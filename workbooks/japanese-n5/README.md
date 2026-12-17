# Japanese N5 starter

An original beginner course: 80 lessons in 12 chapters, with 300 written drills. It covers hiragana, katakana, the first kanji, words, sentences, grammar chapters and short reading passages. Each chapter ends with a check that uses only what came before it.

This is the built-in workbook. The shared UI renders its kana and kanji worksheets, grammar chapters and study plan directly, so it does not use the smaller [workbook format](../../schema/) that other courses use.

## Files

| File | Contents |
| --- | --- |
| `lessons.json` | Every lesson, generated. Do not edit by hand. |
| `n5_plan.json` | The Library's study plan, generated with the lessons. |
| `kana.js` | KanjiVG stroke paths for each kana. |
| `kanji.json` | KanjiVG stroke paths for each kanji the course teaches. |
| `kanji_spelling.py` | Shows standard N5 kanji spellings at load time, beside the kana the course was written in. |
| `generator/` | The authored source. `course.py` checks it and writes `lessons.json` and `n5_plan.json`. |

## Edit the course

Edit the source in `generator/`, then regenerate from the repository root. The generator refuses a change that reorders or rewrites a released item.

```sh
.venv/bin/python workbooks/japanese-n5/generator/course.py
.venv/bin/python workbooks/japanese-n5/generator/check_kanji_spelling.py
```

Saved ink, bookmarks and progress use each lesson's id and row position, and the printed text identifies a sheet of ink. Keep all three stable once a lesson is released.

## Credits

Lesson text and exercises are original, copyright 2026 Polyink contributors, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The stroke paths in `kana.js` and `kanji.json`, and the diagrams built from them, are adapted from [KanjiVG](https://kanjivg.tagaini.net/) © Ulrich Apel under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Polyink computes points, direction arrows and tracing guides from the paths. See [NOTICE](../../NOTICE).
