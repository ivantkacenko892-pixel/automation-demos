# telegram-post-formatter

Turn plain Markdown-style text into **Telegram-ready HTML messages**: correct escaping, bold/italic/links/code,
bullet lists, hashtag handling, and automatic splitting of long posts under Telegram's 4096-character limit.

> Portfolio demo project. Pure Python standard library, no third-party dependencies.

## Demo

Input (`examples/post.md`):

```markdown
# Weekly update

**Big news:** we shipped the *new* export tool.

- faster `csv` export
- fixed a bug with <tags> & ampersands

Read more: [release notes](https://example.com/notes?a=1&b=2)

#product #Update
```

```bash
python -m tgformat examples/post.md --hashtag weekly
```

```html
<b>Weekly update</b>

<b>Big news:</b> we shipped the <i>new</i> export tool.

• faster <code>csv</code> export
• fixed a bug with &lt;tags&gt; &amp; ampersands

Read more: <a href="https://example.com/notes?a=1&amp;b=2">release notes</a>

#product #Update

#weekly
```

The hashtag `#weekly` was missing and was appended; `#product` and `#Update` were already there.

## Why

Telegram's `HTML` parse mode rejects a message if a single `<` or `&` is not escaped, and long posts are cut or refused.
This tool takes the text an editor actually writes and produces messages that are safe to send.

## Features

- `**bold**`, `*italic*` / `_italic_`, `` `code` ``, `[text](https://link)`, `# headings` (as bold), `- bullets`
- Everything else is HTML-escaped; code spans are never formatted inside; `snake_case_names` and `2 * 3 * 4` stay untouched
- Only `http(s)` links are converted - `javascript:` and other schemes are left as plain text
- Hashtag extraction (Latin and Cyrillic), de-duplicated and case-insensitive
- Optional extra hashtags appended to the last message when they are missing
- Smart splitting: paragraphs first, then sentences, then words, then a hard cut; the limit is checked **after** HTML escaping

## Usage

```bash
echo "**Big news!** Read [our post](https://example.com) #news" | python -m tgformat
# <b>Big news!</b> Read <a href="https://example.com">our post</a> #news

python -m tgformat post.md --limit 4096 --hashtag product --json
```

As a library:

```python
from tgformat import format_post, extract_hashtags

messages = format_post(open("post.md", encoding="utf-8").read(), extra_hashtags=["weekly"])
for message in messages:
    bot.send_message(chat_id, message, parse_mode="HTML")
```

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `file` | stdin | input file |
| `--limit` | `4096` | maximum characters per message |
| `--hashtag` | none | add this hashtag if the text lacks it (can be repeated) |
| `--json` | off | print a JSON object with `messages` and `hashtags` |

## How it works

`markdown_to_telegram_html` first stashes code spans and links behind placeholders, escapes the remaining text, applies the
inline rules, and finally puts the stashed fragments back. `format_post` splits the **source** text and converts every piece,
shrinking the budget and retrying when escaping makes a piece longer than the limit.

## Tests

```bash
python -m unittest discover -v
```

## Limitations

- Only a small, well-defined Markdown subset is supported (no tables, images or nested lists).
- Nested formatting of the same kind (for example bold inside a bold heading) is not handled.

## License

MIT
