"""Standard N5 kanji spellings for the Japanese the course displays.

study_data() passes the exported lessons through spell_lessons(). lessons.json
and the course generator stay in kana and the authored kanji they teach; this
layer only changes what is shown, and only where the course gives the kana
reading of the Japanese:

  VOCABULARY and SENTENCES items[i][0]     reading: kana[i]
  usage[i].jp                              reading: usageKana[i]
  grammarChapter section examples .jp      reading: .kana
  checkSentences[j].answer                 reading: .kana
  reading-* passages: drills[i].answer     reading: answerKana[i]
  GRAMMAR examples[i] example, solution    reading: exampleKana[i]
    and choices

The first five show their kana beside the Japanese, so any N5 kanji may be
used. A grammar example, its solution and its two quiz choices show no kana
line, so a word there gains kanji only when the KANJI lessons have taught them
by then, or when the same lesson's chapter pages, up to that row, show that
very spelling with its kana (駅 after 駅（えき）); counts (ひとつ, ふたり) keep their kana. Quiz choices
are respelled as a pair: a word gets kanji only if it gets the same kanji in
both choices, so the spelling never gives the answer away and the contrast
between them (かって, かいて; くじ, きゅうじ) stays as authored. The solution stays equal to the correct choice.

Everything else keeps its authored spelling: kana and kanji lessons, the two
sound lessons, GRAMMAR items (a grammar page's ink is tied to them), drills
outside the reading passages (the kana the learner writes from memory), the
quizzes of grammar-describe, whose choices contrast kana spelling, common
slips, and English prose with kana in it ("は + な", "のみます becomes
のみません"), which has no reading line.

What the learner traces on word pages, phrase sheets and grammar pages stays
the authored spelling, so a hiragana chapter still practises hiragana and saved
ink keeps its identity: lesson.written[i] for items, .written on chapter
examples, and drill.written for reading questions. Chapter checks trace the
displayed answer with its kana above. Their saved ink is tied to that spelling.

Matching is by words, never substrings. A string is split at spaces and
punctuation; each chunk must parse completely and grammatically into known
words (the lexicon below, its inflections, and every kana word the course
teaches), and it is respelled only if every such parse gives the same spelling.
Unknown words, ambiguous parses and anything whose reading would not match the
authored kana leave the string unchanged, so new curriculum degrades to its
kana.

Checks and coverage: .venv/bin/python tools/check_kanji_spelling.py [--qt]
"""
import copy, re
from collections import Counter

# JLPT N5 kanji (the common 103-character list). Respellings may use only these.
N5_KANJI = set(
    "一二三四五六七八九十百千万円日月火水木金土年時分半午前後今毎週何"
    "人男女子父母友先生学校名国語本書読聞話言見行来出入休食飲買立"
    "上下中外左右東西南北大小高安新古長多少白天気雨電車駅道店社空"
    "山川花魚手足口目耳会間")

# Word classes, for the grammar check in _fits.
NOUN, TIME, COUNT, ADJ, VERB, TE, NAI, NAIDE, COPULA, PLEASE, PARTICLE, OTHER = (
    "noun", "time", "count", "adj", "verb", "te", "nai", "naide", "copula", "please", "particle", "other")

WORDS = {}      # every word a chunk may contain -> its displayed spelling
POS = {}        # word -> word class; missing means OTHER
READINGS = {}   # displayed spelling -> its kana readings
SPELLINGS = {}  # kana word -> spelling with kanji


def _add(word, shown, pos, reading):
    WORDS.setdefault(word, shown)
    POS.setdefault(word, pos)
    READINGS.setdefault(shown, set()).add(reading)
    if shown != word and not re.search(r"[一-鿿]", word):
        SPELLINGS.setdefault(word, shown)


def _word(kana, shown, pos, *authored):
    """A word read `kana`, shown as `shown`, also accepted as authored in `authored` spellings."""
    for w in (kana, shown) + authored:
        _add(w, shown, pos, kana)


