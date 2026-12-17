"""Book-style grammar chapters and checkpoint sentence practice for lessons.json.

CHAPTERS[lesson_id] becomes `grammarChapter` on each of the six GRAMMAR lessons:
  id, number (study order 1-6, matching topic.order + 1), part ("core" or "reading-help"),
  title, subtitle, before (what to know first), intro [paragraphs],
  terms [{term, meaning}]: plain definitions, given before the chapter relies on them,
  sections [{id, item, heading, body [paragraphs], analogy, pattern, examples}]:
    item is the index of the lesson item the section explains; analogy and pattern may be "".
    examples [{id, jp, kana, romaji, english, note}]
  mistakes [{id, wrong, right, rightKana, rightRomaji, why}], summary [lines].

CHECK_SENTENCES[lesson_id] becomes `checkSentences` on each chapter checkpoint:
  5 x {id, prompt, answer, kana, romaji, english}. The prompt states the situation and
  the meaning in English only; it never prints a word of the answer.

Authors write jp/answer, romaji and english. The generator adds kana (generator/kana_readings.py)
and proves the kana reads as the romaji. Japanese uses only kana, kanji and words taught by
the lesson's position in the course. Chapters 1 and 2 space words; later chapters do not.
Ids are permanent: never reuse or renumber one, because saved ink may be keyed by it.
"""


def ex(id, jp, romaji, english, note=""):
    return dict(id=id, jp=jp, romaji=romaji, english=english, note=note)


def sec(id, item, heading, body, examples, analogy="", pattern=""):
    return dict(id=id, item=item, heading=heading, body=body, analogy=analogy,
                pattern=pattern, examples=examples)


def mistake(id, wrong, right, romaji, why):
    return dict(id=id, wrong=wrong, right=right, rightRomaji=romaji, why=why)


