# How a lesson reaches the screen

The Japanese workbook contains authored lessons, readings and stroke paths. Its generator checks prerequisites and preserves lesson order. The export step assembles the text a learner sees, the study plan, and stroke geometry into a local JSON file.

Run the export without connecting a tablet.

```sh
.venv/bin/python demo/study.py --export study-data.json
```

The [desktop demo](../demo/) loads the lesson data in Qt Quick. The [Paper Pro launcher](../devices/remarkable/) passes the export to a native Qt process. Both load the [shared QML files](../engine/ui/). Python runs on the host.

## Where to change behavior

| Task | Start here |
| --- | --- |
| Change course content | [Japanese workbook](../workbooks/japanese-n5/) |
| Change tracing or answer reveals | [Study.qml](../engine/ui/Study.qml) |
| Change the lesson index | [Library.qml](../engine/ui/Library.qml) |
| Handle pen events or panel refresh | [Paper Pro adapter](../devices/remarkable/) |

## Saved work

The Japanese workbook still uses lesson IDs and row positions in save keys. Preserve both when editing a released lesson. A different prompt or row order can attach a learner's history to another exercise.

A sheet of ink belongs to a specific layout and printed model. Change the layout version when writing regions move. Check a previous save with synthetic marks before merging a layout change. A bookmark, an answer reveal and a recall rating are independent actions.
