"""Verify independent reveals and bookmarks with a non-language workbook."""
from pathlib import Path
import sys

from PySide6.QtQml import QQmlExpression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo"))
import study

app, engine = study.build(state={}, workbooks=[ROOT / "workbooks/fractions"])
window = engine.rootObjects()[0]


def run(code):
    expr = QQmlExpression(engine.contextForObject(window), window, code)
    result = expr.evaluate()[0]
    assert not expr.hasError(), expr.error().toString()
    app.processEvents()
    return result


run('finishSetup("", "frac")')
assert run('library.levels.length === 1 && library.levels[0].label === "Chapters"')
assert run('library.kindName("SENTENCES") === "Practice"')
run('openLesson(1, 0)')
assert run('lesson.id === "equal-shares-check" && !revealed(0)')
run('toggleRow(0)')
assert run('revealed(0) && !revealed(1) && phraseRows[0].write === "5/10"')
run('toggleBookmark(1, 0)')
assert run('isBookmarked(1, 0)')
run('switchLanguage("ja")')
assert run('language === "ja" && !isBookmarked(1, 0)')
run('switchLanguage("frac")')
assert run('language === "frac" && isBookmarked(1, 0)')
print("Fraction answers reveal separately and bookmarks stay in their workbook")
