---
title: Boosting your online presence and making it easier for readers to find
date: 2026-05-01
date_modified: 2026-12-28
excerpt: Learn how Pureblog uses metadata, sitemaps and RSS feeds, and how its build warnings help you prepare posts for search engines.
---

The visibility of your content online is a key point not to be overlooked if you want to build your audience or, more humbly, share your thoughts. Pureblog has been designed from the ground up to allow the best ranking of your content on search engines (Google, Bing, etc.) and on LLMs (ChatGPT, Claude, Gemini, etc.).

This page explains the features built into Pureblog that improve the visibility of your content.

# Core Web Vitals (_back to the basics_)

Core Web Vitals are Google metrics that evaluate the real user experience of a website through loading speed (_LCP_), responsiveness (_INP_) and visual stability (_CLS_). They are essential for SEO (_Search Engine Optimization_, i.e. ranking factors); they target specific thresholds, namely an _LCP_ ≤ 2.5 s, an _INP_ ≤ 200 ms and a _CLS_ ≤ 0.1, analysed in the [Google Search Console](https://search.google.com/search-console).

The 3 Core Web Vitals are:

- **Loading speed** or [LCP (Largest Contentful Paint)](https://web.dev/articles/lcp): This measures the time needed to display the largest visible element (image, text block) on screen. A good LCP is less than or equal to 2.5 seconds.
- **Interaction responsiveness** or [INP (Interaction to Next Paint)](https://web.dev/articles/inp): This measures the latency of all user interactions (clicks, taps). The measurement is based on the worst interaction. It replaces _FID (First Input Delay)_ as of March 2024, with a target of 200 milliseconds or less.
- **Visual stability** or [CLS (Cumulative Layout Shift)](https://web.dev/articles/cls): This measures unexpected layout shifts. The score must be less than or equal to 0.1 to ensure stable navigation.

These elements are addressed by Pureblog in two ways:

1. The whole of your Pureblog is static HTML. That is, it is built during generation. Pages are lightweight and require no post-processing in the visitor's browser. This means that _LCP_ and _INP_ remain extremely low even with a lot of content.
2. All pages share a single format based on a template under your control. The template ensures consistency across your Pureblog, while remaining customisable (see also [how to customise the design of your Pureblog](posts/004-design-layout-and-typography.en.md)).

![Performance of Pureblog on Google Search Console](assets/img/lighthouse_performance.png)

# Key SEO elements

All key SEO elements are handled by Pureblog.

When you look closely at a Google search result, you find the following key elements:

- The site title
- The icon (_favicon_)
- The URL
- The page title
- The page description

![Anatomy of a Google search result](assets/img/anatomy_google_entry_en.png)

The site title is set in the configuration file (`config/config.yml`) with the `general.site_title` parameter.

The site icon (favicon) is generated automatically by Pureblog from a single emoji defined in the `theme.favicon_emoji` parameter of the configuration file (e.g. `📝`). Pureblog produces an SVG file accessible at `/favicon.svg` and references it on every page of the site, with no external graphical resource required.

The URL is defined by the page `slug` and the language code. The `slug` is derived from the Markdown file name. The `slug` is important for SEO.

The page title and description are defined in the post front matter with the `title` and `excerpt` tags respectively.

Each blog post has a description (`excerpt` in the front matter of your post). This description is generated automatically using the first 200 characters of your post if it is not set. The description is used in the meta tag of your post pages (`<meta name="description" content="..."/>`).

Each language's landing page uses the corresponding description under `languages.meta_descriptions` in `config/config.yml`. The root redirect also uses the description for the first language in `languages.codes`. Write 110–160 characters per description; the build warns about lengths outside this range without stopping.

# Social sharing previews

Pureblog adds [Open Graph](https://ogp.me/) tags to posts and homepages so social platforms can show a title, description and image when you share a link. Posts use their own title and description; homepages use the site title and the description for their language. When you share the root URL, the preview points to the default language homepage.

Set `general.site_url` to the absolute HTTP(S) base URL of your deployed blog. To use the same preview image across the site, set `seo.open_graph_image` to the absolute HTTP(S) URL of a public PNG or JPEG. If you omit it, you can still set `seo.open_graph_fallback_image` to supply an absolute HTTP(S) image URL for `og:image` only. This site uses a transparent 1×1 PNG for that fallback.

Pureblog also adds X (Twitter) Card tags. It requests a large-image card when `seo.open_graph_image` is set and a standard summary card without a `twitter:image` tag otherwise.

# Structured data for search engines and AI tools

Pureblog automatically adds [Schema.org `BlogPosting`](https://schema.org/BlogPosting) structured data to every post page in JSON-LD format. It gives search engines and AI tools a machine-readable way to identify the headline (`headline`), author (`author`), publication date (`datePublished`), and last update (`dateModified`).

The headline and publication date come from the post's `title` and `date` in the front matter. The author comes from `general.author` in `config/config.yml`. When you make a substantial update, set `date_modified` in the front matter (for example, `date_modified: 2026-05-15`). Pureblog uses the same date in `dateModified` and in the visible “last edition” label. If you omit it, Pureblog uses the publication date for both dates in the structured data.

To identify the organization behind your blog, add an `seo.organization` block to `config/config.yml`. Pureblog adds a [Schema.org `Organization`](https://schema.org/Organization) item to the root page and each language homepage. The item's `url` comes from `general.site_url`.

```yaml
seo:
  robots_file: "seo/robots.txt"
  organization:
    name: "Example Organization"
    logo: "https://www.example.com/assets/logo.svg"
    same_as:
      - "https://www.linkedin.com/company/example-organization/"
```

Use an absolute HTTP(S) URL for the logo and at least one official profile URL in `same_as`. Pureblog publishes these links as `sameAs` on the organization itself. List only profiles your organization controls or that officially represent it. If your blog does not represent an organization, omit the block.

# Writing checks during the build

When you run `make build`, Pureblog checks each post and prints any problems to the console. Each warning names the Markdown file and suggests a fix. Warnings do not stop the build.

- Start the post body with a `#` heading if it uses headings, and move down one level at a time (`#`, then `##`, then `###`). You can jump back to any higher level.
- Write a `title` of 50–70 characters and an `excerpt` of 110–160 characters in the front matter. An omitted excerpt still triggers a warning, even though Pureblog generates a fallback description.
- Include at least 50 words in the rendered post body. The front matter does not count.

# Separation between title and URL

Many blogs use the page title as the URL. We think that's a bad idea. Indeed, the page title may contain "stop" words (such as "the", "an", etc.). The URL does not need those "stop" words. The URL should be as short as possible and contain keywords useful for SEO. Furthermore, a change in the page title to fix a typo should not break URLs already referenced on other sites or in search engines.

That is why the page title and the URL are two distinct concepts in Pureblog.

The page title (which appears on the page and is visible to visitors) is set in the front matter of the post (under the `title` tag). It is also that title which is used to build the indexes listing all the pages of the site.

The URL, on the other hand, is built from the post filename. The filename has the form `<id>-<slug>.<lang>.md`. The `id` identifier links together the same page written in different languages. The `slug` is the URL that will be used. The language is the 2-character ISO code (`lang`).

So a file named `002-write-new-post.en.md` will be served at the URL `/en/write-new-post/`.

# The sitemap

A sitemap is an XML file that lists the essential pages, videos and files of a website for search engines. It acts as a map, helping crawlers discover and index content efficiently, especially for new sites or complex structures.

For a blog, it also helps ensure that all pages are indexed, including those no longer on the front page of the site (on a 2nd or 3rd page, for example).

Why is the sitemap important?

- **Fast and complete indexing**: It allows Google and other engines to quickly find all pages, even those poorly interconnected (weak internal linking).
- **Updates signalled**: It tells crawlers the last modification date of pages, prompting them to come back and refresh the index.
- **SEO optimisation**: It helps better convey the structure of the site and index specific contents (videos, images, news).
- **Required for some sites**: Crucial for large sites, recent sites with few external links, or those using rich content (video).

Pureblog automatically generates a sitemap file for your entire Pureblog, taking translations and language availability into account. For each page, the last modification date (`<lastmod>`) is taken from the post date; for index pages, the date used is the date of the most recent post in the relevant language.

The sitemap file is available at the URL <https://www.example.com/sitemap.xml> and it is referenced automatically in the `robots.txt` to make it easier to discover by crawlers (search engines and LLMs).

Example sitemap for this Pureblog: <https://www.pureblog.dev/sitemap.xml>.

# RSS feeds

The RSS feed (_Really Simple Syndication_) is an XML file format used to syndicate and automatically distribute frequently updated web content (articles, news, podcasts). It allows users to subscribe to their favourite sites and receive new updates without having to visit each site individually.

Users can read the latest publications as summaries or full text via dedicated readers such as [Feedly](https://feedly.com/), [Inoreader](https://www.inoreader.com/) or browser extensions.

Pureblog provides one RSS feed per language. RSS feeds are generated automatically when your Pureblog is built. RSS feeds are available at URLs of the form `https://www.example.com/<lang>/feed.xml`.

For the language you are currently reading on this site, the RSS feed is available at <https://www.pureblog.dev/en/feed.xml> and it is referenced on every page in a `<link>` tag for autodiscovery (_RSS autodiscovery_) to ensure easy discovery by third-party applications.

An RSS feed is always made up of a set of articles.

Each article contains:

- A title set in the front matter of your post (`title` tag)
- A description set in the front matter of your post (`excerpt` tag). If this tag is not set, Pureblog automatically uses the first 200 characters of your post.
- The publication moment, made up of the date in the front matter of your post (`date` tag) and the configuration (`publish.default_timezone` and `publish.default_publish_hour`).
- A permalink built from the filename of your post (the famous `slug`). ⚠️ It is important not to change these _slugs_ too much, otherwise it will negatively impact ranking on search engines.

# Configuration files for search engines and LLMs

Pureblog also handles an additional configuration file for search engines and LLMs.

The `robots.txt` file is a text file placed at the root of a website that gives instructions to crawlers about which pages to explore or not. It is mainly used to manage crawl budget and block access to private areas, but does not prevent indexing if the page is linked elsewhere.

Pureblog uses the `robots.txt` file referenced in the configuration (`config/config.yml`) under the `seo.robots_file` parameter. During build, the referenced file is copied to the final site and the `Sitemap:` directive is appended automatically (only if not already present). You can therefore manage the contents of your source `robots.txt` freely without fear of duplicates.

The `robots.txt` file is available at the URL <https://www.pureblog.dev/robots.txt>.

# Other useful features

Pureblog is compatible with browser reader modes without altering the layout.