# Nouns. Only N5 kanji, with standard okurigana. Words whose usual kanji is beyond
# N5 (いえ 家, あか 赤, すき 好き, いぬ 犬, ぎんこう 銀行) stay kana. Kana にほん is not
# respelled: it is also に + 本. The course writes 日本 itself.
for kana, shown in {
        "うえ": "上", "した": "下", "なか": "中", "まえ": "前", "そと": "外", "みぎ": "右",
        "ひだり": "左", "うしろ": "後ろ",
        "えき": "駅", "みせ": "店", "でんしゃ": "電車", "がっこう": "学校", "だいがく": "大学",
        "あし": "足", "くち": "口", "みみ": "耳", "おて": "お手",
        "ひと": "人", "さかな": "魚", "ほん": "本", "なまえ": "名前", "こども": "子ども",
        "ともだち": "友だち", "がくせい": "学生", "せんせい": "先生", "でぐち": "出口",
        "しんぶん": "新聞", "やすみ": "休み", "やま": "山", "かわ": "川", "みず": "水",
        "じかん": "時間", "なん": "何", "なに": "何"}.items():
    _word(kana, shown, NOUN)
_word("にほんご", "日本語", NOUN, "日本ご")
_word("あのひと", "あの人", OTHER)
# Time words take no particle and may sit before a noun or a verb.
for kana, shown in {"きょう": "今日", "まいにち": "毎日", "いま": "今", "ごぜん": "午前", "ごご": "午後"}.items():
    _word(kana, shown, TIME)
for kana in "あした きのう あさ ひる よる まいあさ まいばん".split():
    _word(kana, kana, TIME)

# Words the course already writes with taught kanji, with their readings.
AUTHORED = {
    "月よう日": "げつようび", "火よう日": "かようび", "水よう日": "すいようび",
    "木よう日": "もくようび", "金よう日": "きんようび", "土よう日": "どようび",
    "日よう日": "にちようび", "日本": "にほん", "山": "やま", "川": "かわ", "水": "みず",
    "木": "き", "上": "うえ", "下": "した", "中": "なか", "人": "ひと",
}
for shown, kana in AUTHORED.items():
    _add(shown, shown, NOUN, kana)

# Numbers and counters, written in kanji by the course. Each counted word carries
# its own reading, so 四時 is よじ and 三百 is さんびゃく, never digit by digit.
_DIGITS = "〇一二三四五六七八九"
_ONE = {1: "いち", 2: "に", 3: "さん", 4: "よん", 5: "ご", 6: "ろく", 7: "なな", 8: "はち", 9: "きゅう"}


def _kanji_number(n):
    out = ""
    for unit, sign in ((1000, "千"), (100, "百"), (10, "十")):
        d, n = divmod(n, unit)
        if d:
            out += ("" if d == 1 else _DIGITS[d]) + sign
    return out + (_DIGITS[n] if n else "")


def _number_readings(n, ones=None):
    """Readings of 1..9999; `ones` gives the readings of a final digit before a counter."""
    th, rest = divmod(n, 1000)
    h, rest = divmod(rest, 100)
    t, o = divmod(rest, 10)
    parts = []
    if th:
        parts.append({1: ["せん"], 3: ["さんぜん"], 8: ["はっせん"]}.get(th, [_ONE[th] + "せん"]))
    if h:
        parts.append({1: ["ひゃく"], 3: ["さんびゃく"], 6: ["ろっぴゃく"], 8: ["はっぴゃく"]}.get(h, [_ONE[h] + "ひゃく"]))
    if t:
        parts.append(["じゅう"] if t == 1 else [_ONE[t] + "じゅう"])
    if o:
        parts.append((ones or {4: ["よん"], 7: ["なな", "しち"], 9: ["きゅう"]}).get(o, [_ONE[o]]))
    out = [""]
    for p in parts:
        out = [a + b for a in out for b in p]
    return out


for n in range(1, 10000):
    for r in _number_readings(n):
        _add(_kanji_number(n), _kanji_number(n), COUNT, r)
for n in range(1, 25):
    hour = {4: ["よ"], 7: ["しち", "なな"], 9: ["く"]}
    for r in _number_readings(n, hour):
        _add(_kanji_number(n) + "時", _kanji_number(n) + "時", COUNT, r + "じ")
