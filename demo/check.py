"""Offscreen smoke and interaction test for the shared lesson UI, with synthetic ink and in-memory saves.

Run from the repository root:
  QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software .venv/bin/python demo/check.py [screenshot-dir]
"""
import math, sys, time
from pathlib import Path
import study
from PySide6.QtGui import QPainter
from PySide6.QtCore import QRect
from PySide6.QtQml import QQmlExpression
from PySide6.QtCore import QPoint, QPointF, Qt, QtMsgType, qInstallMessageHandler
from PySide6.QtQuick import QQuickWindow  # noqa: F401  (lets rootObjects() return a QQuickWindow)
from PySide6.QtTest import QTest

# Geometry: reuse of the KanjiVG paths, start points, end points and arrow rules.
raw = study.load_kana()
geo = study.kana_geometry()
assert {k: len(geo[k]) for k in "あいうえお"} == {"あ": 3, "い": 2, "う": 2, "え": 2, "お": 3}
for ch, paths in raw.items():
    for d, g in zip(paths, geo[ch]):
        x, y = study.segments(d)[0][0]
        assert g["start"] == [round(x, 2), round(y, 2)]
        end = [x, y]
        for seg in study.segments(d):
            end = seg[3]
        assert math.dist(g["points"][-1], end) < 0.01
        assert len(g["arrows"]) == (3 if g["length"] > 125 else 2 if g["length"] > 75 else 1)
        a = g["arrows"][-1]
        assert math.dist((a["x"], a["y"]), end) < 0.01
first = geo["あ"][0]
assert abs(first["arrows"][0]["angle"]) < 0.3, "あ stroke 1 should point right"
assert abs(geo["あ"][1]["arrows"][-1]["angle"] - math.pi / 2) < 0.6, "あ stroke 2 should end pointing down"
assert "Ulrich Apel" in study.CREDIT and "CC BY-SA 3.0" in study.CREDIT

warnings = []
damage = None  # a list while counting e-paper-relevant redraws: one entry per frame that changed pixels
def collect_warning(kind, context, message):
    if damage is not None and context.category == "qt.scenegraph.softwarecontext.renderer" \
            and message.startswith("render QRegion(") and not message.startswith("render QRegion(null)"):
        damage.append(message)
        return
    if kind != QtMsgType.QtDebugMsg and ".qml" in (message + str(context.file)):
        warnings.append(message)
        print(message, file=sys.stderr)


qInstallMessageHandler(collect_warning)
shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def items(name):
    found, todo = [], [w.contentItem()]
    while todo:
        it = todo.pop()
        if it.objectName() == name and it.isVisible():
            found.append(it)
        todo.extend(it.childItems())
    return sorted(found, key=lambda i: (i.mapToScene(QPointF(0, 0)).y(), i.mapToScene(QPointF(0, 0)).x()))


def item(name):
    found = items(name)
    assert len(found) == 1, f"{name}: {len(found)} visible"
    return found[0]


def at(it, fx=0.5, fy=0.5):
    p = it.mapToScene(QPointF(it.width() * fx, it.height() * fy))
    return QPoint(round(p.x()), round(p.y()))


def click(it, fx=0.5, fy=0.5):
    QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, at(it, fx, fy))
    # Force Qt Quick to finish layout before reading geometry or tapping the next control.
    QTest.qWait(40)
    w.grabWindow()


