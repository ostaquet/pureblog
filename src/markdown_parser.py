"""Markdown to HTML rendering for blog posts.

Centralizes the conversion of Markdown bodies into HTML so the builder
stays focused on file orchestration.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Protocol

import markdown
from markdown.core import Markdown
from markdown.extensions import Extension
from markdown.inlinepatterns import SimpleTagInlineProcessor
from markdown.treeprocessors import Treeprocessor


# A leading empty group is required: SimpleTagInlineProcessor uses
# match group 2 as the tag's inner text.
_STRIKETHROUGH_RE: str = r"()~~(.+?)~~"


class _StrikethroughExtension(Extension):
    """Render ``~~text~~`` as ``<del>text</del>``.

    Registered as an inline processor so it is automatically skipped
    inside inline code spans and fenced code blocks.
    """

    def extendMarkdown(self, md: Markdown) -> None:
        md.inlinePatterns.register(
            SimpleTagInlineProcessor(_STRIKETHROUGH_RE, "del"),
            "pureblog-strikethrough",
            175,
        )


class _HeadingTree(Protocol):
    tag: str

    def iter(self) -> Iterator[_HeadingTree]: ...


class _PostHeadingProcessor(Treeprocessor):
    """Reserve h1 for the page title and keep the deepest headings at h6."""

    def __init__(self, md: Markdown, heading_levels: list[int] | None) -> None:
        super().__init__(md)
        self.heading_levels: list[int] | None = heading_levels

    def run(self, root: _HeadingTree) -> None:
        for heading in root.iter():
            if heading.tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                level: int = int(heading.tag[1])
                if self.heading_levels is not None:
                    self.heading_levels.append(level)
                heading.tag = f"h{min(level + 1, 6)}"


class _PostHeadingExtension(Extension):
    def __init__(self, heading_levels: list[int] | None) -> None:
        super().__init__()
        self.heading_levels: list[int] | None = heading_levels

    def extendMarkdown(self, md: Markdown) -> None:
        processor: _PostHeadingProcessor = _PostHeadingProcessor(md, self.heading_levels)
        md.treeprocessors.register(processor, "pureblog-headings", 5)


def render_markdown(text: str, *, heading_levels: list[int] | None = None) -> str:
    """Convert a Markdown body into HTML.

    Body headings start at h2 and are capped at h6. Also supports emphasis (``**bold**``,
    ``_italic_``, ``~~strike~~``), unordered and ordered lists,
    blockquotes (``>``), inline code (`` `code` ``) and fenced code
    blocks (``` ``` ```).
    If provided, heading_levels collects the original Markdown levels in order.
    """
    extensions: list[str | Extension] = [
        "fenced_code",
        _StrikethroughExtension(),
        _PostHeadingExtension(heading_levels),
    ]
    return markdown.markdown(text, extensions=extensions)