for n in range(1, 60):
    t, o = divmod(n, 10)
    minute = {1: ["いっぷん"], 3: ["さんぷん"], 4: ["よんぷん"], 6: ["ろっぷん"], 8: ["はっぷん", "はちふん"],
              2: ["にふん"], 5: ["ごふん"], 7: ["ななふん"], 9: ["きゅうふん"]}
    heads = _number_readings(t * 10) if t else [""]
    tails = minute[o] if o else []
    readings = [h + m for h in heads for m in tails] if o else [h[:-3] + e for h in heads for e in ("じゅっぷん", "じっぷん")]
    for r in readings:
        _add(_kanji_number(n) + "分", _kanji_number(n) + "分", COUNT, r)
for n in range(1, 11):
    people = {1: ["ひとり"], 2: ["ふたり"], 4: ["よにん"], 7: ["しちにん", "ななにん"], 9: ["きゅうにん", "くにん"]}
    for r in people.get(n, [_number_readings(n)[0] + "にん"]):
        _add(_kanji_number(n) + "人", _kanji_number(n) + "人", COUNT, r)
for kana, shown in zip("ひとつ ふたつ みっつ よっつ いつつ むっつ ななつ やっつ ここのつ".split(), _DIGITS[1:]):
    _word(kana, shown + "つ", COUNT)
_word("ひとり", "一人", COUNT)
_word("ふたり", "二人", COUNT)
for shown, kana in {"何時": "なんじ", "何分": "なんぷん", "何人": "なんにん", "半": "はん", "円": "えん",
                    "まい": "まい", "いくつ": "いくつ", "いくら": "いくら"}.items():
    _add(shown, shown, COUNT, kana)

# Describing words: every ending the course teaches, as whole words.
I_ADJECTIVES = {
    "ちいさい": "小さい", "おおきい": "大きい", "たかい": "高い", "やすい": "安い",
    "あたらしい": "新しい", "ふるい": "古い", "おおい": "多い", "すくない": "少ない",
    "ながい": "長い", "しろい": "白い"}
KANA_ADJECTIVES = ("おいしい あかい あおい いたい とおい あつい おもい あまい つめたい さむい ちかい "
                   "ひろい せまい みじかい くろい たのしい むずかしい やさしい おもしろい わるい").split()
ADJ_ENDINGS = ("い", "く", "くない", "くなかった", "かった", "くて")


def _adjective(kana, shown):
    for end in ADJ_ENDINGS:
        _word(kana[:-1] + end, shown[:-1] + end, ADJ)


for kana, shown in I_ADJECTIVES.items():
    _adjective(kana, shown)
for kana in KANA_ADJECTIVES:
    _adjective(kana, kana)
for word in ("いい", "よく", "よくない", "よくなかった", "よかった", "よくて"):
    _word(word, word, ADJ)

# Verbs: dictionary form, kana before ます, before ない, and the te form, kana then kanji.
# Godan endings give the stems: く → き, か, いて.
GODAN = {"う": "いわって", "つ": "ちたって", "る": "りらって", "む": "みまんで", "ぶ": "びばんで",
         "ぬ": "になんで", "く": "きかいて", "ぐ": "ぎがいで", "す": "しさして"}
MASU = ("ます", "ません", "ました", "ませんでした", "ませんか", "ましょう", "ますか", "ましたか", "ましょうか")
VERBS = [
    # kana, kanji or None, group (1: drop る; 5: godan; k: 来る)
    ("たべる", "食べる", "1"), ("みる", "見る", "1"), ("ねる", None, "1"), ("おきる", None, "1"),
    ("いる", None, "1"), ("できる", None, "1"),
    ("のむ", "飲む", "5"), ("よむ", "読む", "5"), ("かく", "書く", "5"), ("きく", "聞く", "5"),
    ("はなす", "話す", "5"), ("かう", "買う", "5"), ("いく", "行く", "5"), ("あう", "会う", "5"),
    ("まつ", None, "5"), ("かえる", None, "5"), ("ある", None, "5"), ("とる", None, "5"),
    ("のる", None, "5"), ("わかる", None, "5"),
    ("くる", "来る", "k"),
]
# Kana forms that are also another word, kept kana: あって is also ある's te form.
NOT_RESPELLED = {"あって"}


