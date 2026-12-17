"""Desktop Qt Quick demo of the shared lesson UI in engine/ui.

Run from the repository root:
  .venv/bin/python demo/study.py                                         the Japanese N5 workbook
  .venv/bin/python demo/study.py --workbook examples/spanish-greetings   also install another workbook
  .venv/bin/python demo/study.py --export study-data.json                write the offline lesson data and exit

Stroke diagrams reuse the KanjiVG paths in workbooks/japanese-n5/kana.js.
KanjiVG (c) Ulrich Apel, https://kanjivg.tagaini.net/, CC BY-SA 3.0.
"""
import argparse, json, math, os, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
ui = root/"engine"/"ui"
japanese = root/"workbooks"/"japanese-n5"
sys.path[:0] = [str(japanese), str(root/"tools")]
import workbook

CREDIT = "Stroke diagrams adapted from KanjiVG © Ulrich Apel · kanjivg.tagaini.net · CC BY-SA 3.0"


def load_kana(path=japanese/"kana.js"):
    text = path.read_text(encoding="utf-8")
    start = text.index("const kana=") + len("const kana=")
    return json.loads(text[start:].strip().rstrip(";"))


def segments(d):
    """Absolute cubic segments for an SVG path using M, L, C and S (either case)."""
    tokens = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", d)
    out, i, cur, cmd, last_ctrl = [], 0, (0.0, 0.0), None, None
    def num():
        nonlocal i
        i += 1
        return float(tokens[i-1])
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]; i += 1
            if cmd not in "MmLlCcSs":
                raise ValueError(f"Unsupported path command {cmd!r} in {d[:40]}")
        rel = cmd.islower()
        ox, oy = cur if rel else (0.0, 0.0)
        c = cmd.upper()
        if c == "M":
            cur = (ox+num(), oy+num()); last_ctrl = None
            cmd = "l" if rel else "L"
        elif c == "L":
            p = (ox+num(), oy+num())
            out.append((cur, cur, p, p)); cur = p; last_ctrl = None
        elif c == "C":
            c1 = (ox+num(), oy+num()); c2 = (ox+num(), oy+num()); p = (ox+num(), oy+num())
            out.append((cur, c1, c2, p)); cur = p; last_ctrl = c2
        else:
            c1 = (2*cur[0]-last_ctrl[0], 2*cur[1]-last_ctrl[1]) if last_ctrl else cur
            c2 = (ox+num(), oy+num()); p = (ox+num(), oy+num())
            out.append((cur, c1, c2, p)); cur = p; last_ctrl = c2
    return out


def sample(d, per_segment=24):
    pts = []
    for p0, c1, c2, p3 in segments(d):
        for k in range(0 if not pts else 1, per_segment+1):
            t = k/per_segment; u = 1-t
            pts.append(tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*e
                             for a, b, c, e in zip(p0, c1, c2, p3)))
    return pts


def at_length(pts, cum, s):
    s = min(max(s, 0), cum[-1])
    for k in range(1, len(pts)):
        if cum[k] >= s:
            f = (s-cum[k-1])/((cum[k]-cum[k-1]) or 1)
            return [pts[k-1][j]+f*(pts[k][j]-pts[k-1][j]) for j in (0, 1)]
    return list(pts[-1])


def stroke_geometry(d):
    """Polyline, start dot and direction arrows, matching the web diagram rules."""
    pts = sample(d)
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1]+math.dist(a, b))
    length = cum[-1]
    marks = [.31, .68, 1] if length > 125 else [.51, 1] if length > 75 else [1]
    arrows = []
    for t in marks:
        x, y = at_length(pts, cum, length*t)
        px, py = at_length(pts, cum, length*t-4)
        arrows.append({"x": x, "y": y, "angle": math.atan2(y-py, x-px)})
    return {"points": [[round(x, 2), round(y, 2)] for x, y in pts],
            "start": [round(v, 2) for v in pts[0]], "length": round(length, 2), "arrows": arrows}


