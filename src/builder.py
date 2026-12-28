from datetime import date, datetime
import html
import json
import math
from pathlib import Path
import re
import shutil
from string import Template
import sys
from typing import Any, Callable, TypedDict
from urllib.parse import quote

from typing_extensions import NotRequired
import yaml

from config import BlogConfig, OrganizationConfig
from markdown_parser import render_markdown
from post_linter import warn_post_content


class Post(TypedDict):
    title: str
    date: str
    date_modified: NotRequired[str]
    excerpt: str
    reading_time: int
    post_id: str
    slug: str
    lang: str
    html: str


def render_json_ld(schema: dict[str, object]) -> str:
    """Serialize structured data without letting a value close the script element."""
    payload: str = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{payload}</script>'


class BlogBuilder:
    def __init__(self, cfg: BlogConfig):
        self.cfg = cfg

    def template_globals(self) -> dict[str, str]:
        """Return template substitutions that are the same on every page."""
        year: int = datetime.now(tz=self.cfg.default_timezone).year
        return {
            "site_title": self.cfg.site_title,
            "author": self.cfg.author,
            "year": str(year),
            "favicon": f"{self.cfg.site_url}/favicon.svg",
        }

    def build_site(self) -> None:
        self.prepare_build_dir()
        template: Template = Template(
            self.cfg.template_file.read_text(encoding="utf-8")
        )
        posts: list[Post] = self.load_posts()
        translations: dict[str, dict[str, Post]] = group_translations(posts)
        warn_missing_translations(translations, self.cfg.languages)
        self.warn_missing_images(posts)
        self.warn_missing_internal_links(posts)

        for lang in self.cfg.languages:
            self.build_lang(lang, posts, translations, template)

        self.build_root_redirect()
        self.build_404_page()
        self.build_sitemap(posts)
        self.build_robots()
        self.build_favicon()

        print(f"Built {len(posts)} posts -> {self.cfg.build_dir}/")

    def format_reading_time(self, minutes: int, lang: str) -> str:
        """Return localized reading time string, e.g. '2 min read'."""
        label: str = self.cfg.reading_time_labels[lang]
        return f"{minutes} {label}"

    def prepare_build_dir(self) -> None:
        """Clean and recreate the build directory, copy static assets."""
        if self.cfg.build_dir.exists():
            shutil.rmtree(self.cfg.build_dir)
        self.cfg.build_dir.mkdir()
        shutil.copy2(self.cfg.style_file, self.cfg.build_dir / "style.css")
        self.copy_assets()

    def copy_assets(self) -> None:
        """Copy the configured assets directory into ``build/assets/``."""
        source: Path = self.cfg.assets_dir
        if not source.is_dir():
            print(
                f"Warning: assets directory '{source}' not found; "
                f"no assets will be copied.",
                file=sys.stderr,
            )
            return
        shutil.copytree(source, self.cfg.build_dir / "assets")

    def load_posts(self) -> list[Post]:
        """Glob, parse, and sort all posts by date descending."""
        posts: list[Post] = []
        for p in sorted(self.cfg.posts_dir.glob("*.md")):
            post: Post = parse_post(p, lint=True)
            if post.get("lang") not in self.cfg.languages:
                raise ValueError(f"Language not defined in configuration for file {p}")
            posts.append(post)
        posts.sort(key=lambda p: p["date"], reverse=True)
        return posts

    def format_rfc822_date(self, iso_date: str) -> str:
        """Convert an ISO date string (YYYY-MM-DD) to RFC 822 format for RSS.

        Uses Europe/Brussels timezone and 13:00 as the default publish time.
        """
        dt: datetime = datetime.strptime(iso_date, "%Y-%m-%d").replace(
            hour=self.cfg.default_publish_hour, tzinfo=self.cfg.default_timezone
        )
        return dt.strftime("%a, %d %b %Y %H:%M:%S %z")

    def render_rss_item(self, post: Post, lang: str) -> str:
        """Render a single RSS <item> element for a post."""
        url: str = f"{self.cfg.site_url}/{lang}/{post['slug']}/"
        title_escaped: str = html.escape(post["title"])
        description: str = html.escape(build_post_description(post))
        pub_date: str = self.format_rfc822_date(post["date"])
        return (
            "<item>"
            f"<title>{title_escaped}</title>"
            f"<link>{url}</link>"
            f"<description>{description}</description>"
            f"<pubDate>{pub_date}</pubDate>"
            f"<guid>{url}</guid>"
            "</item>"
        )

    def build_feed(self, lang: str, lang_dir: Path, lang_posts: list[Post]) -> None:
        """Build an RSS 2.0 feed.xml for a given language."""
        feed_url: str = f"{self.cfg.site_url}/{lang}/feed.xml"
        lang_url: str = f"{self.cfg.site_url}/{lang}/"
        items: str = "\n".join(self.render_rss_item(post, lang) for post in lang_posts)
        feed: str = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
            "<channel>\n"
            f"<title>{html.escape(self.cfg.site_title)}</title>\n"
            f"<link>{lang_url}</link>\n"
            f"<description>{html.escape(self.cfg.site_title)}</description>\n"
            f"<language>{lang}</language>\n"
            f'<atom:link href="{feed_url}" rel="self" type="application/rss+xml"/>\n'
            f"{items}\n"
            "</channel>\n"
            "</rss>"
        )
        (lang_dir / "feed.xml").write_text(feed, encoding="utf-8")

    def render_post_schema(self, post: Post) -> str:
        """Serialize BlogPosting data for embedding in the article HTML."""
        return render_json_ld(
            {
                "@context": "https://schema.org",
                "@type": "BlogPosting",
                "headline": post["title"],
                "author": {"@type": "Person", "name": self.cfg.author},
                "datePublished": post["date"],
                "dateModified": post.get("date_modified", post["date"]),
            }
        )

    def render_organization_schema(self) -> str:
        """Render the site's organization identity when configured."""
        organization: OrganizationConfig | None = self.cfg.organization
        if organization is None:
            return ""
        return render_json_ld(
            {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": organization.name,
                "url": self.cfg.site_url,
                "logo": organization.logo,
                "sameAs": organization.same_as,
            }
        )

    def render_open_graph(
        self, title: str, description: str, path: str, page_type: str = "website"
    ) -> str:
        """Render the metadata used when a page is shared on social platforms."""
        properties: dict[str, str] = {
            "og:title": title,
            "og:description": description,
            "og:type": page_type,
            "og:url": f"{self.cfg.site_url}/{quote(path)}",
            "og:site_name": self.cfg.site_title,
        }
        image: str | None = (
            self.cfg.open_graph_image or self.cfg.open_graph_fallback_image
        )
        if image is not None:
            properties["og:image"] = image
        return "\n    ".join(
            f'<meta property="{name}" content="{html.escape(value, quote=True)}">'
            for name, value in properties.items()
        )

    def render_twitter_card(self, title: str, description: str) -> str:
        """Render the metadata used when a page is shared on X."""
        image: str | None = self.cfg.open_graph_image
        fields: dict[str, str] = {
            "twitter:card": "summary",
            "twitter:title": title,
            "twitter:description": description,
        }
        if image is not None:
            fields["twitter:image"] = image
        return "\n    ".join(
            f'<meta name="{name}" content="{html.escape(value, quote=True)}">'
            for name, value in fields.items()
        )

    def render_post_dates(self, post: Post) -> str:
        """Show publication and, when supplied, the last edition date."""
        published: str = html.escape(post["date"])
        publication_time: str = f"<time>{published}</time>"
        if "date_modified" not in post:
            return publication_time
        modified: str = post["date_modified"]
        label: str = html.escape(self.cfg.last_edition_labels[post["lang"]])
        return (
            f'{publication_time} <time class="last-edition" datetime="{modified}">'
            f"({label} {modified})</time>"
        )

    def build_post_pages(
        self,
        lang: str,
        lang_dir: Path,
        lang_posts: list[Post],
        translations: dict[str, dict[str, Post]],
        template: Template,
    ) -> None:
        """Write individual post pages for a given language."""
        available_langs: list[str] = self.cfg.languages
        for post in lang_posts:
            slug: str = post["slug"]
            post_id: str = post["post_id"]
            post_dir: Path = lang_dir / slug
            post_dir.mkdir(parents=True)
            sibling_posts: dict[str, Post] = translations.get(post_id, {})

            def resolve(
                other_lang: str, sp: dict[str, Post] = sibling_posts
            ) -> tuple[str, bool]:
                if other_lang in sp:
                    return (f"../../{other_lang}/{sp[other_lang]['slug']}/", True)
                return ("./", False)

            switcher: str = render_lang_switcher(lang, available_langs, resolve)
            back_label: str = self.cfg.back_labels[lang]
            reading_time_str: str = self.format_reading_time(post["reading_time"], lang)
            description: str = post["excerpt"] or html.unescape(
                build_post_description(post)
            )
            page: str = template.substitute(
                title=post["title"],
                site_title_tag="p",
                lang=lang,
                lang_switcher=switcher,
                description=html.escape(description, quote=True),
                open_graph=self.render_open_graph(
                    post["title"], description, f"{lang}/{slug}/", "article"
                ),
                twitter_card=self.render_twitter_card(post["title"], description),
                content=(
                    f'<a href="../" class="back-link">{back_label}</a>'
                    f"<article>"
                    f"<h1>{post['title']}</h1>"
                    f'<div class="meta">'
                    f"{self.render_post_dates(post)}"
                    f'<span class="reading-time">{reading_time_str}</span>'
                    f"</div>"
                    f"{rewrite_post_html_for_page(post['html'], '../..', self.cfg.posts_dir.name)}"
                    f"</article>"
                    f"{self.render_post_schema(post)}"
                ),
                root="../..",
                **self.template_globals(),
            )
            (post_dir / "index.html").write_text(page, encoding="utf-8")

    def build_index_page(
        self,
        lang: str,
        lang_dir: Path,
        lang_posts: list[Post],
        template: Template,
    ) -> None:
        """Write the index page for a given language."""
        available_langs: list[str] = self.cfg.languages
        switcher: str = render_lang_switcher(
            lang,
            available_langs,
            lambda other_lang: (f"../{other_lang}/", True),
        )
        items: list[str] = []
        for post in lang_posts:
            description: str = build_post_description(post)
            excerpt_html: str = f'<p class="excerpt">{description}</p>'
            reading_time_str: str = self.format_reading_time(post["reading_time"], lang)
            items.append(
                f"<article>"
                f'<h2 class="post-list-title"><a href="{post["slug"]}/">{post["title"]}</a></h2>'
                f'<div class="meta">'
                f"<time>{post['date']}</time>"
                f'<span class="reading-time">{reading_time_str}</span>'
                f"</div>"
                f"{excerpt_html}"
                f"</article>"
            )
        index_content: str = "\n".join(items)
        meta_description: str = self.cfg.meta_descriptions[lang]
        description_length: int = len(meta_description.strip())
        if not 110 <= description_length <= 160:
            print(
                f"Warning: languages.meta_descriptions.{lang}: Meta description is "
                f"{description_length} characters; write a description of 110–160 characters.",
                file=sys.stderr,
            )
        page: str = template.substitute(
            title=self.cfg.site_title,
            site_title_tag="h1",
            lang=lang,
            lang_switcher=switcher,
            description=html.escape(meta_description, quote=True),
            open_graph=self.render_open_graph(
                self.cfg.site_title, meta_description, f"{lang}/"
            ),
            twitter_card=self.render_twitter_card(
                self.cfg.site_title, meta_description
            ),
            content=index_content + self.render_organization_schema(),
            root="..",
            **self.template_globals(),
        )
        (lang_dir / "index.html").write_text(page, encoding="utf-8")

    def build_lang(
        self,
        lang: str,
        posts: list[Post],
        translations: dict[str, dict[str, Post]],
        template: Template,
    ) -> None:
        """Build all pages for a given language."""
        lang_dir: Path = self.cfg.build_dir / lang
        lang_dir.mkdir(parents=True, exist_ok=True)
        lang_posts: list[Post] = [p for p in posts if p["lang"] == lang]
        self.build_post_pages(lang, lang_dir, lang_posts, translations, template)
        self.build_index_page(lang, lang_dir, lang_posts, template)
        self.build_feed(lang, lang_dir, lang_posts)

    def build_sitemap(self, posts: list[Post]) -> None:
        """Write sitemap.xml listing all language indexes and post pages."""
        latest_per_lang: dict[str, str] = {}
        for post in posts:
            current: str = latest_per_lang.get(post["lang"], "")
            if post["date"] > current:
                latest_per_lang[post["lang"]] = post["date"]

        entries: list[str] = []
        for lang in self.cfg.languages:
            loc: str = f"{self.cfg.site_url}/{lang}/"
            if lang in latest_per_lang:
                entries.append(
                    f"<url><loc>{loc}</loc>"
                    f"<lastmod>{latest_per_lang[lang]}</lastmod></url>"
                )
            else:
                entries.append(f"<url><loc>{loc}</loc></url>")
        for post in posts:
            post_loc: str = f"{self.cfg.site_url}/{post['lang']}/{post['slug']}/"
            entries.append(
                f"<url><loc>{post_loc}</loc><lastmod>{post['date']}</lastmod></url>"
            )

        sitemap: str = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(entries)
            + "\n</urlset>"
        )
        (self.cfg.build_dir / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    def build_robots(self) -> None:
        """Copy seo/robots.txt to build/, ensuring the Sitemap directive is set."""
        directive: str = f"Sitemap: {self.cfg.site_url}/sitemap.xml"
        if not self.cfg.robots_file.is_file():
            print(
                f"Warning: {self.cfg.robots_file} not found; skipping robots.txt generation.",
                file=sys.stderr,
            )
            return
        source_text: str = self.cfg.robots_file.read_text(encoding="utf-8")
        if directive not in source_text:
            if source_text and not source_text.endswith("\n"):
                source_text += "\n"
            source_text += directive + "\n"
        (self.cfg.build_dir / "robots.txt").write_text(source_text, encoding="utf-8")

    def warn_missing_images(self, posts: list[Post]) -> None:
        """Emit a stderr warning for each post-internal image that is missing."""
        prefix: str = self.cfg.assets_dir.name + "/"
        for post in posts:
            for src in extract_relative_image_sources(post["html"]):
                if not src.startswith(prefix):
                    continue
                relative: str = src[len(prefix) :]
                target: Path = self.cfg.assets_dir / relative
                if target.is_file():
                    continue
                print(
                    f"Warning: post '{post['post_id']}-{post['slug']}.{post['lang']}' "
                    f"references missing image '{src}' (expected at {target}).",
                    file=sys.stderr,
                )

    def warn_missing_internal_links(self, posts: list[Post]) -> None:
        """Warn for each ``posts/{stem}.md`` link that does not resolve."""
        posts_dir_name: str = self.cfg.posts_dir.name
        for post in posts:
            stems: list[str] = extract_internal_post_link_stems(
                post["html"], posts_dir_name
            )
            for stem in stems:
                target: Path = self.cfg.posts_dir / f"{stem}.md"
                if target.is_file():
                    continue
                print(
                    f"Warning: post '{post['post_id']}-{post['slug']}.{post['lang']}' "
                    f"links to missing post '{posts_dir_name}/{stem}.md' "
                    f"(expected at {target}).",
                    file=sys.stderr,
                )

    def build_404_page(self) -> None:
        """Write a self-contained 404 page with inlined CSS and absolute URLs.

        The page uses no relative paths so it renders correctly regardless of
        the URL depth at which the hosting provider serves it (e.g. Firebase
        serves build/404.html for any unmatched URL under any sub-path).
        """
        default_lang: str = self.cfg.languages[0]
        not_found_label: str = self.cfg.not_found_labels[default_lang]
        home_label: str = self.cfg.not_found_home_labels[default_lang]
        home_url: str = f"{self.cfg.site_url}/{default_lang}/"
        css: str = self.cfg.style_file.read_text(encoding="utf-8")
        year: int = datetime.now(tz=self.cfg.default_timezone).year
        favicon_url: str = f"{self.cfg.site_url}/favicon.svg"
        site_title_escaped: str = html.escape(self.cfg.site_title)
        author_escaped: str = html.escape(self.cfg.author)
        switcher: str = render_lang_switcher(
            default_lang,
            self.cfg.languages,
            lambda lang: (f"{self.cfg.site_url}/{lang}/", True),
        )
        content: str = (
            f'<h1>{not_found_label}</h1><p><a href="{home_url}">{home_label}</a></p>'
        )
        page: str = (
            f'<!DOCTYPE html>\n<html lang="{default_lang}">\n<head>\n'
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>404 \u2013 {not_found_label}</title>\n"
            '<meta name="description" content="">\n'
            f'<link rel="icon" type="image/svg+xml" href="{favicon_url}">\n'
            f"<style>\n{css}</style>\n"
            "</head>\n<body>\n"
            "<header>\n"
            f'    <p class="site-title"><a href="{home_url}">{site_title_escaped}</a></p>\n'
            f"    {switcher}\n"
            "</header>\n"
            "<main>\n"
            f"    {content}\n"
            "</main>\n"
            "<footer>\n"
            f"    <p>&copy; {author_escaped} {year}</p>\n"
            "</footer>\n"
            "</body>\n</html>"
        )
        (self.cfg.build_dir / "404.html").write_text(page, encoding="utf-8")

    def build_favicon(self) -> None:
        """Render ``general.favicon_emoji`` into ``build/favicon.svg``."""
        emoji: str = html.escape(self.cfg.favicon_emoji, quote=True)
        svg: str = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            '<text x="50" y="55" font-size="80" text-anchor="middle"'
            ' dominant-baseline="central">'
            f"{emoji}"
            "</text>"
            "</svg>\n"
        )
        (self.cfg.build_dir / "favicon.svg").write_text(svg, encoding="utf-8")

    def build_root_redirect(self) -> None:
        """Write a root index.html that redirects to the default language."""
        default_lang: str = self.cfg.languages[0]
        feed_url: str = f"{default_lang}/feed.xml"
        favicon_url: str = f"{self.cfg.site_url}/favicon.svg"
        title_escaped: str = html.escape(self.cfg.site_title, quote=True)
        description: str = self.cfg.meta_descriptions[default_lang]
        open_graph: str = self.render_open_graph(
            self.cfg.site_title, description, f"{default_lang}/"
        )
        twitter_card: str = self.render_twitter_card(self.cfg.site_title, description)
        redirect_html: str = (
            f'<!DOCTYPE html>\n<html lang="{default_lang}" prefix="og: https://ogp.me/ns#">'
            "\n<head>\n"
            '<meta charset="utf-8">\n'
            f'<meta http-equiv="refresh" content="0;url={default_lang}/">\n'
            f'<meta name="description" content="{html.escape(description, quote=True)}">\n'
            f"{open_graph}\n"
            f"{twitter_card}\n"
            f'<link rel="icon" type="image/svg+xml" href="{favicon_url}">\n'
            f'<link rel="alternate" type="application/rss+xml"'
            f' title="{title_escaped}" href="{feed_url}">\n'
            f"{self.render_organization_schema()}"
            "</head>\n<body></body>\n</html>"
        )
        (self.cfg.build_dir / "index.html").write_text(redirect_html, encoding="utf-8")


