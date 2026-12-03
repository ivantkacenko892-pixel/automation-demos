# tg-news-digest

A small command line bot that turns RSS/Atom feeds into a clean Telegram digest.

It fetches several feeds, drops stories that were already published or are near-duplicates of each other,
filters by age and keywords, and posts a formatted digest to a Telegram chat or channel.

> Portfolio demo project. Pure Python standard library, no third-party dependencies.

## Demo

Offline, takes a second, sends nothing - it runs the whole pipeline on a bundled sample feed
(`examples/sample_feed.xml`, six stories):

```bash
python examples/demo.py
```

```html
<b>Morning digest</b>

1. <a href="https://news.example.com/cycling-lanes">City council approves new cycling lanes</a> <i>(Sample News)</i>

2. <a href="https://news.example.com/bakery">Local bakery wins "Best in Region" award</a> <i>(Sample News)</i>

3. <a href="https://news.example.com/weather?lang=en&amp;ref=rss">Rain &amp; wind expected: what drivers should know</a> <i>(Sample News)</i>

4. <a href="https://news.example.com/museum">Museum opens an exhibition about the region's railway history</a> <i>(Sample News)</i>
```

Six stories went in, four came out: the near-duplicate "cycling lanes!" headline and the story from 2024 were filtered out.
Special characters are escaped (`&amp;`) while apostrophes and quotes stay readable.

## Features

- RSS 2.0 and Atom parsing (`xml.etree`), tolerant to broken feeds: one failing source does not stop the run
- De-duplication by link **and** by near-identical headlines (normalized text + `difflib`), also across runs
- Keyword and "max age" filters
- Telegram HTML formatting with proper escaping; long digests are split into several messages (4096 character limit)
- **Dry run by default** - nothing is sent and no state is stored unless you pass `--send`
- Persistent state file (written atomically), automatically trimmed

## Quick start

```bash
cp feeds.example.json feeds.json          # edit the list of feeds
python -m digest --config feeds.json      # dry run: prints the digest to the console
```

To really post, create a bot with [@BotFather](https://t.me/BotFather), add it to your channel as an admin and set:

```bash
export TELEGRAM_BOT_TOKEN="123456:ABC..."
export TELEGRAM_CHAT_ID="@my_channel"     # or a numeric chat id
python -m digest --config feeds.json --send
```

PowerShell:

```powershell
$env:TELEGRAM_BOT_TOKEN = "123456:ABC..."
$env:TELEGRAM_CHAT_ID = "@my_channel"
python -m digest --config feeds.json --send
```

The token is read from the environment only and is never written to disk or printed.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--config` | `feeds.json` | JSON file with the list of feeds |
| `--state` | `state.json` | stores already published links and headlines |
| `--send` | off | really send to Telegram (otherwise dry run) |
| `--limit` | `10` | maximum number of items in one digest |
| `--keyword` | none | keep only items that mention the word (can be repeated) |
| `--max-age-hours` | `48` | ignore items older than this |
| `--title` | `News digest` | heading of the digest |

Run it on a schedule, for example with cron: `0 8 * * * cd /path/to/tg-news-digest && python -m digest --send`.

## How it works

```
feeds.json -> fetch -> parse (RSS/Atom) -> age + keyword filters
           -> de-duplicate (links, near-identical titles, state file)
           -> format (Telegram HTML, split by 4096 chars) -> send / dry run
```

| Module | Responsibility |
| --- | --- |
| `digest/feeds.py` | download and parse feeds into `Item` objects |
| `digest/dedupe.py` | headline normalization, near-duplicate detection, persistent `SeenStore` |
| `digest/format.py` | Telegram HTML formatting and message splitting |
| `digest/telegram.py` | tiny Bot API client (`urllib`) and a dry-run client |
| `digest/cli.py` | argument parsing and orchestration |

## Tests

```bash
python -m unittest discover -v
```

The tests use fake feeds and a fake Telegram client, so they run offline.

## Limitations

- `xml.etree` is not hardened against maliciously crafted XML. For feeds you do not trust, use `defusedxml`.
- Near-duplicate detection compares headlines only; it is intentionally simple and fast.
- If the process crashes after sending but before saving the state, the same items may be posted again.

## License

MIT
