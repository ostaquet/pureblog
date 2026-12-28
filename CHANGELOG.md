# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- X (Twitter) Cards for posts, language homepages, and the root redirect. Cards reuse the page title, description, and optional `seo.open_graph_image` (_0048-twitter_card_).
- Open Graph social previews for posts, language homepages, and the root redirect, with absolute page URLs and an optional site-wide image (`seo.open_graph_image`) (_0047-open_graph_).
- Post pages show the optional `date_modified` next to the publication date using `languages.last_edition_labels`. The displayed date matches `dateModified` in the post’s structured data (_0046-modified_date_).
- Configurable Schema.org `Organization` JSON-LD on the root and language homepages, with a name, site URL, logo, and official `sameAs` links (_0045-add_organization_schema_).
- Build-time warnings for language landing page meta descriptions outside 110–160 characters. Landing pages use the matching `languages.meta_descriptions` entry and escape it for HTML (_0044-add_meta_for_landing_).
- Post pages include Schema.org `BlogPosting` JSON-LD with the headline, author, publication date, and an optional `date_modified` date that defaults to the publication date (_0043-improve_ai_reading_).
- Build-time writing checks warn about skipped Markdown heading levels, titles outside 50–70 characters, excerpts outside 110–160 characters, and post bodies under 50 words (_0042-add_linter_).
- Footer credit link: the default template now displays a right-aligned `Powered by Pureblog 🤍` link next to the copyright notice (_footer-credit-link_).
- Localized root-page SEO meta descriptions configured under `languages.meta_descriptions`; the description for the default language is included in the root redirect (_0040-add_meta_on_root_).
- Documentation for emoji favicon customization: new "Favicon from an emoji" section in the design posts (`004`) in English, French and Dutch. Explains how to set `theme.favicon_emoji` and why SVG + emoji is preferable to a classic PNG/ICO icon set (_0037-emoji-customization_).
- Custom 404 page (`build/404.html`) generated automatically at build time using the site template and branding. The page displays a "page not found" message in the default language with a link back to the homepage and a full language switcher. Two new mandatory config entries under `languages`: `not_found_labels` and `not_found_home_labels` (_0035-add-404-page_).

### Changed

- Firebase Hosting redirects `/` to `/en/` with an HTTP 301. The generated HTML redirect remains available for other hosts.
- The Pureblog website sets `og:image` to a transparent 1×1 PNG via `seo.open_graph_fallback_image` and keeps X (Twitter) summary cards without an image (_0047-open_graph_, _0048-twitter_card_).

### Performance

- Google Fonts loading is no longer render-blocking: the Lora stylesheet is preloaded and applied asynchronously, with a `noscript` fallback (_0039-speedup_load_).

### Fixed

- Restored Python 3.10 compatibility for `BlogPosting` generation and matched the Docker end-to-end runner's Playwright package to its bundled browsers (_0044-add_meta_for_landing_).
- Fixed title-length warnings in the Dutch design and multilingual management guides.
- Aligned the French and Dutch titles of the online visibility guide with the English title.
- Aligned the English and Dutch titles of the post-writing guide with the French title.
- Updated the English, French, and Dutch documentation titles, excerpts, and contribution guides to clear the build-time writing warnings (_0042-add_linter_).
- Favicon now displays correctly in feed readers such as Inoreader: the `<link rel="icon">` tag uses an absolute URL derived from `general.site_url` and is also present in the root redirect `index.html` (previously only relative references on language pages) (_0038-favicon-in-inoreader_).
- 404 page now works correctly when served from any URL depth (e.g. `/en/brol` as well as `/brol`): the stylesheet is inlined directly in the HTML and all navigation links use absolute URLs derived from `general.site_url`, removing all relative-path dependencies (_0036-fix-404_).

### Fixed

- RSS autodiscovery `<link>` tag is now also present in the root `index.html` (the redirect page), pointing to the default language's feed. The root redirect also uses the configured default language instead of the hardcoded `en` (_0034-rss-discovery-on-root_).

### Changed

- Page titles are the only `h1` on generated content pages. On language home pages, the blog name appears once as a larger `h1`, and each post title is a linked `h2`. On post pages, the site banner uses regular text and Markdown body headings start at `h2` for `#` and stop at `h6` (_0041-html_tags_management_).
- The title is a link to the current language and not to the default language.

## [1.1.1]

### Added