def warn_missing_translations(
    translations: dict[str, dict[str, "Post"]],
    languages: list[str],
) -> None:
    """Print a warning to stderr for each post missing one or more translations."""
    for post_id in sorted(translations.keys()):
        by_lang: dict[str, Post] = translations[post_id]
        missing: list[str] = [lang for lang in languages if lang not in by_lang]
        if not missing:
            continue
        sample_post: Post = next(iter(by_lang.values()))
        print(
            f"Warning: post {post_id} ('{sample_post['title']}') is missing "
            f"translation(s): {', '.join(missing)}",
            file=sys.stderr,
        )


_RELATIVE_IMG_SRC_RE: re.Pattern[str] = re.compile(
    r'(<img\b[^>]*?\bsrc=")(?!https?://|/|#)([^"]+)(")',
    flags=re.IGNORECASE,
)

_NEW_TAB_HREF_RE: re.Pattern[str] = re.compile(
    r'(<a\b[^>]*?)\bhref="tab:([^"]*)"([^>]*>)',
    flags=re.IGNORECASE,
)


def extract_relative_image_sources(html_text: str) -> list[str]:
    """Return all relative ``src`` values from ``<img>`` tags in ``html_text``."""
    return [match.group(2) for match in _RELATIVE_IMG_SRC_RE.finditer(html_text)]


