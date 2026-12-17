"""Regression checks and coverage report for kanji_spelling.py over the current lessons.json.

Run: .venv/bin/python workbooks/japanese-n5/generator/check_kanji_spelling.py       data checks and coverage
     QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
       .venv/bin/python workbooks/japanese-n5/generator/check_kanji_spelling.py --qt
                                                              also compare writing regions with and without kanji

No lesson counts are fixed, so curriculum appended later is checked the same way.
"""
import copy, json, os, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
# The workbook, its generator, and the desktop demo that builds the shared UI for --qt.
sys.path[:0] = [str(root), str(root / "generator"), str(root.parents[1] / "demo")]
import kanji_spelling as ks
from kana_readings import same_reading

KANJI = re.compile(r"[一-鿿]")


def ruby_pieces(jp):
    """The pieces Study.qml's rubyPairs pairs with romaji."""
    return [p for p in re.split(r"\s+", re.sub(r"([、。？！?!])(?=\S)", r"\1 ", jp)) if p]


def display_fields(l):
    """(path, text, kana, romaji) for every string the layer may respell."""
    out = []
    if l["kind"] in ("VOCABULARY", "SENTENCES"):
        for i, item in enumerate(l["items"]):
            out.append((("items", i), item[0], l["kana"][i], l["readings"][i]))
    for i, u in enumerate(l.get("usage", ())):
        out.append((("usage", i), u["jp"], l["usageKana"][i], u["romaji"]))
    for i, c in enumerate(l.get("checkSentences", ())):
        out.append((("check", i), c["answer"], c["kana"], c["romaji"]))
    for si, s in enumerate((l.get("grammarChapter") or {}).get("sections", ())):
        for ei, e in enumerate(s["examples"]):
            out.append((("example", si, ei), e["jp"], e["kana"], e["romaji"]))
    if is_reading(l):
        for i, d in enumerate(l["drills"]):
            out.append((("drill", i), d["answer"], l["answerKana"][i], l["answerReadings"][i]))
    for i, (e, k) in enumerate(zip(l.get("examples", ()), l.get("exampleKana", ()))):
        out.append((("quiz", i), e["example"], k["example"], e["reading"]))
        out.append((("solution", i), e["solution"], k["solution"], e["solutionReading"]))
    return out


def is_reading(l):
    return l["id"].startswith("reading-") and l["kind"] == "SENTENCES"


def strip_display(l):
    """The lesson without the fields the layer may change, for byte comparison."""
    l = copy.deepcopy(l)
    l.pop("written", None)
    if l["kind"] in ("VOCABULARY", "SENTENCES"):
        for item in l["items"]:
            item[0] = None
    for u in l.get("usage", ()):
        u["jp"] = None
    for c in l.get("checkSentences", ()):
        c["answer"] = None
    if is_reading(l):
        for d in l["drills"]:
            d.pop("written", None)
            d["answer"] = None
    for e in l.get("examples", ()):
        e["example"] = e["solution"] = e["choices"] = None
    c = l.get("grammarChapter")
    if c:
        for key in ("intro", "summary"):
            c[key] = None
        for t in c["terms"]:
            t["meaning"] = None
        for s in c["sections"]:
            s["heading"] = s["pattern"] = s["analogy"] = s["body"] = None
            for e in s["examples"]:
                e["jp"] = e["note"] = None
                e.pop("written", None)
        for m in c["mistakes"]:
            m["why"] = None
    return l


def prose_texts(c):
    out = list(c["intro"]) + list(c["summary"]) + [t["meaning"] for t in c["terms"]]
    for s in c["sections"]:
        out += [s["heading"], s["pattern"], s["analogy"]] + list(s["body"]) + [e["note"] for e in s["examples"]]
    return out + [m["why"] for m in c["mistakes"]]


