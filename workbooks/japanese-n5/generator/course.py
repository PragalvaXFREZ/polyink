"""Source for lessons.json: an original N5 starter course.

Run: python3 workbooks/japanese-n5/generator/course.py           validates, then writes lessons.json
     python3 workbooks/japanese-n5/generator/course.py KVG_DIR   also rewrites kana.js from a local
                                                                 KanjiVG kanji/ folder (no network)

Each lesson has exactly five items [Japanese, short English cue, help note], a
`goal` and its chapter's `chapterGoal`. Only HIRAGANA and KATAKANA lessons carry
stroke diagrams and a romaji array. Every other lesson carries five `drills`,
parallel to its items: {prompt, answer, hint}, where answer is the exact
Japanese to write. Each chapter ends with a SENTENCES lesson marked
`checkpoint: true` that uses only symbols and words taught before it.

Saved ink is keyed by lesson id, item index and the printed item[0]. Never
change an existing id, the order of its items or their Japanese text.

Reading aids, added for the live reader and never replacing a field above:
- kana: every lesson, parallel to items; items[i][0] spelled in kana. A lone kanji
  lists its readings like `readings` does ("にち / ひ").
- answerKana: lessons with drills, parallel to drills; each answer in kana.
- model: lessons with `answer`: {jp, kana, romaji, english}, the same sentence split out.
- usageKana: lessons with `usage`, parallel to it; each usage jp in kana.
- exampleKana: GRAMMAR lessons, parallel to examples: {example, solution, choices} in kana.
- grammarChapter: every GRAMMAR lesson; a short book chapter (generator/chapters.py).
- checkSentences: every checkpoint; five more sentences to write (generator/chapters.py).
All kana spellings come from generator/kana_readings.py and are checked against the romaji.

Chapters 01-07 are written below with their side tables in readings.py, usage.py,
grammar_examples.py and chapters.py. Chapters 08 onward live in generator/n5/, one file per
chapter, each lesson bundling its readings, usage, examples, grammar chapter and checks;
they pass the same validation. Grammar study numbers follow GRAMMAR_TOPICS order: core
chapters in course order, then reading help. The run also writes n5_plan.json,
the Library's short study sequence (n5.PLAN expanded to lesson ids).
"""
import json, re, unicodedata
from pathlib import Path

if __package__:
    from .readings import READINGS, ANSWER_READINGS
    from .grammar_examples import EXAMPLES
    from .usage import USAGE
    from .chapters import CHAPTERS, CHECK_SENTENCES, MODEL_ROMAJI
    from .kana_readings import same_reading
    from . import kana_readings, n5
else:
    from readings import READINGS, ANSWER_READINGS
    from grammar_examples import EXAMPLES
    from usage import USAGE
    from chapters import CHAPTERS, CHECK_SENTENCES, MODEL_ROMAJI
    from kana_readings import same_reading
    import kana_readings, n5


def spell(text, romaji):
    """kana_readings.kana, also knowing the kanji words of the N5 chapters in generator/n5/."""
    if len(text) > 1 and kana_readings.KANJI.search(text):
        words = sorted(list(kana_readings.WORDS) + list(n5.KANA.items()), key=lambda p: -len(p[0]))
        for word, spelled in words:
            text = text.replace(word, spelled)
    return kana_readings.kana(text, romaji)

root = Path(__file__).resolve().parent.parent
# The suggested study order is independent of the chapter sequence and saved item keys.
GRAMMAR_TOPICS = {
    "grammar-wa-desu": dict(order=0, title="1   Name things", sample="これ は … です",
                            detail="Name something or ask what it is."),
    "grammar-describe": dict(order=1, title="2   Describe things", sample="… が … です",
                             detail="Describe size, price or taste."),
    "grammar-particles": dict(order=2, title="3   Connect words", sample="の  も  か  に  を",
                              detail="Ask a question or say when things happen."),
    "grammar-masu": dict(order=3, title="4   Talk about actions", sample="ます → ました",
                         detail="Talk about the past or invite someone along."),
    "grammar-voicing": dict(order=4, title="Reading help", sample="か → が   さ → ざ",
                            detail="See how two strokes change a sound."),
    "grammar-small-kana": dict(order=5, title="Reading help", sample="きゃ  しゅ  ちょ  っ",
                               detail="Blend sounds or pause for one beat."),
}

TASKS = {
    "HIRAGANA": "Trace twice, write each alone, then hide the models and recall.",
    "KATAKANA": "Trace, write, then hide the models. Compare each with its hiragana.",
    "KANJI": "Follow the stroke count, then write each kanji from its reading.",
    "VOCABULARY": "Read the word, then see how someone would use it.",
    "GRAMMAR": "Compare the two answers. Which one fits the situation?",
    "SENTENCES": "Read the meaning, then see how the words fit together.",
}
CHECKPOINT_TASK = "Read each situation, write the reply from memory, then check it."

CH1 = "01  First sounds"
CH2 = "02  More hiragana"
CH3 = "03  Hiragana complete"
CH4 = "04  Katakana"
CH5 = "05  More katakana"
CH6 = "06  First kanji"
CH7 = "07  Simple sentences"
CHAPTER_GOALS = {
    CH1: "Read and write the first 15 hiragana and use them in tiny real replies.",
    CH2: "Finish the core hiragana rows and say what is small, big, tasty or sore.",
    CH3: "Complete hiragana, blend small kana and introduce things with は and です.",
    CH4: "Read katakana for borrowed words and fit them into hiragana sentences.",
    CH5: "Finish katakana and handle hotels, cafes and shops in mixed scripts.",
    CH6: "Write numbers, days and nature kanji, and link words with の, も, に, を.",
    CH7: "Use size and place kanji and polite verbs to talk about your week.",
}


def kana(id, title, goal, rows):
    """rows: (character, romaji, note)."""
    return {"id": id, "title": title, "goal": goal, "items": [[c, r, n] for c, r, n in rows],
            "romaji": [r for _, r, _ in rows]}


def other(id, title, kind, goal, rows, drills, answer=None, checkpoint=False):
    """rows: (Japanese, English cue, note). drills: (prompt, exact Japanese answer, hint), one per row."""
    lesson = {"id": id, "title": title, "kind": kind, "goal": goal,
              "task": CHECKPOINT_TASK if checkpoint else TASKS[kind],
              "items": [list(r) for r in rows],
              "drills": [{"prompt": p, "answer": a, "hint": h} for p, a, h in drills]}
    if answer:
        lesson["answer"] = answer
    if checkpoint:
        lesson["checkpoint"] = True
    return lesson