def rewrite_relative_image_sources(html_text: str, root: str) -> str:
    """Prefix relative ``<img src="...">`` paths with ``root`` so they resolve.

    Absolute URLs (``http://...``, ``https://...``), root-relative URLs
    (``/foo``) and fragment URLs (``#anchor``) are left untouched.
    """
    return _RELATIVE_IMG_SRC_RE.sub(
        lambda m: f"{m.group(1)}{root}/{m.group(2)}{m.group(3)}",
        html_text,
    )


def _internal_post_link_re(posts_dir_name: str) -> re.Pattern[str]:
    """Compile a regex matching ``<a href="{posts_dir}/{stem}.md">`` openings."""
    return re.compile(
        r'(<a\b[^>]*?\bhref=")' + re.escape(posts_dir_name) + r'/([^"]+)\.md(")',
        flags=re.IGNORECASE,
    )


def rewrite_new_tab_links(html_text: str) -> str:
    """Convert ``href="tab:URL"`` into a same-tag link that opens in a new tab.

    The ``tab:`` prefix is stripped from the URL and ``target="_blank"`` plus
    ``rel="noopener noreferrer"`` (for tabnabbing protection) are appended to
    the opening tag.
    """
    return _NEW_TAB_HREF_RE.sub(
        lambda m: (
            f'{m.group(1)}href="{m.group(2)}"'
            f' target="_blank" rel="noopener noreferrer"{m.group(3)}'
        ),
        html_text,
    )