def _forms(word, group):
    """(form, class) for every taught form of a verb, written as `word` is."""
    if group == "1":
        stem = word[:-1]
        masu, nai, te = stem, stem + "ない", stem + "て"
    elif group == "k":  # くる, or 来る, whose kanji stays while its reading changes
        masu, nai, te = ("き", "こない", "きて") if word == "くる" else ("来", "来ない", "来て")
    else:
        i, a, *t = GODAN[word[-1]]
        t = "".join(t)
        masu, nai, te = word[:-1] + i, word[:-1] + a + "ない", word[:-1] + t
        if word in ("いく", "行く"):
            te = word[:-1] + "って"
        if word == "ある":
            nai = None
    out = [(word, VERB), (te, TE)] + [(masu + end, VERB) for end in MASU]
    if nai:
        out += [(nai, NAI), (nai + "で", NAIDE)]
    return out


for kana, kanji, group in VERBS:
    kana_forms = _forms(kana, group)
    shown_forms = _forms(kanji, group) if kanji else kana_forms
    for (k, pos), (s, _) in zip(kana_forms, shown_forms):
        _add(k, k if k in NOT_RESPELLED else s, pos, k)
        _add(s, s, pos, k)

# Words that stay in kana: particles, demonstratives, grammar endings, and words
# whose kanji is beyond N5 or not used at this level. They let sentences parse.
PARTICLES = set("はがをにのもとでへかねやなよ") | {"から", "まで"}
COPULAS = ("です ですか でした でしたか じゃ じゃありません ではありません じゃありませんでした "
           "ではありませんでした じゃないです じゃなかったです").split()
KANA = set("""
これ それ あれ どれ この その あの どの ここ そこ あそこ どこ
はい いいえ ええ そう ちょっと いっしょに どうぞ でも
わたし あなた だれ いつ
いえ かお あか あお にがて すき きらい ひま だめ しずか げんき きれい あたま いぬ ねこ なつ あき はる ふゆ
すし いす かさ いけ いか かき かぎ くつ せ たこ あご おなか さいふ めがね
かばん りんご おちゃ おさけ おてあらい きって ざっし えいが しごと つくえ まど へや
ほんや ひるごはん あさごはん ばんごはん やまださん やまだ さとう たなか
さん かぞく あじ かぜ しゅみ しゅくだい とうきょう ぎんこう こうえん てがみ おんがく しゃしん まち
おねがいします とまります のりば
""".split())
for w in PARTICLES:
    _add(w, w, PARTICLE, w)
for w in COPULAS:
    _add(w, w, COPULA, w)
_add("ください", "ください", PLEASE, "ください")
for w in KANA:
    _add(w, w, OTHER, w)

# Readings of kanji that only appear through STRINGS.
EXTRA_READINGS = {"花": "はな", "手": "て"}
for shown, kana in EXTRA_READINGS.items():
    READINGS.setdefault(shown, set()).add(kana)
# Homographs, resolved by hand for whole authored strings.
STRINGS = {
    "きが たかいです。": "木が 高いです。",          # a tree, not 気
    "て": "手",                                      # the vocabulary item: a lone て is never parsed
    "てが いたいです。": "手が いたいです。",
    "あかい はなが すきです。": "あかい 花が すきです。",
    "あのはなが すきです。": "あの花が すきです。",
}

# English prose in grammar chapters: Japanese runs that illustrate meaning, not
# spelling, respelled with their kana after them, as 本（ほん）. Other prose keeps
# its kana: it explains spelling or endings ("Two お in a row make one long o",
# まちます → まって), glosses a word in brackets already ("でんしゃ (train)"), or
# pairs with a drill the learner answers in kana. grammar-describe is about い-word
# spelling, so it stays kana.
PROSE = {
    "grammar-wa-desu": {"これはほんです", "えきは"},
    "grammar-masu": {"たべます", "はい、たべましょう。"},
    "grammar-noun-past": {"きょう"},
    "grammar-time": {"いま", "まいにち", "きょう"},
}
PROSE_RUN = re.compile(r"[ぁ-ゖァ-ヺー一-鿿][ぁ-ゖァ-ヺー一-鿿、。]*")