def kana_geometry():
    return {ch: [stroke_geometry(d) for d in paths] for ch, paths in load_kana().items()}


def spelled(lessons):
    """Display N5 kanji spellings (kanji_spelling.py). JP_KANA_ONLY=1 shows the authored spelling."""
    if os.environ.get("JP_KANA_ONLY") == "1":
        return lessons
    from kanji_spelling import spell_lessons
    return spell_lessons(lessons)


def study_data(workbooks=()):
    """Offline course data shared by the desktop and tablet launchers. Japanese is built in; each workbook
    folder in `workbooks` installs one more course (tools/workbook.py)."""
    paths = json.loads((japanese/"kanji.json").read_text(encoding="utf-8"))["paths"]
    strokes = kana_geometry()
    strokes.update({ch: [stroke_geometry(d) for d in ds] for ch, ds in paths.items()})
    return {"courseCatalog": [workbook.load(path) for path in workbooks],
            "lessons": spelled(json.loads((japanese/"lessons.json").read_text(encoding="utf-8"))),
            "n5StudyPlan": json.loads((japanese/"n5_plan.json").read_text(encoding="utf-8")),
            "strokes": strokes, "strokeCredit": CREDIT}


def build(argv=None, *, state=None, workbooks=()):
    from PySide6.QtCore import QObject, QSettings, Slot
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QJSValue, QQmlApplicationEngine

    class SessionStore(QObject):
        """Keep the native JSON interface with an isolated in-memory store for tests."""
        @Slot(str, result=QJSValue)
        def load(self, key):
            # QVariantList fails Array.isArray in QML. Return real JS arrays for saved ink.
            parse = self.parent().globalObject().property("JSON").property("parse")
            raw = state.get(key, "null") if settings is None else settings.value(key, "null")
            result = parse.call([QJSValue(raw)])
            return QJSValue(QJSValue.NullValue) if result.isError() else result

        @Slot(str, QJSValue, result=bool)
        def save(self, key, value):
            raw = json.dumps(value.toVariant(), ensure_ascii=False)
            if settings is None:
                state[key] = raw
                return True
            settings.setValue(key, raw)
            return settings.status() == QSettings.NoError

    app = QGuiApplication.instance() or QGuiApplication(argv or sys.argv)
    # The demo's own store, never the Japanese Paper app's. Installing workbooks switches to a second one, so a trial
    # course never changes the default demo's saved courses.
    settings = None if state is not None else QSettings(QSettings.IniFormat, QSettings.UserScope, "Polyink",
                                                         "Demo with workbooks" if workbooks else "Demo")
    if settings is not None:
        app.aboutToQuit.connect(settings.sync)
    engine = QQmlApplicationEngine()
    ctx = engine.rootContext()
    engine.session = SessionStore(engine)
    ctx.setContextProperty("inkStore", engine.session)
    for name, value in study_data(workbooks).items():
        ctx.setContextProperty(name, value)
    engine.load(str(ui/"Study.qml"))
    if not engine.rootObjects():
        sys.exit(1)
    return app, engine


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Polyink lesson UI on the desktop, or export its lesson data.")
    parser.add_argument("--workbook", action="append", default=[], type=Path, metavar="DIR",
                        help="also install the workbook in DIR; repeat for more")
    parser.add_argument("--export", type=Path, metavar="FILE", help="write the lesson data a tablet loads to FILE and exit")
    args, qt_args = parser.parse_known_args()
    try:
        for path in args.workbook:
            workbook.load(path)
    except workbook.WorkbookError as e:
        parser.exit(2, f"{e}\n")
    if args.export:
        args.export.write_text(json.dumps(study_data(args.workbook), ensure_ascii=False), encoding="utf-8")
        sys.exit(0)
    app, engine = build(sys.argv[:1] + qt_args, workbooks=args.workbook)
    sys.exit(app.exec())