def drag(a, b):
    QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, a)
    for k in range(1, 6):
        QTest.mouseMove(w, QPoint(a.x() + (b.x() - a.x()) * k // 5, a.y() + (b.y() - a.y()) * k // 5))
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, b)
    QTest.qWait(40)


def ink(page=None):
    book = w.property("book").toVariant() or {}
    return book.get(str(w.property("sheetKey") if page is None else page)) or []


def shot(name):
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
        w.grabWindow().save(str(shots / f"{name}.png"))


def inside(inner, outer):
    a, b = inner.mapToScene(QPointF(0, 0)), outer.mapToScene(QPointF(0, 0))
    return (a.x() >= b.x() - 0.5 and a.y() >= b.y() - 0.5 and
            a.x() + inner.width() <= b.x() + outer.width() + 0.5 and a.y() + inner.height() <= b.y() + outer.height() + 0.5)


def evaluate(code):
    expression = QQmlExpression(engine.contextForObject(w), w, code)
    value = expression.evaluate()[0]
    assert not expression.hasError(), expression.error().toString()
    return value


def expect(code):
    assert evaluate(code), code


def close_session():
    w.close()
    engine.deleteLater()
    QTest.qWait(60)


# Measure the first session before any other window can contribute renderer logs.
# Each frame that changes pixels is one e-paper update. A navigation must change the screen in one frame: a canvas
# created by the change paints a frame late, and the panel shows that as a second refresh. Empty ink tiles stay
# hidden, so pen-free tiles never add damage. The software renderer logs the region it repaints in every frame.
from PySide6.QtCore import QLoggingCategory
QLoggingCategory.setFilterRules("qt.scenegraph.softwarecontext.renderer.debug=true")
app, engine = study.build(state={})
w = engine.rootObjects()[0]
w.resize(1620, 2160)
QTest.qWait(300)
evaluate("finishSetup('Frames')")
QTest.qWait(200)
def redraws(code, settle=400):
    global damage
    damage = []
    evaluate(code)
    QTest.qWait(settle)
    found, damage = damage, None
    assert len(found) == 1, f"{code}: expected one repaint, got {found}"
grammar = "course.findIndex(l => l.kind === 'GRAMMAR')"
kanji = "course.findIndex(l => l.kind === 'KANJI')"
steps = [("kana", "openLesson(0,0)"), ("library", "navLibrary()"), ("grammar", f"openLesson({grammar},0)"),
         ("kana again", "openLesson(0,0)"), ("other kana", "openLesson(1,0)"), ("kanji", f"openLesson({kanji},0)"),
         ("kana from kanji", "openLesson(0,0)"), ("zoom", "openZoom(0)"), ("unzoom", "zoomRow = -1"),
         ("zoom other", "openZoom(1)"), ("unzoom other", "zoomRow = -1")]
for name, code in steps:
    redraws(code)
sheet = item("ink")
tile = w.property("inkTile")
evaluate("sheet.requestPaint()")
QTest.qWait(100)
assert not [t for t in sheet.childItems() if "Canvas" in t.metaObject().className() and t.isVisible() and t.width() > 0], "empty ink tiles must stay hidden"
# Ink survives zoom and a grammar page without late tile paints, and a live stroke damages only its tiles.
start = sheet.mapToScene(QPointF(tile - 40, tile * .5)).toPoint()
QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, start)
QTest.qWait(30)
for i in range(1, 8):
    damage = []
    QTest.mouseMove(w, start + QPoint(i * 30, i * 6))
    # A busy offscreen runner can deliver the first paint after 40 ms.
    deadline = time.monotonic() + 1
    while not damage and time.monotonic() < deadline:
        QTest.qWait(10)
    QTest.qWait(40)
    assert len(damage) == 1 and "1620x2160" not in damage[0], f"pen move {i}: {damage}"
    damage = None
QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, start + QPoint(210, 42))
QTest.qWait(60)
inked = w.grabWindow()
for name, code in [("zoom with ink", "openZoom(0)"), ("unzoom with ink", "zoomRow = -1"),
                   ("grammar with ink", f"openLesson({grammar},0)"), ("kana with ink", "openLesson(0,0)")]:
    redraws(code)
back = w.grabWindow()
assert all(back.pixelColor(start + QPoint(i * 30, i * 6)).lightness() < 150 for i in range(1, 8)), "ink lost on return"
assert len([t for t in sheet.childItems() if "Canvas" in t.metaObject().className() and t.isVisible() and t.width() > 0]) <= 3, "only inked tiles may show"
QLoggingCategory.setFilterRules("")
close_session()