KATAKANA = re.compile(r"[ァ-ヺー]+")
SPLIT = re.compile(r"([\s　、。！？!?・]+)")
KANJI = re.compile(r"[一-鿿]")
KANA_CHAR = re.compile(r"[ぁ-ゖァ-ヺー]")

# Lessons whose Japanese is the sound or spelling being taught.
UNTOUCHED_KINDS = ("HIRAGANA", "KATAKANA", "KANJI")
SOUND_LESSONS = {"grammar-voicing", "grammar-small-kana"}
# Quizzes whose choices contrast kana spelling (ちいさい, ちいさ; おおきい with its long o).
KANA_QUIZZES = {"grammar-describe"}


def _parses(chunk, words, limit=64):
    """Every complete split of chunk into words (katakana runs are one word each), grammar unchecked."""
    found = []

    def walk(i, acc):
        if len(found) >= limit:
            return
        if i == len(chunk):
            found.append(list(acc))
            return
        m = KATAKANA.match(chunk, i)
        if m:
            walk(m.end(), acc + [m.group()])
            return
        for j in range(len(chunk), i, -1):
            w = chunk[i:j]
            if w in words:
                walk(j, acc + [w])
    walk(0, [])
    return found


# Parses must be grammatical, so a word the lexicon does not know cannot hide
# inside known ones: かわいい is not 川 + いい, くつをはきます is not を + は + 来ます,
# できます is not で + 来ます, かいて is not か + いて.
PARTICLE_PAIRS = {"には", "にも", "では", "でも", "とは", "とも", "へは", "へも", "からは", "までは",
                  "からも", "までも", "での", "との", "への", "からの", "までの"}
NO_VERB_AFTER = set("のかなやねよ")
END_ONLY = {"か", "ね", "よ"}


def _fits(a, b):
    """Whether word b may follow word a."""
    pa, pb = POS.get(a, OTHER), POS.get(b, OTHER)
    if a in END_ONLY:  # か, ね, よ close a sentence
        return False
    if pa == PARTICLE and pb == PARTICLE:
        return a + b in PARTICLE_PAIRS
    if pb in (VERB, TE, NAI, NAIDE) and not KANJI.search(b):
        if a in NO_VERB_AFTER or (a == "で" and b[0] in "きこ"):
            return False
    if pa == NOUN:
        return pb in (PARTICLE, COPULA)
    if pa == ADJ:
        return pb != PARTICLE or b in END_ONLY
    if pa in (VERB, PLEASE):
        return b in END_ONLY
    if pa == TE:
        return pb == PLEASE or b == "も" or (pb == VERB and b.startswith("い") and b[1:2] == "ま")
    if pa == NAI:
        return pb == COPULA
    if pa == NAIDE:
        return pb == PLEASE
    if pa == COPULA:
        return pb == COPULA or b in END_ONLY
    return True


def _grammatical_parses(chunk, words, limit=64):
    """Every grammatical split of chunk, or None when there are too many to be sure of."""
    found = []

    def walk(i, acc):
        if len(found) > limit:
            return
        if i == len(chunk):
            # A time word may sit before a noun only when a particle follows it: いま + した is います.
            if not (len(acc) > 1 and POS.get(acc[-2]) == TIME and POS.get(acc[-1]) == NOUN):
                found.append(list(acc))
            return
        m = KATAKANA.match(chunk, i)
        cands = [m.group()] if m else [chunk[i:j] for j in range(len(chunk), i, -1) if chunk[i:j] in words]
        for w in cands:
            if acc and not _fits(acc[-1], w):
                continue
            if not acc and POS.get(w) == PARTICLE:
                continue
            walk(i + len(w), acc + [w])
    walk(0, [])
    return None if len(found) > limit else found


def respell_chunk(chunk, words=None):
    """Respelled chunk, or the chunk itself when a word is unknown or the parses disagree."""
    words = words or WORDS
    parses = _grammatical_parses(chunk, words)
    outputs = {"".join(words.get(w, w) for w in p) for p in parses or ()}
    return outputs.pop() if len(outputs) == 1 else chunk