CHAPTERS = {
    "grammar-voicing": dict(
        id="gc-voicing", number=5, part="reading-help",
        title="Two small marks", subtitle="か → が   さ → ざ",
        before="Know the K, S and T rows of hiragana.",
        intro=[
            "Japanese has fewer letters than sounds. Instead of new letters for g, z and d, "
            "it adds two short strokes, ゛, to the top right of a kana you already know.",
            "Think of ゛ as a switch that makes your voice buzz. Say k, then g, with a hand on "
            "your throat: g buzzes. The shape stays; only the sound changes.",
        ],
        terms=[
            dict(term="kana", meaning="One written sound, like か (ka). Hiragana are the rounded kana."),
            dict(term="voicing mark ゛", meaning="Two short strokes at the top right that make k into g, s into z and t into d."),
        ],
        sections=[
            sec("gc-voicing-s1", 0, "か → が: k becomes g", [
                "Every kana in the K row takes the mark: か き く け こ become が ぎ ぐ げ ご. "
                "Read them ga, gi, gu, ge, go.",
            ], [ex("gc-voicing-s1-e1", "がくせい", "gakusei", "student",
                   "Only the first kana is marked: ga-ku-se-i.")],
                analogy="Same mouth shape, voice switched on.", pattern="か + ゛ = が"),
            sec("gc-voicing-s2", 1, "さ → ざ: s becomes z", [
                "The S row becomes ざ じ ず ぜ ぞ. Notice じ reads ji, just as し reads shi.",
            ], [ex("gc-voicing-s2-e1", "かぜ", "kaze", "wind", "せ (se) with the mark is ぜ (ze).")],
                pattern="さ + ゛ = ざ"),
            sec("gc-voicing-s3", 2, "た → だ: t becomes d", [
                "The T row gives だ, で and ど. ち and つ can take the mark too, but you will "
                "rarely see them.",
            ], [ex("gc-voicing-s3-e1", "でぐち", "deguchi", "exit",
                   "で is て with the mark; ぐ is く with the mark.")],
                pattern="た + ゛ = だ"),
            sec("gc-voicing-s4", 3, "Reading a whole word", [
                "Read a marked word one kana at a time, then blend. In かぎ, か stays plain "
                "and only ぎ buzzes: ka-gi, key.",
            ], [ex("gc-voicing-s4-e1", "かぎ", "kagi", "key", "Without the mark, かき reads kaki.")]),
            sec("gc-voicing-s5", 4, "どこ: asking where", [
                "どこ means where. After a thing, add どこですか to ask politely where it is. "
                "か at the end turns the sentence into a question.",
            ], [ex("gc-voicing-s5-e1", "かさ、どこですか。", "kasa, doko desu ka",
                   "My umbrella, where is it?", "Thing, comma, then どこですか.")]),
        ],
        mistakes=[
            mistake("gc-voicing-m1", "かき", "かぎ", "kagi",
                    "Without the two strokes the second kana reads ki. Key needs ぎ (gi)."),
            mistake("gc-voicing-m2", "どこてすか。", "どこですか。", "doko desu ka",
                    "て without the mark reads te. です starts with で (de)."),
        ],
        summary=[
            "゛ turns k into g, s into z and t into d.",
            "Write the kana first, then the two strokes at its top right.",
            "し with the mark is じ (ji).",
        ],
    ),
    "grammar-describe": dict(
        id="gc-describe", number=2, part="core",
        title="Describe things", subtitle="… が … です",
        before="Know the first hiragana rows and the voicing mark ゛.",
        intro=[
            "A first description needs two parts: the thing, and what it is like. Japanese puts "
            "the thing first and the description last, then ends politely with です.",
            "Picture a shop shelf: first the item, then a sticker saying what it is like. "
            "くつが ちいさいです: shoes, small.",
        ],
        terms=[
            dict(term="particle", meaning="A short word after another word that shows its job. が is a particle."),
            dict(term="describing word", meaning="A word that says what something is like, such as ちいさい. Many end in い."),
            dict(term="polite", meaning="How you speak to strangers, staff or teachers. です makes a sentence polite."),
        ],
        sections=[
            sec("gc-describe-s1", 0, "が points at the thing", [
                "If someone asks which thing is red, name it and add が (ga). Here the umbrella is the answer.",
            ], [ex("gc-describe-s1-e1", "かさが あかいです。", "kasa ga akai desu",
                   "The umbrella is red.", "かさ is the thing; が points at it.")],
                analogy="Imagine choosing from a rack of umbrellas. が singles out the one that answers the question.",
                pattern="thing + が"),
            sec("gc-describe-s2", 1, "です ends politely", [
                "です closes a polite sentence. Its u is nearly silent, so it sounds like dess.",
                "Leave です off and the sentence becomes casual, for friends and family.",
            ], [ex("gc-describe-s2-e1", "おいしいです。", "oishii desu", "It's tasty.",
                   "Polite. Alone, おいしい is casual.")],
                pattern="… + です"),
            sec("gc-describe-s3", 2, "ちいさい: words ending in い", [
                "ちいさい means small. Many describing words end in い, like あかい and おいしい. "
                "They stay the same before です.",
            ], [ex("gc-describe-s3-e1", "かさが ちいさいです。", "kasa ga chiisai desu",
                   "The umbrella is small.")],
                pattern="thing + が + ちいさい + です"),
            sec("gc-describe-s4", 3, "おおきい: a long o", [
                "おおきい is the opposite of ちいさい. Two お in a row make one long o: oo-ki-i.",
            ], [ex("gc-describe-s4-e1", "いえが おおきいです。", "ie ga ookii desu",
                   "The house is big.")],
                analogy="Hold the o like a long note in a song."),
            sec("gc-describe-s5", 4, "たかい: tall or expensive", [
                "たかい means tall for trees and buildings, and expensive for prices. "
                "The situation tells you which.",
            ], [ex("gc-describe-s5-e1", "あかい かさが たかいです。", "akai kasa ga takai desu",
                   "The red umbrella is expensive.", "In a shop, たかい is the price.")]),
        ],
        mistakes=[
            mistake("gc-describe-m1", "がかさ たかいです。", "かさが たかいです。", "kasa ga takai desu",
                    "Put が after かさ to identify which item is expensive."),
            mistake("gc-describe-m2", "おきいです。", "おおきいです。", "ookii desu",
                    "Big needs two お for its long o."),
        ],
        summary=[
            "Thing + が + describing word + です.",
            "が follows the thing; です ends the sentence.",
            "Drop です with friends.",
            "たかい is tall or expensive; context decides.",
        ],
    ),
    "grammar-small-kana": dict(
        id="gc-small-kana", number=6, part="reading-help",
        title="Small kana", subtitle="きゃ  しゅ  ちょ  っ",
        before="Know hiragana up to the Y and W rows.",
        intro=[
            "Some kana are written half size, low in the square. A small kana is not a beat of "
            "its own. It changes the kana in front of it.",
            "Think of it as a little helper leaning on its neighbour: き plus a small ゃ is one "
            "quick sound, kya.",
        ],
        terms=[
            dict(term="beat", meaning="One unit of timing. Each full-size kana takes one beat."),
            dict(term="small kana", meaning="ゃ, ゅ, ょ or っ written half size. They blend or pause instead of adding a sound."),
        ],
        sections=[
            sec("gc-small-kana-s1", 0, "Small ゃ: kya in one beat", [
                "Put a small ゃ after a kana ending in i, such as き, し or ち. The two merge "
                "into one beat: きゃ is kya.",
            ], [ex("gc-small-kana-s1-e1", "きゃ", "kya", "the sound kya",
                   "Full size, きや is two beats: ki-ya.")],
                pattern="き + ゃ = きゃ"),
            sec("gc-small-kana-s2", 1, "Small ゅ: shu", [
                "し with a small ゅ reads shu. Keep ゅ half size and low, or it reads shi-yu.",
            ], [ex("gc-small-kana-s2-e1", "しゅ", "shu", "the sound shu")],
                pattern="し + ゅ = しゅ"),
            sec("gc-small-kana-s3", 2, "Small ょ: cho", [
                "ち with a small ょ reads cho. With the voicing mark, じょ is jo and じゅ is ju.",
            ], [ex("gc-small-kana-s3-e1", "ちょ", "cho", "the sound cho")],
                pattern="ち + ょ = ちょ"),
            sec("gc-small-kana-s4", 3, "きょう: today", [
                "きょう means today. きょ is one beat, then う stretches the o: kyo-u.",
            ], [ex("gc-small-kana-s4-e1", "きょう", "kyou", "today", "きょ + う.")]),
            sec("gc-small-kana-s5", 4, "Small っ: a short pause", [
                "A small っ adds a silent beat and doubles the next sound. きって is kit-te: "
                "pause for a moment before て.",
            ], [ex("gc-small-kana-s5-e1", "きって", "kitte", "stamp",
                   "A full-size つ would read ki-tsu-te.")],
                analogy="Like a breath held before a jump.", pattern="っ + て = tte"),
        ],
        mistakes=[
            mistake("gc-small-kana-m1", "きよう", "きょう", "kyou",
                    "A full-size よ adds a beat: ki-yo-u. Today needs a small ょ."),
            mistake("gc-small-kana-m2", "きつて", "きって", "kitte",
                    "A full-size つ reads tsu. The pause needs a small っ."),
        ],
        summary=[
            "Small ゃ ゅ ょ blend with the kana before them.",
            "Small っ is a pause that doubles the next sound.",
            "Write small kana half size and low.",
        ],
    ),
    "grammar-wa-desu": dict(
        id="gc-name", number=1, part="core",
        title="Name things", subtitle="これ は … です",
        before="Finish hiragana. No grammar is needed first.",
        intro=[
            "The most useful sentence in a new place is 'This is …'. Japanese builds it as "
            "topic, then what it is, then です: これはほんです, this is a book.",
            "は works like a heading on a page. Everything after it is about that heading.",
        ],
        terms=[
            dict(term="particle", meaning="A short word after another word that shows its job. は is a particle."),
            dict(term="noun", meaning="A word for a thing, person or place, such as ほん (book) or えき (station)."),
            dict(term="です", meaning="The polite 'is'. It ends the sentence and makes it polite."),
            dict(term="topic", meaning="What the sentence is about. The particle は marks it."),
        ],
        sections=[
            sec("gc-name-s1", 0, "は marks the topic", [
                "Put は after the topic. As a particle it is written は but read wa.",
                "Use は to describe something already under discussion. Use が to identify which thing answers a question. Both can appear with describing words.",
            ], [ex("gc-name-s1-e1", "えきはあそこです。", "eki wa asoko desu",
                   "The station is over there.", "About the station: over there.")],
                analogy="Like a heading: えきは means 'About the station: …'.",
                pattern="topic + は"),
            sec("gc-name-s2", 1, "X は Y です: X is Y", [
                "Topic, は, a noun, then です means X is Y. です never changes for I, you or it.",
                "When you only name a thing, no particle is needed: りんごです, it's an apple.",
            ], [ex("gc-name-s2-e1", "これはめがねです。", "kore wa megane desu", "These are glasses.")],
                pattern="X は Y です"),
            sec("gc-name-s3", 2, "これ: this, near me", [
                "これ points to something in your hand or right beside you.",
            ], [ex("gc-name-s3-e1", "これはかさです。", "kore wa kasa desu", "This is an umbrella.")],
                analogy="Picture rings around two people: これ is yours, それ the listener's, "
                        "あれ out beyond both.",
                pattern="これは … です"),
            sec("gc-name-s4", 3, "それ: that, near you", [
                "それ points to something near the listener, or to something just mentioned.",
            ], [ex("gc-name-s4-e1", "それはかぎです。", "sore wa kagi desu",
                   "That's a key.", "The key is by the listener.")],
                pattern="それは … です"),
            sec("gc-name-s5", 4, "あれ: that over there", [
                "あれ points to a thing far from you both. あそこ is the matching word for a place.",
                "Add か to the end to ask about it.",
            ], [ex("gc-name-s5-e1", "あれはいえですか。", "are wa ie desu ka",
                   "Is that a house over there?")],
                pattern="あれは … ですか"),
        ],
        mistakes=[
            mistake("gc-name-m1", "これわほんです。", "これはほんです。", "kore wa hon desu",
                    "The topic particle sounds like wa but is always written は."),
            mistake("gc-name-m2", "これはりんごがです。", "これはりんごです。", "kore wa ringo desu",
                    "To say what something is, put the noun straight before です. Nothing goes between."),
        ],
        summary=[
            "X は Y です: X is Y.",
            "Write は, read wa.",
            "これ near me, それ near you, あれ far from both.",
            "Add か at the end to ask.",
        ],
    ),
    "grammar-particles": dict(
        id="gc-connect", number=3, part="core",
        title="Connect words", subtitle="の  も  か  に  を",
        before="Know hiragana, katakana, the number kanji and the days of the week.",
        intro=[
            "Particles are the glue of Japanese. Each comes after a word and tells you its job: "
            "owner, also, question, time or target.",
            "English shows these jobs with word order and words like of, too and on. Japanese "
            "tags each noun instead, like labels on luggage.",
        ],
        terms=[
            dict(term="particle", meaning="A short word after another word that shows its job, such as の or を."),
            dict(term="verb", meaning="An action word, such as たべます (eat). It comes last."),
            dict(term="object", meaning="The thing an action is done to. In 'I eat bread', bread is the object."),
        ],
        sections=[
            sec("gc-connect-s1", 0, "の: of, 's", [
                "A の B means A's B, or the B of A. The owner or the group comes first.",
            ], [ex("gc-connect-s1-e1", "ともだちのカメラ", "tomodachi no kamera",
                   "my friend's camera")],
                analogy="Like an apostrophe-s sitting between two words.", pattern="A の B"),
            sec("gc-connect-s2", 1, "も: also, too", [
                "も replaces は or が to say also. It takes the place of that particle, after "
                "the noun, never at the end.",
            ], [ex("gc-connect-s2-e1", "パンもおいしいです。", "pan mo oishii desu",
                   "The bread is tasty too.")],
                pattern="X も … です"),
            sec("gc-connect-s3", 2, "か: the spoken question mark", [
                "Add か at the end to turn a polite sentence into a question. The word order "
                "stays the same, and the sentence still ends with 。.",
            ], [ex("gc-connect-s3-e1", "あれは山ですか。", "are wa yama desu ka",
                   "Is that a mountain over there?")],
                pattern="… ですか。"),
            sec("gc-connect-s4", 3, "に: at a time", [
                "に marks when something happens: 月よう日に, on Monday. Soon you will also use "
                "it for where you go.",
            ], [ex("gc-connect-s4-e1", "水よう日にパンをたべます。", "suiyoubi ni pan o tabemasu",
                   "On Wednesday I eat bread.")],
                analogy="Like a pin on a calendar.", pattern="time + に"),
            sec("gc-connect-s5", 4, "を: what the action affects", [
                "を follows the object, the thing the verb acts on. Written を, read o.",
                "The verb comes last: object, を, then the verb.",
            ], [ex("gc-connect-s5-e1", "りんごをたべます。", "ringo o tabemasu", "I eat an apple.")],
                pattern="object + を + verb"),
        ],
        mistakes=[
            mistake("gc-connect-m1", "かさのわたし", "わたしのかさ", "watashi no kasa",
                    "The owner comes first. かさのわたし would mean the umbrella's me."),
            mistake("gc-connect-m2", "すしおたべます。", "すしをたべます。", "sushi o tabemasu",
                    "The object particle is read o but always written を."),
        ],
        summary=[
            "の: A's B.  も: also.  か: a question.",
            "に marks a time; を marks the object.",
            "Each particle follows the word it tags.",
            "The verb comes last.",
        ],
    ),
    "grammar-masu": dict(
        id="gc-actions", number=4, part="core",
        title="Talk about actions", subtitle="ます → ました",
        before="Know the particles に and を from Connect words.",
        intro=[
            "Polite verbs end in ます. Change only the ending to say not, did, won't you or "
            "let's. The front of the verb never changes.",
            "Think of the verb as a train: たべ is the engine and the ending is the last "
            "carriage, which you swap.",
        ],
        terms=[
            dict(term="verb", meaning="An action word. Polite verbs end in ます."),
            dict(term="ending", meaning="The last part of a verb. It shows time, a no or an invitation."),
        ],
        sections=[
            sec("gc-actions-s1", 0, "ます: now or later", [
                "たべます means I eat or I will eat. One form covers habits and plans; a time "
                "word makes it clear.",
            ], [ex("gc-actions-s1-e1", "日よう日にケーキをたべます。", "nichiyoubi ni keeki o tabemasu",
                   "I'll eat cake on Sunday.")],
                pattern="たべ + ます"),
            sec("gc-actions-s2", 1, "ません: do not", [
                "Swap ます for ません to say do not or will not.",
            ], [ex("gc-actions-s2-e1", "すしをたべません。", "sushi o tabemasen", "I don't eat sushi.")],
                pattern="たべ + ません"),
            sec("gc-actions-s3", 2, "ました: the past", [
                "Swap ます for ました for something that already happened.",
            ], [ex("gc-actions-s3-e1", "きょう、りんごをたべました。", "kyou, ringo o tabemashita",
                   "Today I ate an apple.")],
                pattern="たべ + ました"),
            sec("gc-actions-s4", 3, "ませんか: a gentle invitation", [
                "Add か to ません and the question becomes a soft invitation: won't you eat? "
                "It leaves the other person free to say no.",
            ], [ex("gc-actions-s4-e1", "パンをたべませんか。", "pan o tabemasen ka",
                   "Would you like some bread?")],
                analogy="Like 'Why don't you…?' in English.", pattern="たべ + ませんか"),
            sec("gc-actions-s5", 4, "ましょう: let's", [
                "ましょう suggests doing something together. It also accepts an invitation: "
                "はい、たべましょう。",
            ], [ex("gc-actions-s5-e1", "大きいケーキをたべましょう。", "ookii keeki o tabemashou",
                   "Let's eat the big cake.")],
                pattern="たべ + ましょう"),
        ],
        mistakes=[
            mistake("gc-actions-m1", "たべますでした。", "たべました。", "tabemashita",
                    "The past is its own ending, ました. Do not add でした to ます."),
            mistake("gc-actions-m2", "パンをたべまん。", "パンをたべません。", "pan o tabemasen",
                    "The not ending is ません, with せ in the middle."),
        ],
        summary=[
            "ます: now or later.  ません: not.  ました: did.",
            "ませんか invites; ましょう says let's.",
            "Only the ending changes.",
        ],
    ),
}


