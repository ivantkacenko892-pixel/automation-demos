# folder-organizer

Tidy up a messy folder (Downloads, a shared drive, an export directory) by sorting its files into sub-folders -
**safely**: you see the plan first, nothing is ever overwritten, and every run can be undone.

> Portfolio demo project. Pure Python standard library, no third-party dependencies.

## Demo

Offline and harmless: `examples/demo.py` fills a temporary folder with six files (one name collides with an existing file),
sorts it and then undoes everything:

```bash
python examples/demo.py
```

```text
$ python -m organizer <folder>        (dry run)
holiday.jpg  ->  Images/holiday.jpg
invoice.pdf  ->  Documents/invoice.pdf
notes.xyz  ->  Other/notes.xyz
photo.png  ->  Images/photo (1).png
setup.zip  ->  Archives/setup.zip
song.mp3  ->  Audio/song.mp3

Dry run: 6 file(s) would be moved. Add --apply to do it.

$ python -m organizer <folder> --apply
Moved 6 file(s). To undo: python -m organizer --undo "<folder>/.organizer-log-20250310-120000.json"

$ python -m organizer --undo <log>
Restored 6 file(s).
```

`Images/photo.png` already existed, so the new `photo.png` became `photo (1).png` - nothing was overwritten.

## Usage

```bash
python -m organizer ~/Downloads                 # dry run: shows the plan, changes nothing
python -m organizer ~/Downloads --apply         # sort by file type
python -m organizer ~/Downloads --by date --apply   # sort by month (YYYY-MM of the modification time)
python -m organizer --undo ~/Downloads/.organizer-log-20250102-030405.json
```

Example plan:

```
holiday.jpg  ->  Images/holiday.jpg
invoice.pdf  ->  Documents/invoice.pdf
setup.zip  ->  Archives/setup.zip

Dry run: 3 file(s) would be moved. Add --apply to do it.
```

## Safety rules

- **Dry run by default.** Without `--apply` the tool only prints what it would do.
- **Never overwrites.** If `Images/photo.jpg` already exists, the new file becomes `photo (1).jpg`.
- **Undo log.** Every `--apply` writes a timestamped `.organizer-log-*.json` next to the files; `--undo` restores them
  (and also never overwrites: if the original name was taken in the meantime, the file comes back as `name (1).ext`).
  The log is written even when a move fails half way.
- **Conservative scope.** Only regular files directly inside the folder are touched - no sub-folders, hidden files or symbolic links.

## Categories

`Images`, `Documents`, `Archives`, `Audio`, `Video`, `Code`, and `Other` for everything else.
The mapping is a plain dictionary in `organizer/core.py` and can be passed to `plan_moves(..., categories=...)`.

## As a library

```python
from organizer import plan_moves, apply_moves, undo

moves = plan_moves("/path/to/folder", by="type")
apply_moves(moves, "/path/to/undo.json")
undo("/path/to/undo.json")
```

## Tests

```bash
python -m unittest discover -v
```

The tests work in temporary folders only.

## Limitations

- Sorting by date uses the file's modification time, which can differ from the "real" creation date.
- The tool is not recursive by design; run it on each folder you want to sort.

## License

MIT