def rewrite_internal_post_links(html_text: str, root: str, posts_dir_name: str) -> str:
    """Rewrite ``href="{posts_dir}/{stem}.md"`` links to the built page URL.

    Each stem is parsed via :func:`split_stem`; the resulting URL is
    ``{root}/{lang}/{slug}/`` so the link works from any page depth.
    Stems that fail to parse are left untouched.
    """
    pattern: re.Pattern[str] = _internal_post_link_re(posts_dir_name)

    def replace(match: re.Match[str]) -> str:
        stem: str = match.group(2)
        try:
            _, slug, lang = split_stem(stem)
        except ValueError:
            return match.group(0)
        return f"{match.group(1)}{root}/{lang}/{slug}/{match.group(3)}"

    return pattern.sub(replace, html_text)


def transform_post_links(html_text: str, root: str, posts_dir_name: str) -> str:
    """Apply all post-link rewrites: new-tab markers and internal post links."""
    html_text = rewrite_new_tab_links(html_text)
    html_text = rewrite_internal_post_links(html_text, root, posts_dir_name)
    return html_text


def rewrite_post_html_for_page(html_text: str, root: str, posts_dir_name: str) -> str:
    """Apply image-source and link rewrites needed to render ``html_text``."""
    html_text = rewrite_relative_image_sources(html_text, root)
    html_text = transform_post_links(html_text, root, posts_dir_name)
    return html_text


