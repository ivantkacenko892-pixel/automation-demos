"""Core functions: Markdown -> Telegram HTML, hashtags, splitting long posts."""

from __future__ import annotations

import re
from html import escape
from typing import Iterable, List

TELEGRAM_LIMIT = 4096

_CODE = re.compile(r"`([^`\n]+)`")
_LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)")
_HEADING = re.compile(r"^#{1,6}[ \t]+(.+)$", re.MULTILINE)
_BULLET = re.compile(r"^[ \t]*[-*][ \t]+", re.MULTILINE)
_BOLD = re.compile(r"\*\*(?!\s)(.+?)(?<!\s)\*\*", re.DOTALL)
_ITALIC_STAR = re.compile(r"(?<![*\w])\*(?![\s*])(.+?)(?<![\s*])\*(?![*\w])")
_ITALIC_UNDERSCORE = re.compile(r"(?<![_\w])_(?![\s_])(.+?)(?<![\s_])_(?![_\w])")
_HASHTAG = re.compile(r"(?<![\w&])#(\w+)", re.UNICODE)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_PLACEHOLDER = re.compile(r"\x00(\d+)\x00")


def _href(url: str) -> str:
    """Make a URL safe inside href="...": escape & < > and percent-encode quote characters."""
    return escape(url, quote=False).replace('"', "%22").replace("'", "%27")


def markdown_to_telegram_html(text: str) -> str:
    """Convert a small Markdown subset to the HTML that Telegram understands.

    Supported: ``**bold**``, ``*italic*`` / ``_italic_``, `` `code` ``, ``[text](https://url)``,
    ``# headings`` (as bold) and ``- bullet`` lists. Everything else is escaped as plain text.
    """
    stash: List[str] = []

    def keep(html_fragment: str) -> str:
        stash.append(html_fragment)
        return f"\x00{len(stash) - 1}\x00"

    text = text.replace("\x00", "")
    text = _CODE.sub(lambda m: keep(f"<code>{escape(m.group(1), quote=False)}</code>"), text)
    text = _LINK.sub(
        lambda m: keep(f'<a href="{_href(m.group(2))}">{escape(m.group(1), quote=False)}</a>'),
        text,
    )
    text = escape(text, quote=False)
    text = _HEADING.sub(lambda m: f"<b>{m.group(1)}</b>", text)
    text = _BULLET.sub("• ", text)
    text = _BOLD.sub(r"<b>\1</b>", text)
    text = _ITALIC_STAR.sub(r"<i>\1</i>", text)
    text = _ITALIC_UNDERSCORE.sub(r"<i>\1</i>", text)
    return _PLACEHOLDER.sub(lambda m: stash[int(m.group(1))], text)


def extract_hashtags(text: str) -> List[str]:
    """Unique hashtags in order of appearance (case-insensitive); pure numbers are ignored."""
    seen = set()
    result: List[str] = []
    for match in _HASHTAG.finditer(text):
        tag = match.group(1)
        if tag.isdigit() or tag.casefold() in seen:
            continue
        seen.add(tag.casefold())
        result.append(f"#{tag}")
    return result


def _hard_split(piece: str, limit: int) -> List[str]:
    return [piece[start:start + limit] for start in range(0, len(piece), limit)]


def _split_long_paragraph(paragraph: str, limit: int) -> List[str]:
    """Split one oversized paragraph on sentence ends, then on words, then by force."""
    chunks: List[str] = []
    current = ""
    for sentence in _SENTENCE_END.split(paragraph):
        candidate = f"{current} {sentence}".strip() if current else sentence
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            chunks.append(current)
        if len(sentence) <= limit:
            current = sentence
            continue
        current = ""
        for word in sentence.split(" "):
            candidate = f"{current} {word}".strip() if current else word
            if len(candidate) <= limit:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                if len(word) > limit:
                    parts = _hard_split(word, limit)
                    chunks.extend(parts[:-1])
                    current = parts[-1]
                else:
                    current = word
    if current:
        chunks.append(current)
    return chunks


def split_text(text: str, limit: int = TELEGRAM_LIMIT) -> List[str]:
    """Split text into pieces of at most ``limit`` characters, preferring paragraph boundaries."""
    if limit < 1:
        raise ValueError("limit must be positive")
    text = text.strip()
    if not text:
        return []
    pieces: List[str] = []
    current = ""
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            pieces.append(current)
            current = ""
        if len(paragraph) <= limit:
            current = paragraph
        else:
            parts = _split_long_paragraph(paragraph, limit)
            pieces.extend(parts[:-1])
            current = parts[-1]
    if current:
        pieces.append(current)
    return pieces


def format_post(text: str, limit: int = TELEGRAM_LIMIT, extra_hashtags: Iterable[str] = ()) -> List[str]:
    """Return ready-to-send HTML messages, each within the Telegram length limit.

    Hashtags from ``extra_hashtags`` that are missing from the text are appended to the last message.
    """
    tags = [tag if tag.startswith("#") else f"#{tag}" for tag in extra_hashtags]
    present = {tag.casefold() for tag in extract_hashtags(text)}
    footer_tags = [tag for tag in tags if tag.casefold() not in present]

    budget = limit
    for _ in range(8):
        messages = [markdown_to_telegram_html(piece) for piece in split_text(text, budget)]
        if footer_tags and messages:
            messages[-1] = f"{messages[-1]}\n\n{' '.join(footer_tags)}"
        if all(len(message) <= limit for message in messages):
            return messages
        budget = max(1, int(budget * 0.8))  # HTML escaping makes text longer; try a smaller budget
    raise ValueError("could not fit the text into the message limit")
