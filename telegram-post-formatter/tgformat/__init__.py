"""Turn Markdown-like text into Telegram-ready HTML messages."""

from .core import extract_hashtags, format_post, markdown_to_telegram_html, split_text

__all__ = ["extract_hashtags", "format_post", "markdown_to_telegram_html", "split_text"]
__version__ = "0.1.0"