def respell(text, words=None):
    """Text with N5 kanji spellings, keeping spaces and punctuation exactly."""
    if text in STRINGS:
        return STRINGS[text]
    return "".join(p if not p or SPLIT.fullmatch(p) else respell_chunk(p, words) for p in SPLIT.split(text))


# Every spelling with a reading. The lexicon is complete by now.
_KNOWN = set(WORDS) | set(READINGS)
_LONGEST = max(map(len, _KNOWN))


def _readings(chunk):
    """Every kana reading of a chunk, over any split into known spellings."""
    at = [set() for _ in range(len(chunk) + 1)]
    at[0].add("")
    for i in range(len(chunk)):
        if not at[i]:
            continue
        # A kana reads as itself; kanji only inside a known word.
        steps = [chunk[i:j] for j in range(i + 1, min(len(chunk), i + _LONGEST) + 1)
                 if chunk[i:j] in _KNOWN or (j == i + 1 and KANA_CHAR.match(chunk[i]))]
        for w in steps:
            sounds = READINGS.get(w) or {w}
            at[i + len(w)] |= {s + r for s in at[i] for r in sounds}
    return at[-1]


def checked(text, kana, words=None, allowed=N5_KANJI):
    """respell(text) if it reads exactly as the authored kana, else text unchanged.
    New kanji must be in `allowed`; kanji already in the text are always kept."""
    new = respell(text, words)
    if new == text:
        return text
    if any(KANJI.match(c) and c not in allowed and c not in text for c in new):
        return text
    if not reads_as(new, kana) or _skeleton(new) != _skeleton(text):
        return text
    return new


def reads_as(text, kana):
    """Whether text, piece by piece, can be read as the kana."""
    pieces, sounds = SPLIT.split(text), SPLIT.split(kana)
    if len(pieces) != len(sounds):
        return False
    for piece, sound in zip(pieces, sounds):
        if SPLIT.fullmatch(piece or " "):
            if piece != sound:
                return False
        elif sound not in _readings(piece):
            return False
    return True


def _skeleton(text):
    """Spaces and punctuation in order: what romaji pairing depends on."""
    return [p for p in SPLIT.split(text) if p and SPLIT.fullmatch(p)]


def _added_kanji(new, old):
    return Counter(c for c in new if KANJI.match(c)) - Counter(c for c in old if KANJI.match(c))


def spell_choices(choices, kanas, correct, words=None, allowed=N5_KANJI):
    """Both quiz choices respelled alike, or the authored pair.

    Each choice is respelled on its own; if the choices then gained different kanji
    (かって, かいて → 買って, 書いて) or one could not be read, only the words both
    share at the start and the end are respelled, and what differs stays as authored."""
    new = [checked(c, k, words, allowed) for c, k in zip(choices, kanas)]
    gained = [_added_kanji(n, c) for n, c in zip(new, choices)]
    if all(g == gained[0] for g in gained):
        return new
    right, sounds = choices[correct], kanas[correct]
    whole = new[correct]
    if whole == right:
        return list(choices)
    head = len(_common(choices))
    tail = len(_common([c[::-1] for c in choices]))
    tail = min(tail, min(map(len, choices)) - head)
    front = back = None
    for cut in range(head, 0, -1):
        text = respell(right[:cut], words)
        if whole.startswith(text) and _shared_reading(text, kanas, str.startswith):
            front = right[:cut], text
            break
    for cut in range(tail, 0, -1):
        text = respell(right[-cut:], words)
        if whole.endswith(text) and _shared_reading(text, kanas, str.endswith):
            back = right[-cut:], text
            break
    out = []
    for c in choices:
        if front:
            c = front[1] + c[len(front[0]):]
        if back:
            c = c[:len(c) - len(back[0])] + back[1]
        out.append(c)
    if any(KANJI.match(ch) and ch not in allowed and ch not in old for n, old in zip(out, choices) for ch in n):
        return list(choices)
    return out


def _common(texts):
    n = 0
    while all(len(t) > n for t in texts) and len({t[n] for t in texts}) == 1:
        n += 1
    return texts[0][:n]