bundle = study.study_data()
catalog = bundle["lessons"]
by_id = {lesson["id"]: lesson for lesson in catalog}
plan_ids = []
for stage in bundle["n5StudyPlan"]:
    assert stage["title"] and stage["goal"] and stage["lessons"]
    for lesson_id in stage["lessons"]:
        assert lesson_id in by_id and lesson_id not in plan_ids, lesson_id
        plan_ids.append(lesson_id)
assert set(plan_ids) == set(by_id)
for label, (W, H) in {"tablet": (810, 1080), "tablet-2x": (1620, 2160), "desktop": (1280, 800), "narrow": (620, 740)}.items():
    # A fresh window per size, so each run starts from an empty session.
    state = {}
    app, engine = study.build(state=state)
    w = engine.rootObjects()[0]
    w.resize(W, H)
    QTest.qWait(300)

    assert w.property("setupOpen")
    shot(f"{label}-welcome")
    click(item("welcomeBegin"))
    if label == "tablet-2x":
        for key in "aki":
            click(item("key-" + key))
        click(item("welcomeContinue"))
    else:
        click(item("welcomeSkip"))
    click(item("welcomeJapanese"))
    assert not w.property("setupOpen") and "setup" in state
    shot(f"{label}-home")
    nav = [item(name) for name in ("navHome", "navLibrary", "navProfile", "navExit")]
    assert all(inside(button, w.contentItem()) for button in nav)
    assert all(at(button).y() == at(nav[0]).y() for button in nav)
    assert all(at(nav[i]).x() < at(nav[i+1]).x() for i in range(3))
    if label == "tablet-2x":
        click(item("navProfile"))
        assert w.property("learnerName") == "Aki"
        shot("tablet-2x-profile")
        click(item("editName"))
        click(item("key-clear"))
        for key in "rei":
            click(item("key-" + key))
        click(item("welcomeContinue"))
        assert w.property("learnerName") == "Rei"
        click(item("navLibrary"))
        click(item("level-N5"))
        click(item("n5Stage0"))
        click(item("n5Lesson0"))
        assert not w.property("browsing") and w.property("followingPlan")
        next_page = w.adjacentPage(1)
        click(item("next"))
        assert w.property("page") == next_page
        click(item("prev"))
        click(item("worksheetBack"))
        assert items("n5Lesson0")
        click(item("libraryBack"))
        click(item("n5Grammar"))
        assert items("grammarGuide")
        click(item("libraryBack"))
        click(item("n5Chapters"))
        click(item("chapter0"))
        assert items("lesson0")
        click(item("navHome"))
    click(item("continue"))
    assert not w.property("browsing")
    if label == "tablet-2x":
        assert w.property("followingPlan")

    # Kana worksheet: one row per kana, one cumulative panel per stroke, two fading traces, blank recall.
    rows = [r for i in range(5) for r in items(f"row{i}")]
    assert len(rows) == 5
    sheet = item("ink")
    assert len(items("panel")) == 12
    for r in rows:
        assert r.mapToScene(QPointF(r.width(), 0)).x() <= sheet.mapToScene(QPointF(0, 0)).x() + 0.5, "models overlap the writing area"
    traces = items("trace")
    assert len(traces) == 10 and all(inside(t, sheet) for t in traces)
    assert max(t.mapToScene(QPointF(t.width(), 0)).x() for t in traces) < sheet.mapToScene(QPointF(sheet.width() * 2 / 3, 0)).x() + 1, "recall column must stay blank"
    assert sheet.mapToScene(QPointF(sheet.width(), sheet.height())).x() <= W and sheet.mapToScene(QPointF(0, sheet.height())).y() <= H
    assert item("next").mapToScene(QPointF(0, item("next").height())).y() <= H, "footer clipped"
    # The page fills the window: no width cap, and the writing area takes most of the screen.
    gutter = w.property("gutter")
    assert sheet.mapToScene(QPointF(sheet.width(), 0)).x() >= W - gutter - 1, "page does not fill the window width"
    assert sheet.width() >= W * 0.55 and sheet.height() >= H * 0.6, "writing area too small"
    assert all(p.width() >= min(W, H) * 0.08 for p in items("panel")), "inline stroke order too small to read"
    assert not items("undo") and not items("clear"), "Undo and Clear are gone"
    nav_top = at(item("navExit"), 0, 0).y()
    assert at(sheet, 1, 1).y() <= nav_top
    shot(f"{label}-kana")
    if label == "tablet-2x":
        # Cross a tile edge after the index has already seen the growing stroke.
        tile = w.property("inkTile")
        y = round(sheet.height() * .13)
        probe = sheet.mapToScene(QPointF(tile + 12, y)).toPoint()
        clean = w.grabWindow().pixelColor(probe)
        evaluate(f"book[sheetKey] = [[[0.1, {y}/sheet.height], [0.12, {y}/sheet.height]]]; sheet.requestPaint()")
        QTest.qWait(60)
        evaluate(f"book[sheetKey][0].push([({tile}+30)/sheet.width, {y}/sheet.height]); sheet.requestPaint()")
        QTest.qWait(60)
        assert w.grabWindow().pixelColor(probe) != clean, "growing stroke missed the neighboring tile"
        evaluate(f"sheet.erase({tile}+12, {y}-3, {tile}+12, {y}+3)")
        QTest.qWait(60)
        assert w.grabWindow().pixelColor(probe) == clean, "erased ink remained on the neighboring tile"
        # The bounds cache rides on each stroke. Saves and the Python bridge must see only points.
        evaluate(f"book[sheetKey] = [[[0.1, {y}/sheet.height], [0.3, {y}/sheet.height]]]; sheet.requestPaint()")
        QTest.qWait(60)
        expect("book[sheetKey][0]._bounds && book[sheetKey][0]._bounds.count === 2")
        expect("Object.keys(book[sheetKey][0]).join() === '0,1'")
        saved = f"[[[0.1,{y}/sheet.height],[0.3,{y}/sheet.height]]]"
        expect(f"JSON.stringify(book[sheetKey]) === JSON.stringify({saved})")
        assert ink() == [[[0.1, y / sheet.height()], [0.3, y / sheet.height()]]], "bounds leaked into saved ink"
        # Device crash: a WeakMap bounds cache failed in gc() within ten erase rounds on Qt 6.10.
        for round_ in range(30):
            evaluate(f"""(() => {{
                const s = []
                for (let i = 0; i < 40; i++) s.push([[(0.05 + i * 0.02), {y}/sheet.height + ({round_} % 3) * 0.01],
                                                     [(0.07 + i * 0.02), {y}/sheet.height + 0.02]])
                book[sheetKey] = s; sheet.requestPaint()
                for (let i = 0; i < 8; i++) sheet.erase({tile}*0.5 + i * 40, {y} - 20, {tile}*0.5 + i * 40, {y} + 40)
                gc()
                return true
            }})()""")
            QTest.qWait(5)
        assert "new WeakMap(" not in (study.ui/"Study.qml").read_text(), "WeakMap ink cache is back"
        evaluate("book[sheetKey] = []; sheet.requestPaint()")
        QTest.qWait(60)
    drag(at(sheet, 0.4, 0.1), at(sheet, 0.5, 0.15))
    assert len(ink()) == 1

    # Tapping a model opens the large practice view: big stroke order, big cells, own ink, Back keeps both.
    inline_panel_width = max(p.width() for p in items("panel"))
    click(item("row2"), 0.5, 0.5)
    assert w.property("zoomRow") == 2 and w.property("chosen") == 2 and len(ink()) == 1
    assert "Ulrich Apel" in item("credit").property("text") and "CC BY-SA 3.0" in item("credit").property("text")
    pad = item("zoomInk")
    assert pad.width() >= W - 2 * gutter - 2 and pad.height() >= H * 0.45, "zoom writing area too small"
    assert len(items("zoomPanel")) == 2 and len(items("zoomTrace")) == 2
    assert min(p.width() for p in items("zoomPanel")) > inline_panel_width, "zoom must enlarge"
    assert not items("panel"), "covered worksheet should be hidden under zoom"
    if label == "tablet-2x":
        panels = items("zoomPanel")
        before = w.grabWindow()
        click(panels[1])
        after = w.grabWindow()
        assert after != before, "selection did not move"
        click(panels[1])
        assert w.grabWindow() == after, "reselecting changed the page"
        for panel in panels:
            rect = QRect(at(panel, 0, 0), at(panel, 1, 1)).adjusted(-1, -1, 1, 1)
            assert before.copy(rect) != after.copy(rect), "old or new selection missing"
            for frame in (before, after):
                painter = QPainter(frame)
                painter.fillRect(rect, Qt.white)
                painter.end()
        assert after == before, "selection changed pixels outside the old and new panels"
    assert at(pad, 1, 1).y() <= nav_top
    click(item("zoomBookmark"))
    expect("isBookmarked(page,zoomRow)")
    click(item("zoomBookmark"))
    drag(at(pad, 0.2, 0.2), at(pad, 0.3, 0.3))
    drag(at(pad, 0.7, 0.7), at(pad, 0.8, 0.8))
    zoom_key = f"z{w.property('page')}-2"
    assert len(ink()) == 1, "zoom must not write on the worksheet"
    assert len((w.property("book").toVariant() or {}).get(zoom_key, [])) == 2
    shot(f"{label}-zoom")
    click(item("nextKana"))
    assert w.property("zoomRow") == 3 and len((w.property("book").toVariant()).get(f"z{w.property('page')}-3", [])) == 0
    click(item("prevKana"))
    assert w.property("zoomRow") == 2
    click(item("closeZoom"))
    assert w.property("zoomRow") == -1 and len(ink()) == 1
    click(item("row2"), 0.5, 0.5)
    assert len((w.property("book").toVariant()).get(zoom_key, [])) == 2, "zoom ink lost"
    click(item("closeZoom"))

    # Controls never write; hide, help and reveal keep ink.
    click(item("hide"))
    assert w.property("hiddenModels") and not items("trace") and not items("panel") and len(ink()) == 1
    shot(f"{label}-hidden")
    click(item("row0"))
    assert w.property("zoomRow") == -1, "hidden models must not open zoom"
    click(item("hide"))
    assert not w.property("hiddenModels") and len(items("trace")) == 10 and len(ink()) == 1
    # First words opens with a handwriting surface directly below the lesson.
    w.openLesson(2, 1, False)
    QTest.qWait(60)
    word_key = w.property("sheetKey")
    sheet = item("ink")
    drag(at(sheet, 0.2, 0.3), at(sheet, 0.3, 0.4))
    assert len(ink(word_key)) == 1 and len(ink(0)) == 1
    assert not items("write") and not items("backToLesson")
    shot(f"{label}-words")
    click(item("bookmark"))
    expect("isBookmarked(2,1)")
    click(item("navLibrary"))
    click(item("savedRow"))
    click(item("saved2-1"), 0.25, 0.5)
    expect("exploring && page===2 && chosen===1")
    click(item("worksheetBack"))
    click(item("unsave2-1"))
    expect("!isBookmarked(2,1)")
    click(item("navHome"))
    click(item("continue"))
    expect("page===2 && chosen===1")
    assert len(ink(word_key)) == 1
    kanji = next(i for i, lesson in enumerate(catalog) if lesson["kind"] == "KANJI")
    w.openLesson(kanji, 0, False)
    QTest.qWait(40)
    readings = items("kanaTrace")
    assert [r.property("text") for r in readings] == [k.split(" / ")[0] for k in catalog[kanji]["kana"]]
    for r in readings:
        assert inside(r, item("ink"))
    for index, passage in enumerate(catalog):
        if not passage["id"].startswith("reading-"):
            continue
        w.openLesson(index, 0, False)
        QTest.qWait(45)
        assert items("phraseModel") and not items("phrasePrompt")
        click(item("readingToggle"))
        assert items("phrasePrompt") and not items("phraseModel")
        click(item("rowEye0"))
        assert item("phraseModel").property("jp") == passage["drills"][0]["answer"]
        click(item("readingToggle"))
        assert items("phraseModel") and not items("phrasePrompt")
    checkpoints = [i for i, lesson in enumerate(catalog) if lesson.get("checkpoint")]
    for index in checkpoints:
        w.openLesson(index, 0, False)
        QTest.qWait(40)
        assert len(items("phrasePrompt")) >= 2
        assert not items("phraseModel") and not items("phraseTrace")
        click(item("rowEye0"))
        assert item("phraseModel").property("jp") == catalog[index]["checkSentences"][0]["answer"]
        assert item("phraseModel").property("romaji") == catalog[index]["checkSentences"][0]["romaji"]
        assert item("phraseModel").property("kana") == catalog[index]["checkSentences"][0]["kana"]
        assert item("phraseTrace").property("text") == catalog[index]["checkSentences"][0]["answer"]
        click(item("rowEye1"))
        assert len(items("phraseModel")) == 2
        click(item("rowEye0"))
        assert len(items("phraseTrace")) == 1
        click(item("rowBookmark1"))
        assert w.isBookmarked(index, 1)
        if index == checkpoints[0]:
            shot(f"{label}-chapter-check")
    grammar = next(i for i, lesson in enumerate(catalog) if lesson.get("grammarChapter", {}).get("number") == 1)
    w.openLesson(grammar, 0, False)
    QTest.qWait(60)
    assert items("bookExample") and items("bookBody") and items("ink")
    shot(f"{label}-grammar")
    close_session()
    if label == "tablet-2x":
        app, engine = study.build(state=state)
        w = engine.rootObjects()[0]
        w.openLesson(2, 1, False)
        assert len(ink(word_key)) == 1
        close_session()

