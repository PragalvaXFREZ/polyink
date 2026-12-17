"""N5 chapters 08 onward, authored one file per chapter. generator/course.py merges them.

Each chapter module defines CH (its title), GOAL (its chapterGoal), KANA (kanji words
spelled in kana) and LESSONS (records from author.lesson). PLAN is the short study
sequence exported to n5_plan.json for the Library.
"""
from . import ch08, ch09, ch10, ch11, ch12

MODULES = [ch08, ch09, ch10, ch11, ch12]

CHAPTER_GOALS = {m.CH: m.GOAL for m in MODULES}
LESSONS = [l for m in MODULES for l in m.LESSONS]
KANA = {}
for m in MODULES:
    for word, spelled in m.KANA.items():
        assert KANA.get(word, spelled) == spelled, ("one reading per word", word)
        KANA[word] = spelled

# The Library's short study sequence. Each stage lists whole chapters by number; the
# generator expands them to lesson ids in course order and writes n5_plan.json.
PLAN = [
    dict(title="Read and write kana", chapters=["01", "02", "03", "04", "05"],
         goal="Read hiragana and katakana in real words, with です and が sentences."),
    dict(title="First kanji and actions", chapters=["06", "07"],
         goal="Write numbers, days and place kanji, and talk about your week."),
    dict(title="Is, isn't, was", chapters=["08"],
         goal="Say what is, isn't, was and wasn't, and read a short introduction."),
    dict(title="Where, who and how", chapters=["09", "10"],
         goal="Say where things are, ask who, when and how much, and read a message."),
    dict(title="Time, numbers and requests", chapters=["11", "12"],
         goal="Tell the time, count and pay, then ask, permit and request politely."),
]