def unit_checks():
    r = ks.respell
    # Words, never substrings.
    assert r("いいえ。") == "いいえ。" and r("いえ") == "いえ"          # いえ (家) is beyond N5; いいえ is not い+いえ
    assert r("ほんや、どこですか。") == "ほんや、どこですか。"           # ほんや is not 本や
    assert r("のみます") == "飲みます" and r("よみます") == "読みます"    # not の+見ます / よ+見ます
    assert r("いきます") == "行きます" and r("きます") == "来ます"
    assert r("ノートにかきます。") == "ノートに書きます。"
    assert r("おてあらいはどこですか。") == "おてあらいはどこですか。"   # not お手
    assert r("はなが いたいです。") == "はなが いたいです。"            # nose or flower: left alone
    assert r("あかい はなが すきです。") == "あかい 花が すきです。"
    assert r("ケーキはちいさいです。") == "ケーキは小さいです。"          # loanwords stay katakana
    assert r("あしたは土よう日です。") == "あしたは土よう日です。"      # authored kanji kept, あした is not 足た
    assert r("どこかに") == "どこかに"                                    # unknown words: unchanged
    # Words the lexicon lacks must not be read as smaller known words.
    for text in ("かわいいです。", "にほんにいきます。", "テニスができます。", "くつをはきます。",
                 "やまもとさんはせんせいです。", "ほんとうですか。", "すみません。", "したいです。"):
        assert r(text) == text or not any(c in r(text) for c in "川本来山下"), (text, r(text))
    assert r("にほんにいきます。") == "にほんにいきます。" and r("かわいいです。") == "かわいいです。"
    assert r("テニスができます。") == "テニスができます。" and r("くつをはきます。") == "くつをはきます。"
    assert r("やまもとさんはせんせいです。") == "やまもとさんはせんせいです。"
    # Taught words in the later chapters, with their inflections.
    for text, want in {"先生にききます。": "先生に聞きます。", "日本ごではなしてください。": "日本語で話してください。",
                       "なまえをかいてください。": "名前を書いてください。", "えきの前であいましょう。": "駅の前で会いましょう。",
                       "本をよんで、ねました。": "本を読んで、ねました。", "まいにちがっこうへ行きます。": "毎日学校へ行きます。",
                       "いま三時です。": "今三時です。", "ここにかかないでください。": "ここに書かないでください。",
                       "みせは十時からです。": "店は十時からです。", "いいえ、やすみです。": "いいえ、休みです。",
                       "このテレビはたかくないです。": "このテレビは高くないです。", "ともだちとはなして、ねます。": "友だちと話して、ねます。",
                       "でんしゃで来ました。": "電車で来ました。", "りんごをみっつかいました。": "りんごを三つ買いました。",
                       "えきは大きくなかったです。": "駅は大きくなかったです。", "いまテレビを見ています。": "今テレビを見ています。"}.items():
        assert r(text) == want, (text, r(text), want)
    # The examples the course plan names.
    for text, want in {"せんせいにききます。": "先生に聞きます。", "にほんごではなしてください。": "日本語で話してください。",
                       "じかんがありません。": "時間がありません。", "三時です。": "三時です。", "なまえ": "名前",
                       "えきで": "駅で", "ともだちと": "友だちと", "よんでください。": "読んでください。"}.items():
        assert r(text) == want, (text, r(text), want)
    assert ks.reads_as("時間", "じかん") and ks.reads_as("三時", "さんじ")
    # Kana the lexicon cannot settle stays kana: できました or で + 来ました, います or いま + した.
    for text in ("でんしゃできました。", "へやにいました。", "きょうはいくないです。", "くじ", "まちて"):
        assert "来" not in r(text) and "今" not in r(text) and "行" not in r(text) and "九" not in r(text), (text, r(text))
    # Readings come from whole words: 四時 is よじ, 三百円 さんびゃくえん, 十分 じゅっぷん.
    assert ks.reads_as("四時です。", "よじです。") and not ks.reads_as("四時です。", "よんじです。")
    assert ks.reads_as("三百円です。", "さんびゃくえんです。") and ks.reads_as("十分", "じゅっぷん")
    # Quiz choices: same kanji in both or the pair as authored, and the contrast stays.
    pair = lambda c, k, right=0: ks.spell_choices(c, k, right, allowed=ks.N5_KANJI)
    assert pair(["パンをかってください。", "パンをかいてください。"], ["パンをかってください。", "パンをかいてください。"]) == \
        ["パンをかってください。", "パンをかいてください。"]
    assert pair(["きょうはいくないです。", "きょうはよくないです。"], ["きょうはいくないです。", "きょうはよくないです。"], 1) == \
        ["今日はいくないです。", "今日はよくないです。"]
    assert pair(["くじ", "きゅうじ"], ["くじ", "きゅうじ"]) == ["くじ", "きゅうじ"]
    assert pair(["飲んで", "飲みて"], ["のんで", "のみて"]) == ["飲んで", "飲みて"]
    assert pair(["カメラはやすかったです。", "カメラはやすいでした。"], ["カメラはやすかったです。", "カメラはやすいでした。"]) == \
        ["カメラは安かったです。", "カメラは安いでした。"]
    taught = ks.course_words([{"kind": "VOCABULARY", "items": [["かわいい", "cute", ""]]}])
    assert ks.respell("かわいい いぬ", taught) == "かわいい いぬ"
    for k, v in ks.SPELLINGS.items():
        assert all(c in ks.N5_KANJI for c in v if KANJI.match(c)), (k, v)
    for k, v in ks.STRINGS.items():
        assert ks._skeleton(k) == ks._skeleton(v), k
    assert ks.N5_KANJI.isdisjoint("曜家赤好犬猫顔朝茶")


