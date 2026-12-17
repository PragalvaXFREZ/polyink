"""Check and compile Polyink workbooks against schema/workbook.schema.json.

Run: python3 tools/workbook.py examples/spanish-greetings          check, then print a summary
     python3 tools/workbook.py --json examples/spanish-greetings   print the compiled course

load(path) returns the course the shared UI installs through its courseCatalog: {id, name, native, level, sample,
lessons}, each lesson in the shape of workbooks/japanese-n5/lessons.json. The schema is the only description of the
format: violations() enforces the subset of JSON Schema it uses, and problems() adds the rules a schema cannot state.
Standard library only.
"""
import json, re, sys
from pathlib import Path

SCHEMA = json.loads((Path(__file__).resolve().parent.parent/"schema"/"workbook.schema.json").read_text(encoding="utf-8"))
KIND = {"words": "VOCABULARY", "phrases": "SENTENCES", "check": "SENTENCES"}
TASK = {"words": "Read the word and its meaning, then write it on the lines.",
        "phrases": "Read each sentence and its meaning, then trace it and write it again.",
        "check": "Read each situation, write the reply from memory, then check it."}
TYPES = {"object": dict, "array": list, "string": str}
KEYWORDS = {"$schema", "$id", "$defs", "$ref", "title", "description", "type", "const", "enum", "pattern", "not",
            "minLength", "minItems", "maxItems", "items", "required", "properties", "additionalProperties"}


def unsupported(rule):
    """Schema keywords violations() would ignore. A rule it cannot enforce must fail loudly, not pass silently."""
    found = set(rule) - KEYWORDS
    for sub in [*rule.get("$defs", {}).values(), *rule.get("properties", {}).values(), rule.get("items"), rule.get("not")]:
        found |= unsupported(sub) if isinstance(sub, dict) else set()
    return found


assert not unsupported(SCHEMA), f"tools/workbook.py does not enforce {sorted(unsupported(SCHEMA))}"


class WorkbookError(ValueError):
    pass


def violations(value, rule, at="workbook"):
    if "$ref" in rule:
        rule = SCHEMA["$defs"][rule["$ref"].rsplit("/", 1)[1]]
    if "type" in rule and not isinstance(value, TYPES[rule["type"]]):
        return [f"{at}: expected {rule['type']}"]
    out = []
    if "const" in rule and (type(value) is not type(rule["const"]) or value != rule["const"]):
        out.append(f"{at}: must be {json.dumps(rule['const'])}")
    if "enum" in rule and value not in rule["enum"]:
        out.append(f"{at}: must be one of {', '.join(rule['enum'])}")
    if "pattern" in rule and isinstance(value, str) and not re.search(rule["pattern"], value):
        out.append(f"{at}: {value!r} must match {rule['pattern']}")
    if "not" in rule and not violations(value, rule["not"], at):
        out.append(f"{at}: {value!r} is reserved")
    if isinstance(value, str) and len(value) < rule.get("minLength", 0):
        out.append(f"{at}: must not be empty")
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            out.append(f"{at}: needs at least {rule['minItems']} entries")
        if len(value) > rule.get("maxItems", len(value)):
            out.append(f"{at}: allows at most {rule['maxItems']} entries")
        for i, item in enumerate(value):
            out += violations(item, rule.get("items", {}), f"{at}[{i}]")
    if isinstance(value, dict):
        props = rule.get("properties", {})
        out += [f"{at}: missing {key}" for key in rule.get("required", ()) if key not in value]
        if rule.get("additionalProperties") is False:
            out += [f"{at}: unknown field {key}" for key in value if key not in props]
        for key, item in value.items():
            if key in props:
                out += violations(item, props[key], f"{at}.{key}")
    return out


def problems(book):
    found = violations(book, SCHEMA)
    if found:
        return found
    seen = set()
    for chapter in book["chapters"]:
        for n, lesson in enumerate(chapter["lessons"]):
            at = f"lesson {lesson['id']}"
            if lesson["id"] in seen:
                found.append(f"{at}: the id is used twice")
            seen.add(lesson["id"])
            if lesson["type"] == "check":
                if n != len(chapter["lessons"]) - 1:
                    found.append(f"{at}: a check must be the last lesson of its chapter")
                found += [f"{at}: row {r + 1} needs a prompt" for r, row in enumerate(lesson["rows"]) if "prompt" not in row]
    return found


def compile_lesson(lesson, number, chapter):
    rows, kind = lesson["rows"], lesson["type"]
    out = {"id": lesson["id"], "chapter": f"{number:02d}  {chapter['title']}", "title": lesson["title"],
           "kind": KIND[kind], "task": lesson.get("task", TASK[kind]),
           "items": [[row["write"], row["meaning"], row.get("note", "")] for row in rows],
           "drills": [{"prompt": row.get("prompt", f"Write “{row['meaning']}”."), "answer": row["write"],
                       "hint": row.get("note", "")} for row in rows],
           "readings": [row.get("say", "") for row in rows],
           "answerReadings": [row.get("say", "") for row in rows]}
    if "goal" in chapter:
        out["chapterGoal"] = chapter["goal"]
    if "goal" in lesson:
        out["goal"] = lesson["goal"]
    if kind == "check":
        out["checkpoint"] = True
        out["checkSentences"] = [{"id": f"{lesson['id']}-c{i + 1}", "prompt": row["prompt"], "answer": row["write"],
                                  "kana": "", "romaji": row.get("say", ""), "english": row["meaning"]}
                                 for i, row in enumerate(rows)]
    return out


def load(path):
    """The compiled course for a workbook folder or its workbook.json. Raises WorkbookError listing every problem."""
    path = Path(path)
    file = path/"workbook.json" if path.is_dir() else path
    try:
        book = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise WorkbookError(f"{file}: {e}") from None
    found = problems(book)
    if found:
        raise WorkbookError(f"{file}:\n  " + "\n  ".join(found))
    return {"id": book["id"], "name": book["name"], "native": book.get("native", ""), "level": book.get("level", ""),
            "sample": book.get("sample", ""),
            "lessons": [compile_lesson(lesson, n, chapter)
                        for n, chapter in enumerate(book["chapters"], 1) for lesson in chapter["lessons"]]}


def catalog(paths):
    courses = []
    seen = set()
    for path in paths:
        course = load(path)
        if course["id"] in seen:
            raise WorkbookError(f"{path}: duplicate workbook id {course['id']!r}. Choose a unique id for each workbook.")
        seen.add(course["id"])
        courses.append(course)
    return courses


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Check Polyink workbooks against schema/workbook.schema.json.")
    parser.add_argument("paths", nargs="+", type=Path, metavar="WORKBOOK", help="a workbook folder or its workbook.json")
    parser.add_argument("--json", action="store_true", help="print each compiled course instead of a summary")
    args = parser.parse_args()
    try:
        courses = catalog(args.paths)
    except WorkbookError as e:
        sys.exit(str(e))
    for path, course in zip(args.paths, courses):
        if args.json:
            print(json.dumps(course, ensure_ascii=False, indent=2))
        else:
            lessons = course["lessons"]
            counts = {"chapter": len({l["chapter"] for l in lessons}), "lesson": len(lessons),
                      "row": sum(len(l["items"]) for l in lessons)}
            print(f"{path}: course {course['id']},", ", ".join(f"{n} {k}{'s' * (n != 1)}" for k, n in counts.items()))
