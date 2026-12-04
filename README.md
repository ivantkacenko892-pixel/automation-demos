<p align="center">
  <img src="docs/banner.png" alt="automation-demos: 8 small Python tools for content and Telegram workflows">
</p>

<p align="center">
  <a href="https://github.com/ivantkacenko892-pixel/automation-demos/actions/workflows/tests.yml"><img src="https://github.com/ivantkacenko892-pixel/automation-demos/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%20%7C%203.12-blue" alt="Python 3.11 and 3.12">
  <img src="https://img.shields.io/badge/dependencies-none-brightgreen" alt="no dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT license"></a>
</p>

# automation-demos

Eight small, working **automation tools for people who publish content** - news channels, newsrooms, community managers -
and for small businesses that take bookings. They fetch, clean, schedule, format, analyse, book and organise things
that are usually done by hand, and they do it safely.

Each project is self-contained: its own README with a demo, a command line interface, sample data and unit tests.
Everything is plain Python (standard library only) - nothing to install.

> Portfolio demo projects. They use **synthetic sample data** and no real clients, channels or credentials.

## Try it in 30 seconds

```bash
git clone https://github.com/ivantkacenko892-pixel/automation-demos.git
cd automation-demos

python tg-news-digest/examples/demo.py          # RSS -> de-duplicated digest (offline sample feed)
python webhook-telegram-relay/examples/demo.py  # signed webhook -> Telegram message, forged one rejected
python folder-organizer/examples/demo.py        # sort a messy folder, then undo it
python news-duplicate-finder/examples/demo.py   # group headlines about the same story (EN + UA)
python salon-booking-bot/examples/demo.py       # Telegram booking bot: no double bookings, reminders (offline)
```

## Projects

| Project | What it does | Highlights |
| --- | --- | --- |
| [`tg-news-digest`](tg-news-digest) | RSS/Atom feeds -> de-duplicated news digest -> Telegram | feed parsing, near-duplicate detection, persistent state, message splitting |
| [`tg-scheduled-publisher`](tg-scheduled-publisher) | Publishes posts from a CSV schedule to a channel | idempotent publishing, crash-safe state, time zones |
| [`webhook-telegram-relay`](webhook-telegram-relay) | Receives signed webhooks and forwards them to Telegram | HMAC verification, input validation, safe templates, HTTP server tests |
| [`telegram-post-formatter`](telegram-post-formatter) | Markdown -> Telegram HTML, hashtags, splitting of long posts | escaping rules, text processing, edge cases |
| [`news-duplicate-finder`](news-duplicate-finder) | Finds headlines about the same story (EN/UA/RU) | similarity scoring, clustering, inverted index |
| [`channel-analytics-report`](channel-analytics-report) | CSV of post metrics -> Markdown report | data validation, statistics, report generation |
| [`folder-organizer`](folder-organizer) | Sorts files into folders with dry run and undo | filesystem safety, undo log, collision handling |
| [`salon-booking-bot`](salon-booking-bot) | Telegram bot for appointments: book, cancel, owner alerts, reminders (EN/DE/UK) | conversation state machine, SQLite transactions, race conditions, Bot API long polling |

## What this repository shows

- **Automation thinking**: every tool removes a manual, repetitive step of a content workflow.
- **Safe by default**: anything that can send or change something runs as a *dry run* until you pass `--send` / `--apply`.
- **No secrets in code**: tokens come from environment variables and are never printed or stored.
- **Idempotent and recoverable**: state files are written atomically, re-running does not repeat work, destructive actions can be undone.
- **Integration basics**: HTTP APIs (Telegram Bot API), webhooks with HMAC signatures, RSS/Atom, CSV/JSON.
- **Tested**: 249 unit tests using fake clients and temporary files (no network needed), run on every push by GitHub Actions on Python 3.11 and 3.12.
- **Documented**: a README with a runnable demo for every project.

## Repository layout

```
automation-demos/
  tg-news-digest/            digest/ (package)  tests/  examples/  README.md
  tg-scheduled-publisher/    publisher/         tests/  README.md
  webhook-telegram-relay/    relay/             tests/  examples/  README.md
  telegram-post-formatter/   tgformat/          tests/  examples/  README.md
  news-duplicate-finder/     dupefinder/        tests/  examples/  README.md
  channel-analytics-report/  channelreport/     tests/  examples/  README.md
  folder-organizer/          organizer/         tests/  examples/  README.md
  salon-booking-bot/         booking/           tests/  examples/  README.md
  run_all_tests.py           runs every project's tests
  .github/workflows/         continuous integration
```

## Run the tests

```bash
python run_all_tests.py                                # every project
cd tg-news-digest && python -m unittest discover -v    # one project
```

## About

I worked for more than three years in news content for the largest network of Telegram channels in Ukraine -
writing, editing and monitoring in real time. These tools come from that kind of work: I automate the routine parts
of publishing and content operations. Based in Germany; open to remote and hybrid roles and projects in
automation and content operations.

[LinkedIn](https://www.linkedin.com/in/ivan-tkachenko-ua/)

Developed with AI assistance (Claude by Anthropic) and covered by automated tests.

## License

MIT - see [LICENSE](LICENSE).