def _shared_reading(text, kanas, match):
    """Whether some reading of text starts (or ends) every choice's kana."""
    pieces = [p for p in SPLIT.split(text) if p]
    sounds = {""}
    for p in pieces:
        sounds = {s + r for s in sounds for r in ({p} if SPLIT.fullmatch(p) else _readings(p))}
    return any(all(match(k, s) for k in kanas) for s in sounds)


def annotate(run):
    """Run respelled word by word, each respelled word followed by its kana: 本（ほん）."""
    out = []
    for piece in SPLIT.split(run):
        parses = _grammatical_parses(piece, WORDS) if piece and not SPLIT.fullmatch(piece) else None
        words = parses[0] if parses else [piece]
        out.append("".join(SPELLINGS[w] + "（" + w + "）" if w in SPELLINGS else w for w in words))
    new = "".join(out)
    return new if "".join(SPLIT.split(respell(run))) == re.sub(r"（[^）]*）", "", new) else run


def spell_prose(text, runs):
    return PROSE_RUN.sub(lambda m: annotate(m.group()) if m.group() in runs else m.group(), text)


def _spell_chapter_prose(chapter, runs):
    def fix(t):
        return spell_prose(t, runs) if isinstance(t, str) else t
    for key in ("intro", "summary"):
        if isinstance(chapter.get(key), list):
            chapter[key] = [fix(t) for t in chapter[key]]
    for t in chapter.get("terms") or []:
        if isinstance(t, dict) and "meaning" in t:
            t["meaning"] = fix(t["meaning"])
    for s in chapter.get("sections") or []:
        if not isinstance(s, dict):
            continue
        for key in ("heading", "pattern", "analogy"):
            if key in s:
                s[key] = fix(s[key])
        if isinstance(s.get("body"), list):
            s["body"] = [fix(t) for t in s["body"]]
        for e in s.get("examples") or []:
            if isinstance(e, dict) and "note" in e:
                e["note"] = fix(e["note"])
    for m in chapter.get("mistakes") or []:
        if isinstance(m, dict) and "why" in m:
            m["why"] = fix(m["why"])


def course_words(lessons):
    """WORDS plus every kana word the course teaches, so a taught word the lexicon
    lacks (かわいい) is one word and can never be read as smaller ones (かわ + いい).
    GRAMMAR items are patterns and fragments (て, して, にあります), not words, so they are left out."""
    words = dict(WORDS)
    for l in lessons:
        if l.get("kind") == "VOCABULARY":
            for item in l.get("items") or []:
                w = item[0] if isinstance(item, list) and item and isinstance(item[0], str) else ""
                if re.fullmatch(r"[ぁ-ゖ]+", w):
                    words.setdefault(w, w)
    return words


def taught_kanji(lessons):
    """For each lesson, the kanji the KANJI lessons have taught up to and including it."""
    seen, out = set(), []
    for l in lessons:
        if l.get("kind") == "KANJI":
            seen |= {c for item in l.get("items") or [] if isinstance(item, list) and item
                     for c in str(item[0]) if KANJI.match(c)}
        out.append(frozenset(seen))
    return out


