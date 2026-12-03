# tg-scheduled-publisher

Publish posts to a Telegram channel on schedule, straight from a CSV file you can edit in Excel or Google Sheets.

Run it from cron (or with `--loop`) and every post whose time has come is published exactly once.

> Portfolio demo project. Pure Python standard library, no third-party dependencies.

## Demo

Dry run on the bundled `posts.example.csv` (two posts are due, one is scheduled for the year 2099):

```bash
python -m publisher --posts posts.example.csv
```

```text
--- dry run: this post would be published ---
Good morning! This is the first scheduled post of the demo channel.
---------------------------------------------
--- dry run: this post would be published ---
Evening update: three links worth reading today.
---------------------------------------------
Would publish 2 post(s); 3 in the schedule.
```

## Features

- Schedule in a plain CSV file: `publish_at,text`
- ISO 8601 times with time zone offsets (`2025-01-01T18:30:00+01:00`, `...Z`); naive times are treated as UTC
- **Idempotent**: every row gets a stable id, published ids are stored in a state file, so a post is never sent twice
- State is saved after each post - a crash or network error in the middle of a run does not lose progress
- Safety limit per run (`--max-per-run`) and a short pause between posts
- **Dry run by default** - nothing is sent unless you pass `--send`
- Clear validation errors with line numbers (empty text, bad date, text over 4096 characters)

## Quick start

```bash
cp posts.example.csv posts.csv                  # edit the schedule
python -m publisher --posts posts.csv           # dry run: shows what would be published
```

Publish for real:

```bash
export TELEGRAM_BOT_TOKEN="123456:ABC..."
export TELEGRAM_CHAT_ID="@my_channel"
python -m publisher --posts posts.csv --send
```

Check the schedule every minute without cron:

```bash
python -m publisher --posts posts.csv --send --loop 60
```

Cron example (every 5 minutes): `*/5 * * * * cd /path/to/tg-scheduled-publisher && python -m publisher --send`

## CSV format

```csv
publish_at,text
2025-01-01T09:00:00Z,"Good morning! This is a scheduled post."
2025-01-01T18:30:00+01:00,"Evening update."
```

Use `--html` if the text contains Telegram HTML (`<b>bold</b>`); otherwise it is sent as plain text.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--posts` | `posts.csv` | the schedule |
| `--state` | `state.json` | ids of already published posts |
| `--send` | off | really publish (otherwise dry run) |
| `--html` | off | parse the text as Telegram HTML |
| `--max-per-run` | `5` | safety limit for one run |
| `--loop SECONDS` | off | keep running and check the schedule periodically |

## How it works

| Module | Responsibility |
| --- | --- |
| `publisher/schedule.py` | CSV loading, validation, stable post ids, "which posts are due" |
| `publisher/state.py` | persistent set of published ids (atomic writes) |
| `publisher/runner.py` | publishing loop with a per-run limit, pauses and crash-safe state |
| `publisher/telegram.py` | tiny Bot API client (`urllib`) and a dry-run client |
| `publisher/cli.py` | arguments, loop mode, error handling |

Editing the text or the time of a row creates a new id, so the changed row is treated as a new post.

## Tests

```bash
python -m unittest discover -v
```

Tests use a fake Telegram client and temporary files, so they run offline.

## Limitations

- If the process dies after Telegram accepted a message but before the state is saved, that post can be sent again.
- The state file is local; run only one instance per schedule.

## License

MIT