changed_quiz = []


def data_checks(lessons, spelled):
    assert [l["id"] for l in lessons] == [l["id"] for l in spelled]
    # Text with no kana line may use kanji taught so far, or kanji its chapter shows with their kana.
    taught = {l["id"]: t | {c for s in (n.get("grammarChapter") or {}).get("sections", ()) for e in s["examples"]
                            for c in e["jp"] if KANJI.match(c)}
              for l, n, t in zip(lessons, spelled, ks.taught_kanji(lessons))}
    changed = unchanged = 0
    missed = []
    for old, new in zip(lessons, spelled):
        assert strip_display(old) == strip_display(new), (old["id"], "only display text may change")
        if old["kind"] in ks.UNTOUCHED_KINDS or old["id"] in ks.SOUND_LESSONS:
            assert old == new, old["id"]
            continue
        for d in new.get("drills", ()):
            assert d["answer"] not in d["prompt"], (old["id"], d)
        if is_reading(old):
            assert [d.get("written", d["answer"]) for d in new["drills"]] == [d["answer"] for d in old["drills"]]
        written = new.get("written")
        if written is not None:
            assert written == [i[0] for i in old["items"]], old["id"]
        for (path, text, kana, romaji), (_, shown, kana2, romaji2) in zip(display_fields(old), display_fields(new)):
            assert kana == kana2 and romaji == romaji2, (old["id"], path)
            if text == shown:
                unchanged += 1
                unknown = [c for c in ks.SPLIT.split(text) if c and not ks.SPLIT.fullmatch(c) and not ks._parses(c, ks.WORDS)]
                if unknown:
                    missed.append((old["id"], path, text, unknown))
                continue
            changed += 1
            where = (old["id"], path, text, shown)
            assert ks._skeleton(text) == ks._skeleton(shown), where
            assert len(ruby_pieces(text)) == len(ruby_pieces(shown)), where
            assert all(c in ks.N5_KANJI or c in text for c in shown if KANJI.match(c)), where
            if path[0] in ("quiz", "solution"):
                assert all(c in taught[old["id"]] or c in text for c in shown if KANJI.match(c)), (where, "untaught kanji")
            assert reads_as(shown, kana), where
            assert same_reading(kana, romaji) or "→" in kana or " / " in kana, where
            if path[0] == "items":
                assert written and written[path[1]] == text, where
            if path[0] == "example":
                assert new["grammarChapter"]["sections"][path[1]]["examples"][path[2]]["written"] == text, where
        if not is_reading(old):
            assert old.get("drills") == new.get("drills"), (old["id"], "drills outside reading passages keep their spelling")
        allowed = taught[old["id"]]
        for e_old, e_new, k in zip(old.get("examples", ()), new.get("examples", ()), old.get("exampleKana", ())):
            where = (old["id"], e_old["choices"], e_new["choices"])
            assert e_new["solution"] == e_new["choices"][e_new["correct"]], where
            for text, shown, kana in zip(e_old["choices"] + [e_old["example"], e_old["solution"]],
                                         e_new["choices"] + [e_new["example"], e_new["solution"]],
                                         k["choices"] + [k["example"], k["solution"]]):
                assert all(c in allowed or c in text for c in shown if KANJI.match(c)), (where, "untaught kanji", shown)
                assert shown == text or reads_as(shown, kana), (where, shown, kana)
                assert ks._skeleton(text) == ks._skeleton(shown), where
            # No spelling tell: both choices gained the same kanji. The contrast stays as authored.
            gained = [ks._added_kanji(n, o) for n, o in zip(e_new["choices"], e_old["choices"])]
            assert gained[0] == gained[1], (where, "one choice gained kanji the other did not")
            head = len(ks._common(e_old["choices"]))
            tail = min(len(ks._common([c[::-1] for c in e_old["choices"]])), min(map(len, e_old["choices"])) - head)
            if sorted(e_old["choices"][0]) != sorted(e_old["choices"][1]):  # a reordered pair has no middle
                for o, n in zip(e_old["choices"], e_new["choices"]):
                    assert o[head:len(o) - tail] in n, (where, "the contrast changed")
            if e_new["choices"] != e_old["choices"]:
                changed_quiz.append(where)
        if old["id"] in ks.KANA_QUIZZES:
            assert old.get("examples") == new.get("examples"), old["id"]
    again = ks.spell_lessons(spelled)
    assert [display_fields(l) for l in again] == [display_fields(l) for l in spelled], "not idempotent"
    assert [l.get("written") for l in again] == [l.get("written") for l in spelled], "written changed on a second pass"
    assert [l.get("examples") for l in again] == [l.get("examples") for l in spelled], "choices changed on a second pass"
    return changed, unchanged, missed