course = [
    # 01  First sounds: vowels, K and S rows, then words and replies built only from them.
    (CH1, "HIRAGANA", kana("hira-a", "First sounds", "Write the five vowels every other kana builds on.", [
        ("あ", "a", "Start with a short horizontal stroke. Compare the loop with the model."),
        ("い", "i", "Notice the gap between the two strokes. The left one is longer."),
        ("う", "u", "Leave a little space between the top mark and the curve."),
        ("え", "e", "Keep the short top mark separate from the lower stroke."),
        ("お", "o", "Look for the small mark on the upper right. Compare it with あ."),
    ])),
    (CH1, "HIRAGANA", kana("hira-ka", "The K row", "Add k to each vowel: か, き, く, け, こ.", [
        ("か", "ka", "Three strokes. The hooked stroke first, then the slant, then the small tick."),
        ("き", "ki", "Four strokes. Two bars, a long slant, then a separate bottom curve."),
        ("く", "ku", "One stroke, like a beak opening to the right."),
        ("け", "ke", "Three strokes. Left line, short bar, then the long right stroke."),
        ("こ", "ko", "Two strokes. A short top with a small hook, a longer bottom."),
    ])),
    (CH1, "VOCABULARY", other("vocab-first-words", "First words", "VOCABULARY",
        "Spell five words with only vowels and the K row.", [
        ("いえ", "house", "い + え. A house or home. Do not confuse it with うえ."),
        ("うえ", "above", "う + え. Above, or on top of something."),
        ("あか", "red", "The color red. Add い to describe a thing: あかい."),
        ("かお", "face", "か + お. Your face."),
        ("えき", "station", "A train station: え + き."),
    ], [
        ("Write 'house' in hiragana: two vowels.", "いえ",
         "い then え. If you wrote うえ, that means 'above'."),
        ("Write 'above'. It differs from 'house' by one kana.", "うえ",
         "Start with う, not い. い + え is house."),
        ("Turn the color into a describing word: あか + one kana.", "あかい",
         "Add い. あかい describes something red."),
        ("Write 'face': a K-row kana, then a vowel.", "かお",
         "か + お. お has the extra mark at the upper right; あ does not."),
        ("Write 'station': a vowel, then a K-row kana.", "えき",
         "え + き. き has two bars; check you did not write け."),
    ])),
    (CH1, "HIRAGANA", kana("hira-sa", "The S row", "Write the S row; し is shi, not si.", [
        ("さ", "sa", "Three strokes. Like き with one bar fewer."),
        ("し", "shi", "One stroke. Straight down, then curve up to the right."),
        ("す", "su", "Two strokes. The bar first, then a line with a small loop."),
        ("せ", "se", "Three strokes. A long bar, a short right line, then the left line."),
        ("そ", "so", "One stroke. Zigzag at the top, then a wide curve below."),
    ])),
    (CH1, "VOCABULARY", other("vocab-s-words", "Words with S", "VOCABULARY",
        "Build five S-row words and tell near pairs apart.", [
        ("すし", "sushi", "Rice with fish or vegetables. Both kana come from the S row."),
        ("あさ", "morning", "あさ is morning. Compare あし, leg: one kana differs."),
        ("いす", "chair", "A chair. Two kana: い + す."),
        ("かさ", "umbrella", "Take a かさ when it rains. A red one is あかい かさ."),
        ("あし", "leg, foot", "あし covers both the leg and the foot."),
    ], [
        ("Write 'sushi'. Both kana come from the S row.", "すし",
         "す has a small loop on its line; し is a single hook."),
        ("Change one kana in あし (leg) to make 'morning'.", "あさ",
         "Only the second kana changes: し becomes さ."),
        ("Write 'chair': a vowel, then an S-row kana.", "いす",
         "い + す. Keep the loop of す small and low."),
        ("It's raining. Write what you take: 'umbrella'.", "かさ",
         "か + さ. さ has one bar; き has two."),
        ("Change one kana in あさ (morning) to make 'leg'.", "あし",
         "さ becomes し. あし covers leg and foot."),
    ])),
    (CH1, "SENTENCES", other("phrases-first", "First phrases", "SENTENCES",
        "Say yes, no, tasty, I like it and over there.", [
        ("ええ、そう。", "Yeah, right.", "、 is a comma and 。 a full stop. ええ is a soft yes; そう means so."),
        ("いいえ。", "No.", "A polite no: い, い, え. One い fewer gives いえ, house."),
        ("おいしい。", "Tasty!", "Say it while eating. Like あかい, it ends in い."),
        ("すき。", "I like it.", "すき means liked. Alone it answers 'Do you like it?'"),
        ("あそこ。", "Over there.", "Away from both of you. Point as you say it. ここ is here."),
    ], [
        ("Agree with just one word: 'Right.'", "そう。",
         "そう alone agrees. ええ、そう。 adds a soft yes first."),
        ("Asked if the station is your house, say 'No, the station.'", "いいえ、えき。",
         "いいえ has two い; いえ alone means house. Then a comma and えき."),
        ("Use it as a describing word: 'Tasty sushi.'", "おいしい すし。",
         "おいしい goes before the thing, like あかい かさ."),
        ("Say casually that you like the red umbrella.", "あかい かさ、すき。",
         "The thing first, a comma, then すき."),
        ("Point to a spot right by you: 'Here.'", "ここ。",
         "ここ is by you; あそこ is over there."),
    ], answer="ええ、おいしい。   Yes, it's tasty.")),
    (CH1, "SENTENCES", other("checkpoint-01", "Checkpoint: Small replies", "SENTENCES",
        "Read and write five real replies with chapter 1 words.", [
        ("えき、あそこ。", "Station? Over there.", "A stranger asks for えき. Point and reply. The comma marks a pause."),
        ("すし、おいしい。", "Sushi: tasty!", "At a sushi counter. Write the food, a comma, then your comment."),
        ("あかい かさ。", "The red umbrella.", "At lost property, describe yours. あかい goes before the thing."),
        ("ええ、すき。", "Yes, I like it.", "A friend asks if you like their gift. ええ agrees; すき says why."),
        ("いいえ、ここ。", "No, it's here.", "Someone points far off for your chair. Correct them: right here."),
    ], [
        ("Say in Japanese: “The chair is over there.”", "いす、あそこ。",
         "Swap えき for いす. Keep the comma and あそこ."),
        ("Say in Japanese: “I like sushi.”", "すし、すき。",
         "Keep すし and the comma; おいしい becomes すき."),
        ("Say in Japanese: “A red chair.”", "あかい いす。",
         "あかい stays first. Only the thing changes."),
        ("Say in Japanese: “Yes, it’s delicious.”", "ええ、おいしい。",
         "ええ and the comma stay; すき becomes おいしい."),
        ("Say in Japanese: “No, over there.”", "いいえ、あそこ。",
         "いいえ stays; ここ becomes あそこ."),
    ], checkpoint=True)),

    # 02  More hiragana: T, N, H, M rows, voicing marks, and describing with が and です.
    (CH2, "HIRAGANA", kana("hira-ta", "The T row", "Write the T row; ち is chi and つ is tsu.", [
        ("た", "ta", "Four strokes. A cross on the left, then こ on the right."),
        ("ち", "chi", "Two strokes. A bar, then a line that bends into a round belly."),
        ("つ", "tsu", "One stroke. A wide arch that curls down at the right."),
        ("て", "te", "One stroke. A bar that turns down into a curve."),
        ("と", "to", "Two strokes. A short slant, then a curve below it."),
    ])),
    (CH2, "GRAMMAR", other("grammar-voicing", "How ka changes to ga", "GRAMMAR",
        "Look at the top right. Read か as ka and が as ga.", [
        ("か → が", "ka → ga", "Look at が. The two short strokes at the top right change ka to ga. Try こ (ko) and ご (go)."),
        ("さ → ざ", "sa → za", "Read さ as sa. Add the two strokes and read ざ as za. For し (shi), you get じ (ji)."),
        ("た → だ", "ta → da", "Read た as ta and だ as da. The same two strokes change と (to) to ど (do)."),
        ("かぎ", "key", "き + marks = ぎ. The H row takes marks for b, a small circle for p."),
        ("どこ", "where?", "ど is と with marks. どこですか asks where something is."),
    ], [
        ("Start with け (ke). Add the two short strokes to write ge.", "げ",
         "Two short ticks at the upper right. A small circle is a different sound."),
        ("Start with し (shi). Add two short strokes at the top right to write ji.", "じ",
         "し + two marks. Romaji says ji, not zi."),
        ("Change 'to' to 'do' in とこ. Write the word for 'where' (doko).", "どこ",
         "Only と takes the marks. こ stays plain."),
        ("Write 'key' (kagi). In かき, change ki to gi.", "かぎ",
         "か stays plain; き becomes ぎ."),
        ("Ask where the station is: えき, where is it?", "えき、どこですか。",
         "どこ, then です, then か. か turns it into a question."),
    ])),
    (CH2, "GRAMMAR", other("grammar-describe", "Describing things", "GRAMMAR",
        "Say what something is like with が and です.", [
        ("が", "what you are describing", "Put が after the thing you describe. In くつが ちいさいです, the shoes are small."),
        ("です", "is (polite)", "Ends a polite sentence. The u is nearly silent: des."),
        ("ちいさい", "small", "Describing words often end in い. ちいさいです is the polite form."),
        ("おおきい", "big", "Two お in a row make a long o. The opposite of ちいさい."),
        ("たかい", "tall, expensive", "Context decides: a tall tree or an expensive bag."),
    ], [
        ("Start describing an umbrella. Write かさ and the short word that follows it.", "かさが",
         "が comes straight after the thing it marks."),
        ("Make it polite: おいしい + __", "おいしいです",
         "Add です after the describing word. おいしい does not change."),
        ("Say politely that the house is small.", "いえが ちいさいです。",
         "いえ, が, ちいさい, です. ち is the T-row chi."),
        ("Say politely that the shoes are big.", "くつが おおきいです。",
         "くつ + が, then おおきい with two お."),
        ("The umbrella costs a lot. Say it politely.", "かさが たかいです。",
         "たかい means expensive here. End with です."),
    ])),
    (CH2, "SENTENCES", other("sentences-first", "First sentences", "SENTENCES",
        "Describe shoes, chairs and food in full sentences.", [
        ("くつが ちいさいです。", "The shoes are small.", "くつ is shoes. が marks them. The space only helps you read."),
        ("いすが おおきいです。", "The chair is big.", "Swap the word before が to talk about something else."),
        ("かさが たかいです。", "The umbrella is expensive.", "たかい also means tall. Here it is the price."),
        ("すしが おいしいです。", "The sushi is tasty.", "おいしい with です is the polite way to praise food."),
        ("あしが いたいです。", "My leg hurts.", "いたい means painful. Put the sore body part before が."),
    ], [
        ("Say in Japanese: “My face is small.”", "かおが ちいさいです。",
         "かお replaces くつ. が and ちいさいです stay."),
        ("Say in Japanese: “The chair is small.”", "いすが ちいさいです。",
         "おおきい and ちいさい are opposites. Keep が and です."),
        ("Say in Japanese: “Sushi is expensive.”", "すしが たかいです。",
         "すし replaces かさ. たかい still means pricey."),
        ("Make すしが おいしいです。 casual by dropping です.", "すしが おいしい。",
         "Without です it is casual, for friends. Keep が."),
        ("Say in Japanese: “My face hurts.”", "かおが いたいです。",
         "Any body part can go before が いたいです."),
    ], answer="えきが おおきいです。   The station is big.")),
    (CH2, "HIRAGANA", kana("hira-na", "The N row", "Write the N row and keep ね and ぬ distinct.", [
        ("な", "na", "Four strokes. A cross, a dot, then a line with a loop."),
        ("に", "ni", "Three strokes. A left line, then こ on the right."),
        ("ぬ", "nu", "Two strokes. A short slant, then a crossing loop that ends in a curl."),
        ("ね", "ne", "Two strokes. A vertical, then a zigzag ending in a loop."),
        ("の", "no", "One stroke. Start in the middle and circle to the left."),
    ])),
    (CH2, "VOCABULARY", other("vocab-animals-body", "Animals and the body", "VOCABULARY",
        "Name pets, summer and body parts with the new rows.", [
        ("いぬ", "dog", "い + ぬ. A dog."),
        ("ねこ", "cat", "ね + こ. A cat."),
        ("なつ", "summer", "The season of summer: な + つ."),
        ("くち", "mouth", "く + ち. Your mouth."),
        ("て", "hand", "One kana, one word: a hand."),
    ], [
        ("Write 'dog'. The second kana is from the N row.", "いぬ",
         "い + ぬ. ぬ ends in a small curl at the bottom right."),
        ("Say politely that you like cats.", "ねこが すきです。",
         "すき takes が: the thing you like comes first."),
        ("Say politely, 'I like summer.'", "なつが すきです。",
         "な + つ, then が すきです. つ is one wide stroke."),
        ("The mouth is big. Write it politely.", "くちが おおきいです。",
         "く + ち. ち has a round belly, unlike さ."),
        ("Your hand hurts. Say it politely.", "てが いたいです。",
         "One kana for hand, then が いたいです."),
    ])),
    (CH2, "HIRAGANA", kana("hira-ha", "The H row", "Write the H row; は and ほ differ by one bar.", [
        ("は", "ha", "Three strokes. A left line, a bar, then a line with a loop."),
        ("ひ", "hi", "One stroke. A small hook in, then a wide bowl rising right."),
        ("ふ", "fu", "Four strokes. A top mark, a curve, then two side dots."),
        ("へ", "he", "One stroke. A short rise, then a long fall to the right."),
        ("ほ", "ho", "Four strokes. Like は with one more bar on top."),
    ])),
    (CH2, "HIRAGANA", kana("hira-ma", "The M row", "Write the M row and compare ま with ほ and も.", [
        ("ま", "ma", "Three strokes. Two bars, then a line ending in a loop."),
        ("み", "mi", "Two strokes. A loop like a ribbon, then a short slant."),
        ("む", "mu", "Three strokes. A bar, a loop line, then a dot on the right."),
        ("め", "me", "Two strokes. A short slant, then a crossing loop. ぬ adds a curl."),
        ("も", "mo", "Three strokes. A hook-shaped line first, then two bars."),
    ])),
    (CH2, "VOCABULARY", other("vocab-people-nature", "People and nature", "VOCABULARY",
        "Name people, fish and the head with the H and M rows.", [
        ("はな", "flower", "Also means nose. Context tells them apart."),
        ("ひと", "person", "ひと is a person. あのひと means that person."),
        ("さかな", "fish", "Three kana: さ + か + な."),
        ("みみ", "ear", "One kana twice: み + み."),
        ("あたま", "head", "あ + た + ま. Your head."),
    ], [
        ("Write 'flower'. The same word also means nose.", "はな",
         "は + な. Context, not spelling, tells flower from nose."),
        ("Write 'that person' with あの.", "あのひと",
         "あの + ひと, with no particle between them."),
        ("The fish is big. Write it politely.", "さかなが おおきいです。",
         "さ + か + な, then が おおきいです."),
        ("Ears that are big: write it politely.", "みみが おおきいです。",
         "み twice, then が おおきいです."),
        ("Your head hurts. Write it politely.", "あたまが いたいです。",
         "あ + た + ま. ま has two bars and a loop."),
    ])),
    (CH2, "SENTENCES", other("checkpoint-02", "Checkpoint: Likes and aches", "SENTENCES",
        "Describe likes, pain, food and fit in polite sentences.", [
        ("あのいぬが すきです。", "I like that dog.", "At a pet shop window. あの points to it; すき takes が."),
        ("みみが いたいです。", "My ear hurts.", "At a clinic desk. Name the body part, then が いたいです."),
        ("さかなが たかいです。", "The fish is pricey.", "At a fish market stall. たかい means expensive here."),
        ("かぎ、どこですか。", "My key, where is it?", "Searching the house. Speech often drops the particle like this."),
        ("くつが いたいです。", "My shoes pinch.", "Trying on shoes. Shoes that hurt your feet are いたい too."),
    ], [
        ("Say in Japanese: “I like that cat.”", "あのねこが すきです。",
         "Only いぬ becomes ねこ. あの stays in front."),
        ("Say in Japanese: “My mouth hurts.”", "くちが いたいです。",
         "くち replaces みみ. ち has a round belly."),
        ("Say in Japanese: “The fish is delicious.”", "さかなが おいしいです。",
         "たかい becomes おいしい. が and です stay."),
        ("Say in Japanese: “Where are my shoes?”", "くつ、どこですか。",
         "Swap かぎ for くつ. か at the end asks."),
        ("Say in Japanese: “The shoes are expensive.”", "くつが たかいです。",
         "いたい becomes たかい, expensive."),
    ], checkpoint=True)),

    # 03  Hiragana complete: Y, W, R rows, ん, small kana, then は ... です introductions.
    (CH3, "HIRAGANA", kana("hira-ya-wa", "Y, W and wo", "Write や, ゆ, よ, わ and を, the object marker.", [
        ("や", "ya", "Three strokes. A curved line, a dot, then a long slant."),
        ("ゆ", "yu", "Two strokes. A loop with a tail, then a line through it."),
        ("よ", "yo", "Two strokes. A short bar, then a line ending in a loop."),
        ("わ", "wa", "Two strokes. Like ね without the final loop."),
        ("を", "wo", "Three strokes. Read o. Used only to mark the object."),
    ])),
    (CH3, "GRAMMAR", other("grammar-small-kana", "Small や, ゆ, よ and つ", "GRAMMAR",
        "Blend small ゃ, ゅ, ょ and double sounds with small っ.", [
        ("きゃ", "kya", "A small ゃ after an i-sound kana blends into one beat: kya."),
        ("しゅ", "shu", "し + small ゅ. Write it half size, low in the square."),
        ("ちょ", "cho", "ち + small ょ. With marks, じゅ is ju."),
        ("きょう", "today", "きょ + う: kyou, a long o."),
        ("きって", "stamp", "A small っ doubles the next sound: kit-te."),
    ], [
        ("Write kyo: き + a small kana.", "きょ",
         "ょ is half size and sits low. A full-size よ reads ki-yo."),
        ("Write sha: し + a small kana.", "しゃ",
         "Small ゃ makes one beat. A full-size や makes two."),
        ("Write ja. Start with じ (ji), then add a small や.", "じゃ",
         "し with marks is じ; a small ゃ blends it to ja."),
        ("Write 'today': kyou, with a long o.", "きょう",
         "きょ then う. The う lengthens the o."),
        ("Write 'stamp': kit-te, with a pause.", "きって",
         "Small っ before て makes the pause. Full-size つ reads ki-tsu-te."),
    ])),
    (CH3, "HIRAGANA", kana("hira-ra", "The R row", "Write the R row; れ, ね and わ share a shape.", [
        ("ら", "ra", "Two strokes. A small mark, then a line with a round base."),
        ("り", "ri", "Two strokes. A short left line, then a long right one."),
        ("る", "ru", "One stroke. Like ろ with a small loop at the end."),
        ("れ", "re", "Two strokes. Like ね, but the end kicks outward."),
        ("ろ", "ro", "One stroke. A zigzag top and an open round base."),
    ])),
    (CH3, "HIRAGANA", kana("hira-n-voiced", "ん and two dots", "Read ん, が, ざ, だ and ば aloud, then write them.", [
        ("ん", "n", "One stroke. The only kana with no vowel sound."),
        ("が", "ga", "か plus two short marks at the upper right."),
        ("ざ", "za", "Compare さ (sa) with ざ (za). Look at the top right."),
        ("だ", "da", "た plus two marks. Write the marks last."),
        ("ば", "ba", "は plus two marks. A small circle instead gives ぱ."),
    ])),
    (CH3, "VOCABULARY", other("vocab-things", "Everyday things", "VOCABULARY",
        "Name a book, bag, apple, glasses and a friend.", [
        ("ほん", "book", "ほ + ん. A book."),
        ("かばん", "bag", "ば has two marks: ba, not ha."),
        ("りんご", "apple", "ご is こ with two marks."),
        ("めがね", "glasses", "Glasses. Compare か (ka) with が (ga)."),
        ("ともだち", "friend", "Look at the third sound. It is だ (da), not た (ta)."),
    ], [
        ("Write 'book'. It ends in the kana with no vowel.", "ほん",
         "ほ + ん. ほ has two bars on the right; は has one."),
        ("The bag is expensive. Write it politely.", "かばんがたかいです。",
         "ば has two marks: ba. は would read ha."),
        ("Say politely that you like apples.", "りんごがすきです。",
         "ご is こ with marks. すき takes が."),
        ("Ask 'Glasses... where?' politely, without a particle.", "めがね、どこですか。",
         "め + が + ね, a comma, then どこですか."),
        ("Write 'friend'.", "ともだち",
         "と + も + だ + ち. だ is た with marks."),
    ])),
    (CH3, "GRAMMAR", other("grammar-wa-desu", "This is ...", "GRAMMAR",
        "Introduce things with は and point with これ, それ, あれ.", [
        ("は", "what you are talking about", "Spelled は, read wa. It marks the topic: what the sentence is about."),
        ("です", "is (polite)", "Topic は + noun + です: X is Y. です stays the same for I, you or it."),
        ("これ", "this (near me)", "Points to something near the speaker: これはりんごです。"),
        ("それ", "that (near you)", "Points to something near the listener, or just mentioned."),
        ("あれ", "that over there", "Points to something far from both. Like あそこ, but for things."),
    ], [
        ("Make the station the topic: えき + one kana.", "えきは",
         "Write は but say wa. Not わ."),
        ("Name the fruit politely: 'It's an apple.'", "りんごです。",
         "Noun + です. No が when you say what a thing is."),
        ("Holding a bag: 'This is a bag.'", "これはかばんです。",
         "これ for near you, then は, かばん, です."),
        ("The apple is by your friend: 'That is an apple.'", "それはりんごです。",
         "それ for things near the listener."),
        ("Point far away: 'That over there is a house.'", "あれはいえです。",
         "あれ for things far from you both."),
    ])),
    (CH3, "SENTENCES", other("sentences-this-is", "A short introduction", "SENTENCES",
        "Introduce yourself and name things around you.", [
        ("わたしはがくせいです。", "I am a student.", "わたし is I. がくせい is a student; せんせい, a teacher."),
        ("これはほんです。", "This is a book.", "Topic これ, marker は, then what it is: ほん + です."),
        ("それはかばんです。", "That is a bag.", "Swap これ for それ when the thing is near the listener."),
        ("あれはなんですか。", "What is that over there?", "なん is what. か at the end makes a question; no ? needed."),
        ("はい、そうです。", "Yes, that's right.", "はい is yes. そうです agrees: that's right."),
    ], [
        ("Say in Japanese: “My friend is a student.”", "ともだちはがくせいです。",
         "ともだち replaces わたし. は and です stay."),
        ("Say in Japanese: “Is this a book?”", "これはほんですか。",
         "Add か before 。. The word order does not change."),
        ("Say in Japanese: “Is that a bag?”", "それはかばんですか。",
         "それ for near the listener, か for a question."),
        ("Say in Japanese: “What is this?”", "これはなんですか。",
         "これ replaces あれ. なん is what."),
        ("Answer これはほんですか。 with yes and the noun.", "はい、ほんです。",
         "はい, a comma, then the noun + です."),
    ], answer="わたしはせんせいです。   I am a teacher.")),
    (CH3, "SENTENCES", other("checkpoint-03", "Checkpoint: Around town", "SENTENCES",
        "Ask about and name people and things politely.", [
        ("ともだちはせんせいです。", "My friend is a teacher.", "Introducing a friend at a party. Topic は, then who they are + です."),
        ("これはりんごですか。", "Is this an apple?", "At a market stall, holding the fruit. か at the end asks."),
        ("あれはえきですか。", "Is that the station?", "A building far away from you both. あれ points at it."),
        ("めがねはどこですか。", "Where are my glasses?", "Searching before work. は marks the topic, どこ asks where."),
        ("かばんはそれです。", "My bag is that one.", "At a cloakroom, pointing at a bag near the attendant."),
    ], [
        ("Say in Japanese: “Is your friend a teacher?”", "ともだちはせんせいですか。",
         "Add か before 。. Read は as wa."),
        ("As the stall owner, answer これはりんごですか。 with yes.", "はい、りんごです。",
         "はい, a comma, then りんご + です."),
        ("Say in Japanese: “That over there is the station.”", "あれはえきです。",
         "Drop the か. Everything else stays."),
        ("Say in Japanese: “Where is the station?”", "えきはどこですか。",
         "Swap めがね for えき. Same pattern."),
        ("Say in Japanese: “This one is the book.”", "ほんはこれです。",
         "これ for near you; それ was near the attendant."),
    ], checkpoint=True)),

    # 04  Katakana: the first five rows, each set beside its hiragana twin.
    (CH4, "KATAKANA", kana("kata-a", "Katakana vowels", "Write the katakana vowels beside their hiragana.", [
        ("ア", "a", "Two strokes. A bar with a hook, then a slant down left. Hiragana: あ."),
        ("イ", "i", "Two strokes. A slant, then a straight line down. Hiragana: い."),
        ("ウ", "u", "Three strokes. A dot, a short line, then a hooked roof. Like う with a roof."),
        ("エ", "e", "Three strokes. Top bar, a vertical, then a longer base. Hiragana: え."),
        ("オ", "o", "Three strokes. A bar, a hooked line, then a slant. Hiragana: お."),
    ])),
    (CH4, "KATAKANA", kana("kata-ka", "Katakana K row", "Write the katakana K row; most echo hiragana.", [
        ("カ", "ka", "Two strokes. Like か without the small tick."),
        ("キ", "ki", "Three strokes. Two bars, then a line down through them. き adds a curve."),
        ("ク", "ku", "Two strokes. A short slant, then a hooked line. Hiragana: く."),
        ("ケ", "ke", "Three strokes. A slant, a bar, then a long falling stroke. Hiragana: け."),
        ("コ", "ko", "Two strokes. A square bracket open to the left. A squarer こ."),
    ])),
    (CH4, "KATAKANA", kana("kata-sa", "Katakana S row", "Write the katakana S row; mind the angles of シ and ソ.", [
        ("サ", "sa", "Three strokes. A bar, a short line, then a long curve. Hiragana: さ."),
        ("シ", "shi", "Three strokes. Two dots stacked, then a stroke rising up. Hiragana: し."),
        ("ス", "su", "Two strokes. A hooked bar, then a short slant. Hiragana: す."),
        ("セ", "se", "Two strokes. A hooked bar, then a line curving right. Hiragana: せ."),
        ("ソ", "so", "Two strokes. A dot, then a long stroke falling down. Hiragana: そ."),
    ])),
    (CH4, "KATAKANA", kana("kata-ta", "Katakana T row", "Write the T row; ツ's dots sit side by side, unlike シ.", [
        ("タ", "ta", "Three strokes. Like ク with a short inner mark. Hiragana: た."),
        ("チ", "chi", "Three strokes. A short slant, a bar, then a hook. Hiragana: ち."),
        ("ツ", "tsu", "Three strokes. Two dots side by side, then a long fall. シ stacks its dots."),
        ("テ", "te", "Three strokes. Two bars, then a line curving left. Hiragana: て."),
        ("ト", "to", "Two strokes. A vertical, then a short mark to the right. Hiragana: と."),
    ])),
    (CH4, "KATAKANA", kana("kata-na", "Katakana N row", "Write the N row; ニ and ノ are the simplest katakana.", [
        ("ナ", "na", "Two strokes. A long bar, then a line curving left. Hiragana: な."),
        ("ニ", "ni", "Two strokes. A short top bar, a longer bottom bar. Hiragana: に."),
        ("ヌ", "nu", "Two strokes. Like ス with a short crossing mark. Hiragana: ぬ."),
        ("ネ", "ne", "Four strokes. A dot, a hooked line, a vertical, a dot. Hiragana: ね."),
        ("ノ", "no", "One stroke. A single slant from top right. Hiragana: の."),
    ])),
    (CH4, "VOCABULARY", other("vocab-loanwords-1", "Borrowed words", "VOCABULARY",
        "Read borrowed words and the long-vowel bar ー.", [
        ("ケーキ", "cake", "The bar ー makes the vowel long: keeki. Hiragana uses a vowel kana."),
        ("タクシー", "taxi", "シー is a long shi."),
        ("スキー", "skiing", "ス + キ + long mark. Compare すき, liked: same sounds, short."),
        ("ネクタイ", "necktie", "Four katakana, no long marks."),
        ("ノート", "notebook", "A notebook, from the word note."),
    ], [
        ("Write keeki (cake) in katakana.", "ケーキ",
         "Use the bar ー for the long e, not a second エ."),
        ("Write takushii (taxi) in katakana.", "タクシー",
         "シ has stacked dots and a rising stroke. Then ー."),
        ("Write sukii (skiing) in katakana.", "スキー",
         "スキー is skiing; すき is liked. The bar and the script differ."),
        ("Write nekutai (necktie) in katakana.", "ネクタイ",
         "No bar here: タイ is two separate sounds."),
        ("Write nooto (notebook) in katakana.", "ノート",
         "ノ is one slant. The bar replaces a second vowel."),
    ])),
    (CH4, "SENTENCES", other("checkpoint-04", "Checkpoint: Mixed scripts", "SENTENCES",
        "Read and write katakana words inside hiragana sentences.", [
        ("ケーキはおいしいです。", "The cake is delicious.", "At a cafe counter. Katakana for the cake, hiragana for the rest."),
        ("タクシーはどこですか。", "Where are the taxis?", "Leaving a station at night. Ask with どこですか."),
        ("ネクタイはたかいですか。", "Is the necktie expensive?", "Shopping for a gift. たかい means expensive here."),
        ("スキーがすきです。", "I like skiing.", "Small talk in winter. スキー and すき sound alike in two scripts."),
        ("ノートはここです。", "The notebook is here.", "A classmate asks for your notebook. ここ: right here by you."),
    ], [
        ("Say in Japanese: “The cake is expensive.”", "ケーキはたかいです。",
         "おいしい becomes たかい. ケーキは stays."),
        ("Say in Japanese: “Where is my notebook?”", "ノートはどこですか。",
         "Swap タクシー for ノート. Keep ー after ノ."),
        ("Say in Japanese: “The necktie is expensive.”", "ネクタイはたかいです。",
         "Drop the か. Nothing else moves."),
        ("Say in Japanese: “I like cake.”", "ケーキがすきです。",
         "すき takes が. ケーキ replaces スキー."),
        ("Say in Japanese: “The necktie is over there.”", "ネクタイはあそこです。",
         "あそこ: far from you both. ネクタイ has no bar."),
    ], checkpoint=True)),

    # 05  More katakana: the remaining rows, voiced katakana and everyday loanwords.
    (CH5, "KATAKANA", kana("kata-ha", "Katakana H row", "Write the H row; ヘ is nearly identical to へ.", [
        ("ハ", "ha", "Two strokes. Two short lines spreading apart. Hiragana: は."),
        ("ヒ", "hi", "Two strokes. A short bar, then a line that turns right. Hiragana: ひ."),
        ("フ", "fu", "One stroke. A bar that bends down to the left. Like the top of ふ."),
        ("ヘ", "he", "One stroke. Almost the same as hiragana へ."),
        ("ホ", "ho", "Four strokes. A cross with a dot on each side. Hiragana: ほ."),
    ])),
    (CH5, "KATAKANA", kana("kata-ma", "Katakana M row", "Write the M row; ミ is three slants, not three bars.", [
        ("マ", "ma", "Two strokes. A hooked bar, then a short mark. Hiragana: ま."),
        ("ミ", "mi", "Three strokes. Three short slants, top to bottom. Hiragana: み."),
        ("ム", "mu", "Two strokes. A bent line, then a small dot. Hiragana: む."),
        ("メ", "me", "Two strokes. A long slant crossed by a short one. Like め without the loop."),
        ("モ", "mo", "Three strokes. Two bars, then a line turning right. Like も."),
    ])),
    (CH5, "KATAKANA", kana("kata-ya-wa", "Katakana Y, W and wo", "Write ヤ, ユ, ヨ, ワ and ヲ beside their hiragana.", [
        ("ヤ", "ya", "Two strokes. A hooked bar, then a short line down. Like や."),
        ("ユ", "yu", "Two strokes. A hooked line, then a long base bar. Hiragana: ゆ."),
        ("ヨ", "yo", "Three strokes. Like コ with a middle bar. Hiragana: よ."),
        ("ワ", "wa", "Two strokes. A short line, then a hooked roof. Like ウ without the dot."),
        ("ヲ", "wo", "Three strokes. Rare in modern writing; hiragana を marks objects."),
    ])),
    (CH5, "KATAKANA", kana("kata-ra", "Katakana R row", "Write the R row; tell ル from レ and ロ from コ.", [
        ("ラ", "ra", "Two strokes. A short bar, then フ below it. Hiragana: ら."),
        ("リ", "ri", "Two strokes. A short line, then a long curving one. Like り."),
        ("ル", "ru", "Two strokes. A curve, then a line kicking up. Hiragana: る."),
        ("レ", "re", "One stroke. Down, then up to the right. Hiragana: れ."),
        ("ロ", "ro", "Three strokes. A small closed box. コ is open on the left."),
    ])),
    (CH5, "KATAKANA", kana("kata-n-voiced", "ン and two dots", "Compare カ (ka) with ガ (ga). Watch how ン rises.", [
        ("ン", "n", "Two strokes. The last stroke rises. ソ falls."),
        ("ガ", "ga", "カ plus two marks at the upper right."),
        ("ザ", "za", "サ plus two marks."),
        ("ダ", "da", "タ plus two marks."),
        ("バ", "ba", "ハ plus two marks. A small circle gives パ."),
    ])),
    (CH5, "VOCABULARY", other("vocab-loanwords-2", "Things from abroad", "VOCABULARY",
        "Read hotel, camera, TV, bread and coffee.", [
        ("ホテル", "hotel", "ホ + テ + ル. Compare ほ: same sound, squarer shape."),
        ("カメラ", "camera", "カ + メ + ラ."),
        ("テレビ", "television", "ビ is ヒ with two marks."),
        ("パン", "bread", "パ is ハ with a small circle."),
        ("コーヒー", "coffee", "Two long marks: koohii."),
    ], [
        ("Write hoteru (hotel) in katakana.", "ホテル",
         "ホ has four strokes; テ two bars and a curve; ル kicks up."),
        ("Write kamera (camera) in katakana.", "カメラ",
         "メ is two crossing slants. ラ is a bar over フ."),
        ("Write terebi (TV). Change ヒ (hi) to bi for the last sound.", "テレビ",
         "ビ is ヒ + two marks. レ is one stroke."),
        ("Write pan (bread) with the small circle.", "パン",
         "ハ + small circle = パ. ン rises; ソ would fall."),
        ("Write koohii (coffee): two long vowels.", "コーヒー",
         "One ー after コ and one after ヒ."),
    ])),
    (CH5, "SENTENCES", other("checkpoint-05", "Checkpoint: Hotel and cafe", "SENTENCES",
        "Ask and answer at a hotel, cafe and shop.", [
        ("ホテルはあそこです。", "The hotel is over there.", "A tourist asks you the way. Point and answer with あそこ."),
        ("コーヒーがすきです。", "I like coffee.", "Small talk at a cafe. すき takes が, as with ねこ."),
        ("パンはおいしいですか。", "Is the bread good?", "At a bakery, asking a staff member. か asks the question."),
        ("それはカメラですか。", "Is that a camera?", "A friend holds a small box. それ: near the listener."),
        ("テレビはおおきいです。", "The TV is big.", "Reading a product card in an electronics shop."),
    ], [
        ("Say in Japanese: “The hotel is here.”", "ホテルはここです。",
         "あそこ becomes ここ. ホテル stays."),
        ("Say in Japanese: “I like bread.”", "パンがすきです。",
         "パ has a small circle, not two marks."),
        ("Say in Japanese: “Is the coffee good?”", "コーヒーはおいしいですか。",
         "Two ー: koohii. End with ですか."),
        ("Say in Japanese: “Is that building over there a hotel?”", "あれはホテルですか。",
         "あれ: far from both. ホテル replaces カメラ."),
        ("Say in Japanese: “The camera is small.”", "カメラはちいさいです。",
         "ちいさい stays in hiragana; カメラ in katakana."),
    ], checkpoint=True)),

    # 06  First kanji: numbers, the weekday kanji, nature, then の, も, か, に, を.
    (CH6, "KANJI", other("kanji-numbers-1", "Numbers one to five", "KANJI",
        "Write 一 to 五 with correct stroke order and count.", [
        ("一", "one", "1 stroke. いち. Left to right."),
        ("二", "two", "2 strokes. に. The bottom bar is longer."),
        ("三", "three", "3 strokes. さん. The middle bar is shortest."),
        ("四", "four", "5 strokes. よん or し. Frame, two inner strokes, close the base last."),
        ("五", "five", "4 strokes. ご. Top bar, then the inner frame."),
    ], [
        ("Write いち (one) in kanji.", "一",
         "One stroke, left to right. Not the long-vowel bar ー."),
        ("Write に (two) in kanji.", "二",
         "Short top bar, longer base. Katakana ニ looks almost the same."),
        ("Write さん (three) in kanji.", "三",
         "Three bars: the middle is shortest, the bottom longest."),
        ("Write よん (four) in kanji.", "四",
         "Frame, two inner strokes, then close the base: five in all."),
        ("Write ご (five) in kanji.", "五",
         "Top bar, the down stroke, the frame, then the base."),
    ])),
    (CH6, "KANJI", other("kanji-numbers-2", "Numbers six to ten", "KANJI",
        "Write 六 to 十 and count from one to ten.", [
        ("六", "six", "4 strokes. ろく. A dot and bar, then two legs."),
        ("七", "seven", "2 strokes. なな or しち. A bar, then the hook."),
        ("八", "eight", "2 strokes. はち. Two lines spreading apart, like katakana ハ."),
        ("九", "nine", "2 strokes. きゅう or く. Slant first."),
        ("十", "ten", "2 strokes. じゅう. The bar before the line."),
    ], [
        ("Write ろく (six) in kanji.", "六",
         "Dot on top, then a bar, then two short legs."),
        ("Write なな (seven) in kanji.", "七",
         "Bar first, then the hook that crosses and turns right."),
        ("Write はち (eight) in kanji.", "八",
         "Two strokes spreading apart. Katakana ハ is the same shape."),
        ("Write きゅう (nine) in kanji.", "九",
         "The short slant first, then the hooked stroke."),
        ("Write じゅう (ten) in kanji.", "十",
         "Bar before the vertical. Both strokes are long."),
    ])),
    (CH6, "KANJI", other("kanji-days-1", "Sun, moon, fire, water, tree", "KANJI",
        "Write sun, moon, fire, water and tree for the weekdays.", [
        ("日", "sun, day", "4 strokes. にち or ひ. Close the box last."),
        ("月", "moon, month", "4 strokes. げつ or つき. A long left curve."),
        ("火", "fire", "4 strokes. か or ひ. Two side dots first."),
        ("水", "water", "4 strokes. すい or みず. The center hook first."),
        ("木", "tree", "4 strokes. もく or き. Bar, line, then two legs."),
    ], [
        ("Write ひ (sun, day) in kanji.", "日",
         "A tall box with a middle bar. Close the base last."),
        ("Write つき (moon) in kanji.", "月",
         "Long left curve, the hooked side, then two inner bars."),
        ("Write ひ (fire) in kanji, not the sun kanji.", "火",
         "Two side dots first, then the two long strokes."),
        ("Rewrite みず (water) in kanji.", "水",
         "The center hook first, then the left, then the right."),
        ("Rewrite き (tree) in kanji.", "木",
         "Bar, vertical, then two legs: 十 with legs."),
    ])),
    (CH6, "KANJI", other("kanji-nature", "Gold, earth and land", "KANJI",
        "Write gold, earth, mountain, river and person.", [
        ("金", "gold, money", "8 strokes. きん or かね. The roof first."),
        ("土", "earth, soil", "3 strokes. ど or つち. The bottom bar is longer."),
        ("山", "mountain", "3 strokes. さん or やま. The middle line first."),
        ("川", "river", "3 strokes. かわ. Left to right."),
        ("人", "person", "2 strokes. じん, にん or ひと. 三人 is three people."),
    ], [
        ("Write かね (money) in kanji.", "金",
         "The roof first, then the bars and dots: eight strokes."),
        ("Write つち (soil) in kanji.", "土",
         "Short top bar, long base bar."),
        ("Write やま (mountain) in kanji.", "山",
         "The middle line first, then the two sides joined at the base."),
        ("Write かわ (river) in kanji.", "川",
         "Three lines, left to right. The right one is longest."),
        ("Write 'three people' with two kanji.", "三人",
         "Read さんにん. 人 is two strokes leaning together."),
    ])),
    (CH6, "VOCABULARY", other("vocab-weekdays", "Days of the week", "VOCABULARY",
        "Write Monday to Friday with the よう日 pattern.", [
        ("月よう日", "Monday", "げつようび. The moon's day. Each day is kanji + よう日."),
        ("火よう日", "Tuesday", "かようび. Fire's day. Here 火 reads か."),
        ("水よう日", "Wednesday", "すいようび. Water's day."),
        ("木よう日", "Thursday", "もくようび. The tree's day."),
        ("金よう日", "Friday", "きんようび. Gold's day. Then 土よう日 and 日よう日."),
    ], [
        ("Write Monday: the moon kanji + よう日.", "月よう日",
         "げつようび. 月 has a long left curve."),
        ("Write Tuesday.", "火よう日",
         "Fire's day, かようび. Side dots on 火 first."),
        ("Write Wednesday.", "水よう日",
         "Water's day, すいようび. Not 木, which is Thursday."),
        ("Write Thursday.", "木よう日",
         "Tree's day, もくようび. 木 is 十 with legs."),
        ("Write Friday, the day before 土よう日.", "金よう日",
         "Gold's day, きんようび. 金 starts with its roof."),
    ])),
    (CH6, "GRAMMAR", other("grammar-particles", "Small joining words", "GRAMMAR",
        "Join words with の, も, か, に and を.", [
        ("の", "of, 's", "A の B: the B of A. わたしのほん means my book."),
        ("も", "also, too", "Replaces は: わたしもがくせいです。 I am a student too."),
        ("か", "question mark", "Ends a question. Japanese often skips ?"),
        ("に", "at, on, to", "Marks a time or destination: 月よう日に, on Monday."),
        ("を", "what the action affects", "Read o. Marks the object: パンをたべます。I eat bread."),
    ], [
        ("My umbrella: join わたし and かさ.", "わたしのかさ",
         "Owner first, then の, then the thing."),
        ("You like dogs. Add that you like cats too.", "ねこもすきです。",
         "も replaces が: ねこが becomes ねこも."),
        ("Turn into a question: これはパンです。", "これはパンですか。",
         "Add か before 。. Nothing else moves."),
        ("On Friday: add the time particle to 金よう日.", "金よう日に",
         "に follows the day. Read it ni."),
        ("I eat sushi: mark the object.", "すしをたべます。",
         "を, read o, follows the thing eaten."),
    ])),
    (CH6, "SENTENCES", other("checkpoint-06", "Checkpoint: Plans and people", "SENTENCES",
        "Read and write kanji in real plans and questions.", [
        ("三人です。", "Three people.", "At a restaurant door, staff ask how many. Hold up three fingers."),
        ("日よう日にすしをたべます。", "I'll eat sushi on Sunday.", "A note in your planner. に marks the day, を the food."),
        ("山の水はおいしいです。", "Mountain water tastes good.", "A sign by a spring on a hike. 山の: of the mountain."),
        ("あの人はせんせいですか。", "Is that person a teacher?", "Whispering at a school event. 人 reads ひと here."),
        ("わたしもすきです。", "I like it too.", "A friend says they like cats. Agree: も means too."),
    ], [
        ("Say in Japanese: “There are five of us.”", "五人です。",
         "五 + 人, read ごにん."),
        ("Say in Japanese: “I eat bread on Saturday.”", "土よう日にパンをたべます。",
         "土よう日 replaces 日よう日; パン replaces すし."),
        ("Say in Japanese: “The river water tastes good.”", "川の水はおいしいです。",
         "川 replaces 山. の still joins them."),
        ("Say in Japanese: “Is that person a student?”", "あの人はがくせいですか。",
         "がくせい replaces せんせい. 人 is still ひと."),
        ("Say in Japanese: “My friend likes it too.”", "ともだちもすきです。",
         "ともだち replaces わたし. も still means too."),
    ], checkpoint=True)),

    # 07  Simple sentences: size and place kanji, polite verbs, then plans across a week.
    (CH7, "KANJI", other("kanji-size-place", "Size and position", "KANJI",
        "Write big, small, inside, above and below.", [
        ("大", "big", "3 strokes. だい or おお. 大きい is big. Bar, then the two legs."),
        ("小", "small", "3 strokes. しょう or ちい. 小さい is small. The hook first."),
        ("中", "middle, inside", "4 strokes. ちゅう or なか. The line goes last."),
        ("上", "up, above", "3 strokes. うえ. The vertical first. いすの上: on the chair."),
        ("下", "down, below", "3 strokes. した. The bar first. いすの下: under the chair."),
    ], [
        ("Rewrite with kanji: おおきい.", "大きい",
         "Only おお becomes 大; きい stays in hiragana."),
        ("Rewrite with kanji: ちいさい.", "小さい",
         "ちい becomes 小; さい stays in hiragana."),
        ("Inside the bag: かばん + の + なか, with kanji.", "かばんの中",
         "中 reads なか here. Its vertical goes last."),
        ("On the chair: いす + の + うえ, with kanji.", "いすの上",
         "上: the vertical, a short bar, then the long base."),
        ("Under the tree: write it with two kanji.", "木の下",
         "木 + の + 下. 下 starts with its bar."),
    ])),
    (CH7, "GRAMMAR", other("grammar-masu", "Polite verb endings", "GRAMMAR",
        "Turn one verb into polite present, past and invitations.", [
        ("たべます", "eat, will eat", "ます is the polite present and future: I eat, I will eat."),
        ("たべません", "do not eat", "Swap ます for ません to say do not or will not."),
        ("たべました", "ate", "Swap ます for ました for the polite past."),
        ("たべませんか", "won't you eat?", "Add か to ません for a gentle invitation."),
        ("たべましょう", "let's eat", "ましょう suggests doing it together: let's."),
    ], [
        ("I eat cake: ケーキ, を, then the polite verb.", "ケーキをたべます。",
         "を marks the food. ます ends politely."),
        ("Say you do not eat fish.", "さかなをたべません。",
         "ます becomes ません. を stays."),
        ("Say you ate bread.", "パンをたべました。",
         "ます becomes ました for the past."),
        ("Invite a friend: won't you eat some cake?", "ケーキをたべませんか。",
         "ません + か is a soft invitation."),
        ("Suggest eating apples together.", "りんごをたべましょう。",
         "ましょう means let's. No か needed."),
    ])),
    (CH7, "VOCABULARY", other("vocab-verbs", "Five useful verbs", "VOCABULARY",
        "Use drink, go, see, read and buy with を and に.", [
        ("のみます", "drink", "みずをのみます。I drink water. を marks the drink."),
        ("いきます", "go", "Use に for where: えきにいきます。"),
        ("みます", "see, watch", "テレビをみます。I watch TV."),
        ("よみます", "read", "ほんをよみます。I read a book."),
        ("かいます", "buy", "パンをかいます。I buy bread. Past: かいました."),
    ], [
        ("Invite someone: won't you drink some water?", "水をのみませんか。",
         "のみます becomes のみませんか. を marks the drink."),
        ("Say you went to the hotel.", "ホテルにいきました。",
         "に marks where. ます becomes ました."),
        ("Say you don't watch TV.", "テレビをみません。",
         "みます becomes みません. Keep を."),
        ("Suggest reading a book together.", "ほんをよみましょう。",
         "よみます becomes よみましょう."),
        ("Say you bought a camera.", "カメラをかいました。",
         "かいます becomes かいました. を follows カメラ."),
    ])),
    (CH7, "SENTENCES", other("sentences-days", "My week", "SENTENCES",
        "Plan your week with days, places and polite verbs.", [
        ("月よう日にいきます。", "I go on Monday.", "に marks the day. Add a place with a second に."),
        ("水をのみます。", "I drink water.", "水 is みず. を marks what you drink."),
        ("きょうは金よう日です。", "Today is Friday.", "きょう is today. は makes it the topic."),
        ("山は大きいです。", "The mountain is big.", "大きい is big. Read おおきい; only おお is kanji."),
        ("ねこも小さいです。", "The cat is small too.", "も replaces は: the cat as well. 小さい is ちいさい."),
    ], [
        ("Say in Japanese: “I’ll go on Wednesday.”", "水よう日にいきます。",
         "水よう日 replaces 月よう日. に stays."),
        ("Say in Japanese: “I drank water.”", "水をのみました。",
         "のみます becomes のみました."),
        ("Say in Japanese: “Is today Friday?”", "きょうは金よう日ですか。",
         "Add か. Nothing else moves."),
        ("Say in Japanese: “The river is big.”", "川は大きいです。",
         "川 replaces 山. 大きい is kanji + きい."),
        ("Say in Japanese: “The dog is small too.”", "いぬも小さいです。",
         "いぬ replaces ねこ. も means too."),
    ], answer="わたしは日よう日に山にいきます。   I go to the mountains on Sunday.")),
    (CH7, "SENTENCES", other("checkpoint-07", "Checkpoint: Weekend plans", "SENTENCES",
        "Invite, accept, and describe past and future plans.", [
        ("コーヒーをのみませんか。", "Want to get a coffee?", "Inviting a coworker on a break. ませんか is a soft invitation."),
        ("はい、のみましょう。", "Sure, let's.", "Accepting the invitation. ましょう: let's do it together."),
        ("月よう日に山にいきました。", "On Monday I went hiking.", "A diary entry. Two に: one for the day, one for the place."),
        ("ねこはいすの上です。", "The cat is on the chair.", "A note for a pet sitter. いすの上: on top of the chair."),
        ("テレビはみません。", "I don't watch TV.", "Answering a survey. を becomes は to contrast: TV, I don't watch."),
    ], [
        ("Say in Japanese: “Would you like to read a book together?”", "ほんをよみませんか。",
         "Same ませんか ending; よみます is read."),
        ("Say in Japanese: “Yes, let’s go.”", "はい、いきましょう。",
         "いきます becomes いきましょう. はい first."),
        ("Say in Japanese: “I’ll go to the river on Saturday.”", "土よう日に川にいきます。",
         "ました becomes ます for the future. Two に again."),
        ("Say in Japanese: “The cat is under the chair.”", "ねこはいすの下です。",
         "上 becomes 下. の stays between いす and 下."),
        ("Say in Japanese: “I don’t drink coffee.”", "コーヒーはのみません。",
         "のみます becomes のみません. は for contrast."),
    ], checkpoint=True)),
]


