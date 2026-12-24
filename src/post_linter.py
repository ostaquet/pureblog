"""Report non-blocking writing checks for a blog post."""

from html.parser import HTMLParser
import re
import sys


_WORD_RE: re.Pattern[str] = re.compile(r"[^\W_]+(?:[’'-][^\W_]+)*")


class _BodyTextParser(HTMLParser):
    """Collect rendered text without counting tags, attributes or script/style data."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden_tag: str = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self.hidden_tag = tag
        if tag in ("br", "hr"):
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag == self.hidden_tag:
            self.hidden_tag = ""
        if tag in ("p", "li", "div", "pre", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self.hidden_tag:
            self.parts.append(data)


def warn_post_content(
    filename: str, title: str, excerpt: str, body_html: str, heading_levels: list[int]
) -> None:
    """Print actionable warnings for a single post without changing its content."""
    messages: list[str] = []
    title_length: int = len(title.strip())
    excerpt_length: int = len(excerpt.strip())
    if not 50 <= title_length <= 70:
        messages.append(f"Title is {title_length} characters; write a title of 50–70 characters.")
    if not 110 <= excerpt_length <= 160:
        messages.append(
            f"Excerpt is {excerpt_length} characters; set `excerpt` in the front matter "
            "to 110–160 characters."
        )

    previous_level: int = 0
    for number, level in enumerate(heading_levels, start=1):
        if level > previous_level + 1:
            expected: str = "#" * (previous_level + 1)
            messages.append(
                f"Markdown heading {number} skips a level ({'#' * level}); "
                f"use {expected} here or add the missing parent heading."
            )
        previous_level = level

    parser: _BodyTextParser = _BodyTextParser()
    try:
        parser.feed(body_html)
        parser.close()
    except AssertionError:
        # HTMLParser rejects unknown marked declarations in raw HTML.
        messages.append("Could not count post body words; check raw HTML for invalid markup.")
    else:
        word_count: int = len(_WORD_RE.findall("".join(parser.parts)))
        if word_count < 50:
            messages.append(
                f"Post body has {word_count} words; add text to reach at least 50 words."
            )

    for message in messages:
        print(f"Warning: {filename}: {message}", file=sys.stderr)
