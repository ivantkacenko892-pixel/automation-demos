# channel-analytics-report

Turn a CSV export of post statistics (a Telegram channel, a blog, a newsletter) into a readable **Markdown report**:
key numbers, the best hours and days to publish, and the top posts by views and by engagement.

> Portfolio demo project. Pure Python standard library, no third-party dependencies.
> The bundled `examples/metrics.csv` is **synthetic sample data**, not real channel statistics.

## Demo

A report generated from the bundled synthetic data is committed as [`examples/report.md`](examples/report.md):

```bash
python -m channelreport examples/metrics.csv --title "Weekly channel report (sample data)" -o examples/report.md
```

Excerpt:

```markdown
## Key numbers

| Metric | Value |
| --- | ---: |
| Total views | 31,500 |
| Average views per post | 1,575.0 |
| Median views per post | 1,305.0 |
| Total reactions | 1,476 |
| Total forwards | 605 |
| Average engagement rate | 5.5% |
```

## Usage

```bash
python -m channelreport examples/metrics.csv --title "March report" --utc-offset 1 -o report.md
```

| Option | Meaning |
| --- | --- |
| `file` | CSV with `published_at,views` and optionally `reactions,forwards,text` |
| `--top 5` | how many posts to list in each top table |
| `--title` | report heading |
| `--utc-offset 1` | show times in this UTC offset (hours), so "best hour" is in your local time |
| `-o report.md` | write to a file instead of printing |

### CSV format

```csv
published_at,views,reactions,forwards,text
2025-03-03T08:00:00Z,1250,48,12,Morning digest: top stories of the day
```

`published_at` is ISO 8601 (naive times are treated as UTC). Numbers may contain thousand separators (`"1,250"`).
Errors point at the line number (`line 7: 'views' must be a whole number`).

## What is in the report

- **Key numbers**: total / average / median views, reactions, forwards, average engagement rate
  (`(reactions + forwards) / views`, posts without views are excluded from the average)
- **Best hours** and **best days** to post, by average views
- **Top posts** by views and by engagement rate

## As a library

```python
from channelreport import load_metrics, summarize, render_markdown

posts = load_metrics("metrics.csv", utc_offset_hours=1)
print(render_markdown(summarize(posts, top=5), title="Weekly report", utc_offset_hours=1))
```

## Tests

```bash
python -m unittest discover -v
```

## Limitations

- "Best hour/day" is based on average views of the posts in the file; with few posts it is only a hint, not a statistical proof.
- The tool analyses one flat CSV; it does not talk to any analytics API.

## License

MIT