def lessons():
    out = []
    for chapter, kind, lesson in course:
        entry = {"id": lesson["id"], "chapter": chapter, "chapterGoal": CHAPTER_GOALS[chapter],
                 "title": lesson["title"], "goal": lesson["goal"], "kind": kind,
                 "task": lesson.get("task", TASKS[kind]), "items": lesson["items"]}
        if kind in ("HIRAGANA", "KATAKANA"):
            entry["romaji"] = lesson["romaji"]
        for key in ("drills", "answer", "checkpoint"):
            if key in lesson:
                entry[key] = lesson[key]
        entry["readings"] = entry["romaji"] if kind in KANA_KINDS else READINGS[lesson["id"]]
        if kind not in KANA_KINDS:
            entry["answerReadings"] = ANSWER_READINGS[lesson["id"]]
        if kind == "GRAMMAR":
            entry["examples"] = EXAMPLES[lesson["id"]]
            entry["topic"] = GRAMMAR_TOPICS[lesson["id"]]
        if kind in ("VOCABULARY", "SENTENCES"):
            entry["usage"] = USAGE[lesson["id"]]
        add_reading_aids(entry)
        out.append(entry)
    return out


def with_kana(d, text_key, romaji_key, kana_key):
    """Copy of d with kana_key inserted right after text_key."""
    out = {}
    for k, v in d.items():
        out[k] = v
        if k == text_key:
            out[kana_key] = spell(d[text_key], d[romaji_key])
    return out