# Use a fresh engine with the same synthetic store, including an earlier saved position.
state = {"position": '{"id":"hira-ka","row":2,"zoom":2}', "second-setup": '{"name":"Archived"}'}
app, engine = study.build(state=state)
w = engine.rootObjects()[0]
expect("!setupOpen && browsing && savedPage===1 && savedRow===2")
evaluate("resumeStudy(); toggleBookmark(1,2)")
expect("page===1 && chosen===2 && zoomRow===2 && isBookmarked(1,2)")
close_session()
app, engine = study.build(state=state)
w = engine.rootObjects()[0]
expect("!setupOpen && isBookmarked(1,2) && savedRow===2")
evaluate("toggleBookmark(1,2); exploreItem(0,1); backToList(); resumeStudy()")
expect("!isBookmarked(1,2) && page===1 && chosen===2 && zoomRow===2")
assert state["second-setup"] == '{"name":"Archived"}'
close_session()
# Install one synthetic course in memory to exercise the future multi-course path with overlapping IDs.
from unittest.mock import patch
catalog_data = study.study_data()
catalog_data["courseCatalog"] = [{"id": "test", "name": "Test course", "lessons": catalog_data["lessons"][:1]}]
state = {}
with patch.object(study, "study_data", return_value=catalog_data):
    app, engine = study.build(state=state)
    w = engine.rootObjects()[0]
    evaluate("finishSetup('Sample','ja'); openLesson(1,2); toggleBookmark(0,1); navProfile(); enrollLanguage('test')")
    expect("course.length===1 && language==='test' && savedPage===0 && !isBookmarked(0,1)")
    evaluate("openLesson(0,3); toggleBookmark(0,3); switchLanguage('ja')")
    expect("savedPage===1 && savedRow===2 && isBookmarked(0,1) && !isBookmarked(0,3)")
    evaluate("switchLanguage('test')")
    close_session()
    app, engine = study.build(state=state)
    w = engine.rootObjects()[0]
    expect("language==='test' && enrolled.length===2 && savedRow===3 && isBookmarked(0,3)")
    close_session()
