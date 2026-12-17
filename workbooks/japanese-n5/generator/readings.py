"""Hand-authored romaji readings for every non-kana lesson in lessons.json.

READINGS[lesson_id][i] reads the Japanese model item items[i][0].
ANSWER_READINGS[lesson_id][i] reads the drill answer drills[i]["answer"].

Conventions, chosen for beginners:
- Lowercase Hepburn with spaces between words and particles.
- Particles are written as said: は → wa, を → o (へ → e).
- Long vowels follow the kana spelling: おおきい ookii, きょう kyou,
  せんせい sensei. Katakana ー doubles the vowel: ケーキ keeki.
- Small っ doubles the next consonant: きって kitte.
- ん before a vowel or y takes an apostrophe: きんようび kin'youbi.
- 、 becomes a comma; 。 is dropped.
- Transformations keep the arrow: か → が reads ka → ga.
- Kanji shown alone list the readings from the item's note, in the note's
  order, separated by " / ". Drill answers use the reading the prompt asks for.

Run: python3 workbooks/japanese-n5/generator/readings.py    checks coverage against lessons.json
"""

READINGS = {
    "vocab-first-words": ["ie", "ue", "aka", "kao", "eki"],
    "vocab-s-words": ["sushi", "asa", "isu", "kasa", "ashi"],
    "phrases-first": ["ee, sou", "iie", "oishii", "suki", "asoko"],
    "checkpoint-01": ["eki, asoko", "sushi, oishii", "akai kasa", "ee, suki", "iie, koko"],
    "grammar-voicing": ["ka → ga", "sa → za", "ta → da", "kagi", "doko"],
    "grammar-describe": ["ga", "desu", "chiisai", "ookii", "takai"],
    "sentences-first": [
        "kutsu ga chiisai desu",
        "isu ga ookii desu",
        "kasa ga takai desu",
        "sushi ga oishii desu",
        "ashi ga itai desu",
    ],
    "vocab-animals-body": ["inu", "neko", "natsu", "kuchi", "te"],
    "vocab-people-nature": ["hana", "hito", "sakana", "mimi", "atama"],
    "checkpoint-02": [
        "ano inu ga suki desu",
        "mimi ga itai desu",
        "sakana ga takai desu",
        "kagi, doko desu ka",
        "kutsu ga itai desu",
    ],
    "grammar-small-kana": ["kya", "shu", "cho", "kyou", "kitte"],
    "vocab-things": ["hon", "kaban", "ringo", "megane", "tomodachi"],
    "grammar-wa-desu": ["wa", "desu", "kore", "sore", "are"],
    "sentences-this-is": [
        "watashi wa gakusei desu",
        "kore wa hon desu",
        "sore wa kaban desu",
        "are wa nan desu ka",
        "hai, sou desu",
    ],
    "checkpoint-03": [
        "tomodachi wa sensei desu",
        "kore wa ringo desu ka",
        "are wa eki desu ka",
        "megane wa doko desu ka",
        "kaban wa sore desu",
    ],
    "vocab-loanwords-1": ["keeki", "takushii", "sukii", "nekutai", "nooto"],
    "checkpoint-04": [
        "keeki wa oishii desu",
        "takushii wa doko desu ka",
        "nekutai wa takai desu ka",
        "sukii ga suki desu",
        "nooto wa koko desu",
    ],
    "vocab-loanwords-2": ["hoteru", "kamera", "terebi", "pan", "koohii"],
    "checkpoint-05": [
        "hoteru wa asoko desu",
        "koohii ga suki desu",
        "pan wa oishii desu ka",
        "sore wa kamera desu ka",
        "terebi wa ookii desu",
    ],
    "kanji-numbers-1": ["ichi", "ni", "san", "yon / shi", "go"],
    "kanji-numbers-2": ["roku", "nana / shichi", "hachi", "kyuu / ku", "juu"],
    "kanji-days-1": ["nichi / hi", "getsu / tsuki", "ka / hi", "sui / mizu", "moku / ki"],
    "kanji-nature": ["kin / kane", "do / tsuchi", "san / yama", "kawa", "jin / nin / hito"],
    "vocab-weekdays": ["getsuyoubi", "kayoubi", "suiyoubi", "mokuyoubi", "kin'youbi"],
    "grammar-particles": ["no", "mo", "ka", "ni", "o"],
    "checkpoint-06": [
        "sannin desu",
        "nichiyoubi ni sushi o tabemasu",
        "yama no mizu wa oishii desu",
        "ano hito wa sensei desu ka",
        "watashi mo suki desu",
    ],
    "kanji-size-place": ["dai / oo", "shou / chii", "chuu / naka", "ue", "shita"],
    "grammar-masu": ["tabemasu", "tabemasen", "tabemashita", "tabemasen ka", "tabemashou"],
    "vocab-verbs": ["nomimasu", "ikimasu", "mimasu", "yomimasu", "kaimasu"],
    "sentences-days": [
        "getsuyoubi ni ikimasu",
        "mizu o nomimasu",
        "kyou wa kin'youbi desu",
        "yama wa ookii desu",
        "neko mo chiisai desu",
    ],
    "checkpoint-07": [
        "koohii o nomimasen ka",
        "hai, nomimashou",
        "getsuyoubi ni yama ni ikimashita",
        "neko wa isu no ue desu",
        "terebi wa mimasen",
    ],
}