def add_reading_aids(entry):
    id = entry["id"]
    entry["kana"] = [spell(i[0], r) for i, r in zip(entry["items"], entry["readings"])]
    if "drills" in entry:
        entry["answerKana"] = [spell(d["answer"], r) for d, r in zip(entry["drills"], entry["answerReadings"])]
    if "answer" in entry:
        jp, english = entry["answer"].split("   ")
        romaji = MODEL_ROMAJI[id]
        entry["model"] = dict(jp=jp, kana=spell(jp, romaji), romaji=romaji, english=english)
    if "usage" in entry:
        entry["usageKana"] = [spell(u["jp"], u["romaji"]) for u in entry["usage"]]
    if "examples" in entry:
        entry["exampleKana"] = [dict(example=spell(e["example"], e["reading"]),
                                     solution=spell(e["solution"], e["solutionReading"]),
                                     choices=[spell(c, "") for c in e["choices"]]) for e in entry["examples"]]
    if id in CHAPTERS:
        c = dict(CHAPTERS[id], number=entry["topic"]["order"] + 1)
        c = {k: c[k] for k in ("id", "number", *[k for k in c if k not in ("id", "number")])}
        c["sections"] = [dict(s, examples=[with_kana(e, "jp", "romaji", "kana") for e in s["examples"]])
                         for s in c["sections"]]
        c["mistakes"] = [with_kana(m, "right", "rightRomaji", "rightKana") for m in c["mistakes"]]
        entry["grammarChapter"] = c
    if id in CHECK_SENTENCES:
        entry["checkSentences"] = [with_kana(c, "answer", "romaji", "kana") for c in CHECK_SENTENCES[id]]