# A workbook installs only through --workbook, and the format rejects what Study.qml would silently drop or misread.
import copy, json, workbook
example = study.root/"examples"/"spanish-greetings"
assert study.study_data()["courseCatalog"] == [], "a workbook must be opt-in"
book = json.loads((example/"workbook.json").read_text(encoding="utf-8"))
assert workbook.problems(book) == []
def broken(change):
    bad = copy.deepcopy(book)
    change(bad, bad["chapters"][0]["lessons"])
    return workbook.problems(bad)
assert broken(lambda b, ls: b.update(id="ja")) and broken(lambda b, ls: b.update(id="es-1"))
assert broken(lambda b, ls: ls[0].update(id="reading-hello")), "reading- ids turn a sheet into a reading passage"
assert broken(lambda b, ls: ls[1].update(id=ls[0]["id"])) and broken(lambda b, ls: ls.reverse())
assert broken(lambda b, ls: ls[2]["rows"][0].pop("prompt")) and broken(lambda b, ls: ls[0]["rows"][0].update(sound="x"))
assert broken(lambda b, ls: b.update(polyink=True))

# The example plays in the shared UI: choose it at setup, write on every surface, reveal a check, resume the ink.
state = {}
app, engine = study.build(state=state, workbooks=[example])
w = engine.rootObjects()[0]
w.resize(810, 1080)
QTest.qWait(300)
click(item("welcomeBegin"))
click(item("welcomeSkip"))
click(item("welcome-es"))
expect("language === 'es' && course.length === 3 && !setupOpen")
# The taps a learner makes: Home continues into the first lesson, Next walks to the check, Library opens the chapter.
click(item("continue"))
expect("!browsing && page === 0")
click(item("next"))
expect("page === 1")
click(item("next"))
expect("page === 2 && chapterCheck")
click(item("navLibrary"))
click(item("level-workbook"))
click(item("chapter0"))
click(item("lesson0"))
expect("!browsing && page === 0")
spanish = study.study_data([example])["courseCatalog"][0]["lessons"]
for page, lesson in enumerate(spanish):
    w.openLesson(page, 0, False)
    QTest.qWait(60)
    sheet = item("ink")
    drag(at(sheet, 0.2, 0.3), at(sheet, 0.4, 0.35))
    assert len(ink()) == 1, lesson["id"]
    shot(f"example-{lesson['id']}")
