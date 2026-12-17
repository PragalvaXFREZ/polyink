"""Compact authoring helpers for the N5 chapters in generator/n5/.

One call to lesson() holds everything a lesson needs: its items with their romaji,
its drills with answer romaji, and the side tables the generator merges into
lessons.json (usage, grammar examples, the grammar chapter, check sentences, the
model answer). generator/course.py turns each record into the same structure as the
hand-written chapters 01-07, so validation is identical.

  item(jp, english, note, romaji)            one of five lesson items
  drill(prompt, answer, hint, romaji)        one of five writing drills
  use(focus, jp, romaji, english, parts)     a usage note (VOCABULARY, SENTENCES)
  gex(focus, rule, example, reading, meaning, parts, tryIt,
      solution, solutionReading, why, other, correct)
                                             a worked example (GRAMMAR); `other`
                                             is the contrasting choice and
                                             `correct` the index of the solution
  check(prompt, answer, romaji, english)     a checkpoint sentence; ids are numbered
"""
if __package__ and __package__.startswith("tools"):
    from ..chapters import ex, sec, mistake  # noqa: F401  (re-exported for chapter files)
else:
    from chapters import ex, sec, mistake  # noqa: F401


def item(jp, english, note, romaji):
    return (jp, english, note, romaji)


def drill(prompt, answer, hint, romaji):
    return (prompt, answer, hint, romaji)


def use(focus, jp, romaji, english, parts):
    return dict(focus=focus, jp=jp, romaji=romaji, english=english, parts=parts)


def gex(focus, rule, example, reading, meaning, parts, tryIt, solution, solutionReading, why,
        other, correct):
    choices = [solution, other] if correct == 0 else [other, solution]
    return dict(focus=focus, rule=rule, example=example, reading=reading, meaning=meaning,
                parts=parts, tryIt=tryIt, solution=solution, solutionReading=solutionReading,
                why=why, choices=choices, correct=correct)


def check(prompt, answer, romaji, english):
    return (prompt, answer, romaji, english)


def lesson(chapter, kind, id, title, goal, items, drills, *, words="", forms="", usage=None,
           examples=None, topic=None, book=None, checks=None, answer=None, task=None,
           checkpoint=False):
    """words: new words the notes teach (space separated), as WORDS in course.py.
    forms: inflected forms the lesson's rule produces for words taught earlier."""
    assert len(items) == 5 and len(drills) == 5, id
    return dict(chapter=chapter, kind=kind, id=id, title=title, goal=goal, items=items,
                drills=drills, words=words, forms=forms, usage=usage, examples=examples,
                topic=topic, book=book, task=task, answer=answer, checkpoint=checkpoint,
                checks=[dict(id=f"{id}-c{n}", prompt=p, answer=a, romaji=r, english=e)
                        for n, (p, a, r, e) in enumerate(checks or (), 1)] or None)