reads_as = ks.reads_as


def qt_checks():
    """Writing regions and printed traces are identical with and without the kanji layer."""
    import study
    from PySide6.QtCore import QPointF
    from PySide6.QtQuick import QQuickWindow  # noqa: F401
    from PySide6.QtTest import QTest

    def regions(kana_only):
        os.environ["JP_KANA_ONLY"] = "1" if kana_only else "0"
        state = {"setup": '{"name":"","done":true}'}
        app, engine = study.build(state=state)
        w = engine.rootObjects()[0]
        w.resize(810, 1080)
        QTest.qWait(200)
        lessons = study.study_data()["lessons"]
        out, shown = [], []
        for i, l in enumerate(lessons):
            if l["kind"] in ("HIRAGANA", "KATAKANA", "KANJI"):
                continue
            # A reading passage is visited twice: as the passage, then as its question sheet.
            for questions in (False, True) if is_reading(l) else (False,):
                checkpoint = bool(l.get("checkpoint"))
                answers = checkpoint or questions
                for row in range(len(l["items"])):
                    w.openLesson(i, row, False)
                    w.setProperty("readingQuestions", questions)
                    QTest.qWait(20)
                    assert w.property("questionSheet") == answers, (l["id"], questions)
                    for name in ("ink", "wordTrace", "phraseTrace", "bookTrace"):
                        for it in found(w, name):
                            p = it.mapToScene(QPointF(0, 0))
                            text = it.property("text") if name != "ink" else w.sheetIdentity()
                            out.append((l["id"], questions, row, name, round(p.x()), round(p.y()), round(it.width()),
                                        round(it.height()), "" if checkpoint and name in ("ink", "phraseTrace") else text))
                    shown.extend(it.property("text") for it in found(w, "focus"))
                    for n in range(5):
                        eye = found(w, "rowEye%d" % n)
                        if eye:
                            w.toggleRow(n)
                    QTest.qWait(20)
                    for it in found(w, "phraseTrace"):
                        p = it.mapToScene(QPointF(0, 0))
                        out.append((l["id"], questions, row, "open", round(p.x()), round(p.y()),
                                    it.property("text") if not checkpoint else ""))
            w.setProperty("readingQuestions", False)
        w.close()
        engine.deleteLater()
        QTest.qWait(60)
        assert any(r[3] == "ink" and r[6] > 100 and r[7] > 100 for r in out), "no writing region was laid out"
        assert any(r[3] == "open" for r in out) and any(r[3] == "wordTrace" for r in out), "traces not reached"
        assert any(r[1] and r[3] == "open" for r in out), "no reading question sheet was opened"
        return out, shown

    def found(w, name):
        res, todo = [], [w.contentItem()]
        while todo:
            it = todo.pop()
            if it.objectName() == name and it.isVisible():
                res.append(it)
            todo.extend(it.childItems())
        return res

    (with_kanji, kanji_text), (kana_only, kana_text) = regions(False), regions(True)
    assert "駅" in kanji_text and "駅" not in kana_text, "the kanji layer was not active in the Qt run"
    assert with_kanji == kana_only, next((a, b) for a, b in zip(with_kanji, kana_only) if a != b)
    return len(with_kanji)


if __name__ == "__main__":
    lessons = json.loads((root / "lessons.json").read_text(encoding="utf-8"))
    unit_checks()
    spelled = ks.spell_lessons(lessons)
    changed, unchanged, missed = data_checks(lessons, spelled)
    prose = sum(a != b for x, y in zip(lessons, spelled) if x.get("grammarChapter")
                for a, b in zip(prose_texts(x["grammarChapter"]), prose_texts(y["grammarChapter"])))
    print(f"Respelled {changed} of {changed + unchanged} displayed Japanese strings and {len(changed_quiz)} quiz choice pairs;"
          f" {prose} grammar prose strings annotated.")
    for m in missed:
        print("  kept as written, words not in the lexicon:", *m)
    if "--qt" in sys.argv:
        print(f"Writing regions match, and traces and ink identities outside chapter checks and reading questions,"
              f" with and without kanji ({qt_checks()} checks).")
    print("Kanji spelling checks passed")