KANA_KINDS = ("HIRAGANA", "KATAKANA")
JAPANESE = re.compile(r"[　-ヿ一-鿿]")


def validate(data):
    non_kana = {l["id"] for l in data if l["kind"] not in KANA_KINDS}
    assert non_kana == set(READINGS) == set(ANSWER_READINGS)
    assert {l["id"] for l in data if l["kind"] == "GRAMMAR"} == set(EXAMPLES) == set(GRAMMAR_TOPICS)
    assert {l["id"] for l in data if l["kind"] in ("VOCABULARY", "SENTENCES")} == set(USAGE)
    assert {l["id"] for l in data if l["kind"] == "GRAMMAR"} == set(CHAPTERS)
    assert {l["id"] for l in data if l.get("checkpoint")} == set(CHECK_SENTENCES)
    assert {l["id"] for l in data if "answer" in l} == set(MODEL_ROMAJI)
    check_reading_aids(data)
    ids, chapters = set(), {}
    for l in data:
        assert l["id"] not in ids, l["id"]; ids.add(l["id"])
        assert l["kind"] in KANA_KINDS + ("KANJI", "VOCABULARY", "GRAMMAR", "SENTENCES")
        assert re.fullmatch(r"\d\d  \S.*", l["chapter"]), l["chapter"]
        assert 0 < len(l["chapterGoal"]) <= 75, (l["id"], len(l["chapterGoal"]))
        assert 0 < len(l["goal"]) <= 60, (l["id"], len(l["goal"]))
        assert 0 < len(l["task"]) <= 90, l["id"]
        assert len(l["items"]) == 5, l["id"]
        for key in ("readings", "answerReadings") if l["kind"] not in KANA_KINDS else ("readings",):
            assert len(l[key]) == 5 and all(r.strip() and not JAPANESE.search(r) for r in l[key]), l["id"]
        if "usage" in l:
            assert len(l["usage"]) == len(l["items"]), l["id"]
            for use in l["usage"]:
                assert set(use) == {"focus", "jp", "romaji", "english", "parts"}, (l["id"], use)
                assert all(isinstance(v, str) and v.strip() for v in use.values())
                assert len(use["focus"]) <= 68 and len(use["parts"]) <= 85, use
                assert JAPANESE.search(use["jp"]) and not JAPANESE.search(use["romaji"]), use
        if l["kind"] == "GRAMMAR":
            assert len(l["examples"]) == 5
            for ex in l["examples"]:
                fields = {"rule", "example", "reading", "meaning", "tryIt", "solution", "solutionReading",
                          "focus", "parts", "why"}
                assert set(ex) == fields | {"choices", "correct"}, (l["id"], ex)
                assert all(isinstance(ex[k], str) and ex[k].strip() for k in fields)
                assert len(ex["focus"]) <= 55 and len(ex["parts"]) <= 88 and len(ex["why"]) <= 88, ex
                assert isinstance(ex["choices"], list) and len(ex["choices"]) == 2
                assert len({v.strip() for v in ex["choices"] if v.strip()}) == 2
                assert ex["correct"] in (0, 1) and ex["choices"][ex["correct"]] == ex["solution"], ex
                assert ex["example"] != ex["solution"], (l["id"], ex)
                assert ex["solution"] not in ex["tryIt"], (l["id"], ex)
                assert all(not JAPANESE.search(ex[k]) for k in ("reading", "solutionReading"))

        for jp, en, note in l["items"]:
            assert len(jp) <= 14 and len(en) <= 28 and len(note) <= 90, (l["id"], jp, en, len(note))
        assert ("romaji" in l) == (l["kind"] in KANA_KINDS), l["id"]
        assert ("drills" in l) == (l["kind"] not in KANA_KINDS), l["id"]
        if "drills" in l:
            assert len(l["drills"]) == 5, l["id"]
            for d, item in zip(l["drills"], l["items"]):
                assert set(d) == {"prompt", "answer", "hint"}, (l["id"], d)
                assert all(isinstance(v, str) and v.strip() for v in d.values()), (l["id"], d)
                assert len(d["prompt"]) <= 80 and len(d["answer"]) <= 14 and len(d["hint"]) <= 90, (l["id"], d)
                assert not re.search(r"[A-Za-z?]", d["answer"]), (l["id"], d["answer"])
                assert d["answer"] not in d["prompt"], (l["id"], "prompt gives away", d["answer"])
                if l["kind"] in ("VOCABULARY", "KANJI"):
                    word = item[0][:-1] if item[0].endswith("ます") else item[0]  # verbs may be conjugated
                    assert word in d["answer"], (l["id"], item[0], d["answer"])
        assert l.get("checkpoint", True) is True, l["id"]
        chapters.setdefault(l["chapter"], []).append(l)
    for name, ls in chapters.items():
        assert len({l["chapterGoal"] for l in ls}) == 1, name
        marked = [l for l in ls if l.get("checkpoint")]
        assert marked == [ls[-1]] and ls[-1]["kind"] == "SENTENCES", (name, "one closing checkpoint")
        assert ls[-1]["id"] not in WORDS, (ls[-1]["id"], "a checkpoint may not introduce words")
    assert list(chapters) == sorted(chapters), "chapters must stay contiguous and in order"
    assert [i[0] for i in data[0]["items"]] == list("あいうえお")
    for l in data:
        taught = "".join(s for item in l["items"] for s in item)
        for w in WORDS.get(l["id"], "").split():
            assert w in taught, (l["id"], "WORDS lists a word its items never show", w)
    problems = check_sequence(data) + check_words(data) + check_fresh(data)
    assert not problems, problems
    paths = json.loads((root/"kanji.json").read_text(encoding="utf-8"))["paths"]
    missing = [i[0] for l in data if l["kind"] == "KANJI" for i in l["items"] if i[0] not in paths]
    assert not missing, ("KANJI items need KanjiVG stroke paths in kanji.json", missing)