def spell_lessons(lessons):
    """A copy of lessons with respelled display text; ids, order and readings untouched."""
    out = copy.deepcopy(lessons)
    words = course_words(out)
    for l, taught in zip(out, taught_kanji(out)):
        if l.get("kind") in UNTOUCHED_KINDS or l.get("id") in SOUND_LESSONS:
            continue
        kana = l.get("kana") or []
        if l.get("kind") in ("VOCABULARY", "SENTENCES") and len(kana) == len(l.get("items", ())):
            written = []
            for item, k in zip(l["items"], kana):
                written.append(item[0])
                if isinstance(item[0], str) and isinstance(k, str):
                    item[0] = checked(item[0], k, words)
            if written != [i[0] for i in l["items"]]:
                l["written"] = written
        usage, usage_kana = l.get("usage") or [], l.get("usageKana") or []
        for u, k in zip(usage, usage_kana):
            if isinstance(u, dict) and isinstance(u.get("jp"), str) and isinstance(k, str):
                u["jp"] = checked(u["jp"], k, words)
        for c in l.get("checkSentences") or []:
            if isinstance(c, dict) and isinstance(c.get("answer"), str) and isinstance(c.get("kana"), str):
                c["answer"] = checked(c["answer"], c["kana"], words)
        if str(l.get("id", "")).startswith("reading-") and l.get("kind") == "SENTENCES":
            for d, k in zip(l.get("drills") or [], l.get("answerKana") or []):
                if isinstance(d, dict) and isinstance(d.get("answer"), str) and isinstance(k, str):
                    display = checked(d["answer"], k, words)
                    if display != d["answer"]:
                        d.setdefault("written", d["answer"])
                        d["answer"] = display
        chapter = l.get("grammarChapter")
        sections = [x for x in (chapter.get("sections") or []) if isinstance(x, dict)] if isinstance(chapter, dict) else []
        shown = [set() for _ in l.get("items") or ()]  # spellings with kana on the chapter pages up to each row
        for row, s in zip(_section_rows(sections, len(shown)), sections):
            for e in s.get("examples") or []:
                if isinstance(e, dict) and isinstance(e.get("jp"), str) and isinstance(e.get("kana"), str):
                    new = checked(e["jp"], e["kana"], words)
                    if new != e["jp"]:
                        e["written"], e["jp"] = e.get("written", e["jp"]), new
                    for later in shown[max(0, row):]:
                        later |= _kanji_words(e["jp"])
        if l.get("id") not in KANA_QUIZZES:
            for e, k, seen in zip(l.get("examples") or [], l.get("exampleKana") or [], shown):
                if isinstance(e, dict) and isinstance(k, dict):
                    _spell_quiz(e, k, _quiz_words(words, taught, seen), taught | {c for w in seen for c in w})
        if isinstance(chapter, dict) and l.get("id") in PROSE:
            _spell_chapter_prose(chapter, PROSE[l["id"]])
    return out


def _section_rows(sections, n):
    """The item each chapter section belongs to, as Study.qml's bookSections assigns them."""
    if any(isinstance(x.get("item"), int) and not isinstance(x.get("item"), bool) for x in sections):
        return [x.get("item") if isinstance(x.get("item"), int) else -1 for x in sections]
    return [min(n - 1, i * n // len(sections)) for i in range(len(sections))]


def _kanji_words(text):
    """The words with kanji in a displayed string, as its parse splits it."""
    out = set()
    for chunk in SPLIT.split(text):
        parses = _grammatical_parses(chunk, WORDS) if chunk and not SPLIT.fullmatch(chunk) else None
        if parses:
            out |= set.intersection(*({w for w in p if KANJI.search(w)} for p in parses))
    return out


def _quiz_words(words, taught, shown):
    """The lexicon for text with no kana line: a word takes kanji only when its kanji are taught,
    or when the same lesson shows that very spelling with its kana. Counts keep their kana:
    二つ would read に to a learner still meeting ふたつ."""
    out = dict(words)
    for w, s in words.items():
        if w != s:
            new = {c for c in s if KANJI.match(c)} - {c for c in w if KANJI.match(c)}
            if POS.get(w) == COUNT or not (new <= taught or s in shown):
                out[w] = w
    return out


def _spell_quiz(e, k, words, allowed):
    """A GRAMMAR example, its solution and its two choices."""
    allowed = allowed & N5_KANJI
    if isinstance(e.get("example"), str) and isinstance(k.get("example"), str):
        e["example"] = checked(e["example"], k["example"], words, allowed)
    choices, kanas, right = e.get("choices"), k.get("choices"), e.get("correct")
    if (isinstance(choices, list) and isinstance(kanas, list) and len(choices) == len(kanas) == 2
            and all(isinstance(x, str) for x in choices + kanas) and right in (0, 1)):
        was = choices[right]
        e["choices"] = spell_choices(choices, kanas, right, words, allowed)
        if e.get("solution") == was:
            e["solution"] = e["choices"][right]
    elif isinstance(e.get("solution"), str) and isinstance(k.get("solution"), str):
        e["solution"] = checked(e["solution"], k["solution"], words, allowed)
