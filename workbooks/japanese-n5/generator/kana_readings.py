"""Kana spellings for Japanese that contains kanji, and a romaji cross-check.

kana(text, romaji) returns text with every kanji word spelled in kana, so the
reader can show Japanese, kana and romaji together. Pure-kana text comes back
unchanged. A text that is a lone kanji (a KANJI lesson item or drill answer) is
spelled from its romaji reading, which already lists the readings the note
teaches ("nichi / hi" → "にち / ひ").

to_romaji(kana) applies the conventions in generator/readings.py so the generator
can prove each kana spelling matches the hand-authored romaji.
"""
import re

# Kanji words as they appear in the course, longest first. Each is read the same
# way everywhere it appears.
WORDS = [
    ("月よう日", "げつようび"), ("火よう日", "かようび"), ("水よう日", "すいようび"),
    ("木よう日", "もくようび"), ("金よう日", "きんようび"), ("土よう日", "どようび"),
    ("日よう日", "にちようび"), ("よう日", "ようび"),
    ("二人", "ふたり"), ("三人", "さんにん"), ("五人", "ごにん"), ("六人", "ろくにん"), ("あの人", "あのひと"),
    ("大きい", "おおきい"), ("小さい", "ちいさい"),
    ("山", "やま"), ("川", "かわ"), ("水", "みず"), ("木", "き"), ("上", "うえ"),
    ("下", "した"), ("中", "なか"), ("月", "つき"), ("人", "ひと"),
]
KANJI = re.compile(r"[一-鿿]")

_ROWS = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o",
    "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
    "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go",
    "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
    "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
    "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
    "だ": "da", "ぢ": "ji", "づ": "zu", "で": "de", "ど": "do",
    "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no",
    "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo",
    "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro",
    "わ": "wa", "を": "o", "ん": "n",
}
_SMALL = {"ゃ": "a", "ゅ": "u", "ょ": "o"}
_SMALL_VOWELS = {"ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o"}
_ROMAJI_TO_KANA = sorted(((v, k) for k, v in _ROWS.items() if k not in "ぢづを"),
                         key=lambda p: -len(p[0]))


def _hira(c):
    return chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c


def to_romaji(text):
    """Kana to romaji without spaces or punctuation; は and へ stay ha and he."""
    out, i, s = [], 0, [_hira(c) for c in re.sub(r"[\s　、。？！?!・→/]", "", text)]
    while i < len(s):
        c = s[i]
        nxt = s[i + 1] if i + 1 < len(s) else ""
        if c == "っ":
            out.append("")
            i += 1
            following = to_romaji("".join(s[i:i + 2]))[:1]
            out[-1] = following
            continue
        if c == "ー":
            out.append(out[-1][-1] if out else "")
            i += 1
            continue
        if c not in _ROWS:
            raise ValueError("no romaji for " + c + " in " + text)
        r = _ROWS[c]
        if nxt in _SMALL_VOWELS:  # loanword sounds such as ティ (ti) and ファ (fa)
            r = (r[:-1] if r != "fu" else "f") + _SMALL_VOWELS[nxt]
            i += 1
        elif nxt in _SMALL:
            r = (r[:-1] if r.endswith(("chi", "shi", "ji")) else r[:-1] + "y") + _SMALL[nxt]
            r = r.replace("chiy", "ch").replace("shiy", "sh")
            i += 1
        out.append(r)
        i += 1
    return "".join(out)


def same_reading(kana_text, romaji):
    """True if kana_text reads as romaji under the readings.py conventions."""
    have = to_romaji(kana_text)
    for alt in (romaji, romaji.replace("'", ""), romaji.replace("wo", "o")):
        tokens = re.split(r"[\s,.!?/→]+", alt.strip())
        want = "".join(tokens)
        if have == want:
            return True
        # Particles: は is written ha but read wa; へ is read e.
        variants = [""]
        for t in tokens:
            opts = {"wa": ("wa", "ha"), "e": ("e", "he")}.get(t, (t,))
            variants = [v + o for v in variants for o in opts]
        if have in variants:
            return True
    return False


def _from_romaji(word):
    out, i = "", 0
    word = word.replace("'", "")
    while i < len(word):
        if word[i] == "n" and (i + 1 == len(word) or word[i + 1] not in "aiueoy"):
            out, i = out + "ん", i + 1
            continue
        if i + 1 < len(word) and word[i] == word[i + 1] and word[i] not in "aiueon":
            out, i = out + "っ", i + 1
            continue
        for combo, small in (("ky", "き"), ("sh", "し"), ("ch", "ち"), ("j", "じ"), ("ny", "に"),
                             ("hy", "ひ"), ("my", "み"), ("ry", "り"), ("gy", "ぎ"), ("by", "び")):
            if word.startswith(combo, i) and i + len(combo) < len(word) \
                    and word[i + len(combo)] in "auo" and not word.startswith(("sa", "su", "so"), i + 1):
                if (combo, word[i + len(combo)]) in (("sh", "i"), ("ch", "i"), ("j", "i")):
                    break
                out += small + {"a": "ゃ", "u": "ゅ", "o": "ょ"}[word[i + len(combo)]]
                i += len(combo) + 1
                break
        else:
            for r, k in _ROMAJI_TO_KANA:
                if word.startswith(r, i):
                    out, i = out + k, i + len(r)
                    break
            else:
                raise ValueError("cannot spell " + word)
    return out


def kana(text, romaji):
    """Kana spelling of text; romaji is its hand-authored reading."""
    if not KANJI.search(text):
        return text
    if len(text) == 1:
        return " / ".join(_from_romaji(r.strip()) for r in romaji.split("/"))
    out = text
    for word, spelled in WORDS:
        out = out.replace(word, spelled)
    if KANJI.search(out):
        raise ValueError("no kana for kanji in " + text)
    return out