CHAPTER_KEYS = {"id", "number", "part", "title", "subtitle", "before", "intro", "terms",
                "sections", "mistakes", "summary"}
SECTION_KEYS = {"id", "item", "heading", "body", "analogy", "pattern", "examples"}


def reads(kana_text, romaji):
    if " / " in romaji:
        parts = kana_text.split(" / ")
        return len(parts) == len(romaji.split(" / ")) and all(map(same_reading, parts, romaji.split(" / ")))
    return "→" in kana_text or same_reading(kana_text, romaji)


def check_reading_aids(data):
    """Kana fields hold no kanji and read exactly as the romaji; chapter ids are unique."""
    kanji = re.compile(r"[一-鿿]")
    ids = set()

    def fresh_id(i, prefix):
        assert isinstance(i, str) and i.startswith(prefix) and i not in ids, (prefix, i)
        ids.add(i)

    def spelled(text, k, romaji, where):
        assert not kanji.search(k) and reads(k, romaji), (where, text, k, romaji)
        if not kanji.search(text):
            assert k == text, (where, text, k)

    for l in data:
        assert len(l["kana"]) == 5, l["id"]
        for item, k, r in zip(l["items"], l["kana"], l["readings"]):
            spelled(item[0], k, r, l["id"])
        for d, k, r in zip(l.get("drills", ()), l.get("answerKana", ()), l.get("answerReadings", ())):
            spelled(d["answer"], k, r, l["id"])
        assert ("answerKana" in l) == ("drills" in l), l["id"]
        assert ("usageKana" in l) == ("usage" in l) and ("exampleKana" in l) == ("examples" in l), l["id"]
        for u, k in zip(l.get("usage", ()), l.get("usageKana", ())):
            spelled(u["jp"], k, u["romaji"], l["id"])
        for e, k in zip(l.get("examples", ()), l.get("exampleKana", ())):
            spelled(e["example"], k["example"], e["reading"], l["id"])
            spelled(e["solution"], k["solution"], e["solutionReading"], l["id"])
            assert len(k["choices"]) == 2 and not any(kanji.search(c) for c in k["choices"]), l["id"]
            assert k["choices"][e["correct"]] == k["solution"], l["id"]
        if "model" in l:
            m = l["model"]
            assert set(m) == {"jp", "kana", "romaji", "english"} and l["answer"].startswith(m["jp"]), l["id"]
            spelled(m["jp"], m["kana"], m["romaji"], l["id"])
        c = l.get("grammarChapter")
        assert (c is not None) == (l["kind"] == "GRAMMAR"), l["id"]
        if c:
            assert set(c) == CHAPTER_KEYS, (l["id"], set(c) ^ CHAPTER_KEYS)
            assert c["number"] == l["topic"]["order"] + 1 and c["part"] in ("core", "reading-help"), l["id"]
            fresh_id(c["id"], "gc-")
            assert len(c["title"]) <= 30 and len(c["subtitle"]) <= 24 and len(c["before"]) <= 90, c["id"]
            assert 1 <= len(c["intro"]) <= 3 and 1 <= len(c["summary"]) <= 5, c["id"]
            assert all(0 < len(p) <= 260 for p in c["intro"]), c["id"]
            assert all(0 < len(p) <= 60 for p in c["summary"]), c["id"]
            for t in c["terms"]:
                assert set(t) == {"term", "meaning"} and len(t["term"]) <= 20 and len(t["meaning"]) <= 120, t
            assert [s["item"] for s in c["sections"]] == list(range(5)), c["id"]
            for s in c["sections"]:
                assert set(s) == SECTION_KEYS, (c["id"], s)
                fresh_id(s["id"], c["id"] + "-s")
                assert 0 < len(s["heading"]) <= 44 and len(s["analogy"]) <= 120 and len(s["pattern"]) <= 40, s["id"]
                assert 1 <= len(s["body"]) <= 3 and all(0 < len(p) <= 260 for p in s["body"]), s["id"]
                assert 1 <= len(s["examples"]) <= 3, s["id"]
                for e in s["examples"]:
                    assert set(e) == {"id", "jp", "kana", "romaji", "english", "note"}, e
                    fresh_id(e["id"], s["id"] + "-e")
                    assert len(e["jp"]) <= 24 and len(e["english"]) <= 60 and len(e["note"]) <= 90, e
                    spelled(e["jp"], e["kana"], e["romaji"], e["id"])
            for m in c["mistakes"]:
                assert set(m) == {"id", "wrong", "right", "rightKana", "rightRomaji", "why"}, m
                fresh_id(m["id"], c["id"] + "-m")
                assert m["wrong"] != m["right"] and len(m["why"]) <= 120, m
                spelled(m["right"], m["rightKana"], m["rightRomaji"], m["id"])
        cs = l.get("checkSentences")
        assert (cs is not None) == bool(l.get("checkpoint")), l["id"]
        if cs:
            assert len(cs) == 5, l["id"]
            for x in cs:
                assert set(x) == {"id", "prompt", "answer", "kana", "romaji", "english"}, x
                fresh_id(x["id"], l["id"] + "-c")
                assert len(x["prompt"]) <= 80 and len(x["answer"]) <= 14 and len(x["english"]) <= 40, x
                assert not JAPANESE.search(x["prompt"]), (x["id"], "the prompt gives the meaning only")
                spelled(x["answer"], x["kana"], x["romaji"], x["id"])