def chk(id, prompt, answer, romaji, english):
    return dict(id=id, prompt=prompt, answer=answer, romaji=romaji, english=english)


CHECK_SENTENCES = {
    "checkpoint-01": [
        chk("checkpoint-01-c1", "Someone asks for the station. You are standing at it. Reply.",
            "えき、ここ。", "eki, koko", "The station? Right here."),
        chk("checkpoint-01-c2", "Tell a friend which house is yours: the red one.",
            "あかい いえ。", "akai ie", "The red house."),
        chk("checkpoint-01-c3", "Asked if your umbrella is red, agree softly that it is.",
            "ええ、あかい。", "ee, akai", "Yes, it's red."),
        chk("checkpoint-01-c4", "A friend says the meal is good. Agree: right, tasty.",
            "そう、おいしい。", "sou, oishii", "Right, it's tasty."),
        chk("checkpoint-01-c5", "Someone is looking for their umbrella. Point far off and tell them.",
            "かさ、あそこ。", "kasa, asoko", "The umbrella? Over there."),
    ],
    "checkpoint-02": [
        chk("checkpoint-02-c1", "Politely describe a kitten: it is small.",
            "ねこが ちいさいです。", "neko ga chiisai desu", "The cat is small."),
        chk("checkpoint-02-c2", "Politely warn a visitor about your dog's size: it is big.",
            "いぬが おおきいです。", "inu ga ookii desu", "The dog is big."),
        chk("checkpoint-02-c3", "At a clinic, politely say your nose hurts.",
            "はなが いたいです。", "hana ga itai desu", "My nose hurts."),
        chk("checkpoint-02-c4", "At dinner, politely praise the fish someone is pointing at.",
            "あのさかなが おいしいです。", "ano sakana ga oishii desu", "That fish is tasty."),
        chk("checkpoint-02-c5", "Your dog has wandered off. Ask politely where it is.",
            "いぬ、どこですか。", "inu, doko desu ka", "The dog, where is it?"),
    ],
    "checkpoint-03": [
        chk("checkpoint-03-c1", "Hand over a letter stamp and say politely what it is.",
            "これはきってです。", "kore wa kitte desu", "This is a stamp."),
        chk("checkpoint-03-c2", "Your friend holds something odd. Ask politely what it is.",
            "それはなんですか。", "sore wa nan desu ka", "What is that?"),
        chk("checkpoint-03-c3", "At a cloakroom, ask politely where your bag is.",
            "かばんはどこですか。", "kaban wa doko desu ka", "Where is my bag?"),
        chk("checkpoint-03-c4", "At a school event, say the teacher is that person.",
            "せんせいはあのひとです。", "sensei wa ano hito desu", "The teacher is that person."),
        chk("checkpoint-03-c5", "Ask politely whether your friend is a student.",
            "ともだちはがくせいですか。", "tomodachi wa gakusei desu ka", "Is your friend a student?"),
    ],
    "checkpoint-04": [
        chk("checkpoint-04-c1", "At a stationery shop, ask if the thing you hold is a notebook.",
            "これはノートですか。", "kore wa nooto desu ka", "Is this a notebook?"),
        chk("checkpoint-04-c2", "Outside a station, point far off: the taxi is there.",
            "タクシーはあそこです。", "takushii wa asoko desu", "The taxi is over there."),
        chk("checkpoint-04-c3", "At a cafe, say politely that the cake is small.",
            "ケーキはちいさいです。", "keeki wa chiisai desu", "The cake is small."),
        chk("checkpoint-04-c4", "At a clothing shop, ask politely whether the necktie is small.",
            "ネクタイはちいさいですか。", "nekutai wa chiisai desu ka", "Is the necktie small?"),
        chk("checkpoint-04-c5", "At a rental counter, point out where the skis are.",
            "スキーはあそこです。", "sukii wa asoko desu", "The skis are over there."),
    ],
    "checkpoint-05": [
        chk("checkpoint-05-c1", "Lost in a new city, ask politely where the hotel is.",
            "ホテルはどこですか。", "hoteru wa doko desu ka", "Where is the hotel?"),
        chk("checkpoint-05-c2", "In a shop, say the camera over there is expensive.",
            "あのカメラはたかいです。", "ano kamera wa takai desu", "That camera is expensive."),
        chk("checkpoint-05-c3", "Asked about hobbies, say politely that you like TV.",
            "テレビがすきです。", "terebi ga suki desu", "I like TV."),
        chk("checkpoint-05-c4", "At a cafe, ask whether the drink in your hand is coffee.",
            "これはコーヒーですか。", "kore wa koohii desu ka", "Is this coffee?"),
        chk("checkpoint-05-c5", "A guest asks for bread. Say it is right here.",
            "パンはここです。", "pan wa koko desu", "The bread is here."),
    ],
    "checkpoint-06": [
        chk("checkpoint-06-c1", "At a restaurant door, say there are six of you.",
            "六人です。", "rokunin desu", "Six people."),
        chk("checkpoint-06-c2", "Write in your planner that you eat cake on Friday.",
            "金よう日にケーキをたべます。", "kin'youbi ni keeki o tabemasu", "I eat cake on Friday."),
        chk("checkpoint-06-c3", "Say that person is a teacher as well.",
            "あの人もせんせいです。", "ano hito mo sensei desu", "That person is a teacher too."),
        chk("checkpoint-06-c4", "Leaving a cafe, ask politely where your umbrella is.",
            "わたしのかさはどこですか。", "watashi no kasa wa doko desu ka", "Where is my umbrella?"),
        chk("checkpoint-06-c5", "Handed a cup on a hike, ask if this is river water.",
            "これは川の水ですか。", "kore wa kawa no mizu desu ka", "Is this river water?"),
    ],
    "checkpoint-07": [
        chk("checkpoint-07-c1", "In your diary, say you read a book on Sunday.",
            "日よう日にほんをよみました。", "nichiyoubi ni hon o yomimashita", "I read a book on Sunday."),
        chk("checkpoint-07-c2", "Tell a friend where the key is: inside the bag.",
            "かぎはかばんの中です。", "kagi wa kaban no naka desu", "The key is in the bag."),
        chk("checkpoint-07-c3", "Invite a friend, gently, to watch TV.",
            "テレビをみませんか。", "terebi o mimasen ka", "Would you like to watch TV?"),
        chk("checkpoint-07-c4", "Say your plan: you are going to the station on Tuesday.",
            "火よう日にえきにいきます。", "kayoubi ni eki ni ikimasu", "I'll go to the station on Tuesday."),
        chk("checkpoint-07-c5", "Tell someone what you bought at the market: a big apple.",
            "大きいりんごをかいました。", "ookii ringo o kaimashita", "I bought a big apple."),
    ],
}


# Romaji for the model sentence in a lesson's `answer` ("Japanese   English"), exported as `model`.
MODEL_ROMAJI = {
    "phrases-first": "ee, oishii",
    "sentences-first": "eki ga ookii desu",
    "sentences-this-is": "watashi wa sensei desu",
    "sentences-days": "watashi wa nichiyoubi ni yama ni ikimasu",
}
