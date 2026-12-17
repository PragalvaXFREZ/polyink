"""Check local documentation links and the offline payload a Paper Pro receives."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def check_links():
    for page in ROOT.rglob("*.md"):
        if any(part.startswith(".") for part in page.relative_to(ROOT).parts):
            continue
        for href in re.findall(r"\]\(([^)\s]+)\)", page.read_text(encoding="utf-8")):
            url = urlsplit(href)
            if url.scheme or not url.path:
                continue
            target = (page.parent / unquote(url.path)).resolve()
            if not target.is_relative_to(ROOT) or not target.exists():
                raise ValueError(f"{page.relative_to(ROOT)} has a broken link to {href}")


def check_export():
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "study-data.json"
        subprocess.run(
            [sys.executable, ROOT / "demo/study.py", "--export", output],
            cwd=tmp, check=True,
        )
        data = json.loads(output.read_text(encoding="utf-8"))
    lessons = data["lessons"]
    ids = {lesson["id"] for lesson in lessons}
    if len(ids) != len(lessons) or not ids:
        raise ValueError("Japanese lesson IDs must be present and unique")
    plan = {key for section in data["n5StudyPlan"] for key in section["lessons"]}
    if ids != plan:
        raise ValueError(f"Study plan and exported lessons disagree on {ids ^ plan}")
    if not data["strokes"].get("あ") or "KanjiVG" not in data["strokeCredit"]:
        raise ValueError("Missing opening stroke guide or credit")
    print(f"Exported {len(ids)} lessons with {len(data['strokes'])} stroke guides")


def check_duplicate_ids():
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "study-data.json"
        output.write_bytes(b"previous export")
        example = ROOT / "workbooks/fractions"
        result = subprocess.run(
            [sys.executable, ROOT / "demo/study.py", "--export", output,
             "--workbook", example, "--workbook", example],
            capture_output=True, text=True,
        )
        assert result.returncode != 0 and "duplicate workbook id" in result.stderr
        assert output.read_bytes() == b"previous export"


if __name__ == "__main__":
    check_links()
    check_export()
    check_duplicate_ids()