def extract_internal_post_link_stems(html_text: str, posts_dir_name: str) -> list[str]:
    """Return all stems referenced via ``href="{posts_dir}/{stem}.md"``."""
    pattern: re.Pattern[str] = _internal_post_link_re(posts_dir_name)
    return [match.group(2) for match in pattern.finditer(html_text)]


def build_post_description(post: Post) -> str:
    """Return the post description: excerpt or truncated plain text."""
    if post["excerpt"]:
        return post["excerpt"]
    plain: str = re.sub(r"<[^>]+>", "", post["html"])
    if len(plain) <= 200:
        return plain
    return plain[:200] + "..."


def render_lang_switcher(
    current_lang: str,
    available_langs: list[str],
    link_builder: Callable[[str], tuple[str, bool]],
) -> str:
    """Generate a language switcher nav element.

    `link_builder` returns `(href, is_translated)` for each other language.
    When `is_translated` is False the link is rendered strikethrough so the
    reader can see the translation is missing without hitting a 404.
    """
    items: list[str] = []
    for lang in available_langs:
        if lang == current_lang:
            items.append(f"<span>{lang}</span>")
            continue
        href: str
        is_translated: bool
        href, is_translated = link_builder(lang)
        if is_translated:
            items.append(f'<a href="{href}">{lang}</a>')
        else:
            items.append(f'<a href="{href}" class="missing-translation">{lang}</a>')
    return '<nav class="lang-switcher">' + " | ".join(items) + "</nav>"