def check_fresh(data):
    """Drill answers are unique, and a checkpoint writes sentences the learner has not written before."""
    seen, problems = set(), []
    for l in data:
        if l["kind"] == "SENTENCES":
            texts = [i[0] for i in l["items"]]
            if l.get("checkpoint"):
                problems += [(l["id"], "recycled", t) for t in texts if re.sub(r"\s", "", t) in seen]
            seen.update(re.sub(r"\s", "", t) for t in texts)
        for d in l.get("drills", ()):
            key = re.sub(r"\s", "", d["answer"])
            if key in seen:
                problems.append((l["id"], "repeated drill answer", d["answer"]))
            seen.add(key)
        for c in l.get("checkSentences", ()):
            key = re.sub(r"\s", "", c["answer"])
            if key in seen:
                problems.append((l["id"], "check sentence already practised", c["answer"]))
            seen.add(key)
    return problems


def check_stable(old, new):
    """Saved ink and progress are keyed by lesson id, item index and the printed Japanese."""
    by_id = {l["id"]: l for l in new}
    for l in old:
        n = by_id.get(l["id"])
        assert n, ("lesson removed", l["id"])
        assert (n["chapter"], n["kind"]) == (l["chapter"], l["kind"]), l["id"]
        assert [i[:2] for i in n["items"]] == [i[:2] for i in l["items"]], ("prompt changed", l["id"])
        for key, ids in (("checkSentences", lambda l: [c["id"] for c in l.get("checkSentences", ())]),
                         ("grammarChapter", lambda l: [s["id"] for s in l.get("grammarChapter", {}).get("sections", ())])):
            if key in l:  # writable ids are permanent once exported
                assert ids(n)[:len(ids(l))] == ids(l), ("ids changed or reordered", l["id"], key)
        if "checkSentences" in l:
            assert [c["answer"] for c in n["checkSentences"]][:5] == [c["answer"] for c in l["checkSentences"]], l["id"]
    order = [l["id"] for l in new if l["id"] in {o["id"] for o in old}]
    assert order == [l["id"] for l in old], "existing lessons were reordered"