ANSWER_READINGS = {
    "vocab-first-words": ["ie", "ue", "akai", "kao", "eki"],
    "vocab-s-words": ["sushi", "asa", "isu", "kasa", "ashi"],
    "phrases-first": ["sou", "iie, eki", "oishii sushi", "akai kasa, suki", "koko"],
    "checkpoint-01": ["isu, asoko", "sushi, suki", "akai isu", "ee, oishii", "iie, asoko"],
    "grammar-voicing": ["ge", "ji", "doko", "kagi", "eki, doko desu ka"],
    "grammar-describe": [
        "kasa ga",
        "oishii desu",
        "ie ga chiisai desu",
        "kutsu ga ookii desu",
        "kasa ga takai desu",
    ],
    "sentences-first": [
        "kao ga chiisai desu",
        "isu ga chiisai desu",
        "sushi ga takai desu",
        "sushi ga oishii",
        "kao ga itai desu",
    ],
    "vocab-animals-body": [
        "inu",
        "neko ga suki desu",
        "natsu ga suki desu",
        "kuchi ga ookii desu",
        "te ga itai desu",
    ],
    "vocab-people-nature": [
        "hana",
        "ano hito",
        "sakana ga ookii desu",
        "mimi ga ookii desu",
        "atama ga itai desu",
    ],
    "checkpoint-02": [
        "ano neko ga suki desu",
        "kuchi ga itai desu",
        "sakana ga oishii desu",
        "kutsu, doko desu ka",
        "kutsu ga takai desu",
    ],
    "grammar-small-kana": ["kyo", "sha", "ja", "kyou", "kitte"],
    "vocab-things": [
        "hon",
        "kaban ga takai desu",
        "ringo ga suki desu",
        "megane, doko desu ka",
        "tomodachi",
    ],
    "grammar-wa-desu": [
        "eki wa",
        "ringo desu",
        "kore wa kaban desu",
        "sore wa ringo desu",
        "are wa ie desu",
    ],
    "sentences-this-is": [
        "tomodachi wa gakusei desu",
        "kore wa hon desu ka",
        "sore wa kaban desu ka",
        "kore wa nan desu ka",
        "hai, hon desu",
    ],
    "checkpoint-03": [
        "tomodachi wa sensei desu ka",
        "hai, ringo desu",
        "are wa eki desu",
        "eki wa doko desu ka",
        "hon wa kore desu",
    ],
    "vocab-loanwords-1": ["keeki", "takushii", "sukii", "nekutai", "nooto"],
    "checkpoint-04": [
        "keeki wa takai desu",
        "nooto wa doko desu ka",
        "nekutai wa takai desu",
        "keeki ga suki desu",
        "nekutai wa asoko desu",
    ],
    "vocab-loanwords-2": ["hoteru", "kamera", "terebi", "pan", "koohii"],
    "checkpoint-05": [
        "hoteru wa koko desu",
        "pan ga suki desu",
        "koohii wa oishii desu ka",
        "are wa hoteru desu ka",
        "kamera wa chiisai desu",
    ],
    "kanji-numbers-1": ["ichi", "ni", "san", "yon", "go"],
    "kanji-numbers-2": ["roku", "nana", "hachi", "kyuu", "juu"],
    "kanji-days-1": ["hi", "tsuki", "hi", "mizu", "ki"],
    "kanji-nature": ["kane", "tsuchi", "yama", "kawa", "sannin"],
    "vocab-weekdays": ["getsuyoubi", "kayoubi", "suiyoubi", "mokuyoubi", "kin'youbi"],
    "grammar-particles": [
        "watashi no kasa",
        "neko mo suki desu",
        "kore wa pan desu ka",
        "kin'youbi ni",
        "sushi o tabemasu",
    ],
    "checkpoint-06": [
        "gonin desu",
        "doyoubi ni pan o tabemasu",
        "kawa no mizu wa oishii desu",
        "ano hito wa gakusei desu ka",
        "tomodachi mo suki desu",
    ],
    "kanji-size-place": ["ookii", "chiisai", "kaban no naka", "isu no ue", "ki no shita"],
    "grammar-masu": [
        "keeki o tabemasu",
        "sakana o tabemasen",
        "pan o tabemashita",
        "keeki o tabemasen ka",
        "ringo o tabemashou",
    ],
    "vocab-verbs": [
        "mizu o nomimasen ka",
        "hoteru ni ikimashita",
        "terebi o mimasen",
        "hon o yomimashou",
        "kamera o kaimashita",
    ],
    "sentences-days": [
        "suiyoubi ni ikimasu",
        "mizu o nomimashita",
        "kyou wa kin'youbi desu ka",
        "kawa wa ookii desu",
        "inu mo chiisai desu",
    ],
    "checkpoint-07": [
        "hon o yomimasen ka",
        "hai, ikimashou",
        "doyoubi ni kawa ni ikimasu",
        "neko wa isu no shita desu",
        "koohii wa nomimasen",
    ],
}


def check(lessons):
    """Raise AssertionError unless both tables cover every non-kana lesson of chapters 01-07 exactly.
    Chapters 08 onward keep their readings beside their items in generator/n5/."""
    ids = [l["id"] for l in lessons if l["kind"] not in ("HIRAGANA", "KATAKANA") and l["chapter"][:2] <= "07"]
    for name, table in (("READINGS", READINGS), ("ANSWER_READINGS", ANSWER_READINGS)):
        assert sorted(table) == sorted(ids), (name, set(table) ^ set(ids))
        for lid, rows in table.items():
            assert len(rows) == 5, (name, lid)
            for r in rows:
                assert r and r == r.lower() and r == r.strip() and "  " not in r, (name, lid, r)
                assert not any(ord(c) > 0x2FFF for c in r), (name, lid, r)
    return len(ids)


if __name__ == "__main__":
    import json
    from pathlib import Path

    lessons = json.loads((Path(__file__).resolve().parent.parent / "lessons.json").read_text())
    print(f"readings cover {check(lessons)} lessons")
