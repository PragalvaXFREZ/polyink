# Polyink

Offline handwriting workbooks for e-ink tablets, starting with the reMarkable Paper Pro.

[Try the desktop demo](demo/) · [Paper Pro setup](devices/remarkable/) · [Create a workbook](docs/creating-workbooks.md) · [Contribute](CONTRIBUTING.md)

![Two Paper Pro photos showing the stroke order for た, ち, つ, て and と beside the hiragana index](docs/images/paper-pro.jpg)

*The Japanese workbook on a Paper Pro. Pick a row in the index, follow the stroke order, then hide the models and write from memory.*

## Learn written Japanese

The [Japanese N5 starter](workbooks/japanese-n5/) has 80 lessons across 12 chapters. Practice kana and kanji, read short passages, and check your answers one sentence at a time. Bookmark a difficult exercise and return to it later. Revealing an answer leaves your recall rating alone.

Polyink works offline after setup. You don't need an account. Ink and progress stay on the device.

## Try it

**Desktop demo.** Run the same lesson pages with Python 3.12, Qt Quick and a mouse. From the repository root, run these commands on macOS or Linux.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r demo/requirements.txt
.venv/bin/python demo/study.py
```

To try another subject, launch the demo with a workbook and choose it during setup or in Profile.

```sh
.venv/bin/python demo/study.py --workbook workbooks/fractions
```

The [fractions workbook](workbooks/fractions/) teaches equivalent fractions. The [Spanish example](examples/spanish-greetings/) adds pronunciation guides. Both are editable JSON.

**Paper Pro.** The [experimental build](devices/remarkable/) requires a prepared developer device. Enabling Developer Mode resets the tablet. The trial temporarily replaces the notebook interface and the stock lock screen is unavailable during a session. Read the [compatibility notes](docs/compatibility.md) before attempting it.

## Help build Polyink

- **Teach a lesson.** [Report a workbook correction](https://github.com/PragalvaXFREZ/polyink/issues/new?template=workbook.yml) with the lesson title, a better example, and why it helps.
- **Work on the app.** Start with the [shared lesson UI](engine/ui/) and the [architecture notes](docs/architecture.md).
- **Bring another tablet.** Read the [porting guide](docs/porting.md) and tell us which device you can test.

## Credits

[MIT](LICENSE) covers the code. Original lesson text uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Stroke diagrams adapt [KanjiVG](https://kanjivg.tagaini.net/) by Ulrich Apel under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). See [NOTICE](NOTICE) for asset credits.

Polyink is independent of reMarkable.