# Symbols a lesson explains in its notes, beyond the kana and kanji it drills.
# DAKUTEN: two marks voice a sound. HANDAKUTEN: the small circle. SMALL: half-size kana.
EXPLAINS = {"phrases-first": "、。", "grammar-voicing": ["DAKUTEN", "HANDAKUTEN", "゛", "゜"],
            "grammar-small-kana": ["SMALL"], "vocab-loanwords-1": "ー"}
SMALL = dict(zip("ぁぃぅぇぉっゃゅょァィゥェォッャュョ", "あいうえおつやゆよアイウエオツヤユヨ"))


def strings(l):
    """Every learner-facing string in a lesson."""
    out = [l["chapterGoal"], l["goal"], l["task"], l.get("answer", "")]
    out += [s for item in l["items"] for s in item]
    out += [v for d in l.get("drills", ()) for v in d.values()]
    for ex in l.get("examples", ()):
        out.extend(v for v in ex.values() if isinstance(v, str))
        out.extend(ex["choices"])
    out += [v for use in l.get("usage", ()) for v in use.values()]
    out += l.get("kana", []) + l.get("answerKana", [])
    out += [v for v in l.get("model", {}).values()] + l.get("usageKana", [])
    out += [v for k in l.get("exampleKana", ()) for v in [k["example"], k["solution"]] + k["choices"]]
    c = l.get("grammarChapter")
    if c:
        out += [c["title"], c["subtitle"], c["before"]] + c["intro"] + c["summary"]
        out += [v for t in c["terms"] for v in t.values()]
        for s in c["sections"]:
            out += [s["heading"], s["analogy"], s["pattern"]] + s["body"]
            out += [v for e in s["examples"] for v in e.values()]
        out += [v for m in c["mistakes"] for v in m.values()]
    out += [v for cs in l.get("checkSentences", ()) for v in cs.values()]
    return out


def check_sequence(data):
    """Every Japanese symbol in a lesson must be drilled or explained by then."""
    known, problems = set(), []

    def ok(c):
        if c in known or c == "　":
            return True
        base = unicodedata.normalize("NFD", c)
        if len(base) == 2 and base[1] == "゙" and "DAKUTEN" in known:
            return base[0] in known
        if len(base) == 2 and base[1] == "゚" and "HANDAKUTEN" in known:
            return base[0] in known
        return "SMALL" in known and SMALL.get(c) in known

    for l in data:
        if l["kind"] in KANA_KINDS + ("KANJI",):
            known.update(i[0] for i in l["items"])
        known.update(EXPLAINS.get(l["id"], ()))
        for c in "".join(strings(l)):
            if JAPANESE.match(c) and not ok(c):
                problems.append((l["id"], c))
    return problems


# Words a lesson teaches in its notes, beyond the vocabulary, kanji and grammar items it lists.
WORDS = {
    "vocab-first-words": "あかい",
    "phrases-first": "ええ そう いいえ おいしい すき あそこ ここ",
    "grammar-voicing": "かぎ どこ です か",
    "grammar-describe": "くつ",
    "sentences-first": "いたい",
    "vocab-people-nature": "あの",
    "grammar-small-kana": "きょう きって",
    "sentences-this-is": "わたし がくせい なん はい せんせい",
    "kanji-days-1": "ひ つき みず き",
    "kanji-nature": "かね つち やま かわ ひと",
    "vocab-weekdays": "よう日 土よう日 日よう日",
    "grammar-particles": "たべます",
    "kanji-size-place": "大きい 小さい なか うえ した",
    "vocab-verbs": "みず",
}
# Lessons that drill sounds rather than words: their drill answers may be single syllables.
SOUND_LESSONS = {"grammar-voicing", "grammar-small-kana"}
MASU = ("ません", "ました", "ませんか", "ましょう")


def segments(text, lexicon):
    """True if text, minus spaces and punctuation, splits entirely into known words."""
    text = re.sub(r"[\s　、。]", "", text)
    reach = [True] + [False] * len(text)
    for i in range(len(text)):
        if reach[i]:
            for w in lexicon:
                if text.startswith(w, i):
                    reach[i + len(w)] = True
    return reach[-1]


def check_words(data):
    """Sentences, model answers and drill answers may only use words taught by then."""
    lexicon, problems = set(), []
    for l in data:
        if l["kind"] in ("VOCABULARY", "KANJI", "GRAMMAR"):
            lexicon.update(i[0] for i in l["items"] if not re.search(r"[\s→]", i[0]))
        lexicon.update(WORDS.get(l["id"], "").split())
        lexicon.update(FORMS.get(l["id"], "").split())
        if "たべませんか" in lexicon:  # grammar-masu teaches the polite endings for every ます verb
            lexicon.update(w[:-2] + end for w in list(lexicon) if w.endswith("ます") for end in MASU)
        texts = [i[0] for i in l["items"]] if l["kind"] == "SENTENCES" else []
        texts += [l["answer"].split("   ")[0]] if "answer" in l else []
        texts += [d["answer"] for d in l.get("drills", ())] if l["id"] not in SOUND_LESSONS else []
        texts += [c["answer"] for c in l.get("checkSentences", ())]
        if "grammarChapter" in l and l["id"] not in SOUND_LESSONS:
            c = l["grammarChapter"]
            texts += [e["jp"] for s in c["sections"] for e in s["examples"]]
            texts += [m["right"] for m in c["mistakes"]]
        problems += [(l["id"], "unknown word in", t) for t in texts if not segments(t, lexicon)]
    return problems


# Chapters 08 onward live in generator/n5/, one file per chapter, each lesson with its side tables.
CHAPTER_GOALS.update(n5.CHAPTER_GOALS)
READINGS, ANSWER_READINGS, EXAMPLES, USAGE = dict(READINGS), dict(ANSWER_READINGS), dict(EXAMPLES), dict(USAGE)
CHAPTERS, CHECK_SENTENCES, MODEL_ROMAJI = dict(CHAPTERS), dict(CHECK_SENTENCES), dict(MODEL_ROMAJI)
FORMS = {}  # inflected forms a grammar rule produces for words taught earlier
CORE, HELP = [k for k, t in GRAMMAR_TOPICS.items() if "Reading" not in t["title"]], \
             [k for k, t in GRAMMAR_TOPICS.items() if "Reading" in t["title"]]
for rec in n5.LESSONS:
    id = rec["id"]
    rows = [(jp, en, note) for jp, en, note, _ in rec["items"]]
    drills = [(p, a, h) for p, a, h, _ in rec["drills"]]
    answer = rec["answer"] and rec["answer"][0] + "   " + rec["answer"][1]
    lesson = other(id, rec["title"], rec["kind"], rec["goal"], rows, drills, answer, rec["checkpoint"])
    if rec["task"]:
        lesson["task"] = rec["task"]
    course.append((rec["chapter"], rec["kind"], lesson))
    READINGS[id] = [r for *_, r in rec["items"]]
    ANSWER_READINGS[id] = [r for *_, r in rec["drills"]]
    if rec["usage"]:
        USAGE[id] = rec["usage"]
    if rec["kind"] == "GRAMMAR":
        EXAMPLES[id] = rec["examples"]
        GRAMMAR_TOPICS[id] = dict(rec["topic"])
        CHAPTERS[id] = rec["book"]
        CORE.append(id)
    if rec["checks"]:
        CHECK_SENTENCES[id] = rec["checks"]
    if rec["answer"]:
        MODEL_ROMAJI[id] = rec["answer"][2]
    if rec["words"]:
        WORDS[id] = rec["words"]
    if rec["forms"]:
        FORMS[id] = rec["forms"]
# Study order: the core chapters in course order, then the reading help.
for n, id in enumerate(CORE + HELP):
    t = GRAMMAR_TOPICS[id]
    t["order"] = n
    if id in CORE:
        t["title"] = f"{n + 1}   " + t["title"].split("   ")[-1]


def study_plan(data):
    """n5.PLAN with each stage's chapters expanded to lesson ids; every lesson appears once."""
    plan = [dict(title=st["title"], goal=st["goal"],
                 lessons=[l["id"] for l in data if l["chapter"][:2] in st["chapters"]]) for st in n5.PLAN]
    ids = [i for st in plan for i in st["lessons"]]
    assert ids == [l["id"] for l in data], "the plan must cover every lesson once, in course order"
    assert all(len(st["title"]) <= 30 and len(st["goal"]) <= 75 for st in plan)
    return plan


def kana_paths(kvg_dir):
    out = {}
    for l in lessons():
        if "romaji" in l:
            for ch, _, _ in l["items"]:
                svg = (Path(kvg_dir)/f"{ord(ch):05x}.svg").read_text(encoding="utf-8")
                out[ch] = re.findall(r'<path[^>]* d="([^"]+)"', svg)
    return out


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Validate and export the offline Japanese course.")
    parser.add_argument("kvg_dir", type=Path, nargs="?", help="local KanjiVG kanji directory")
    args = parser.parse_args()
    if args.kvg_dir is not None and not args.kvg_dir.is_dir():
        parser.error("kvg_dir must be an existing directory")
    paths = kana_paths(args.kvg_dir) if args.kvg_dir is not None else None
    data = lessons()
    validate(data)
    target = root/"lessons.json"
    if target.exists():
        check_stable(json.loads(target.read_text(encoding="utf-8")), data)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root/"n5_plan.json").write_text(json.dumps(study_plan(data), ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
    if paths is not None:
        head = ("// Stroke paths extracted from KanjiVG © Ulrich Apel https://kanjivg.tagaini.net/ "
                "CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/\n")
        body = json.dumps(paths, ensure_ascii=False, separators=(",", ": "))
        (root/"kana.js").write_text(head + "const kana=" + body + "\n", encoding="utf-8")
    print(len(data), "lessons,", len({l["chapter"] for l in data}), "chapters,",
          sum(len(l.get("drills", ())) for l in data), "drills")