- English translations of the user-facing documentation under `posts/` (`001-getting-started.en.md`, `002-write-a-new-post.en.md`, `004-design-layout-and-typography.en.md`, `005-multilingual-management.en.md`, `006-online-visibility.en.md`, `010-contributions-and-open-source.en.md`). `AGENTS.md` updated so future feature work updates the French and English posts together (_0032-translate-user-doc-to-en_).
- Dutch translations of the user-facing documentation under `posts/` (`001-eerste-stappen.nl.md`, `002-een-nieuw-bericht-schrijven.nl.md`, `004-ontwerp-opmaak-en-typografie.nl.md`, `005-meertalig-beheer.nl.md`, `006-online-zichtbaarheid.nl.md`, `010-bijdragen-en-open-source.nl.md`). `AGENTS.md` updated so future feature work updates the French, English and Dutch posts together (_0033-translate-user-doc-to-nl_).
- Setup the deployment on Firebase Hosting.

### Changed

- Improve overall documentation.
- Change end-to-end testing in order to have a separated environment for E2E testing. The Pureblog used for E2E tests is living now in `e2e/e2e_test_pureblog` and the documentation has been updated.

## [1.1.0]

### Added

- Emoji-based favicon: new mandatory `general.favicon_emoji` config field (validated as a single emoji-like grapheme). The build renders an SVG favicon at `/favicon.svg` containing the emoji and the page template references it via `<link rel="icon" type="image/svg+xml">`, suppressing the browser's default `favicon.ico` 404 (_0031-add-favicon_)
- Configurable header and footer: the page header `h1` now substitutes `$site_title` from `general.site_title`, and the footer renders `© $author $year` driven by the new mandatory `general.author` field plus the build-time current year (in `publish.default_timezone`). New template placeholders: `$site_title`, `$author`, `$year` (_0030-substitute-others-tags_)
- Link support in blog posts: auto-links (`<URL>`), standard inline links (`[label](URL)`, same tab), new-tab links via a `tab:` URL prefix (rewritten at build time to `target="_blank" rel="noopener noreferrer"`), and internal post links of the form `[label](posts/{stem}.md)` (rewritten to `/{lang}/{slug}/` from any page depth). Missing internal-link targets emit a stderr warning. Documented in `docs/markdown-cheatsheet.md` (_0029-support-links_)
- Responsive image styling: post images are constrained to the article's text width via `article img { max-width: 100%; height: auto; }` so oversized images shrink to fit the layout (including on window resize) while smaller images keep their natural size. Verified end-to-end across narrow and wide viewports (_0028-format-images_)
- Image support in blog posts: standard Markdown `![alt](url)` syntax for both external (absolute) URLs and internal assets. The configured `general.assets_dir` directory (default `assets/`) is copied verbatim into `build/assets/` on every build, relative `<img>` paths are rewritten per page so they resolve from any depth, and a stderr warning is emitted for any referenced internal image that is missing on disk. Documented in `docs/markdown-cheatsheet.md` (_0027-support-images_)
- Extended Markdown support for blog posts: headers (`#` to `####`), bold, italic, strikethrough (`~~text~~`), unordered and ordered lists, blockquotes, inline code and fenced code blocks. Markdown-to-HTML conversion now lives in `src/markdown_parser.py` (with dedicated tests in `src/test_markdown_parser.py`) and is documented in `docs/markdown-cheatsheet.md` (_0026-support-extensive-markdown_)
- End-to-end test suite under `e2e/` (Dockerfile based on `mcr.microsoft.com/playwright/python`, entrypoint `e2e/run.sh`, tests in `e2e/test_e2e.py`) covering root redirect, per-language indexes, post rendering, language switching, missing-translation self-link, RSS feeds, sitemap and `robots.txt`. Invoked via `make e2e` and kept separate from `make test` (_0025-add-e2e-tests_)
- Auto-generated `sitemap.xml` listing language indexes and post pages with `lastmod` dates, plus `robots.txt` copied from `seo/robots.txt` with the `Sitemap:` directive injected (_0022-improve-seo_)
- Localized back link on post pages: "Back" (en), "Retour" (fr), "Terug" (nl) (_0018-back-link-localization_)
- Strikethrough for missing-translation links is now applied via the `.missing-translation` CSS class in `theme/style.css` instead of the `<s>` HTML element, making it easier to customize in the theme (_0021-missing-translation-with-css_)
- Add support of agentic tool Opencode (details in `.opencode` with a safe setup as already done for Claude Code)
- Linter and SAST tooling: `flake8`, `mypy --strict`, and `bandit` are now run via `make lint`. Configuration lives in `.flake8` and `pyproject.toml`. `requirements.txt` updated; existing source code adjusted to pass all three checks (_0024-add-python-linter_)

### Changed