assert len(items("phrasePrompt")) >= 2 and not items("phraseModel"), "a check hides its answers"
click(item("rowEye0"))
assert item("phraseModel").property("jp") == "¡Hola, amigo!"
expect("library.chapters.length === 1")
assert all(key in ("setup", "courses") or key.startswith("course-es-") for key in state), sorted(state)
assert "course-es-word-v2-greetings-words-0" in state
close_session()
app, engine = study.build(state=state, workbooks=[example])
w = engine.rootObjects()[0]
w.openLesson(0, 0, False)
QTest.qWait(60)
expect("language === 'es'")
assert len(ink()) == 1, "workbook ink lost on restart"
close_session()
# The schema's row bounds: one-row and ten-row lessons of each type lay out a writing surface without warnings,
# though the hidden character grid still holds the five kana rows of the Japanese page shown first.
import tempfile
def rows(n, check):
    return [dict(write=f"palabra{i}", meaning=f"word {i}", **({"prompt": f"Situation {i}."} if check else {}))
            for i in range(n)]
bounds = dict(polyink=1, id="zz", name="Bounds", chapters=[
    dict(title=f"{n} rows", lessons=[dict(id=f"{t}{n}", type=t, title=t, rows=rows(n, t == "check"))
                                     for t in ("words", "phrases", "check")]) for n in (1, 10)])
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp)/"workbook.json").write_text(json.dumps(bounds), encoding="utf-8")
    app, engine = study.build(state={}, workbooks=[Path(tmp)])
w = engine.rootObjects()[0]
w.resize(620, 740)
QTest.qWait(300)
evaluate("finishSetup('', 'zz')")
for page in range(6):
    for row in (0, int(evaluate(f"course[{page}].items.length")) - 1):
        w.openLesson(page, row, False)
        QTest.qWait(40)
        assert item("ink").width() > 100 and item("ink").height() > 60, (page, row)
close_session()
assert not warnings, warnings
print("Passed desktop interaction, ink, course navigation, bookmarks, legacy resume and example workbook checks")
