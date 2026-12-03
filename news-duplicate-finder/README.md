# news-duplicate-finder

Find headlines that describe the **same story** in a list of news, even when the words are reordered,
the endings differ or there is a typo. Works for English, Ukrainian, Russian and other languages that use letters.

> Portfolio demo project. Pure Python standard library, no third-party dependencies.

Typical use: a news channel or newsroom collects items from many sources and wants to publish each story once.

## Usage

```bash
python -m dupefinder examples/headlines.txt
```

```
11 headlines, 3 duplicate group(s), 3 duplicate(s) found.

Group 1 (2 headlines):
  [1] Government announces new tax rules for small businesses
  [2] New tax rules for small businesses announced by the government

Group 2 (2 headlines):
  [6] У Києві оголосили нові правила руху транспорту
  [7] Нові правила руху транспорту оголосили у Києві
...
```

The sample also contains a weather pair that is *not* grouped at the default threshold
(`--threshold 0.6` groups it) - a good illustration of the precision/recall trade-off.

| Option | Meaning |
| --- | --- |
| `file` | `.txt` (one headline per line, `#` for comments) or `.csv` with a `title` column |
| `--threshold 0.7` | how similar two headlines must be (0..1); higher is stricter |
| `--unique` | print the list without duplicates (the first headline of every group is kept) |
| `--json` | machine-readable output |

As a library:

```python
from dupefinder import find_clusters, unique_headlines

clusters = find_clusters(headlines, threshold=0.7)     # [[0, 2, 4], [1, 5]]
clean = unique_headlines(headlines, clusters)
```

## How it works

1. **Normalize**: Unicode normalization, lower-casing, punctuation removed.
2. **Compare** two headlines with the larger of
   - the overlap of *word stems* (the first 5 letters of every word longer than 2 letters) - robust to word order and endings,
   - `difflib.SequenceMatcher` on the normalized text - robust to typos.
3. **Cluster** with union-find, so grouping is transitive (A~B and B~C put A, B, C together).
   An inverted index (stem -> headlines) means only headlines that share a word stem are compared, so it stays fast on long lists.

## Tests

```bash
python -m unittest discover -v
```

## Limitations

- Stems are a deliberate simplification, not real lemmatization. Very short headlines can be grouped too eagerly - raise the threshold.
- It compares headlines only, not the article text, and does not understand meaning (synonyms).

## License

MIT
