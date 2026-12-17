import QtQuick
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: root
    visible: true
    // The Paper Pro window is 1620x2160 physical at DPR 1, so u is 2 from creation.
    width: 1620; height: 2160
    minimumWidth: 420; minimumHeight: 560
    title: "Japanese Paper   /   Desktop study"
    color: root.paper
    // The destination or toggled state supplies feedback on the panel. A transient
    // pressed color would schedule a second e-paper update on release.
    readonly property bool pressFeedback: Qt.platform.pluginName !== "epaper"
    property int page: 0
    property int chosen: 0
    property bool hiddenModels: false
    property bool helpOpen: false
    property int zoomRow: -1
    // Set by the tablet launcher before it sends the mouse events of a Marker's eraser tail. Read once per
    // gesture, at press: that whole gesture erases instead of writing.
    property bool erasing: false
    property var book: ({})
    // Side of the square ink tiles in pixels. A value larger than the writing area gives one full-size tile,
    // the old single-canvas behaviour, for an A/B on the tablet.
    property int inkTile: 256
    // Cross the QVariant boundary once. Repeated nested reads in QML otherwise
    // convert the entire course and its polylines on each library refresh.
    // The open course's lessons. Japanese comes from `lessons`; any other installed course brings its own.
    readonly property var course: {
        const other = language !== "ja" ? catalog.find(c => c.id === language) : null
        return other ? other.lessons : japaneseLessons
    }
    readonly property var japaneseLessons: typeof courseData !== "undefined" ? courseData.lessons : JSON.parse(JSON.stringify(lessons))
    readonly property var diagrams: typeof courseData !== "undefined" ? courseData.strokes : JSON.parse(JSON.stringify(strokes))
    readonly property var lesson: course[page]
    readonly property var current: lesson.items[chosen]
    readonly property bool kanaPage: lesson.kind === "HIRAGANA" || lesson.kind === "KATAKANA"
    readonly property bool kanjiPage: lesson.kind === "KANJI"
    readonly property int maxStrokes: {
        let n = 1
        for (const item of gridItems) if (diagrams[item[0]]) n = Math.max(n, diagrams[item[0]].length)
        return n
    }
    // Stroke panels per model row and in the zoom strip: the most strokes of any character in the course. A
    // character with fewer strokes hides its spare panels instead of rebuilding them. Rebuilt canvases paint a
    // frame late, which the e-paper panel shows as a second refresh.
    readonly property int panelSlots: {
        let n = 1
        for (const l of course) if (l.kind === "HIRAGANA" || l.kind === "KATAKANA" || l.kind === "KANJI")
            for (const item of l.items) if (diagrams[item[0]]) n = Math.max(n, diagrams[item[0]].length)
        return n
    }
    readonly property color ink: "#212e28"
    readonly property color paper: Qt.platform.pluginName === "epaper" ? "white" : "#fffdf6"
    readonly property color accent: "#a43918"
    readonly property color rule: "#d9dad1"
    // One unit per 810 logical pixels of width, so the Paper Pro at 810x1080 or 1620x2160 scales chrome
    // and type together instead of leaving a fixed-size page in the middle of the screen.
    readonly property real u: Math.max(1, Math.min(width / 810, height / 1080))
    // Read by the tablet trial launcher to place its Exit button in the footer.
    readonly property real gutter: Math.round(Math.max(12, Math.min(28 * u, width * 0.025)))
    readonly property string zoomKey: zoomRow >= 0 ? "z" + page + "-" + zoomRow : ""
    function logSize(when) {
        console.log("Study size " + when + ": window " + width + "x" + height + ", page " + page_.width + "x" + page_.height
                    + ", u " + u + ", dpr " + Screen.devicePixelRatio)
    }
    property bool browsing: typeof inkStore !== "undefined"
    property var progress: ({})
    property var history: ({})
    property var bookmarks: ({})
    function isBookmarked(lessonIndex, row) {
        return bookmarks[course[lessonIndex].id + "/" + row] === true
    }
    function toggleBookmark(lessonIndex, row) {
        const key = course[lessonIndex].id + "/" + row
        const next = Object.assign({}, bookmarks)
        if (next[key]) delete next[key]
        else next[key] = true
        bookmarks = next
        writeState("bookmarks", next)
    }
    function today() {
        const now = new Date()
        return Math.floor(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / 86400000)
    }
    function recordRecall(value) {
        const day = today()
        const prior = history[itemKey]
        let level = 0
        if (value === "known") {
            level = prior && prior.level > 0 ? Math.min(4, prior.level + (prior.day < day ? 1 : 0)) : 1
        }
        const due = day + [0, 1, 3, 7, 21][level]
        history = Object.assign({}, history, { [itemKey]: {day, level, due} })
        writeState("history", history)
        setProgress(value)
    }
    property var queue: []
    property int reviewIndex: -1
    readonly property bool reviewing: reviewIndex >= 0
    // Kana and kanji share the five-row worksheet. A kanji row adds its kana reading to trace.
    readonly property bool grid: (kanaPage || kanjiPage) && !reviewing
    // The rows of the last character worksheet. Held while another page shows, so its rows and their canvases
    // survive a trip to a grammar page or the library and need no fresh, one-frame-late paint on return.
    // Derived from lesson directly: a handler may run before the grid binding has seen the new lesson.
    property var gridItems: []
    function holdGridItems() {
        const kind = lesson.kind
        if ((kind === "HIRAGANA" || kind === "KATAKANA" || kind === "KANJI") && reviewIndex < 0 && gridItems !== lesson.items)
            gridItems = lesson.items
    }
    onLessonChanged: holdGridItems()
    onReviewIndexChanged: holdGridItems()
    // Lesson surfaces. Each has one ink layer named "ink" over its writing region, and its controls sit outside it.
    readonly property bool wordPage: lesson.kind === "VOCABULARY" && !reviewing
    readonly property bool phraseSheet: lesson.kind === "SENTENCES" && !reviewing
    readonly property bool readingPassage: phraseSheet && lesson.id.indexOf("reading-") === 0
    property bool readingQuestions: false
    readonly property bool questionSheet: chapterCheck || (readingPassage && readingQuestions)
    readonly property bool chapterCheck: phraseSheet && !!lesson.checkpoint
    readonly property bool grammarBook: lesson.kind === "GRAMMAR" && !reviewing
    // The phrase sheet shows as many rows as fit. sheetStart is its first row.
    property int sheetStart: 0
    readonly property int sheetRows: phraseSheet ? Math.max(1, phrases.perSheet) : 1
    readonly property string itemKey: lesson.id + "-" + chosen
    // Every key and file below names a layout. A change to a writing region's size or printed model needs a new one,
    // so ink from an earlier layout is never shown on the wrong lines.
    readonly property string sheetKey: reviewing ? "review" : grid ? String(page) : wordPage ? "word-" + itemKey
        : phraseSheet ? (questionSheet ? "question-" : "phr-") + lesson.id + "-" + sheetStart + "-" + sheetRows : grammarBook ? "gram-" + itemKey : "item-" + itemKey
    readonly property string sheetFile: grid ? (kanjiPage ? "kgrid-v1-" : "grid-v2-") + lesson.id
        : wordPage ? "word-v2-" + itemKey
        : phraseSheet ? (chapterCheck ? "check-v1-" : questionSheet ? "reading-check-v1-" : "phrases-v1-") + lesson.id + "-" + sheetStart + "-" + sheetRows
        : grammarBook ? "gram-v1-" + itemKey : "item-v2-" + itemKey
    // v2: the navigation bar shortened the enlarged pad.
    readonly property string zoomFile: "zoom-v2-" + itemKey
    property bool followingPlan: false
    property bool savedPlan: false
    readonly property var planPages: {
        const byId = new Map(course.map((lesson, page) => [lesson.id, page]))
        const pages = []
        for (const stage of library.studyPlan)
            for (const id of stage.lessons)
                if (byId.has(id) && pages.indexOf(byId.get(id)) < 0) pages.push(byId.get(id))
        return pages
    }
    function adjacentPage(delta) {
        if (followingPlan) return planPages[planPages.indexOf(page) + delta] ?? -1
        const n = page + delta
        return n >= 0 && n < course.length ? n : -1
    }
    property int savedPage: 0
    property int savedRow: 0
    property int savedZoom: -1
    property bool initialized: false

    // Tie marks to the exact printed prompts as well as the layout version.
    function sheetIdentity() {
        if (zoomRow >= 0) return current[0]
        if (grid) return lesson.items.map(item => item[0]).join("|")
        if (phraseSheet) return phraseRows.slice(sheetStart, sheetStart + sheetRows).map(r => r.write).join("|")
        if (grammarBook) return current[0] + "|" + bookTrace
        return writtenFor(chosen)
    }
    // What the learner writes for item `row`: the authored spelling. Displayed text may use more kanji
    // (kanji_spelling.py) with its kana above, but traces, ink identity and metrics follow this.
    function writtenFor(row) {
        const w = Array.isArray(lesson.written) ? lesson.written[row] : null
        return typeof w === "string" && w ? w : lesson.items[row] ? String(lesson.items[row][0]) : ""
    }
    function restoreInk(key, file) {
        if (key && !book[key] && typeof inkStore !== "undefined") {
            const saved = readState(file)
            if (saved && saved.prompt === sheetIdentity() && Array.isArray(saved.marks)) {
                book[key] = saved.marks
                for (const surface of [sheet, wordInk, phraseInk, bookInk, zoomInk])
                    if (surface.visible && surface.key === key) surface.refreshPage()
            }
        }
    }
    // The rows of a phrase lesson or chapter check: the Japanese, its kana and romaji beneath, the meaning, and for a
    // check the situation that prompts it. Authored check sentences replace the older mixed drills when present.
    readonly property var phraseRows: {
        if (lesson.kind !== "SENTENCES") return []
        const s = v => typeof v === "string" ? v : ""
        const at = (list, i) => Array.isArray(list) ? s(list[i]) : ""
        if (lesson.checkpoint && Array.isArray(lesson.checkSentences) && lesson.checkSentences.length)
            return lesson.checkSentences.map(c => ({ prompt: s(c.prompt), jp: s(c.answer), kana: s(c.kana),
                                                     romaji: s(c.romaji), english: s(c.english), write: s(c.answer) }))
        if (questionSheet && Array.isArray(lesson.drills))
            return lesson.drills.map((d, i) => ({ prompt: s(d.prompt), jp: s(d.answer), kana: at(lesson.answerKana, i),
                                                  romaji: at(lesson.answerReadings, i), english: "", write: s(d.written || d.answer) }))
        return lesson.items.map((item, i) => ({ prompt: "", jp: s(item[0]), kana: at(lesson.kana, i),
                                                romaji: at(lesson.readings, i), english: s(item[1]), write: writtenFor(i) }))
    }
    // The rows of a chapter check whose eye is open: the answer, its reading and its trace show together.
    property var shownRows: ({})
    function revealed(row) { return !questionSheet || shownRows[row] === true }
    function toggleRow(row) {
        chosen = row
        shownRows = Object.assign({}, shownRows, { [row]: !shownRows[row] })
        remember()
    }
    function turnSheet(start) {
        showSheet(start)
        chosen = sheetStart
        remember()
    }
    function showSheet(start) {
        const n = phraseRows.length
        sheetStart = Math.max(0, Math.min(Math.max(0, n - 1), start))
        restoreInk(sheetKey, sheetFile)
    }
    // Later, so the keys that depend on sheetRows are already up to date.
    onSheetRowsChanged: Qt.callLater(() => { if (phraseSheet) showSheet(Math.floor(sheetStart / sheetRows) * sheetRows) })
    function str(v) { return typeof v === "string" ? v : "" }
    function textList(v) { return Array.isArray(v) ? v.filter(x => typeof x === "string" && x) : str(v) ? [v] : [] }
    // The authored chapter for a grammar lesson, when the course has one.
    readonly property var grammarChapter: lesson.grammarChapter && typeof lesson.grammarChapter === "object" ? lesson.grammarChapter : null
    function bookExample(e) {
        return { jp: str(e && (e.jp || e.example)), write: str(e && e.written) || str(e && (e.jp || e.example)),
                 kana: str(e && e.kana), romaji: str(e && (e.romaji || e.reading)),
                 english: str(e && (e.english || e.meaning)), note: str(e && (e.note || (typeof e.parts === "string" ? e.parts : ""))) }
    }
    // The sections shown for item `row`: those the chapter assigns to it, else its share in order. Without a chapter,
    // one section is made from the item, its note and its worked example.
    function bookSections(row) {
        const all = grammarChapter && Array.isArray(grammarChapter.sections) ? grammarChapter.sections.filter(x => x && typeof x === "object") : []
        if (all.length) {
            const n = lesson.items.length
            const tagged = all.some(x => Number.isInteger(x.item))
            const mine = all.filter((x, i) => tagged ? x.item === row : Math.min(n - 1, Math.floor(i * n / all.length)) === row)
            return mine.map(x => ({ heading: str(x.heading), pattern: str(x.pattern), body: textList(x.body), analogy: str(x.analogy),
                                    examples: (Array.isArray(x.examples) ? x.examples : []).map(bookExample).filter(e => e.jp) }))
        }
        const item = lesson.items[row], e = lesson.examples ? lesson.examples[row] : null
        const said = lesson.readings ? str(lesson.readings[row]) : ""
        return [{ heading: item[0] + (said ? "   " + said : "") + "   ·   " + item[1], pattern: "",
                  body: textList(e && e.rule).concat(textList(item[2])), analogy: "",
                  examples: e && e.example ? [bookExample(e)] : [] }]
    }
    readonly property var bookMistakes: {
        const m = grammarChapter ? grammarChapter.mistakes : null
        return (Array.isArray(m) ? m : m ? [m] : []).map(x => typeof x === "string" ? x : x && typeof x === "object"
            ? [x.wrong ? "✗  " + x.wrong : "", x.right ? "✓  " + x.right : "", str(x.why || x.note)].filter(Boolean).join("\n") : "").filter(Boolean)
    }
    readonly property var bookSummary: grammarChapter ? textList(grammarChapter.summary) : []
    // The Japanese printed pale on a grammar page's first writing line: the section's first example.
    readonly property string bookTrace: {
        if (lesson.kind !== "GRAMMAR") return ""
        for (const x of bookSections(chosen)) if (x.examples.length) return x.examples[0].write
        return ""
    }
    // Pairs each piece of Japanese with its romaji, when both split at spaces and punctuation into the same number of
    // pieces. Otherwise empty, and the romaji goes on its own line beneath the whole sentence.
    function rubyPairs(jp, romaji) {
        const pieces = String(jp || "").replace(/([、。？！?!])(?=\S)/g, "$1 ").split(/\s+/).filter(Boolean)
        const sounds = String(romaji || "").split(/\s+/).filter(Boolean)
        if (!pieces.length || pieces.length !== sounds.length || pieces.length === 1) return []
        return pieces.map((p, i) => ({ jp: p, ro: sounds[i] }))
    }
    // The authored kana spelling of a row, for kanji and words that contain kanji.
    function kanaFor(row) {
        return Array.isArray(lesson.kana) && typeof lesson.kana[row] === "string" ? lesson.kana[row] : ""
    }
    function remember() {
        if (!initialized || reviewing) return
        if (!progress[itemKey]) setProgress("seen")
        if (exploring) return
        savedPage = page
        savedRow = chosen
        savedZoom = zoomRow
        savedPlan = followingPlan
        if (typeof inkStore !== "undefined")
            writeState("position", { id: lesson.id, row: chosen, zoom: zoomRow, plan: followingPlan })
    }
    function setProgress(value) {
        progress = Object.assign({}, progress, { [itemKey]: value })
        if (typeof inkStore !== "undefined") writeState("progress", progress)
    }
    property bool exploring: false
    property bool summaryOpen: false
    property string practiceMode: ""
    property int correct: 0
    property int practiceOrigin: 0
    readonly property var example: lesson.examples ? lesson.examples[chosen] : null
    readonly property string reading: lesson.readings ? lesson.readings[chosen] : (lesson.romaji ? lesson.romaji[chosen] : "")
    readonly property string answerReading: lesson.answerReadings ? lesson.answerReadings[chosen] : reading
    property bool comparing: false
    readonly property bool readingKind: lesson.kind === "GRAMMAR" || lesson.kind === "VOCABULARY" || lesson.kind === "SENTENCES"
    readonly property var usage: lesson.usage && lesson.usage[chosen] ? lesson.usage[chosen] : null
    // The one worked example shown under the item, whichever schema it came from.
    readonly property var shown: {
        const e = example, s = usage
        const text = v => typeof v === "string" ? v : ""
        if (e && e.example) return { focus: text(e.focus), jp: text(e.example), romaji: text(e.reading), english: text(e.meaning), parts: e.parts }
        if (s && s.jp) return { focus: text(s.focus), jp: text(s.jp), kana: lesson.usageKana ? text(lesson.usageKana[chosen]) : "", romaji: text(s.romaji), english: text(s.english), parts: s.parts }
        return null
    }
    // A two-way question for a pattern, only when both answers and the right one are given.
    readonly property var quiz: example && Array.isArray(example.choices) && example.choices.length === 2
                                && (example.correct === 0 || example.correct === 1) ? example : null
    // The answer picked on the reading page. It is feedback only and never counts toward progress.
    property int picked: -1
    onChosenChanged: picked = -1
    onPageChanged: { picked = -1; readingQuestions = false; sheetStart = 0; shownRows = {} }
    function choose(i) { if (quiz && picked < 0) picked = i }
    function escaped(s) {
        return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    }
    // Japanese with its focus underlined in the accent colour, for a StyledText label.
    function marked(text, focus) {
        text = String(text || "")
        const at = focus ? text.indexOf(focus) : -1
        if (at < 0) return escaped(text)
        return escaped(text.slice(0, at)) + "<font color=\"" + accent + "\"><u>" + escaped(focus) + "</u></font>"
               + escaped(text.slice(at + focus.length))
    }
    // Word-by-word pieces as {jp, gloss} from a list of strings ("かぞく = family"), [jp, gloss...] pairs or
    // {jp, romaji, english} objects, dropping anything empty. A plain string is prose and is shown as written.
    function partList(parts) {
        if (!Array.isArray(parts)) return []
        const out = []
        for (const p of parts) {
            let jp = "", gloss = ""
            if (typeof p === "string") {
                const m = p.match(/^(.*?)\s+(?:=|–|—|:)\s+(.*)$/)
                jp = m ? m[1] : p; gloss = m ? m[2] : ""
            } else if (Array.isArray(p)) {
                jp = String(p[0] || ""); gloss = p.slice(1).filter(v => v).join("  ·  ")
            } else if (p && typeof p === "object") {
                jp = String(p.jp || p.text || p.part || "")
                gloss = [p.romaji || p.reading, p.english || p.meaning || p.gloss].filter(v => v).join("  ·  ")
            }
            jp = jp.trim(); gloss = String(gloss).trim()
            if (jp || gloss) out.push({ jp, gloss })
        }
        return out
    }
    function toggleModels() {
        helpOpen = false
        hiddenModels = !hiddenModels
        comparing = false
    }
    function assess(value) {
        if (reviewing) { rate(value); return }
        if (!comparing || hiddenModels) return
        recordRecall(value)
        comparing = false
    }
    property int practiceOffset: 0
    readonly property var drill: lesson.drills && lesson.drills[chosen] ? lesson.drills[chosen] : null
    readonly property string question: kanaPage ? "Write “" + current[1] + "” in " + lesson.kind.toLowerCase()
                                                : drill ? drill.prompt : current[1]
    readonly property string expected: drill ? drill.answer : current[0]
    readonly property string practiceTitle: ({ quick: "Quick practice", missed: "Review",
                                               checkpoint: "Chapter check" })[practiceMode] || "Practice"
    function endPractice() {
        summaryOpen = false
        reviewIndex = -1
        practiceMode = ""
        queue = []
        delete book.review
        hiddenModels = false
        comparing = false
        helpOpen = false
        picked = -1
    }
    function goHome(destination = "home") {
        endPractice()
        exploring = false
        zoomRow = -1
        page = savedPage
        chosen = savedRow
        library.reset(destination)
        browsing = true
    }
    function backToList() {
        if (library.view === "home") { goHome(); return }
        endPractice()
        exploring = false
        zoomRow = -1
        page = savedPage
        chosen = savedRow
        browsing = true
    }
    function openLesson(n, row, preview = false) { enterLesson(n, row, preview, false) }
    function openPlanLesson(n) { enterLesson(n, 0, false, true) }
    function enterLesson(n, row, preview, fromPlan) {
        readingQuestions = false
        followingPlan = fromPlan
        endPractice()
        exploring = preview
        zoomRow = -1
        page = n
        chosen = row
        browsing = false
        shownRows = {}
        // A chapter check opens as one sheet of sentences, never as a graded run of prompts.
        if (phraseSheet) showSheet(Math.floor(row / sheetRows) * sheetRows)
        else restoreInk(sheetKey, sheetFile)
        remember()
    }
    function exploreItem(n, row) { openLesson(n, row, true) }
    function resumeStudy() {
        const z = savedZoom
        enterLesson(savedPage, savedRow, false, savedPlan && planPages.includes(savedPage))
        if (z >= 0 && (grid || kanjiPage)) openZoom(z)
    }
    function practice(items, mode) {
        if (!items.length) return
        closeProfiles()
        summaryOpen = false
        practiceOrigin = page
        comparing = false
        practiceMode = mode
        correct = 0
        queue = items
        showPrompt(0)
    }
    function practicePool() {
        const groups = { again: [], seen: [], known: [], due: [] }
        const day = today()
        for (let i = 0; i < course.length; ++i) {
            const l = course[i]
            for (let j = 0; j < l.items.length; ++j) {
                const k = l.id + "-" + j
                const status = progress[k]
                if (status === "known" && history[k] && history[k].due <= day) groups.due.push([i, j])
                else if (groups[status]) groups[status].push([i, j])
            }
        }
        groups.due.sort((a,b) => history[course[a[0]].id + "-" + a[1]].due - history[course[b[0]].id + "-" + b[1]].due)
        return groups
    }
    function startReview() {
        const groups = practicePool()
        practice(groups.again.concat(groups.due).slice(0, 8), "missed")
    }
    function quickPractice() {
        const groups = practicePool()
        const pool = []
        for (const group of [groups.again, groups.due, groups.seen, groups.known])
            for (let i = 0; i < group.length; ++i) pool.push(group[(practiceOffset + i) % group.length])
        for (let i = 0; pool.length < 5 && i < course[savedPage].items.length; ++i)
            if (!pool.some(pair => pair[0] === savedPage && pair[1] === i)) pool.push([savedPage, i])
        practiceOffset++
        practice(pool.slice(0, 5), "quick")
    }
    function showPrompt(i) {
        if (i >= queue.length) {
            if (practiceMode === "missed") { goHome(); return }
            summaryOpen = true
            browsing = true
            helpOpen = false
            book.review = []
            return
        }
        reviewIndex = i
        page = queue[i][0]
        chosen = queue[i][1]
        book.review = []
        hiddenModels = true
        helpOpen = false
        browsing = false
        sheet.refreshPage()
    }
    function retryPractice() {
        summaryOpen = false
        correct = 0
        showPrompt(0)
    }
    function leavePractice() {
        backToList()
    }
    function continueCourse() {
        const next = practiceOrigin + 1
        if (exploring || next >= course.length) { backToList(); return }
        if (course[next].chapter !== course[practiceOrigin].chapter) library.reset()
        openLesson(next, 0)
    }
    // Moves on in a practice run without recording a grade.
    function nextPrompt() { if (reviewing && !summaryOpen) showPrompt(reviewIndex + 1) }
    function rate(value) {
        if (!reviewing || hiddenModels || summaryOpen) return
        recordRecall(value)
        if (value === "known") correct++
        showPrompt(reviewIndex + 1)
    }
    function selectItem(row) {
        comparing = false
        // A new word or pattern is read before it is written.
        if (readingKind && !reviewing) hiddenModels = false
        chosen = row
        helpOpen = false
        restoreInk(sheetKey, sheetFile)
        remember()
    }
    function moveTo(n) {
        if (followingPlan && library.view === "planLessons") {
            const stage = library.studyPlan.findIndex(group => group.lessons.includes(course[n].id))
            if (stage >= 0 && stage !== library.planStage) library.openPlanStage(stage)
        }
        enterLesson(n, 0, exploring, followingPlan)
    }
    function openZoom(row) {
        comparing = false
        chosen = row
        helpOpen = false
        zoomRow = row
        restoreInk(zoomKey, zoomFile)
        remember()
    }
    function closeZoom() {
        zoomRow = -1
        if (kanjiPage) restoreInk(sheetKey, sheetFile)
        remember()
    }

    // One learner per tablet. Their saves use the unprefixed keys the first learner always had; keys written by
    // the retired second learner ("second-*") stay in the store untouched and unread.
    property bool profilesOpen: false
    property bool setupOpen: false
    property bool editingName: false
    property string learnerName: ""
    readonly property string profileName: learnerName || "Learner"
    // Courses. Only Japanese has content in this build; the list is data so another course can be added later.
    // An optional `courseCatalog` context property installs more courses: [{ id, name, native, level, sample,
    // lessons }]. None ships in this build.
    readonly property var catalog: {
        const extra = typeof courseData !== "undefined" ? courseData.courseCatalog : typeof courseCatalog === "undefined" ? [] : JSON.parse(JSON.stringify(courseCatalog))
        return Array.isArray(extra) ? extra.filter(c => c && typeof c.id === "string" && /^[a-z]{2,8}$/.test(c.id)
                                                   && c.id !== "ja" && Array.isArray(c.lessons) && c.lessons.length) : []
    }
    readonly property var languages: [
        { id: "ja", name: "Japanese", native: "日本語", level: "N5 starter", sample: "あいうえお", available: true }
    ].concat(catalog.map(c => ({ id: c.id, name: String(c.name || c.id), native: String(c.native || ""),
                                 level: String(c.level || ""), sample: String(c.sample || ""), available: true })))
    property var enrolled: ["ja"]
    property string language: "ja"
    readonly property var currentLanguage: languages.find(l => l.id === language) || languages[0]
    function languageById(id) { return languages.find(l => l.id === id && l.available) || null }
    function saveCourses() { writeState("courses", { enrolled: enrolled, current: language }) }
    function enrollLanguage(id) {
        if (!languageById(id)) return
        if (enrolled.indexOf(id) < 0) enrolled = enrolled.concat([id])
        switchLanguage(id)
    }
    // Each course keeps its own progress, bookmarks, position and ink; switching closes the open exercise first.
    function switchLanguage(id) {
        if (enrolled.indexOf(id) < 0 || !languageById(id)) return
        if (id === language) { saveCourses(); return }
        closeProfiles()
        endPractice()
        exploring = false
        zoomRow = -1
        page = 0
        chosen = 0
        book = {}
        language = id
        saveCourses()
        loadCourse()
        goHome()
        sheet.requestPaint()
        zoomInk.requestPaint()
    }
    function cancelRename() {
        setupOpen = false
        editingName = false
    }
    function editName() {
        editingName = true
        setupOpen = true
    }
    // Onboarding ends by choosing a course; a rename passes no course. Other fields in "setup" are kept.
    function finishSetup(name, languageId) {
        learnerName = String(name || "").trim().slice(0, 24)
        const prior = readState("setup")
        writeState("setup", Object.assign({}, prior && typeof prior === "object" ? prior : {}, { name: learnerName }))
        if (languageId) enrollLanguage(languageId)
        setupOpen = false
        editingName = false
    }
    function showLibrary() {
        closeProfiles()
        goHome("library")
    }
    // Name and enrolment are global. Everything else belongs to the open course: Japanese keeps the unprefixed
    // keys it always had, another course prefixes them with its id.
    function stateKey(key) {
        return key === "setup" || key === "courses" || language === "ja" ? key : "course-" + language + "-" + key
    }
    function readState(key) {
        if (typeof inkStore === "undefined") return null
        return inkStore.load(stateKey(key))
    }
    function writeState(key, value) {
        if (typeof inkStore === "undefined") return
        inkStore.save(stateKey(key), value)
    }
    function openProfiles() {
        if (!browsing) goHome()
        profilesOpen = true
    }
    function closeProfiles() { profilesOpen = false }
    function browseKind(kind) {
        closeProfiles()
        library.openKind(kind)
    }
    // The fixed bottom bar. Each destination leaves the open exercise the way Home always has.
    // Space the bar takes from the bottom of the window: the old 80-unit Exit band, or more where the bar's
    // minimum touch size makes it taller than that.
    readonly property real navInset: Math.max(Math.round(80 * Math.min(u, height / 1080, width / 810)),
                                              Math.ceil(height - navBar.y) + 4)
    readonly property string navCurrent: setupOpen ? "" : profilesOpen ? "profile"
        : browsing && !summaryOpen ? (library.view === "home" ? "home" : "library") : ""
    // Which screen is showing. The tablet launcher tracks page changes to restore native page rendering, so the
    // previous page does not stay faintly visible under fast pen refresh. It must not change while writing: list page,
    // overlay and library navigation here (a tap that replaces what is drawn), never ink, row taps on worksheets,
    // reveals or quiz picks. New views or view state, in Library.qml too, belong here.
    readonly property string screenKey: [setupOpen, setupPage.item ? setupPage.item.step : "", editingName,
        profilesOpen, summaryOpen, browsing, page, zoomRow, helpOpen, comparing, hiddenModels, exploring, reviewIndex,
        practiceMode, readingQuestions, sheetStart, (grid && !helpOpen) || phraseSheet ? "" : chosen,
        library.view, library.level, library.chapterIndex, library.kind, library.filter, library.sheet,
        library.planStage, library.grammarGuide].join("|")
    // Honest course progress: a lesson counts once any of its items has been opened. Nothing here claims mastery.
    function lessonVisited(i) {
        const l = course[i]
        for (let row = 0; row < l.items.length; row++) if (progress[l.id + "-" + row]) return true
        return false
    }
    readonly property var visited: { const out = []; for (let i = 0; i < course.length; i++) out.push(lessonVisited(i)); return out }
    readonly property int visitedCount: visited.filter(v => v).length
    function navHome() { closeProfiles(); goHome() }
    function navLibrary() { showLibrary() }
    function showSaved() {
        closeProfiles()
        goHome()
        library.showSaved()
    }
    function navProfile() { openProfiles() }
    // Leaves Study. The tablet launcher finishes the session when the application quits.
    function exitApp() { Qt.quit() }
    // The learner, then the open course's state.
    function loadProfile() {
        page = 0
        chosen = 0
        const setup = readState("setup")
        const courses = readState("courses")
        learnerName = setup && typeof setup.name === "string" ? setup.name : ""
        editingName = false
        // Saves from before course choice existed were all Japanese. A course no longer installed is skipped.
        const picked = courses && Array.isArray(courses.enrolled)
            ? courses.enrolled.filter(id => typeof id === "string" && languageById(id)) : []
        enrolled = picked.length ? picked : ["ja"]
        language = courses && enrolled.indexOf(courses.current) >= 0 ? courses.current : enrolled[0]
        loadCourse()
        // Existing learners go straight to their bookmark.
        setupOpen = typeof inkStore !== "undefined" && !setup && !courses && !readState("position")
                    && !Object.keys(progress).length && !Object.keys(history).length
    }
    function loadCourse() {
        bookmarks = readState("bookmarks") || {}
        history = readState("history") || {}
        progress = readState("progress") || {}
        savedPage = 0
        savedRow = 0
        savedZoom = -1
        savedPlan = false
        const pos = readState("position")
        if (pos) {
            const n = course.findIndex(l => l.id === pos.id)
            if (n >= 0 && Number.isInteger(pos.row) && pos.row >= 0 && pos.row < course[n].items.length) {
                savedPage = n
                savedPlan = pos.plan === true
                savedRow = pos.row
                savedZoom = pos.zoom === pos.row ? pos.row : -1
            }
        }
        page = savedPage
        chosen = savedRow
    }
    Component.onCompleted: {
        logSize("created")
        loadProfile()
        holdGridItems()
        initialized = true
    }
    Loader {
        id: setupPage
        anchors.fill: parent
        z: 100
        active: root.setupOpen
        sourceComponent: Component { Welcome { host: root } }
    }
    component Label: Text { color: root.ink; font.pixelSize: Math.round(15 * root.u) }
    // Small capitals line that names a section of a page.
    component Kicker: Text {
        color: "#9b432b"; font.pixelSize: Math.round(12 * root.u); font.bold: true; font.letterSpacing: 1.4
    }
    // Japanese with its romaji directly beneath, piece over piece when they pair up. Kana shows above when the Japanese
    // has kanji, and the meaning below.
    component Ruby: Column {
        id: ruby
        property string jp
        property string romaji
        property string kana
        property string english
        property real size: Math.round(30 * root.u)
        readonly property var pairs: root.rubyPairs(jp, romaji)
        spacing: Math.round(2 * root.u)
        Label {
            visible: ruby.kana !== "" && ruby.kana !== ruby.jp
            width: ruby.width; wrapMode: Text.Wrap
            font.pixelSize: Math.round(ruby.size * 0.5); color: "#60685e"
            text: ruby.kana
        }
        Flow {
            visible: ruby.pairs.length > 0
            width: ruby.width
            spacing: Math.round(ruby.size * 0.3)
            Repeater {
                model: ruby.pairs
                Column {
                    required property var modelData
                    Label { anchors.horizontalCenter: parent.horizontalCenter; font.pixelSize: ruby.size; text: modelData.jp }
                    Label { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.ro
                            font.family: "Georgia"; font.italic: true; color: "#914127"; font.pixelSize: Math.round(ruby.size * 0.55) }
                }
            }
        }
        Label {
            visible: !ruby.pairs.length
            width: ruby.width; wrapMode: Text.Wrap
            font.pixelSize: ruby.size; text: ruby.jp
        }
        Label {
            visible: !ruby.pairs.length && text !== ""
            width: ruby.width; wrapMode: Text.Wrap
            font.family: "Georgia"; font.italic: true; color: "#914127"; font.pixelSize: Math.round(ruby.size * 0.55)
            text: ruby.romaji
        }
        Label {
            visible: text !== ""
            width: ruby.width; wrapMode: Text.Wrap
            font.pixelSize: Math.round(Math.max(15 * root.u, ruby.size * 0.55)); color: "#49574f"
            text: ruby.english
        }
    }
    // One answer of a two-way question. After a pick the right answer gets a heavy frame and a tick, a wrong pick a
    // cross, and the other answer fades. Nothing can be picked twice.
    component Choice: Rectangle {
        id: choiceBox
        property int which
        readonly property bool settled: root.picked >= 0
        readonly property bool isRight: root.quiz ? root.quiz.correct === which : false
        readonly property string answer: root.quiz ? String(root.quiz.choices[which] || "") : ""
        implicitHeight: Math.round(76 * root.u)
        color: root.paper; radius: Math.round(6 * root.u)
        border.color: settled && !isRight && root.picked !== which ? root.rule : root.ink
        border.width: Math.round((settled && isRight ? 3 : 1.5) * root.u)
        Text {
            anchors.fill: parent; anchors.margins: Math.round(10 * root.u)
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            fontSizeMode: Text.Fit; minimumPixelSize: Math.round(14 * root.u); font.pixelSize: Math.round(28 * root.u)
            color: choiceBox.settled && !choiceBox.isRight && root.picked !== choiceBox.which ? "#a9aea4" : root.ink
            text: (choiceBox.settled && choiceBox.isRight ? "✓  " : choiceBox.settled && root.picked === choiceBox.which ? "✗  " : "")
                  + choiceBox.answer
        }
        MouseArea { anchors.fill: parent; enabled: !choiceBox.settled; cursorShape: Qt.PointingHandCursor; onClicked: root.choose(choiceBox.which) }
    }
    // Borderless text control, underlined so it reads as tappable on e-paper. `dark` is the one filled primary
    // action on a row. The whole padded box takes the tap, so the target stays large without drawing a frame.
    component Btn: Item {
        id: btn
        property string caption
        property bool dark: false
        signal hit()
        implicitHeight: Math.round(42 * root.u); implicitWidth: txt.implicitWidth + Math.round((dark ? 34 : 22) * root.u)
        width: implicitWidth; height: implicitHeight
        Rectangle { anchors.fill: parent; radius: Math.round(6 * root.u); visible: btn.dark; color: btn.enabled ? "#213c32" : "#a9aea4" }
        Label { id: txt; anchors.centerIn: parent; text: btn.caption
                color: btn.dark ? "white" : btn.enabled ? root.ink : "#a9aea4"
                font.pixelSize: Math.round(16 * root.u); font.bold: true; font.underline: !btn.dark && btn.enabled }
        MouseArea { id: mouse; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: btn.hit() }
    }
    // Square icon control, drawn with lines so it needs no symbol font on the tablet. Same height as Btn, so rows
    // that swap a caption for an icon keep their size. `on` fills the bookmark and crosses out the eye.
    component IconBtn: Item {
        id: icon
        property string name
        property bool on: false
        property bool dark: false
        signal hit()
        implicitWidth: Math.round(42 * root.u); implicitHeight: Math.round(42 * root.u)
        width: implicitWidth; height: implicitHeight
        Rectangle { anchors.fill: parent; radius: Math.round(6 * root.u); visible: icon.dark; color: icon.enabled ? "#213c32" : "#a9aea4" }
        Canvas {
            id: glyph
            anchors.centerIn: parent
            width: Math.round(26 * root.u); height: width
            readonly property color tone: icon.dark ? "white" : icon.enabled ? root.ink : "#b8bcb3"
            onToneChanged: requestPaint()
            Connections { target: icon; function onNameChanged() { glyph.requestPaint() } function onOnChanged() { glyph.requestPaint() } }
            onPaint: {
                const c = getContext("2d"), w = width, h = height
                c.reset()
                c.strokeStyle = tone; c.fillStyle = tone
                c.lineWidth = Math.max(1.5, w * 0.09); c.lineCap = "round"; c.lineJoin = "round"
                c.beginPath()
                const n = icon.name
                if (n === "back" || n === "prev") { c.moveTo(w * .64, h * .16); c.lineTo(w * .3, h * .5); c.lineTo(w * .64, h * .84) }
                else if (n === "next") { c.moveTo(w * .36, h * .16); c.lineTo(w * .7, h * .5); c.lineTo(w * .36, h * .84) }
                else if (n === "up") { c.moveTo(w * .16, h * .64); c.lineTo(w * .5, h * .3); c.lineTo(w * .84, h * .64) }
                else if (n === "down") { c.moveTo(w * .16, h * .36); c.lineTo(w * .5, h * .7); c.lineTo(w * .84, h * .36) }
                else if (n === "close") { c.moveTo(w * .2, h * .2); c.lineTo(w * .8, h * .8); c.moveTo(w * .8, h * .2); c.lineTo(w * .2, h * .8) }
                else if (n === "finish") { c.moveTo(w * .14, h * .52); c.lineTo(w * .4, h * .78); c.lineTo(w * .88, h * .22) }
                else if (n === "eye") {
                    c.moveTo(w * .06, h * .5); c.quadraticCurveTo(w * .5, h * .06, w * .94, h * .5)
                    c.quadraticCurveTo(w * .5, h * .94, w * .06, h * .5)
                    c.moveTo(w * .64, h * .5); c.arc(w * .5, h * .5, w * .14, 0, Math.PI * 2)
                    if (icon.on) { c.moveTo(w * .14, h * .86); c.lineTo(w * .86, h * .14) }
                } else if (n === "bookmark") {
                    c.moveTo(w * .24, h * .08); c.lineTo(w * .76, h * .08); c.lineTo(w * .76, h * .92)
                    c.lineTo(w * .5, h * .7); c.lineTo(w * .24, h * .92); c.closePath()
                    if (icon.on) c.fill()
                } else if (n === "help") {
                    c.arc(w * .5, h * .5, w * .42, 0, Math.PI * 2)
                    c.moveTo(w * .36, h * .38); c.quadraticCurveTo(w * .38, h * .2, w * .52, h * .22)
                    c.quadraticCurveTo(w * .68, h * .26, w * .64, h * .4); c.quadraticCurveTo(w * .6, h * .5, w * .5, h * .54); c.lineTo(w * .5, h * .62)
                    c.moveTo(w * .5, h * .76); c.lineTo(w * .5, h * .77)
                } else if (n === "expand") {
                    c.moveTo(w * .12, h * .38); c.lineTo(w * .12, h * .12); c.lineTo(w * .38, h * .12)
                    c.moveTo(w * .62, h * .12); c.lineTo(w * .88, h * .12); c.lineTo(w * .88, h * .38)
                    c.moveTo(w * .88, h * .62); c.lineTo(w * .88, h * .88); c.lineTo(w * .62, h * .88)
                    c.moveTo(w * .38, h * .88); c.lineTo(w * .12, h * .88); c.lineTo(w * .12, h * .62)
                } else if (n === "resume") { c.moveTo(w * .28, h * .14); c.lineTo(w * .82, h * .5); c.lineTo(w * .28, h * .86); c.closePath(); c.fill() }
                c.stroke()
            }
        }
        ActionSemantics {
            anchors.fill: parent
            label: icon.name === "bookmark" ? (icon.on ? "Remove bookmark" : "Bookmark")
                 : icon.name === "eye" ? (icon.on ? "Reveal" : "Hide") : icon.name
            onActivated: if (icon.enabled) icon.hit()
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: icon.hit() }
    }
    // Free-hand ink stored per key in book, as strokes of [x, y] points relative to the surface so it survives
    // resizing. The surface is a grid of small Canvas tiles at integer offsets, each drawing in surface pixels,
    // so a pen move or an eraser step repaints and re-uploads only the tiles its padded box meets, never one
    // full-size texture. A pen move queues its new segment on those tiles, batched until their next paint.
    // An eraser gesture (root.erasing at press) cuts every stroke where its swept circle crosses it, keeping
    // the pieces on either side, and repaints only the erased patch of each tile it meets. A whole-tile paint
    // (resize, key change, requestPaint) redraws that tile from book.
    component InkCanvas: Item {
        id: inkCanvas
        readonly property bool writingSurface: true
        property string key
        // The saved-state file for this surface's ink. Empty: the ink stays in memory only.
        property string file
        readonly property real lineW: 3 * root.u
        // Reach of a stroke beyond its points, shared by live drawing and the tile index, so a tile a live
        // segment shows is always one the index can repaint.
        readonly property real inkPad: Math.max(lineW, lineW / 2 + 2)
        readonly property real eraserR: 14 * root.u
        readonly property int tile: Math.max(64, root.inkTile)
        readonly property int cols: Math.max(1, Math.ceil(width / tile))
        readonly property int rows: Math.max(1, Math.ceil(height / tile))
        property bool erasingStroke: false
        property real lastX: 0
        property real lastY: 0
        onWidthChanged: refreshPage(); onHeightChanged: refreshPage(); onKeyChanged: { indexCache = null; refreshPage() }
        onVisibleChanged: if (visible && stale) refreshPage()

        // Tiles live as long as the surface, so showing a surface or turning a page never creates canvases. A newly
        // created Canvas paints once on its own a frame later, which the panel shows as a second refresh. A tile
        // without ink stays hidden: it never paints and never adds to the panel's damage. A page switch hides the
        // tiles that carried old marks and paints only the tiles that hold incoming marks.
        // A hidden surface only notes the change and refreshes when it is shown again.
        property bool stale: false
        function refreshPage() {
            if (!visible) { stale = true; return }
            stale = false
            const strokes = key ? book[key] : null
            const incoming = strokes && strokes.length ? tileIndex(strokes) : null
            for (let i = 0; i < tiles.count; i++) {
                const t = tiles.itemAt(i)
                if (!t) continue
                if (incoming && incoming.has(i)) t.show()
                else if (t.inked) t.clear()
            }
        }
        function requestPaint() { refreshPage() }
        function grow(r, x0, y0, x1, y1) {
            return r ? [Math.min(r[0], x0), Math.min(r[1], y0), Math.max(r[2], x1), Math.max(r[3], y1)] : [x0, y0, x1, y1]
        }
        // Calls f(tile) for every tile meeting the pixel box b, clamped to the grid.
        function eachTile(b, f) {
            const c0 = Math.max(0, Math.floor(b[0] / tile)), c1 = Math.min(cols - 1, Math.floor(b[2] / tile))
            const r0 = Math.max(0, Math.floor(b[1] / tile)), r1 = Math.min(rows - 1, Math.floor(b[3] / tile))
            for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
                const t = tiles.itemAt(r * cols + c)
                if (t) f(t)
            }
        }
        function queue(x0, y0, x1, y1) {
            const pad = inkPad
            const b = [Math.min(x0, x1) - pad, Math.min(y0, y1) - pad, Math.max(x0, x1) + pad, Math.max(y0, y1) + pad]
            eachTile(b, t => { if (!t.inked) t.show(); else { t.pending.push([x0, y0, x1, y1]); t.mark(b) } })
        }
        // Normalized bounds survive resizing. Stroke arrays are append-only until the
        // eraser replaces them with new pieces. The cache lives on the stroke itself, so it
        // dies with the stroke. A WeakMap crashed the Paper Pro's Qt 6.10 during garbage
        // collection. The property is non-enumerable, and JSON and toVariant() keep only
        // array elements, so saved ink is unchanged.
        function strokeBounds(stroke) {
            let b = stroke._bounds
            if (!b) {
                b = { left: Infinity, top: Infinity, right: -Infinity, bottom: -Infinity, count: 0 }
                Object.defineProperty(stroke, "_bounds", { value: b, writable: true })
            }
            for (; b.count < stroke.length; b.count++) {
                const p = stroke[b.count]
                b.left = Math.min(b.left, p[0]); b.right = Math.max(b.right, p[0])
                b.top = Math.min(b.top, p[1]); b.bottom = Math.max(b.bottom, p[1])
            }
            return b
        }
        function outside(stroke, w, h, left, top, right, bottom) {
            const b = strokeBounds(stroke)
            return b.right * w < left || b.left * w > right || b.bottom * h < top || b.top * h > bottom
        }
        // Build a tile index on demand. Only the last stroke can still grow.
        // A saved sheet, eraser split or resize gets a fresh index in paint order.
        property var indexCache: null
        function tileIndex(strokes) {
            let cache = indexCache
            if (!cache || cache.strokes !== strokes || cache.w !== width || cache.h !== height || cache.tile !== tile || cache.pad !== inkPad) {
                cache = { strokes, w: width, h: height, tile, pad: inkPad, buckets: new Map(), count: 0, tailLength: 0 }
                indexCache = cache
            }
            let i = cache.count
            if (i && strokes[i - 1].length !== cache.tailLength) i--
            for (; i < strokes.length; i++) {
                const stroke = strokes[i], b = strokeBounds(stroke)
                const left = Math.max(0, Math.floor((b.left * width - inkPad) / tile))
                const right = Math.min(cols - 1, Math.floor((b.right * width + inkPad) / tile))
                const top = Math.max(0, Math.floor((b.top * height - inkPad) / tile))
                const bottom = Math.min(rows - 1, Math.floor((b.bottom * height + inkPad) / tile))
                for (let r = top; r <= bottom; r++) for (let col = left; col <= right; col++) {
                    const id = r * cols + col
                    if (!cache.buckets.has(id)) cache.buckets.set(id, new Set())
                    cache.buckets.get(id).add(stroke)
                }
            }
            cache.count = strokes.length
            cache.tailLength = strokes.length ? strokes[strokes.length - 1].length : 0
            return cache.buckets
        }
        // Qt Quick's Canvas accepts SVG path data. Cache the pixel coordinates
        // for replay after exposure or erasing, keeping original points for input and saves.
        // Ramer-Douglas-Peucker in display pixels. Preserve endpoints, turns and
        // retracing. Only replay uses the 1/8-pixel tolerance. Stored points,
        // live pen segments and the eraser's intersection tests stay full resolution.
        function replayCoordinates(stroke, w, h) {
            const coords = [stroke[0][0] * w, stroke[0][1] * h]
            // Bound the work per span even for a very long zigzag.
            const spans = []
            for (let hi = stroke.length - 1; hi > 0; hi -= 128)
                spans.push([Math.max(0, hi - 128), hi])
            while (spans.length) {
                const [lo, hi] = spans.pop()
                const ax = stroke[lo][0] * w, ay = stroke[lo][1] * h
                const bx = stroke[hi][0] * w, by = stroke[hi][1] * h
                const dx = bx - ax, dy = by - ay, length2 = dx * dx + dy * dy
                let maxError2 = 0.125 * 0.125, split = -1
                for (let i = lo + 1; i < hi; i++) {
                    const x = stroke[i][0] * w - ax, y = stroke[i][1] * h - ay
                    const t = length2 ? Math.max(0, Math.min(1, (x * dx + y * dy) / length2)) : 0
                    const ex = x - t * dx, ey = y - t * dy
                    const error2 = ex * ex + ey * ey
                    if (error2 > maxError2) { maxError2 = error2; split = i }
                }
                if (split < 0) coords.push(bx, by)
                else spans.push([split, hi], [lo, split])
            }
            return coords
        }
        function strokePath(stroke, w, h) {
            const b = strokeBounds(stroke)
            if (b.pathWidth !== w || b.pathHeight !== h || b.pathCount !== stroke.length) {
                b.path = "M" + replayCoordinates(stroke, w, h).join(" ")
                b.pathWidth = w
                b.pathHeight = h
                b.pathCount = stroke.length
            }
            return b.path
        }
        function drawStrokes(c, box) {
            const w = width, h = height, pad = inkPad
            const strokes = book[key]
            if (!strokes || !strokes.length) return
            // Paint boxes are clipped to one canvas tile by its paint handler.
            const id = box ? Math.floor(box[1] / tile) * cols + Math.floor(box[0] / tile) : 0
            const candidates = box ? tileIndex(strokes).get(id) : strokes
            if (!candidates) return
            for (const stroke of candidates) {
                if (!stroke.length || (box && outside(stroke, w, h, box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad))) continue
                if ("path" in c && stroke.length > 1) {
                    c.path = strokePath(stroke, w, h)
                } else {
                    c.beginPath(); c.moveTo(stroke[0][0] * w, stroke[0][1] * h)
                    for (const p of stroke) c.lineTo(p[0] * w, p[1] * h)
                }
                c.stroke()
            }
            return true
        }

        Repeater {
            id: tiles
            model: inkCanvas.cols * inkCanvas.rows
            // A resize recreates the grid. Its new tiles start hidden, so ink is shown again here.
            onCountChanged: inkCanvas.refreshPage()
            Canvas {
                id: tileCanvas
                required property int index
                // Shown only while it may hold ink. Hidden tiles keep no texture on screen.
                property bool inked: false
                visible: inked
                property bool hasMarks: false
                property var pending: []   // [x0, y0, x1, y1] surface-pixel segments drawn since the last paint
                property var damage: null  // [x0, y0, x1, y1] erased surface-pixel patch to repaint
                x: (index % inkCanvas.cols) * inkCanvas.tile
                y: Math.floor(index / inkCanvas.cols) * inkCanvas.tile
                // Zero-sized while hidden: Qt then neither allocates its image nor paints it on its own.
                width: inked ? Math.max(0, Math.min(inkCanvas.tile, inkCanvas.width - x)) : 0
                height: inked ? Math.max(0, Math.min(inkCanvas.tile, inkCanvas.height - y)) : 0
                onXChanged: if (inked) requestPaint(); onYChanged: if (inked) requestPaint()
                onWidthChanged: if (inked) requestPaint(); onHeightChanged: if (inked) requestPaint()

                // Shows the tile and repaints it whole from the book, which already holds any new segment.
                function show() {
                    pending = []
                    damage = null
                    inked = true
                    requestPaint()
                }
                // Hides the tile. Its stale image is never shown again, as show() always repaints it whole.
                function clear() {
                    inked = false
                    hasMarks = false
                    pending = []
                    damage = null
                }
                // Marks the part of the surface-pixel box r that lies in this tile.
                function mark(r) {
                    const x0 = Math.max(0, Math.floor(r[0] - x)), y0 = Math.max(0, Math.floor(r[1] - y))
                    const x1 = Math.min(width, Math.ceil(r[2] - x)), y1 = Math.min(height, Math.ceil(r[3] - y))
                    if (x1 > x0 && y1 > y0) markDirty(Qt.rect(x0, y0, x1 - x0, y1 - y0))
                }
                onPaint: region => {
                    const c = getContext("2d")
                    const whole = region.x <= 0 && region.y <= 0 && region.x + region.width >= width && region.y + region.height >= height
                    if (whole || (!pending.length && !damage)) c.reset()
                    // Every paint draws in surface pixels, so a segment crossing a border lands identically in both tiles.
                    c.setTransform(1, 0, 0, 1, -x, -y)
                    c.strokeStyle = root.ink; c.lineCap = "round"; c.lineJoin = "round"; c.lineWidth = inkCanvas.lineW
                    if (whole || (!pending.length && !damage)) {
                        hasMarks = inkCanvas.drawStrokes(c, [x, y, x + width, y + height]) === true
                    } else {
                        if (pending.length) {
                            hasMarks = true
                            c.beginPath()
                            for (const s of pending) { c.moveTo(s[0], s[1]); c.lineTo(s[2], s[3]) }
                            c.stroke()
                        }
                        // After the new segments, so a segment erased in the same frame is cleared again.
                        if (damage) {
                            const x0 = Math.max(x, Math.floor(damage[0])), y0 = Math.max(y, Math.floor(damage[1]))
                            const x1 = Math.min(x + width, Math.ceil(damage[2])), y1 = Math.min(y + height, Math.ceil(damage[3]))
                            if (x1 > x0 && y1 > y0) {
                                c.save()
                                c.beginPath(); c.rect(x0, y0, x1 - x0, y1 - y0); c.clip()
                                c.clearRect(x0, y0, x1 - x0, y1 - y0)
                                inkCanvas.drawStrokes(c, [x0, y0, x1, y1])
                                c.restore()
                            }
                        }
                    }
                    pending = []
                    damage = null
                    // Nothing left to show: hide the tile rather than keep a transparent texture on screen.
                    if (!hasMarks) inked = false
                }
            }
        }

        // Interval of t in which a + b t lies in [lo, hi].
        function span(a, b, lo, hi) {
            if (Math.abs(b) < 1e-12) return a >= lo && a <= hi ? [-Infinity, Infinity] : null
            const t0 = (lo - a) / b, t1 = (hi - a) / b
            return t0 < t1 ? [t0, t1] : [t1, t0]
        }
        // Interval of t in which p + t d lies within r of c.
        function disk(px, py, dx, dy, cx, cy, r) {
            const fx = px - cx, fy = py - cy, A = dx * dx + dy * dy, B = 2 * (fx * dx + fy * dy), C = fx * fx + fy * fy - r * r
            if (A < 1e-12) return C <= 0 ? [-Infinity, Infinity] : null
            const D = B * B - 4 * A * C
            if (D < 0) return null
            const s = Math.sqrt(D)
            return [(-B - s) / (2 * A), (-B + s) / (2 * A)]
        }
        // Part of the segment p..q (t in 0..1) inside the capsule of radius r around a..b, or null. The capsule is
        // convex, so the part is one interval: the union of its two end discs and its body strip, clipped to 0..1.
        function cut(px, py, qx, qy, ax, ay, bx, by, r) {
            const dx = qx - px, dy = qy - py, ex = bx - ax, ey = by - ay, len = Math.hypot(ex, ey)
            const parts = [disk(px, py, dx, dy, ax, ay, r), disk(px, py, dx, dy, bx, by, r)]
            if (len > 1e-9) {
                const ux = ex / len, uy = ey / len, fx = px - ax, fy = py - ay
                const along = span(fx * ux + fy * uy, dx * ux + dy * uy, 0, len)
                const across = span(fx * -uy + fy * ux, dx * -uy + dy * ux, -r, r)
                if (along && across && Math.max(along[0], across[0]) <= Math.min(along[1], across[1]))
                    parts.push([Math.max(along[0], across[0]), Math.min(along[1], across[1])])
            }
            let lo = Infinity, hi = -Infinity
            for (const part of parts) if (part) { lo = Math.min(lo, part[0]); hi = Math.max(hi, part[1]) }
            lo = Math.max(0, lo); hi = Math.min(1, hi)
            return hi - lo > 1e-6 ? [lo, hi] : null
        }
        // Removes the ink within eraserR of the pixel segment a..b, splitting strokes and keeping what is outside.
        function erase(ax, ay, bx, by) {
            const strokes = book[key]
            if (!strokes || !strokes.length) return
            const w = width, h = height, r = eraserR + lineW / 2
            const bx0 = Math.min(ax, bx) - r, bx1 = Math.max(ax, bx) + r, by0 = Math.min(ay, by) - r, by1 = Math.max(ay, by) + r
            const buckets = tileIndex(strokes)
            let nearby = false
            eachTile([bx0, by0, bx1, by1], t => {
                const bucket = buckets.get(t.index)
                if (!nearby && bucket) for (const stroke of bucket) {
                    if (!outside(stroke, w, h, bx0, by0, bx1, by1)) { nearby = true; break }
                }
            })
            if (!nearby) return
            const at = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]
            const kept = []
            let hit = false
            for (const stroke of strokes) {
                if (outside(stroke, w, h, bx0, by0, bx1, by1)) {
                    kept.push(stroke)
                    continue
                }
                const pieces = []
                let cur = [], changed = false
                for (let i = 1; i < stroke.length; i++) {
                    const p = stroke[i - 1], q = stroke[i]
                    const px = p[0] * w, py = p[1] * h, qx = q[0] * w, qy = q[1] * h
                    const t = Math.max(px, qx) < bx0 || Math.min(px, qx) > bx1 || Math.max(py, qy) < by0 || Math.min(py, qy) > by1
                              ? null : cut(px, py, qx, qy, ax, ay, bx, by, r)
                    if (!cur.length && (!t || t[0] > 0)) cur.push(p)
                    if (!t) { cur.push(q); continue }
                    changed = true
                    if (t[0] > 0) cur.push(at(p, q, t[0]))
                    if (cur.length >= 2) pieces.push(cur)
                    cur = t[1] < 1 ? [at(p, q, t[1]), q] : []
                }
                if (!changed) { kept.push(stroke); continue }
                if (cur.length >= 2) pieces.push(cur)
                hit = true
                for (const piece of pieces) kept.push(piece)
            }
            if (!hit) return
            book[key] = kept
            const pad = eraserR + lineW + 2
            const d = [Math.min(ax, bx) - pad, Math.min(ay, by) - pad, Math.max(ax, bx) + pad, Math.max(ay, by) + pad]
            // A hidden tile holds no ink, so there is nothing to clear on it.
            eachTile(d, t => { if (t.inked) { t.damage = grow(t.damage, d[0], d[1], d[2], d[3]); t.mark(d) } })
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.CrossCursor
            onReleased: {
                    if (!root.reviewing && inkCanvas.file && typeof inkStore !== "undefined" && book[inkCanvas.key])
                    writeState(inkCanvas.file, { prompt: root.sheetIdentity(), marks: book[inkCanvas.key] })
            }
            onPressed: m => {
                inkCanvas.erasingStroke = root.erasing
                inkCanvas.lastX = m.x; inkCanvas.lastY = m.y
                if (inkCanvas.erasingStroke) { inkCanvas.erase(m.x, m.y, m.x, m.y); return }
                const k = inkCanvas.key
                if (!book[k]) book[k] = []
                book[k].push([[m.x / width, m.y / height], [(m.x + 0.1) / width, m.y / height]])
                inkCanvas.queue(m.x, m.y, m.x + 0.1, m.y)
            }
            onPositionChanged: m => {
                if (!pressed) return
                if (inkCanvas.erasingStroke) {
                    inkCanvas.erase(inkCanvas.lastX, inkCanvas.lastY, m.x, m.y)
                } else {
                    const a = book[inkCanvas.key]
                    if (!a || !a.length) return
                    a[a.length - 1].push([m.x / width, m.y / height])
                    inkCanvas.queue(inkCanvas.lastX, inkCanvas.lastY, m.x, m.y)
                }
                inkCanvas.lastX = m.x; inkCanvas.lastY = m.y
            }
        }
    }
    // KanjiVG stroke diagram drawn from geometry precomputed in study.py.
    // step < 0 draws the whole character in baseColor. Otherwise strokes before
    // step are dark, the current stroke is red with a start dot and arrows, and
    // later strokes are pale.
    component StrokeDiagram: Canvas {
        id: diagram
        property string glyph
        property int step: -1
        property color baseColor: root.ink
        property real markScale: 1
        readonly property var geometry: diagrams[glyph] || []
        onGlyphChanged: requestPaint()
        onStepChanged: requestPaint()
        onBaseColorChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c = getContext("2d")
            c.reset()
            const side = Math.min(width, height)
            if (side <= 0) return
            const s = side / 109
            c.translate((width - side) / 2, (height - side) / 2)
            c.scale(s, s)
            c.lineCap = "round"; c.lineJoin = "round"; c.lineWidth = 4
            for (let i = 0; i < geometry.length; i++) {
                const pts = geometry[i].points
                c.strokeStyle = step < 0 ? baseColor : i === step ? root.accent : i < step ? "#34443b" : "#d9dbd3"
                c.beginPath(); c.moveTo(pts[0][0], pts[0][1])
                for (let k = 1; k < pts.length; k++) c.lineTo(pts[k][0], pts[k][1])
                c.stroke()
            }
            if (step < 0 || step >= geometry.length) return
            const g = geometry[step], m = markScale
            c.fillStyle = root.accent; c.strokeStyle = "white"; c.lineWidth = 1
            c.beginPath(); c.arc(g.start[0], g.start[1], 4 * m, 0, Math.PI * 2); c.fill(); c.stroke()
            c.lineWidth = 0.65
            for (const a of g.arrows) {
                c.save()
                c.translate(a.x, a.y); c.rotate(a.angle); c.scale(m, m)
                c.beginPath(); c.moveTo(4, 0); c.lineTo(-5, -5); c.lineTo(-5, 5); c.closePath()
                c.fill(); c.stroke()
                c.restore()
            }
        }
    }

    Rectangle {
        id: page_
        visible: !root.browsing && root.zoomRow < 0
        anchors.fill: parent
        color: root.paper

        // Beginner guidance and in-place help. Kept on the page so the window's own state stays in one place.
        property int step: 0      // stroke shown by the help stepper
        readonly property var glyphStrokes: diagrams[current[0]] || []
        readonly property bool hasStrokes: (kanaPage || kanjiPage) && glyphStrokes.length > 0
        readonly property var vowelSounds: ({ a: "say “ah”", i: "say “ee”", u: "say “oo” with relaxed lips",
                                              e: "say “eh”", o: "say “oh”, kept short" })
        function soundLine(row) {
            const r = lesson.romaji ? lesson.romaji[row] || "" : ""
            return r ? (vowelSounds[r] ? r + "  ·  " + vowelSounds[r] : "Sounds like “" + r + "”") : ""
        }
        Connections {
            target: root
            function onChosenChanged() { page_.step = 0 }
            function onPageChanged() { page_.step = 0 }
            function onHelpOpenChanged() { page_.step = 0 }
        }

        ColumnLayout {
            id: column
            anchors.fill: parent; anchors.margins: root.gutter; anchors.bottomMargin: root.gutter + root.navInset
            spacing: 0

            // One header line of icons: back, the lesson, then the controls for this page. No coaching text.
            RowLayout {
                id: header
                Layout.fillWidth: true
                spacing: Math.round(6 * root.u)
                IconBtn {
                    objectName: "worksheetBack"; name: "back"
                    onHit: reviewing ? leavePractice() : backToList()
                }
                Column {
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    Label {
                        objectName: "kicker"
                        width: parent.width; elide: Text.ElideRight
                        text: reviewing ? (reviewIndex + 1) + " / " + queue.length
                              : (exploring ? "LOOK UP   /   " : "") + (chapterCheck ? "CHAPTER CHECK" : lesson.kind)
                                + (phraseSheet && phraseRows.length > sheetRows
                                   ? "   ·   " + (sheetStart + 1) + "–" + Math.min(phraseRows.length, sheetStart + sheetRows) + " / " + phraseRows.length : "")
                        font.pixelSize: Math.round(12 * root.u); font.letterSpacing: 1.4; font.bold: true; color: "#9b432b"
                    }
                    Label {
                        width: parent.width
                        text: reviewing ? practiceTitle : lesson.title.replace(/^Checkpoint:\s*/, "")
                        font.family: "Georgia"; font.pixelSize: Math.round(26 * root.u)
                        elide: Text.ElideRight
                    }
                }
                Btn {
                    objectName: "readingToggle"; visible: readingPassage
                    caption: readingQuestions ? "Passage" : "Questions"
                    onHit: { readingQuestions = !readingQuestions; shownRows = {}; turnSheet(0) }
                }
                IconBtn { objectName: "studyHere"; name: "resume"; visible: !reviewing && exploring
                          onHit: { library.reset(); openLesson(page, chosen) } }
                IconBtn { objectName: "sheetPrev"; name: "up"; visible: phraseSheet && phraseRows.length > sheetRows
                          enabled: sheetStart > 0; onHit: turnSheet(sheetStart - sheetRows) }
                IconBtn { objectName: "sheetNext"; name: "down"; visible: phraseSheet && phraseRows.length > sheetRows
                          enabled: sheetStart + sheetRows < phraseRows.length; onHit: turnSheet(sheetStart + sheetRows) }
                IconBtn { objectName: "hide"; name: "eye"; on: hiddenModels; visible: grid || reviewing; onHit: toggleModels() }
                IconBtn { objectName: "bookmark"; name: "bookmark"; visible: !reviewing && !phraseSheet
                          on: isBookmarked(page, chosen); onHit: toggleBookmark(page, chosen) }
                IconBtn { objectName: "explain"; name: helpOpen ? "close" : "help"; visible: grid || wordPage || reviewing
                          enabled: !hiddenModels; onHit: { comparing = false; helpOpen = !helpOpen } }
                IconBtn { objectName: "nextPrompt"; name: "next"; visible: reviewing; onHit: nextPrompt() }
            }
            // Lined pages: item tabs, then the prompt. Help covers the prompt block in place at its own size, so the
            // lined sheet below never moves and saved writing stays on its rules.
            ColumnLayout {
                visible: !grid && !phraseSheet
                Layout.fillWidth: true
                Layout.topMargin: 12 * root.u
                spacing: Math.round(8 * root.u)
                RowLayout {
                    visible: !reviewing
                    Layout.fillWidth: true
                    spacing: Math.round(6 * root.u)
                    Repeater {
                        model: grid ? [] : lesson.items
                        Btn {
                            required property int index
                            required property var modelData
                            objectName: "item" + index
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            dark: chosen === index
                            caption: !hiddenModels && modelData[0].length <= 5 ? modelData[0] : String(index + 1)
                            onHit: selectItem(index)
                        }
                    }
                }
                Item {
                    id: promptArea
                    visible: reviewing
                    Layout.fillWidth: true
                    // Preserve the original Japanese and English line metrics for saved ink.
                    Layout.preferredHeight: reviewing ? 221 * root.u : modelMetric.implicitHeight + cueMetric.implicitHeight + 56 * root.u
                    Label { id: modelMetric; visible: false; text: writtenFor(chosen); font.pixelSize: 40 * root.u }
                    Label { id: cueMetric; visible: false; text: current[1]; font.pixelSize: 21 * root.u }

                    ColumnLayout {
                        id: prompt
                        anchors.fill: parent
                        spacing: worked ? 0 : Math.round(3 * root.u)
                        visible: !helpOpen
                        readonly property bool grammar: !!root.example && !reviewing
                        readonly property bool solution: grammar && comparing
                        readonly property bool worked: grammar && !hiddenModels && !comparing
                        readonly property string model: (reviewing ? expected : solution ? example.solution
                                                      : worked ? example.example : current[0]) || ""
                        readonly property string sound: (reviewing ? answerReading : solution ? example.solutionReading
                                                      : worked ? example.reading : reading) || ""
                        Label {
                            objectName: "pattern"
                            visible: prompt.grammar && !hiddenModels
                            Layout.fillWidth: true
                            Layout.preferredHeight: 24 * root.u
                            font.pixelSize: 19 * root.u; font.bold: true
                            fontSizeMode: Text.Fit; minimumPixelSize: 13 * root.u
                            text: prompt.grammar ? current[0] + "   " + reading + "    ·    " + current[1] : ""
                        }
                        Label {
                            objectName: "rule"
                            visible: prompt.worked
                            Layout.fillWidth: true; Layout.preferredHeight: 35 * root.u
                            font.pixelSize: 17 * root.u; fontSizeMode: Text.Fit; minimumPixelSize: 12 * root.u
                            wrapMode: Text.Wrap
                            text: prompt.worked ? example.rule || "" : ""
                        }
                        Label {
                            objectName: "model"
                            Layout.fillWidth: true; Layout.fillHeight: true
                            Layout.minimumHeight: 24 * root.u
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            wrapMode: hiddenModels ? Text.Wrap : Text.NoWrap
                            font.pixelSize: (hiddenModels ? 26 : prompt.worked ? 29 : 40) * root.u
                            fontSizeMode: Text.Fit; minimumPixelSize: 14 * root.u
                            text: !hiddenModels ? prompt.model : reviewing ? question
                                : (example ? example.tryIt : current[1]) || ""
                        }
                        Label {
                            visible: reviewing && !hiddenModels && /[一-龯々]/.test(expected) && text.length > 0
                            Layout.fillWidth: true; Layout.preferredHeight: 22 * root.u
                            horizontalAlignment: Text.AlignHCenter
                            font.pixelSize: Math.round(17 * root.u); fontSizeMode: Text.Fit
                            text: (drill ? (lesson.answerKana || [])[chosen] : kanaFor(chosen)) || ""
                        }
                        Label {
                            objectName: "reading"
                            visible: !hiddenModels || !reviewing
                            Layout.fillWidth: true; Layout.preferredHeight: (prompt.worked ? 19 : 27) * root.u
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            font.family: "Georgia"; font.italic: true; color: "#914127"
                            font.pixelSize: (prompt.worked ? 17 : 21) * root.u; minimumPixelSize: 12 * root.u
                            fontSizeMode: Text.Fit
                            text: hiddenModels ? (reviewing ? "" : reading) : prompt.sound
                        }
                        Label {
                            objectName: "meaning"
                            visible: !hiddenModels
                            Layout.fillWidth: true
                            Layout.preferredHeight: (reviewing ? 80 : prompt.worked ? 20 : 42) * root.u
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            fontSizeMode: Text.Fit; minimumPixelSize: 12 * root.u
                            font.pixelSize: (prompt.worked ? 16 : 19) * root.u; wrapMode: Text.Wrap
                            text: reviewing ? (hiddenModels ? question : question + "\n" + (drill ? drill.hint : current[2]))
                                : (prompt.worked ? example.meaning : prompt.solution ? example.tryIt : current[1]) || ""
                        }
                    }

                    // Help for a lined page: stroke steps for a kanji, otherwise the authored explanation.
                    Rectangle {
                        objectName: "note"
                        visible: helpOpen && !grid
                        anchors.fill: parent
                        color: "#f3f4ec"; radius: Math.round(6 * root.u)
                        MouseArea { anchors.fill: parent }
                        RowLayout {
                            anchors.fill: parent; anchors.margins: Math.round(12 * root.u)
                            spacing: Math.round(16 * root.u)
                            StrokeDiagram {
                                objectName: "helpDiagram"
                                visible: page_.hasStrokes
                                Layout.fillHeight: true; Layout.preferredWidth: height
                                glyph: page_.hasStrokes ? current[0] : ""; step: page_.step; markScale: 1.1
                            }
                            ColumnLayout {
                                Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumWidth: 0
                                spacing: Math.round(4 * root.u)
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Label {
                                        objectName: "noteTitle"
                                        Layout.fillWidth: true; Layout.minimumWidth: 0; elide: Text.ElideRight
                                        text: page_.hasStrokes ? current[0] + "   " + reading + "   ·   STROKE " + (page_.step + 1) + " OF " + page_.glyphStrokes.length
                                                               : current[0] + "    " + reading
                                        font.bold: true; font.letterSpacing: 0.6
                                    }
                                    IconBtn { objectName: "strokePrev"; visible: page_.hasStrokes; name: "prev"; enabled: page_.step > 0; onHit: page_.step-- }
                                    IconBtn { objectName: "strokeNext"; visible: page_.hasStrokes; name: "next"; enabled: page_.step < page_.glyphStrokes.length - 1; onHit: page_.step++ }
                                }
                                Label {
                                    objectName: "helpText"
                                    Layout.fillWidth: true; Layout.fillHeight: true
                                    wrapMode: Text.Wrap; verticalAlignment: Text.AlignTop
                                    fontSizeMode: Text.Fit; minimumPixelSize: Math.round(12 * root.u); font.pixelSize: Math.round(16 * root.u)
                                    lineHeight: 1.2
                                    text: (page_.hasStrokes ? "" : "“" + current[1] + "”\n") + current[2]
                                          + (reviewing && drill ? "\n" + drill.hint : "")
                                }
                            }
                        }
                    }
                }
            }
            // Column headings for the kana worksheet.
            Item {
                id: hint
                visible: grid
                Layout.topMargin: Math.round(10 * root.u); Layout.fillWidth: true
                Layout.preferredHeight: visible ? Math.round(20 * root.u) : 0
                Repeater {
                    readonly property real cell: writing.width / writing.cols
                    model: hiddenModels ? [["Sound", 0, models.width], ["Write from memory", models.width, writing.width]]
                                        : [["Stroke order", 0, models.width], ["Trace", models.width, cell * 2],
                                           ["Write", models.width + cell * 2, cell]].concat(kanjiPage ? [["Kana", models.width + cell * 3, cell]] : [])
                    Label {
                        required property var modelData
                        x: modelData[1]; width: modelData[2]
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData[0].toUpperCase(); font.pixelSize: Math.round(12 * root.u); font.letterSpacing: 1; font.bold: true; color: "#60685e"
                    }
                }
            }

            Item {
                id: article
                visible: grid || reviewing
                Layout.topMargin: Math.round(4 * root.u)
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 200
                // From the held rows, so a hidden worksheet keeps its geometry and its canvases need no repaint.
                readonly property real rowH: height / Math.max(1, root.gridItems.length)

                // Model column: romaji, an Enlarge link and one cumulative numbered panel per stroke.
                Rectangle {
                    id: models
                    visible: grid
                    // Keeps its width while the worksheet is hidden, so the hidden ink grid and rows are not rebuilt.
                    width: grid || !reviewing ? Math.round(parent.width * 0.38) : 0; height: parent.height
                    color: "#f4f4eb"
                    // A count model keeps the rows, and their canvases, alive across same-sized pages and under the
                    // zoom overlay. Fresh canvases paint a frame late, which the panel shows as a second refresh.
                    Repeater {
                        model: root.gridItems.length
                        Item {
                            id: modelRow
                            required property int index
                            readonly property var modelData: root.gridItems[index] || ["", ""]
                            readonly property var geometry: diagrams[modelData[0]] || []
                            readonly property real head: Math.round(24 * root.u)
                            readonly property real panel: Math.max(8, Math.min(modelRow.height - modelRow.head - 6, (modelRow.width - 2 * Math.round(10 * root.u) - 4 * (root.maxStrokes - 1)) / root.maxStrokes))
                            objectName: "row" + index
                            y: index * article.rowH; width: models.width; height: article.rowH
                            Rectangle { width: parent.width; height: 1; color: root.rule }
                            Rectangle {
                                x: 0; y: 1; width: Math.round(4 * root.u); height: parent.height - 1; color: "#355645"
                                visible: chosen === modelRow.index && !hiddenModels
                            }
                            Label {
                                id: sound
                                x: Math.round(10 * root.u); y: hiddenModels ? (parent.height - height) / 2 : 2
                                width: Math.max(0, parent.width - 2 * x - (hiddenModels ? 0 : 60 * root.u))
                                horizontalAlignment: hiddenModels ? Text.AlignHCenter : Text.AlignLeft
                                readonly property string syllable: lesson.romaji ? lesson.romaji[modelRow.index]
                                                                   : lesson.readings ? lesson.readings[modelRow.index] : ""
                                // A kanji row reads as its kana, its romaji and its meaning, so the two scripts are learnt together.
                                text: kanjiPage ? [kanaFor(modelRow.index), syllable, hiddenModels ? "" : modelRow.modelData[1]].filter(Boolean).join("  ·  ")
                                    : syllable + (page_.vowelSounds[syllable] && !hiddenModels && lesson.kind === "HIRAGANA"
                                    ? "  ·  " + page_.vowelSounds[syllable] : "")
                                    + (!hiddenModels && lesson.kind === "KATAKANA" ? "   " + String.fromCharCode(modelRow.modelData[0].charCodeAt(0) - 96) : ""); font.family: "Georgia"; font.italic: true
                                font.pixelSize: Math.round((hiddenModels ? 26 : 18) * root.u); color: "#914127"
                                fontSizeMode: Text.HorizontalFit; minimumPixelSize: Math.round(12 * root.u)
                            }
                            Canvas {
                                // Enlarge mark. The whole row opens the large view.
                                visible: !hiddenModels
                                anchors.right: parent.right; anchors.rightMargin: Math.round(8 * root.u); y: 4
                                width: Math.round(16 * root.u); height: width
                                onPaint: {
                                    const c = getContext("2d"), w = width, h = height
                                    c.reset(); c.strokeStyle = "#355645"; c.lineWidth = Math.max(1.5, w * 0.12); c.lineCap = "round"
                                    c.beginPath()
                                    c.moveTo(0, h * .35); c.lineTo(0, 0); c.lineTo(w * .35, 0)
                                    c.moveTo(w * .65, 0); c.lineTo(w, 0); c.lineTo(w, h * .35)
                                    c.moveTo(w, h * .65); c.lineTo(w, h); c.lineTo(w * .65, h)
                                    c.moveTo(w * .35, h); c.lineTo(0, h); c.lineTo(0, h * .65)
                                    c.stroke()
                                }
                            }
                            Row {
                                visible: !hiddenModels
                                x: Math.round(10 * root.u); y: modelRow.head + (parent.height - modelRow.head - modelRow.panel) / 2
                                spacing: 4
                                Repeater {
                                    model: root.panelSlots
                                    Item {
                                        required property int index
                                        readonly property bool used: index < modelRow.geometry.length
                                        objectName: "panel"
                                        visible: used
                                        // Zero-sized when spare, so a hidden canvas keeps no image and never paints.
                                        width: used ? modelRow.panel : 0; height: width
                                        StrokeDiagram { anchors.fill: parent; glyph: parent.used ? modelRow.modelData[0] : ""; step: parent.index; markScale: 1.25 }
                                        Label { x: 1; y: 0; text: parent.index + 1; font.pixelSize: Math.round(Math.max(11, modelRow.panel * 0.16)); font.weight: Font.DemiBold; color: "#913c23" }
                                    }
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                enabled: !hiddenModels
                                cursorShape: Qt.PointingHandCursor
                                onClicked: openZoom(modelRow.index)
                            }
                        }
                    }
                }

                // Help for the kana sheet replaces the model column only. The writing area and its ink stay put.
                Rectangle {
                    objectName: "note"
                    visible: helpOpen && grid
                    width: models.width; height: parent.height
                    color: "#f4f4eb"
                    MouseArea { anchors.fill: parent }
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: Math.round(10 * root.u)
                        spacing: Math.round(6 * root.u)
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: Math.round(2 * root.u)
                            Repeater {
                                model: helpOpen && grid ? lesson.items : []
                                Btn {
                                    required property int index
                                    required property var modelData
                                    objectName: "helpItem" + index
                                    Layout.fillWidth: true; Layout.preferredWidth: 1
                                    dark: chosen === index
                                    caption: modelData[0]
                                    onHit: { root.chosen = index; remember() }
                                }
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Label {
                                objectName: "noteTitle"
                                Layout.fillWidth: true; Layout.minimumWidth: 0; elide: Text.ElideRight
                                text: "STROKE " + (page_.step + 1) + " OF " + Math.max(1, page_.glyphStrokes.length)
                                font.pixelSize: Math.round(13 * root.u); font.bold: true; font.letterSpacing: 1.2; color: "#9b432b"
                            }
                        }
                        Label {
                            Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
                            font.family: "Georgia"; font.italic: true; color: "#914127"; font.pixelSize: Math.round(17 * root.u)
                            text: page_.soundLine(chosen)
                        }
                        // Square, so the stroke text sits right under it; spare height falls below the buttons.
                        StrokeDiagram {
                            id: helpDiagram
                            objectName: "helpDiagram"
                            Layout.fillWidth: true; Layout.fillHeight: true
                            Layout.minimumHeight: Math.round(60 * root.u); Layout.maximumHeight: width
                            glyph: current[0]; step: page_.step; markScale: 1.1
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            IconBtn { objectName: "strokePrev"; name: "prev"; enabled: page_.step > 0; onHit: page_.step-- }
                            Item { Layout.fillWidth: true }
                            IconBtn { objectName: "strokeNext"; name: "next"; enabled: page_.step < page_.glyphStrokes.length - 1; onHit: page_.step++ }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                // Writing area: lined paper for words, three cells per row for kana. Ink covers all of it,
                // traces included.
                Item {
                    id: writing
                    x: models.width
                    width: parent.width - x; height: parent.height
                    // Kana: dark trace, pale trace, write alone. Kanji adds a cell for its kana reading.
                    readonly property int cols: kanjiPage ? 4 : 3

                    Canvas {
                        id: lines
                        anchors.fill: parent
                        onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
                        Connections { target: root; function onGridChanged() { lines.requestPaint() } function onKanjiPageChanged() { lines.requestPaint() } }
                        onPaint: {
                            const c = getContext("2d")
                            c.reset()
                            c.strokeStyle = "#d5d6cd"; c.lineWidth = 1
                            c.beginPath()
                            if (grid) {
                                const rows = lesson.items.length
                                for (let r = 0; r <= rows; r++) { const y = Math.min(height - 0.5, Math.round(r * height / rows) + 0.5); c.moveTo(0, y); c.lineTo(width, y) }
                                for (let k = 0; k <= writing.cols; k++) { const x = Math.min(width - 0.5, Math.round(k * width / writing.cols) + 0.5); c.moveTo(x, 0); c.lineTo(x, height) }
                            } else {
                                const step = 60 * root.u
                                for (let i = 0; i < height; i += step) { c.moveTo(0, Math.round(i) + 0.5); c.lineTo(width, Math.round(i) + 0.5) }
                            }
                            c.stroke()
                        }
                    }
                    Repeater {
                        model: root.gridItems.length
                        Item {
                            id: traceRow
                            required property int index
                            readonly property var modelData: root.gridItems[index] || ["", ""]
                            visible: grid
                            y: index * article.rowH; width: writing.width; height: article.rowH
                            Repeater {
                                // Solid pale colours, so crossings do not darken as they would with opacity.
                                model: ["#b0b2ac", "#dedfd7"]
                                StrokeDiagram {
                                    required property int index
                                    required property var modelData
                                    objectName: "trace"
                                    visible: !hiddenModels
                                    x: index * writing.width / writing.cols + 4; y: 4; width: writing.width / writing.cols - 8; height: traceRow.height - 8
                                    glyph: traceRow.modelData[0]; baseColor: modelData
                                }
                            }
                            // The kanji's kana reading, pale enough to trace over.
                            Text {
                                objectName: "kanaTrace"
                                visible: kanjiPage && !hiddenModels
                                x: 3 * writing.width / writing.cols + 6; y: 6; width: writing.width / writing.cols - 12; height: traceRow.height - 12
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                fontSizeMode: Text.Fit; minimumPixelSize: Math.round(12 * root.u)
                                font.pixelSize: Math.round(traceRow.height * 0.42); color: "#c4c6bf"
                                text: kanjiPage ? kanaFor(traceRow.index).split(" / ")[0] : ""
                            }
                        }
                    }

                    InkCanvas { id: sheet; objectName: "ink"; anchors.fill: parent; key: grid || reviewing ? root.sheetKey : ""; file: grid ? root.sheetFile : "" }
                }
            }

            // A word page: the word with its kana and romaji directly beneath, one example in use, then ruled lines with
            // the word printed pale to trace. Ink covers the ruled lines below the reading.
            // Its size is fixed by the layout, never by the text, so saved ink stays where it was written.
            Item {
                id: wordSheet
                objectName: "wordPage"
                visible: wordPage
                Layout.topMargin: Math.round(8 * root.u)
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 200
                readonly property real readH: Math.round(height * 0.52)
                readonly property real lineH: (height - readH) / 3
                readonly property string kana: wordPage ? kanaFor(chosen) : ""

                Flickable {
                    id: wordRead
                    width: parent.width; height: wordSheet.readH
                    clip: true
                    contentHeight: wordText.implicitHeight
                    interactive: contentHeight > height
                    boundsBehavior: Flickable.StopAtBounds
                    Connections { target: root; function onChosenChanged() { wordRead.contentY = 0 } }
                    Column {
                        id: wordText
                        width: wordRead.width
                        spacing: Math.round(4 * root.u)
                        Label {
                            objectName: "focusKana"
                            visible: text !== ""
                            width: parent.width; elide: Text.ElideRight
                            font.pixelSize: Math.round(22 * root.u); color: "#60685e"
                            text: wordSheet.kana && wordSheet.kana !== current[0] ? wordSheet.kana : ""
                        }
                        Label {
                            objectName: "focus"
                            width: parent.width; height: Math.round(76 * root.u)
                            fontSizeMode: Text.HorizontalFit; minimumPixelSize: Math.round(24 * root.u)
                            font.pixelSize: Math.round(64 * root.u); verticalAlignment: Text.AlignBottom
                            text: wordPage ? current[0] : ""
                        }
                        Label {
                            objectName: "focusReading"
                            width: parent.width; elide: Text.ElideRight
                            font.family: "Georgia"; font.italic: true; color: "#914127"; font.pixelSize: Math.round(26 * root.u)
                            text: wordPage ? reading : ""
                        }
                        Label {
                            objectName: "focusMeaning"
                            width: parent.width; elide: Text.ElideRight
                            font.pixelSize: Math.round(22 * root.u)
                            text: wordPage ? current[1] : ""
                        }
                        Item { width: 1; height: Math.round(14 * root.u) }
                        Ruby {
                            objectName: "exampleText"
                            visible: !!shown
                            width: parent.width
                            jp: shown ? shown.jp : ""; kana: shown && shown.kana ? shown.kana : ""; romaji: shown ? shown.romaji : ""
                            size: Math.round(30 * root.u)
                        }
                        Label {
                            objectName: "exampleMeaning"
                            visible: !!shown && text !== ""
                            width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
                            font.pixelSize: Math.round(19 * root.u); color: "#49574f"
                            text: shown ? shown.english : ""
                        }
                    }
                }
                // Ruled practice lines. The word is printed dark then pale for tracing; the last line is blank.
                Canvas {
                    id: wordLines
                    y: wordSheet.readH; width: parent.width; height: parent.height - y
                    onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
                    onPaint: {
                        const c = getContext("2d")
                        c.reset(); c.strokeStyle = "#d5d6cd"; c.lineWidth = 1
                        c.beginPath()
                        for (let i = 0; i <= 3; i++) { const y = Math.min(height - 0.5, Math.round(i * wordSheet.lineH) + 0.5); c.moveTo(0, y); c.lineTo(width, y) }
                        c.stroke()
                    }
                }
                Repeater {
                    model: wordPage ? ["#b0b2ac", "#dedfd7"] : []
                    Text {
                        required property int index
                        required property var modelData
                        objectName: "wordTrace"
                        x: Math.round(8 * root.u); y: wordSheet.readH + index * wordSheet.lineH
                        width: parent.width - 2 * x; height: wordSheet.lineH
                        verticalAlignment: Text.AlignVCenter; fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: Math.round(20 * root.u); font.pixelSize: Math.round(wordSheet.lineH * 0.62)
                        color: modelData; text: writtenFor(chosen)
                    }
                }
                InkCanvas { id: wordInk; objectName: "ink"; anchors.fill: wordLines; key: wordPage ? root.sheetKey : ""; file: wordPage ? root.sheetFile : "" }
                // Notes cover the reading half only. The practice lines and their ink stay in place.
                Rectangle {
                    objectName: "note"
                    visible: wordPage && helpOpen
                    width: parent.width; height: wordSheet.readH
                    color: "#f3f4ec"; radius: Math.round(6 * root.u)
                    MouseArea { anchors.fill: parent }
                    Label {
                        objectName: "helpText"
                        anchors.fill: parent; anchors.margins: Math.round(16 * root.u)
                        wrapMode: Text.Wrap; verticalAlignment: Text.AlignTop; lineHeight: 1.3
                        fontSizeMode: Text.Fit; minimumPixelSize: Math.round(12 * root.u); font.pixelSize: Math.round(20 * root.u)
                        text: !wordPage ? "" : [current[2], shown && shown.focus && shown.jp.indexOf(shown.focus) < 0 ? shown.focus : "",
                                                shown && typeof shown.parts === "string" ? shown.parts
                                                : shown ? partList(shown.parts).map(p => p.jp + (p.gloss ? "   " + p.gloss : "")).join("\n") : ""]
                                                .filter(Boolean).join("\n\n")
                    }
                }
            }

            // Phrases and chapter checks: several sentences on one sheet, as many as fit. Each row has the Japanese with
            // its romaji beneath and a writing band with the sentence printed pale to trace. In a chapter check the row
            // shows its situation, and its eye reveals the answer, reading and trace together. Bookmarks and eyes sit
            // in a gutter to the left of the ink, where a finger tap is never taken for writing.
            Item {
                id: phrases
                objectName: "phraseSheet"
                visible: phraseSheet
                Layout.topMargin: Math.round(10 * root.u)
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 200
                readonly property real minRow: Math.round(160 * root.u)
                readonly property int perSheet: Math.max(1, Math.min(Math.max(1, phraseRows.length), Math.floor(height / minRow)))
                readonly property real rowH: height / perSheet
                readonly property real side: Math.round(52 * root.u)
                readonly property real textH: Math.round(rowH * 0.5)

                Repeater {
                    model: phraseSheet ? phrases.perSheet : 0
                    Item {
                        id: phraseControls
                        required property int index
                        readonly property int row: sheetStart + index
                        visible: row < phraseRows.length
                        y: index * phrases.rowH; width: phrases.side; height: phrases.rowH
                        Column {
                            y: Math.round(6 * root.u)
                            spacing: Math.round(4 * root.u)
                            IconBtn { objectName: "rowEye" + phraseControls.index; name: "eye"; visible: questionSheet
                                      on: !revealed(phraseControls.row); onHit: toggleRow(phraseControls.row) }
                            IconBtn { objectName: "rowBookmark" + phraseControls.index; name: "bookmark"
                                      on: isBookmarked(page, phraseControls.row); onHit: toggleBookmark(page, phraseControls.row) }
                        }
                    }
                }
                Item {
                    id: phraseArea
                    x: phrases.side; width: parent.width - x; height: parent.height
                    Canvas {
                        id: phraseRules
                        anchors.fill: parent
                        onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
                        Connections { target: phrases; function onPerSheetChanged() { phraseRules.requestPaint() } }
                        onPaint: {
                            const c = getContext("2d")
                            c.reset(); c.lineWidth = 1
                            c.strokeStyle = "#c9cbc1"; c.beginPath()
                            for (let r = 1; r < phrases.perSheet; r++) { const y = Math.round(r * phrases.rowH) + 0.5; c.moveTo(0, y); c.lineTo(width, y) }
                            c.stroke()
                            // A faint rule between the reading and the writing band of each row.
                            c.strokeStyle = "#e6e7df"; c.beginPath()
                            for (let r = 0; r < phrases.perSheet; r++) {
                                const y = Math.round(r * phrases.rowH + phrases.textH) + 0.5
                                c.moveTo(0, y); c.lineTo(width, y)
                            }
                            c.stroke()
                        }
                    }
                    Repeater {
                        model: phraseSheet ? phrases.perSheet : 0
                        Item {
                            id: phraseRow
                            required property int index
                            readonly property int row: sheetStart + index
                            readonly property var sentence: phraseRows[row] || null
                            readonly property bool open: revealed(row)
                            objectName: "phrase" + index
                            visible: !!sentence
                            y: index * phrases.rowH; width: phraseArea.width; height: phrases.rowH
                            Label {
                                objectName: "phrasePrompt"
                                visible: questionSheet
                                x: Math.round(8 * root.u); y: Math.round(6 * root.u)
                                width: parent.width - 2 * x; height: Math.round(phrases.textH * 0.36)
                                wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
                                fontSizeMode: Text.Fit; minimumPixelSize: Math.round(12 * root.u); font.pixelSize: Math.round(19 * root.u)
                                text: phraseRow.sentence ? phraseRow.sentence.prompt : ""
                            }
                            ColumnLayout {
                                id: sentenceText
                                objectName: "phraseModel"
                                visible: phraseRow.open
                                x: Math.round(8 * root.u)
                                y: questionSheet ? Math.round(phrases.textH * 0.4) : Math.round(4 * root.u)
                                width: parent.width - 2 * x
                                height: phrases.textH - y - Math.round(3 * root.u)
                                spacing: 0
                                readonly property string jp: phraseRow.sentence ? phraseRow.sentence.jp : ""
                                readonly property string kana: phraseRow.sentence ? phraseRow.sentence.kana : ""
                                readonly property string romaji: phraseRow.sentence ? phraseRow.sentence.romaji : ""
                                readonly property string english: questionSheet || !phraseRow.sentence ? "" : phraseRow.sentence.english
                                Repeater {
                                    model: [
                                        { value: sentenceText.kana !== sentenceText.jp ? sentenceText.kana : "", size: 15 },
                                        { value: sentenceText.jp, size: 29 },
                                        { value: sentenceText.romaji, size: 16 },
                                        { value: sentenceText.english, size: 18 }
                                    ]
                                    Text {
                                        required property int index
                                        required property var modelData
                                        objectName: "phraseText" + index
                                        visible: text.length > 0
                                        text: modelData.value
                                        Layout.fillWidth: true; Layout.fillHeight: true
                                        Layout.minimumHeight: 0
                                        Layout.preferredHeight: modelData.size * root.u
                                        font.pixelSize: Math.round(modelData.size * root.u)
                                        fontSizeMode: Text.Fit; minimumPixelSize: 1
                                        verticalAlignment: Text.AlignVCenter
                                        color: index === 2 ? "#505050" : "#202020"
                                    }
                                }
                            }
                            Text {
                                objectName: "phraseTrace"
                                visible: phraseRow.open
                                x: Math.round(8 * root.u); y: phrases.textH
                                width: parent.width - 2 * x; height: phrases.rowH - phrases.textH
                                verticalAlignment: Text.AlignVCenter; fontSizeMode: Text.HorizontalFit
                                minimumPixelSize: Math.round(16 * root.u); font.pixelSize: Math.round(height * 0.58)
                                color: "#cfd1c9"; text: phraseRow.sentence ? phraseRow.sentence.write : ""
                            }
                        }
                    }
                    InkCanvas { id: phraseInk; objectName: "ink"; anchors.fill: parent; key: phraseSheet ? root.sheetKey : ""; file: phraseSheet ? root.sheetFile : "" }
                }
            }

            // A grammar lesson reads like a chapter of a book, one section per item: the pattern, plain explanation,
            // an analogy, examples with kana and romaji beside them, then the usual slips and a summary on the last
            // section. Lined paper below takes ink for the learner's own sentences.
            Item {
                id: reader
                objectName: "grammarBook"
                visible: grammarBook
                Layout.topMargin: Math.round(6 * root.u)
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 200
                readonly property real bandH: Math.round(height * 0.26)
                readonly property var sections: grammarBook ? bookSections(chosen) : []
                readonly property bool first: chosen === 0
                readonly property bool last: chosen === lesson.items.length - 1
                Connections {
                    target: root
                    function onChosenChanged() { bookText.contentY = 0 }
                    function onPageChanged() { bookText.contentY = 0 }
                }
                Flickable {
                    id: bookText
                    objectName: "lessonPage"
                    width: parent.width; height: parent.height - reader.bandH - Math.round(10 * root.u)
                    clip: true
                    contentWidth: width; contentHeight: bookColumn.implicitHeight + Math.round(24 * root.u)
                    interactive: contentHeight > height + 1
                    boundsBehavior: Flickable.StopAtBounds
                    ColumnLayout {
                        id: bookColumn
                        // A comfortable reading measure on a wide page.
                        x: Math.round((bookText.width - width) / 2); width: Math.min(bookText.width, Math.round(720 * root.u))
                        spacing: 0
                        // Chapter opening, on the first section only.
                        Label {
                            objectName: "chapterTitle"
                            visible: reader.first && !!grammarChapter && text !== ""
                            Layout.fillWidth: true; Layout.topMargin: Math.round(6 * root.u)
                            wrapMode: Text.Wrap; font.family: "Georgia"; font.pixelSize: Math.round(32 * root.u)
                            text: grammarChapter ? str(grammarChapter.title) : ""
                        }
                        Label {
                            visible: reader.first && text !== ""
                            Layout.fillWidth: true; Layout.topMargin: Math.round(4 * root.u)
                            wrapMode: Text.Wrap; font.family: "Georgia"; font.italic: true; color: "#60685e"; font.pixelSize: Math.round(19 * root.u)
                            text: grammarChapter ? str(grammarChapter.subtitle) : ""
                        }
                        Label {
                            visible: reader.first && text !== ""
                            Layout.fillWidth: true; Layout.topMargin: Math.round(10 * root.u)
                            wrapMode: Text.Wrap; color: "#49574f"; font.pixelSize: Math.round(16 * root.u)
                            text: grammarChapter ? str(grammarChapter.before) : ""
                        }
                        Repeater {
                            model: reader.first && grammarChapter ? textList(grammarChapter.intro) : []
                            Label {
                                required property var modelData
                                Layout.fillWidth: true; Layout.topMargin: Math.round(12 * root.u)
                                wrapMode: Text.Wrap; lineHeight: 1.35; font.family: "Georgia"; font.pixelSize: Math.round(20 * root.u)
                                text: modelData
                            }
                        }
                        Repeater {
                            model: reader.first && grammarChapter && Array.isArray(grammarChapter.terms) ? grammarChapter.terms : []
                            Label {
                                required property var modelData
                                Layout.fillWidth: true; Layout.topMargin: Math.round(6 * root.u)
                                wrapMode: Text.Wrap; textFormat: Text.StyledText; font.pixelSize: Math.round(18 * root.u)
                                text: "<b>" + escaped(modelData && modelData.term) + "</b>   " + escaped(modelData && modelData.meaning)
                            }
                        }
                        Rectangle { visible: reader.first && !!grammarChapter; Layout.fillWidth: true; Layout.topMargin: Math.round(18 * root.u); implicitHeight: 1; color: root.rule }

                        Repeater {
                            model: reader.sections
                            ColumnLayout {
                                required property var modelData
                                objectName: "bookSection"
                                Layout.fillWidth: true
                                spacing: 0
                                Label {
                                    objectName: "sectionHeading"
                                    Layout.fillWidth: true; Layout.topMargin: Math.round(18 * root.u)
                                    wrapMode: Text.Wrap; font.family: "Georgia"; font.pixelSize: Math.round(27 * root.u)
                                    text: modelData.heading
                                }
                                Rectangle {
                                    visible: modelData.pattern !== ""
                                    Layout.fillWidth: true; Layout.topMargin: Math.round(12 * root.u)
                                    implicitHeight: patternText.implicitHeight + Math.round(20 * root.u)
                                    color: "#f3f4ec"; radius: Math.round(6 * root.u)
                                    Label {
                                        id: patternText
                                        objectName: "pattern"
                                        x: Math.round(14 * root.u); y: Math.round(10 * root.u); width: parent.width - 2 * x
                                        wrapMode: Text.Wrap; font.pixelSize: Math.round(24 * root.u)
                                        text: modelData.pattern
                                    }
                                }
                                Repeater {
                                    model: modelData.body
                                    Label {
                                        required property var modelData
                                        objectName: "bookBody"
                                        Layout.fillWidth: true; Layout.topMargin: Math.round(12 * root.u)
                                        wrapMode: Text.Wrap; lineHeight: 1.35; font.family: "Georgia"; font.pixelSize: Math.round(20 * root.u)
                                        text: modelData
                                    }
                                }
                                RowLayout {
                                    visible: modelData.analogy !== ""
                                    Layout.fillWidth: true; Layout.topMargin: Math.round(14 * root.u)
                                    spacing: Math.round(12 * root.u)
                                    Rectangle { Layout.fillHeight: true; implicitWidth: Math.round(3 * root.u); color: root.accent }
                                    Label {
                                        objectName: "analogy"
                                        Layout.fillWidth: true
                                        wrapMode: Text.Wrap; lineHeight: 1.3; font.family: "Georgia"; font.italic: true; font.pixelSize: Math.round(19 * root.u)
                                        text: modelData.analogy
                                    }
                                }
                                Repeater {
                                    model: modelData.examples
                                    ColumnLayout {
                                        required property var modelData
                                        objectName: "bookExample"
                                        Layout.fillWidth: true; Layout.topMargin: Math.round(16 * root.u)
                                        spacing: Math.round(3 * root.u)
                                        Ruby {
                                            Layout.fillWidth: true
                                            jp: modelData.jp; romaji: modelData.romaji; kana: modelData.kana
                                            size: Math.round(30 * root.u); english: modelData.english
                                        }
                                        Label {
                                            visible: text !== ""
                                            Layout.fillWidth: true
                                            wrapMode: Text.Wrap; color: "#49574f"; lineHeight: 1.25; font.pixelSize: Math.round(17 * root.u)
                                            text: modelData.note
                                        }
                                    }
                                }
                            }
                        }

                        // A two-way question, when the item has one. Feedback only; it never counts toward progress.
                        Rectangle { visible: !!quiz; Layout.fillWidth: true; Layout.topMargin: Math.round(22 * root.u); implicitHeight: 1; color: root.rule }
                        Label {
                            objectName: "quizQuestion"
                            visible: !!quiz
                            Layout.fillWidth: true; Layout.topMargin: Math.round(14 * root.u)
                            wrapMode: Text.Wrap; font.pixelSize: Math.round(19 * root.u)
                            text: !quiz ? "" : typeof quiz.question === "string" && quiz.question ? quiz.question
                                  : typeof quiz.tryIt === "string" && quiz.tryIt ? quiz.tryIt : ""
                        }
                        RowLayout {
                            visible: !!quiz
                            Layout.fillWidth: true; Layout.topMargin: Math.round(12 * root.u)
                            spacing: Math.round(16 * root.u)
                            Choice { objectName: "choice0"; which: 0; Layout.fillWidth: true; Layout.preferredWidth: 1 }
                            Choice { objectName: "choice1"; which: 1; Layout.fillWidth: true; Layout.preferredWidth: 1 }
                        }
                        Label {
                            objectName: "feedback"
                            visible: !!quiz && picked >= 0
                            Layout.fillWidth: true; Layout.topMargin: Math.round(14 * root.u)
                            wrapMode: Text.Wrap; font.pixelSize: Math.round(19 * root.u); font.bold: true
                            color: quiz && picked === quiz.correct ? root.ink : root.accent
                            text: !quiz || picked < 0 ? "" : (quiz.solution || quiz.choices[quiz.correct])
                                  + (quiz.solutionReading ? "\n" + quiz.solutionReading : "")
                        }
                        Label {
                            objectName: "why"
                            visible: !!quiz && picked >= 0 && text !== ""
                            Layout.fillWidth: true; Layout.topMargin: Math.round(6 * root.u)
                            wrapMode: Text.Wrap; lineHeight: 1.25; font.pixelSize: Math.round(18 * root.u)
                            text: quiz && typeof quiz.why === "string" ? quiz.why : ""
                        }

                        // Chapter close, on the last section only.
                        Kicker { visible: reader.last && bookMistakes.length > 0; Layout.topMargin: Math.round(26 * root.u); text: "COMMON SLIPS" }
                        Repeater {
                            model: reader.last ? bookMistakes : []
                            Label {
                                required property var modelData
                                Layout.fillWidth: true; Layout.topMargin: Math.round(8 * root.u)
                                wrapMode: Text.Wrap; lineHeight: 1.3; font.pixelSize: Math.round(18 * root.u)
                                text: modelData
                            }
                        }
                        Kicker { visible: reader.last && bookSummary.length > 0; Layout.topMargin: Math.round(24 * root.u); text: "IN SHORT" }
                        Repeater {
                            model: reader.last ? bookSummary : []
                            Label {
                                required property var modelData
                                Layout.fillWidth: true; Layout.topMargin: Math.round(8 * root.u)
                                wrapMode: Text.Wrap; lineHeight: 1.35; font.family: "Georgia"; font.pixelSize: Math.round(19 * root.u)
                                text: modelData
                            }
                        }
                    }
                }
                // Lined paper with the section's first example printed pale to trace, then blank lines.
                Item {
                    id: bookBand
                    y: parent.height - reader.bandH; width: parent.width; height: reader.bandH
                    readonly property real lineH: height / 3
                    Rectangle { width: parent.width; height: 1; color: root.rule }
                    Canvas {
                        anchors.fill: parent
                        onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
                        onPaint: {
                            const c = getContext("2d")
                            c.reset(); c.strokeStyle = "#d5d6cd"; c.lineWidth = 1
                            c.beginPath()
                            for (let i = 1; i <= 3; i++) { const y = Math.min(height - 0.5, Math.round(i * bookBand.lineH) + 0.5); c.moveTo(0, y); c.lineTo(width, y) }
                            c.stroke()
                        }
                    }
                    Text {
                        objectName: "bookTrace"
                        x: Math.round(8 * root.u); width: parent.width - 2 * x; height: bookBand.lineH
                        verticalAlignment: Text.AlignVCenter; fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: Math.round(16 * root.u); font.pixelSize: Math.round(bookBand.lineH * 0.55)
                        color: "#cfd1c9"; text: bookTrace
                    }
                    InkCanvas { id: bookInk; objectName: "ink"; anchors.fill: parent; key: grammarBook ? root.sheetKey : ""; file: grammarBook ? root.sheetFile : "" }
                }
            }

            Label {
                visible: grid
                Layout.topMargin: Math.round(4 * root.u); Layout.fillWidth: true; elide: Text.ElideRight
                font.pixelSize: Math.round(11 * root.u); color: "#60685e"
                text: "Stroke diagrams: KanjiVG © Ulrich Apel · CC BY-SA 3.0"
            }
            // Footer. Its centre is left free for the tablet trial's Exit button.
            Item {
                Layout.topMargin: Math.round(8 * root.u); Layout.fillWidth: true; implicitHeight: Math.round(42 * root.u)
                IconBtn { objectName: "prev"; visible: !reviewing; anchors.verticalCenter: parent.verticalCenter; name: "prev"; enabled: adjacentPage(-1) >= 0; onHit: moveTo(adjacentPage(-1)) }
                IconBtn { objectName: "next"; visible: !reviewing; anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right
                          name: adjacentPage(1) < 0 ? "finish" : "next"; dark: true
                          onHit: adjacentPage(1) < 0 ? backToList() : moveTo(adjacentPage(1)) }
            }
        }
    }

    // Large practice for one kana or kanji: full stroke order, two big traces and two blank cells.
    // Covers the worksheet and blocks its input until Back. Ink here is kept per item.
    Rectangle {
        id: zoom
        objectName: "zoom"
        visible: zoomRow >= 0
        anchors.fill: parent
        color: root.paper
        readonly property string glyph: zoomRow >= 0 && (grid || kanjiPage) ? lesson.items[zoomRow][0] : ""
        readonly property var geometry: diagrams[glyph] || []
        // Stroke whose wording shows under the strip. Tapping a panel selects it.
        property int step: 0
        Connections { target: root; function onZoomRowChanged() { zoom.step = 0 } }
        MouseArea { anchors.fill: parent }

        ColumnLayout {
            anchors.fill: parent; anchors.margins: root.gutter; anchors.bottomMargin: root.gutter + root.navInset
            spacing: Math.round(8 * root.u)

            RowLayout {
                Layout.fillWidth: true
                spacing: Math.round(14 * root.u)
                IconBtn { objectName: "closeZoom"; name: "back"; onHit: closeZoom() }
                Label { Layout.preferredWidth: implicitWidth; Layout.minimumWidth: 0; elide: Text.ElideRight
                        font.family: "Georgia"; font.pixelSize: Math.round((kanjiPage ? 20 : 26) * root.u)
                        text: zoom.glyph + "   " + (kanjiPage && zoomRow >= 0 ? kanaFor(zoomRow) + "  " : "") + reading + (kanjiPage ? "  ·  " + current[1] : "") }
                Item { Layout.fillWidth: true }
                IconBtn {
                    objectName: "zoomBookmark"; name: "bookmark"
                    on: zoomRow >= 0 && isBookmarked(page, zoomRow)
                    onHit: toggleBookmark(page, zoomRow)
                }
            }
            Row {
                id: zoomStrip
                Layout.fillWidth: true
                readonly property real panelW: Math.min(150 * root.u, (width - 8 * Math.max(0, zoom.geometry.length - 1)) / Math.max(1, zoom.geometry.length))
                Layout.preferredHeight: panelW
                spacing: 8
                Repeater {
                    model: root.panelSlots
                    Rectangle {
                        required property int index
                        readonly property bool used: index < zoom.geometry.length
                        objectName: "zoomPanel"
                        visible: used
                        width: used ? zoomStrip.panelW : 0; height: width
                        color: "#f4f4ed"; radius: 6
                        Rectangle {
                            anchors.fill: parent
                            visible: parent.index === zoom.step
                            color: "transparent"; radius: parent.radius
                            border.color: root.accent; border.width: Math.round(2 * root.u)
                        }
                        StrokeDiagram { anchors.fill: parent; anchors.margins: 6; glyph: parent.used ? zoom.glyph : ""; step: parent.index; markScale: 1.1 }
                        Label { x: 6; y: 3; text: parent.index + 1; color: "#923821"; font.weight: Font.DemiBold; font.pixelSize: Math.round(16 * root.u) }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: zoom.step = parent.index }
                    }
                }
            }
            Label { objectName: "credit"; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: Math.round(11 * root.u); color: "#4d564b"
                    text: strokeCredit }

            // Two columns by two rows: dark trace, pale trace, then two blank cells. Ink covers all four.
            Item {
                id: pad
                objectName: "zoomPad"
                Layout.fillWidth: true; Layout.fillHeight: true
                Canvas {
                    id: padLines
                    anchors.fill: parent
                    onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
                    onPaint: {
                        const c = getContext("2d")
                        c.reset()
                        c.strokeStyle = "#c9cbc1"; c.lineWidth = 1.5
                        c.strokeRect(0.75, 0.75, width - 1.5, height - 1.5)
                        c.beginPath()
                        c.moveTo(Math.round(width / 2) + 0.5, 0); c.lineTo(Math.round(width / 2) + 0.5, height)
                        c.moveTo(0, Math.round(height / 2) + 0.5); c.lineTo(width, Math.round(height / 2) + 0.5)
                        c.stroke()
                        // Faint centre guides in each cell.
                        c.strokeStyle = "#ecece4"; c.lineWidth = 1
                        c.beginPath()
                        for (const fx of [0.25, 0.75]) { c.moveTo(width * fx, 0); c.lineTo(width * fx, height) }
                        for (const fy of [0.25, 0.75]) { c.moveTo(0, height * fy); c.lineTo(width, height * fy) }
                        c.stroke()
                    }
                }
                Repeater {
                    model: ["#b0b2ac", "#dedfd7"]
                    StrokeDiagram {
                        required property int index
                        required property var modelData
                        objectName: "zoomTrace"
                        x: index * pad.width / 2 + 10; y: 10; width: pad.width / 2 - 20; height: pad.height / 2 - 20
                        glyph: zoom.glyph; baseColor: modelData
                    }
                }
                InkCanvas { id: zoomInk; objectName: "zoomInk"; anchors.fill: parent; key: root.zoomKey; file: root.zoomRow >= 0 ? root.zoomFile : "" }
            }
            // Footer: neighbouring items at the sides, centre left free for the trial's Exit button.
            Item {
                Layout.fillWidth: true; implicitHeight: Math.round(42 * root.u)
                IconBtn { objectName: "prevKana"; anchors.verticalCenter: parent.verticalCenter; name: "prev"
                          enabled: zoomRow > 0; onHit: openZoom(zoomRow - 1) }
                IconBtn { objectName: "nextKana"; anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; name: "next"
                          enabled: zoomRow >= 0 && zoomRow < lesson.items.length - 1; onHit: openZoom(zoomRow + 1) }
            }
        }
    }

    Library { id: library; anchors.fill: parent; host: root; visible: root.browsing && !root.setupOpen && !root.summaryOpen && !root.profilesOpen }
    Loader {
        anchors.fill: parent
        id: profiles
        visible: !root.setupOpen
        active: root.profilesOpen
        sourceComponent: Component { Profiles { host: root } }
    }
    // Home, Library, Profile and Exit on every page, above every overlay. Exit stays during setup.
    NavBar { id: navBar; z: 200; host: root }
    // Keep the library and the exercise out of the hit-test path while reviewing results.
    Loader {
        visible: active
        anchors.fill: parent
        active: root.summaryOpen
        sourceComponent: Component {
            Rectangle {
                color: root.paper
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 40 * root.u
                    anchors.bottomMargin: 100 * root.u
                    spacing: 14 * root.u
                    RowLayout {
                        Layout.fillWidth: true
                        Label { text: practiceTitle.toUpperCase() + "   /   " + profileName; font.bold: true; font.letterSpacing: root.u }
                        Item { Layout.fillWidth: true }
                        Btn { objectName: "summaryLibrary"; caption: "Library"; onHit: showLibrary() }
                    }
                    Rectangle { Layout.fillWidth: true; implicitHeight: 2 * root.u; color: root.ink }
                    // The items just practised, with their answers. Nothing is graded.
                    Label {
                        Layout.fillWidth: true
                        font.pixelSize: 38 * root.u
                        text: queue.length + " / " + queue.length
                    }
                    Item { Layout.fillHeight: true }
                    Repeater {
                        model: root.queue
                        ColumnLayout {
                            required property var modelData
                            readonly property var sourceLesson: root.course[modelData[0]]
                            readonly property int row: modelData[1]
                            Layout.fillWidth: true
                            spacing: 5 * root.u
                            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: root.rule }
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: 0
                                    Label {
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                        text: sourceLesson.drills ? sourceLesson.drills[row].answer + "    " + sourceLesson.answerReadings[row] : sourceLesson.items[row][0] + "    " + sourceLesson.romaji[row]
                                        font.pixelSize: 28 * root.u
                                    }
                                    Label {
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                        text: sourceLesson.drills ? sourceLesson.drills[row].prompt : sourceLesson.items[row][1]
                                        font.pixelSize: 16 * root.u
                                    }
                                }
                                IconBtn { name: "bookmark"; on: root.isBookmarked(modelData[0], row); onHit: root.toggleBookmark(modelData[0], row) }
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12 * root.u
                        Item { Layout.fillWidth: true }
                        IconBtn {
                            objectName: "summaryContinue"
                            dark: true; name: practiceOrigin + 1 >= course.length ? "finish" : "next"
                            onHit: practiceMode === "quick" ? resumeStudy() : continueCourse()
                        }
                    }
                }
            }
        }
    }
}