def group_translations(posts: list[Post]) -> dict[str, dict[str, Post]]:
    """Group posts by post_id, then by lang. Returns {post_id: {lang: Post}}."""
    groups: dict[str, dict[str, Post]] = {}
    for post in posts:
        post_id: str = post["post_id"]
        if post_id not in groups:
            groups[post_id] = {}
        groups[post_id][post["lang"]] = post
    return groups


def parse_post(filepath: Path, *, lint: bool = False) -> Post:
    """Read a markdown file with YAML frontmatter, return post dict."""
    raw: str = filepath.read_text(encoding="utf-8")
    parts: list[str] = raw.split("---", 2)
    frontmatter: str = parts[1]
    body: str = parts[2]
    try:
        metadata: dict[str, Any] = yaml.safe_load(frontmatter)
    except ValueError as exc:
        raise ValueError(f"{filepath.name}: invalid YAML front matter: {exc}") from exc
    title: str = metadata["title"]
    excerpt: str = metadata.get("excerpt", "")
    heading_levels: list[int] | None = [] if lint else None
    content: str = render_markdown(body, heading_levels=heading_levels)
    if heading_levels is not None:
        warn_post_content(filepath.name, title, excerpt or "", content, heading_levels)
    post_id: str
    slug: str
    lang: str
    post_id, slug, lang = split_stem(filepath.stem)
    post: Post = {
        "title": title,
        "date": str(metadata["date"]),
        "excerpt": excerpt,
        "reading_time": estimate_reading_time(body),
        "post_id": post_id,
        "slug": slug,
        "lang": lang,
        "html": content,
    }
    if "date_modified" in metadata:
        modified: str = str(metadata["date_modified"])
        try:
            if date.fromisoformat(modified).isoformat() != modified:
                raise ValueError
        except ValueError as exc:
            raise ValueError(
                f"{filepath.name}: date_modified must be YYYY-MM-DD"
            ) from exc
        post["date_modified"] = modified
    return post


def estimate_reading_time(text: str) -> int:
    """Estimate reading time in minutes from raw markdown text."""
    word_count: int = len(text.split())
    return max(1, math.ceil(word_count / 200))


def split_stem(stem: str) -> tuple[str, str, str]:
    """Extract post_id, slug, and lang from a stem like '001-hello-world.en'.

    Returns (post_id, slug, lang).
    """
    dot_index: int = stem.rfind(".")
    if dot_index == -1:
        raise ValueError(f"No language suffix in stem: {stem!r}")
    prefix_slug: str = stem[:dot_index]
    lang: str = stem[dot_index + 1 :]
    dash_index: int = prefix_slug.find("-")
    if dash_index == -1:
        raise ValueError(f"No prefix-slug separator in stem: {stem!r}")
    post_id: str = prefix_slug[:dash_index]
    slug: str = prefix_slug[dash_index + 1 :]
    if not post_id.isdigit():
        raise ValueError(f"Non-numeric prefix {post_id!r} in stem: {stem!r}")
    if not slug:
        raise ValueError(f"Empty slug in stem: {stem!r}")
    return post_id, slug, lang
