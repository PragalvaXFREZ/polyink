# Contributing to Polyink

A useful first contribution can be a single corrected exercise. If a prompt gives away its answer, quote the prompt, name the lesson and suggest a replacement in a [workbook issue](https://github.com/PragalvaXFREZ/polyink/issues/new?template=workbook.yml). You can do that without installing anything.

To write a new course, [make your first exercise](docs/creating-workbooks.md). For larger changes, share a sample lesson or [device proposal](docs/porting.md) before writing a new renderer. Use [Discussions](https://github.com/PragalvaXFREZ/polyink/discussions) for teaching ideas and setup questions. Report security problems [privately](SECURITY.md).

## Make a change

1. Fork the repository and create a branch for one change. Follow the [demo instructions](demo/) to set up Python and Qt.
2. Find the source in the [architecture guide](docs/architecture.md). Edit authored lessons at the source and regenerate the workbook. Keep existing IDs and row order stable.
3. Run the checks below from the repository root. Include the observed result in the pull request.
4. For visual changes, include a before and after screenshot with synthetic data. Identify the device and firmware for hardware changes. Say which checks still need a physical tablet.

```sh
.venv/bin/python tests/check_release.py
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software .venv/bin/python demo/check.py
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software .venv/bin/python tests/check_fractions.py
```

## What reviewers look for

A workbook reviewer should be able to follow the exercise as a beginner, verify the answer and trace any borrowed asset to its license. An engine reviewer should be able to repeat the change with a saved lesson. A device reviewer needs a way to return to the stock interface.

Use original examples. Credit any source you adapt and include its license. Submit code under [MIT](LICENSE) and original lesson text under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [NOTICE](NOTICE) for stroke diagrams. Keep private notes, device backups and credentials out of commits and reports.

Please follow the [code of conduct](CODE_OF_CONDUCT.md).
