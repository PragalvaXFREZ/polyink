# Desktop demo

Run the [shared lesson UI](../engine/ui/) on a Mac or Linux desktop with a mouse in place of a pen. The demo loads the [Japanese N5 workbook](../workbooks/japanese-n5/) by default. It needs Python 3.12 and the Qt package in `requirements.txt`. Checked with Python 3.12.15 and PySide6-Essentials 6.12.1 on macOS.

Run every command from the repository root.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r demo/requirements.txt
.venv/bin/python demo/study.py
```

## Try another workbook

The Japanese course is the only one installed unless you ask for more. Add a workbook folder with `--workbook`. Repeat the flag to add several.

```sh
.venv/bin/python demo/study.py --workbook examples/spanish-greetings
```

The [Spanish example](../examples/spanish-greetings/workbook.json) has one chapter: five words, five phrases and a chapter check. On a first run, choose Spanish at the end of setup. Otherwise, add it from Profile. The [workbook format](../schema/) explains how to write your own.

Open an added workbook from Home or choose **Chapters** in Library. Word tabs show the word itself only up to five characters, so a longer word shows its row number.

## Export lesson data

The Paper Pro reads the same lessons from one JSON file. This writes the file and exits.

```sh
.venv/bin/python demo/study.py --export study-data.json
.venv/bin/python demo/study.py --workbook examples/spanish-greetings --export study-data.json
```

Without `--workbook`, the export contains only the Japanese course and its `courseCatalog` stays empty. An invalid workbook stops both the demo and the export with a list of problems.

## Saved work

The demo keeps names, progress, bookmarks and ink in its own settings file, never in the Japanese Paper app's. A run with `--workbook` uses a second file, so trying a workbook never changes the default demo's saved courses.

| Run | macOS and Linux location |
| --- | --- |
| `demo/study.py` | `~/.config/Polyink/Demo.ini` |
| `demo/study.py --workbook …` | `~/.config/Polyink/Demo with workbooks.ini` |

Delete a file to start that demo from the welcome screen again.

## Check a change

`check.py` opens the UI offscreen at four window sizes, writes synthetic ink on each kind of page and checks layout, saves, bookmarks, resume and e-paper redraws. It then plays the Spanish example and checks that its ink returns after a restart. It keeps every save in memory and never touches the settings files above. A run takes about a minute.

```sh
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software .venv/bin/python demo/check.py
```

Pass a folder to keep screenshots of each step, for example `demo/check.py /tmp/polyink-shots`. These checks run on a desktop. They say nothing about pen latency or refresh on a real tablet.