- Move theme files (raw template and css) out of source code
- Configuration manager: blog settings now live in `config/config.yml` (general, languages, publish, theme), loaded and validated by `src/config.py`. `build.py` accepts `--config <path>` to point at an alternative file (_0019-config-mgnt_)
- Warning on stderr when a post is missing one or more translations; language switcher renders missing-translation links as strikethrough pointing to the current page (avoids 404s) (_0020-handle-not-translated-post_)
- Split module between `main.py` and `builder.py` to ease the architecture + Refactored unit tests to follow the new module split (CLI in `src/main.py`, generator in `src/builder.py` as `BlogBuilder`); tests live in `src/test_builder.py` and `src/test_config.py` (_0023-refactor-builder-unit-test_)
- Refactor agentic framework: adjust some parts of Claude Code and move `.claude/tasks` to `.tasks` in order to use different tools.

## [1.0.0]

### Added

- RSS feed dates use Europe/Brussels timezone with 13:00 default publish time (_0015-publishing-date-and-hour_)
- Index page shows fallback description (first 200 chars) when no excerpt is set (_0014-fallback-if-excerpt-not-set-on-index_)
- SEO meta description falls back to first 200 characters of post body when no excerpt is set (_0013-fallback-if-excerpt-not-set_)
- RSS feed description uses post excerpt, with fallback to first 200 characters of plain text (_0012-rss-feed-with-excerpt_)
- Per-language RSS 2.0 feeds at `/{lang}/feed.xml` with RSS autodiscovery `<link>` in all HTML pages (_0011-add-rss-feeds_)
- Estimated reading time displayed on post pages and index pages, localized for en/fr/nl (_0010-add-estimated-reading-time_)
- Post excerpts displayed on index page and as `<meta name="description">` for SEO (_0009-add-excerpt_)
- Clean editorial blog design with Lora serif web font (_0008-improve-blog-design_)
- "Back" navigation link on post pages (_0008-improve-blog-design_)
- Multi-language support for English (`en`), French (`fr`), and Dutch (`nl`) (_0006-multi-language-support_)
- Language switcher navigation on all pages (_0006-multi-language-support_)
- Root redirect from `/` to `/en/` (_0006-multi-language-support_)
- Per-language URL structure: `/{lang}/{slug}/` (_0006-multi-language-support_)
- Per-language SEO-friendly slugs via numeric filename prefix (_0007-improve-multi-language-seo_)

### Changed

- Post page layout: h1 title first, then date + reading time in meta div, then content (_0017-improve-design-of-post_)
- Index page layout: title on first line, date and reading time on second, excerpt on third (_0016-improve-design-of-index_)
- Redesigned CSS with editorial typography, refined color palette (`#1a1a1a` text, `#2c5282` accent), improved spacing and layout (_0008-improve-blog-design_)
- Language switcher styled with uppercase labels and active language emphasis (_0008-improve-blog-design_)
- Index page articles now display date above title for cleaner visual hierarchy (_0008-improve-blog-design_)
- Code blocks and blockquotes refined with subtle backgrounds and borders (_0008-improve-blog-design_)
- Post filenames now use `{prefix}-{slug}.{lang}.md` convention with numeric prefix linking translations (e.g. `001-hello-world.en.md` and `001-bonjour-le-monde.fr.md`) (_0007-improve-multi-language-seo_)
- Language switcher on post pages links to the correct per-language slug for each translation (_0007-improve-multi-language-seo_)
- `build.py` decomposed into smaller functions: `prepare_build_dir`, `load_posts`, `build_lang`, `build_post_pages`, `build_index_page`, `build_root_redirect` (_0006-multi-language-support_)
- Template uses `$lang` and `$lang_switcher` placeholders (_0006-multi-language-support_)

## [0.0.1]

### Added

- Minimal blog engine: Python build script converting Markdown posts to static HTML (_0000-base-of-the-blog_)
- Single HTML template with clean URL structure (`/post-slug/`) (_0000-base-of-the-blog_)
- Minimal CSS stylesheet with responsive design (_0000-base-of-the-blog_)
- Makefile with `install`, `build`, `serve`, and `clean` targets (_0000-base-of-the-blog_)
- Sample "Hello World" post demonstrating frontmatter format (_0000-base-of-the-blog_)
- Separate Python virtual environments for Docker (`.venv_docker`) and local (`.venv_local`) to avoid cross-architecture conflicts (_0004-improve-makefile_)

### Changed

- Added explicit type annotations to all functions and variables in `build.py` and `test_build.py` (_0005-clean-code-and-lint_)
- Introduced `Post` TypedDict for type-safe post data (_0005-clean-code-and-lint_)
- Renamed `build()` to `build_site()` for verb-based function naming (_0005-clean-code-and-lint_)
- Added `types-Markdown` and `types-PyYAML` stubs for Pylance compatibility (_0005-clean-code-and-lint_)
- Added Pyright `extraPaths` config in `pyproject.toml` for Pylance import resolution (_0005-clean-code-and-lint_)
