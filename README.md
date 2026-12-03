# automation-demos

Seven small, working **automation tools for content and Telegram workflows**, written in plain Python (standard library only).
Each project is self-contained: its own README, a command line interface, sample data and unit tests.

They are portfolio demo projects. They use **synthetic sample data**, no real clients, channels or credentials.

| Project | What it does | Worth a look |
| --- | --- | --- |
| [`tg-news-digest`](tg-news-digest) | RSS/Atom feeds -> de-duplicated news digest -> Telegram | feed parsing, near-duplicate detection, persistent state, message splitting |
| [`tg-scheduled-publisher`](tg-scheduled-publisher) | Publishes posts from a CSV schedule to a channel | idempotent publishing, crash-safe state, time zones |
| [`webhook-telegram-relay`](webhook-telegram-relay) | Receives signed webhooks and forwards them to Telegram | HMAC verification, input validation, safe templates, HTTP server tests |
| [`telegram-post-formatter`](telegram-post-formatter) | Markdown -> Telegram HTML, hashtags, splitting of long posts | escaping rules, text processing, edge cases |
| [`news-duplicate-finder`](news-duplicate-finder) | Finds headlines about the same story (EN/UA/RU) | similarity scoring, clustering, inverted index |
| [`channel-analytics-report`](channel-analytics-report) | CSV of post metrics -> Markdown report | data validation, statistics, report generation |
| [`folder-organizer`](folder-organizer) | Sorts files into folders with dry run and undo | filesystem safety, undo log, collision handling |

## Principles shared by all projects

- **Safe by default**: every tool that can send or change something runs as a *dry run* until you pass `--send` / `--apply`.
- **No secrets in code**: tokens come from environment variables and are never printed or stored.
- **Idempotent and recoverable**: state files are written atomically; re-running does not repeat work; destructive actions can be undone.
- **Tested offline**: fake clients and temporary files, no network needed. In total 138 unit tests.
- **No dependencies**: nothing to install except Python.

## Run the tests

```bash
python run_all_tests.py                      # every project
cd tg-news-digest && python -m unittest discover -v   # one project
```

Verified locally with Python 3.11; the GitHub Actions workflow also runs Python 3.12.

## Try one

```bash
cd news-duplicate-finder
python -m dupefinder examples/headlines.txt
```

## Notes

Developed with AI assistance (Claude by Anthropic) and covered by automated tests.

## License

MIT - see [LICENSE](LICENSE).
