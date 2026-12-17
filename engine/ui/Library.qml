import QtQuick
import QtQuick.Layouts

// Home and the Library, laid out as open paper: borderless text on a wide margin, hairline rules, no cards.
// Home continues where the learner stopped and shows how far through the course they are. The Library lists
// levels, the saved items and a subject index; a level opens its chapters, a chapter its lessons and checkpoint,
// a subject every item. Study loads it full screen as an overlay. It reads host.course, host.progress,
// host.visited and host.bookmarks (keys lesson.id + "/" + row) and never changes them; every action goes back to
// the host. Nothing animates, hovers or scrolls: long lists turn pages, which suits e-paper refresh. Study's
// fixed bar sits in the bottom host.navInset, which this page leaves empty.
Item {
    id: lib
    objectName: "library"
    required property var host

    readonly property real u: Math.min(host.u, host.height / 1080, host.width / 810)
    readonly property color paper: lib.host.paper
    readonly property color ink: "#1f201b"
    readonly property color soft: "#5d5f53"
    readonly property color faint: "#9a9a8e"
    readonly property color rule: "#d7d6c9"
    readonly property color press: "#e8e6da"
    readonly property color mid: "#a8a79c"
    // The one accent: where the learner is and the checkpoint.
    readonly property color accent: "#953c29"
    readonly property real reserve: Math.round(80 * u)
    readonly property real margin: Math.round(Math.min(64 * u, width * 0.08))
    readonly property real topH: Math.round(72 * u)
    readonly property real line: Math.max(1, Math.round(1.5 * u))
    readonly property string serif: "Georgia"
    readonly property string mincho: "Hiragino Mincho ProN"

    // "home" (the Home tab), "library", "saved", "level", "chapter" or "category". Study treats "home" as the top.
    property string view: "home"
    property string level: "N5"
    property int chapterIndex: 0
    property string kind: ""
    // "all" or "saved".
    property string filter: "all"
    property int sheet: 0

    function reset(destination = "home") {
        grammarGuide = false; view = destination; level = "N5"; chapterIndex = 0; kind = ""; filter = "all"; sheet = 0
    }
    function showLibrary() { grammarGuide = false; view = "library"; sheet = 0 }
    function showSaved() { grammarGuide = false; view = "saved"; sheet = 0 }
    property int planStage: -1
    property bool grammarFromN5: false
    readonly property var studyPlan: host.language !== "ja" ? [] : typeof courseData !== "undefined"
        ? (courseData.n5StudyPlan || []) : typeof n5StudyPlan !== "undefined" ? JSON.parse(JSON.stringify(n5StudyPlan)) : []
    readonly property var stageLessons: {
        if (planStage < 0 || planStage >= studyPlan.length) return []
        const pages = []
        for (const id of studyPlan[planStage].lessons) {
            const page = course.findIndex(lesson => lesson.id === id)
            if (page >= 0) pages.push(page)
        }
        return pages
    }
    function openLevel(id) {
        level = id
        sheet = 0
        planStage = -1
        view = id === "N5" && studyPlan.length ? "plan" : "level"
    }
    function openChapters() { sheet = 0; view = "level" }
    function openPlanStage(stage) { planStage = stage; sheet = 0; view = "planLessons" }
    function openChapter(i) { chapterIndex = Math.max(0, Math.min(i, chapters.length - 1)); sheet = 0; view = "chapter" }
    property bool grammarGuide: false
    function openKind(k, fromN5 = false) { grammarFromN5 = fromN5; grammarGuide = k === "GRAMMAR"; kind = k; filter = "all"; sheet = 0; view = "category" }
    function setFilter(f) { grammarGuide = false; filter = f; sheet = 0 }
    // One step up: a chapter returns to its level, a level or subject to the contents.
    function back() {
        if (view === "chapter") {
            const lv = levelById(level)
            if (!lv.chapters || lv.chapters.indexOf(chapterIndex) < 0) level = "N5"
            openChapters()
        } else if (view === "planLessons" || (view === "category" && grammarFromN5)) {
            openLevel("N5")
        } else showLibrary()
    }

    // Host actions. The subject index explores without moving the reading position when the host supports it.
    function explore(page, row) {
        if (typeof host.exploreItem === "function") host.exploreItem(page, row)
        else host.openLesson(page, row)
    }
    function unsave(page, row) { if (typeof host.toggleBookmark === "function") host.toggleBookmark(page, row) }

    // ---- Data -------------------------------------------------------------------------------------------

    readonly property var course: host.course || []
    readonly property var kindOrder: ["HIRAGANA", "KATAKANA", "KANJI", "VOCABULARY", "GRAMMAR", "SENTENCES"]
    readonly property var kindUnit: ({ HIRAGANA: "characters", KATAKANA: "characters", KANJI: "kanji",
                                       VOCABULARY: "words", GRAMMAR: "patterns", SENTENCES: host.language === "ja" ? "sentences" : "exercises" })
    readonly property var filters: [{ key: "all", name: "All" }, { key: "saved", name: "Saved" }]

    function kindName(kind) { const k = host.activityLabel(kind); return k ? k.charAt(0) + k.slice(1).toLowerCase() : "" }
    function chapterNumber(name) { const m = /^(\d+)\s+(.*)$/.exec(name || ""); return m ? m[1] : "" }
    function chapterTitle(name) { const m = /^(\d+)\s+(.*)$/.exec(name || ""); return m ? m[2] : (name || "Lessons") }
    function chapterLabel(i) {
        const c = chapters[i]
        return c ? (chapterNumber(c.name) || String(i + 1).padStart(2, "0")) : ""
    }
    function gridKind(k) { return k === "HIRAGANA" || k === "KATAKANA" || k === "KANJI" }
    function lessonGoal(l) { return l ? (l.goal || l.task || "") : "" }
    function shortTitle(t) {
        const s = String(t || "").replace(/^Katakana /, "").replace(/^Checkpoint: /, "")
        return s.charAt(0).toUpperCase() + s.slice(1)
    }
    function checkpointText(l) {
        if (!l) return ""
        const c = l.checkpoint
        if (typeof c === "string" && c) return c
        if (c && typeof c === "object") return c.text || c.goal || c.task || l.goal || ""
        return l.goal || "Put the whole chapter to work in a real situation."
    }
    // A plain description of a chapter, used only when the course gives none.
    function storyFor(pages) {
        const n = {}
        for (const p of pages) n[course[p].kind] = (n[course[p].kind] || 0) + course[p].items.length
        const parts = []
        if (n.HIRAGANA) parts.push("write " + n.HIRAGANA + " hiragana")
        if (n.KATAKANA) parts.push("write " + n.KATAKANA + " katakana")
        if (n.KANJI) parts.push("write " + n.KANJI + " kanji")
        if (n.VOCABULARY) parts.push("learn " + n.VOCABULARY + " words")
        if (n.GRAMMAR) parts.push("learn " + n.GRAMMAR + " grammar points")
        if (n.SENTENCES) parts.push("read and write short sentences")
        if (!parts.length) return ""
        const last = parts.pop()
        return "In this chapter you will " + (parts.length ? parts.join(", ") + " and " + last : last) + "."
    }
    // Whether an item has been opened. The app records no grade, so this is the only state shown.
    function opened(page, row) {
        const p = host.progress || {}
        return !!p[course[page].id + "-" + row]
    }
    function isSaved(page, row) {
        const b = host.bookmarks || {}
        return !!b[course[page].id + "/" + row]
    }
    // Lessons opened out of lessons, for a set of lesson indexes.
    function tally(pages) {
        const v = host.visited || []
        const t = { total: 0, done: 0 }
        for (const page of pages) { t.total++; if (v[page]) t.done++ }
        return t
    }
    function tallyText(t) { return t.done + " of " + t.total + (t.total === 1 ? " lesson" : " lessons") + " opened" }

    // [{ name, goal, all: [lesson index], pages: [ordinary lessons], checkpoint: lesson index or -1 }].
    readonly property var chapters: {
        const out = [], at = {}
        for (let i = 0; i < course.length; i++) {
            const l = course[i], c = l.chapter || ""
            if (!(c in at)) { at[c] = out.length; out.push({ name: c, goal: "", all: [], pages: [], checkpoint: -1 }) }
            const ch = out[at[c]]
            ch.all.push(i)
            if (l.checkpoint) {
                if (ch.checkpoint >= 0) ch.pages.push(ch.checkpoint)
                ch.checkpoint = i
            } else ch.pages.push(i)
            if (!ch.goal && l.chapterGoal) ch.goal = l.chapterGoal
        }
        for (const ch of out) {
            ch.pages.sort((a, b) => a - b)
            if (!ch.goal) ch.goal = storyFor(ch.all)
        }
        return out
    }
    readonly property var chapterOf: {
        const a = []
        chapters.forEach((c, i) => c.all.forEach(p => a[p] = i))
        return a
    }
    readonly property var kinds: {
        const present = {}
        for (const l of course) present[l.kind] = true
        const out = kindOrder.filter(k => present[k])
        for (const k in present) if (out.indexOf(k) < 0) out.push(k)
        return out
    }

    // Course levels. N5 contains the authored chapters; Foundations is a shortcut into its first five chapters.
    // Later levels are not written: they are listed honestly as unavailable, with an illustrative outline.
    readonly property var levels: {
        const all = chapters.map((c, i) => i)
        if (host.language !== "ja")
            return [{ id: "workbook", label: "Chapters", chapters: all, note: host.currentLanguage.name }]
        return [
            { id: "Foundations", label: "Foundations", chapters: all.slice(0, Math.min(5, all.length)),
              note: "Kana, first words and small replies", shortcut: true },
            { id: "N5", label: "N5", chapters: all, note: "Starter course" },
            { id: "N4", label: "N4", outline: ["Plain forms", "Linking with て", "Giving and receiving", "Comparisons", "Conditions with たら"] },
            { id: "N3", label: "N3", outline: ["Passive voice", "Making and letting", "Hearsay and appearance", "Formal requests"] },
            { id: "N2", label: "N2", outline: ["Written connectives", "News and opinion", "Nuance particles", "Set phrases"] },
            { id: "N1", label: "N1", outline: ["Literary forms", "Essays and editorials", "Register and idiom"] }
        ]
    }
    function levelById(id) { return levels.find(l => l.id === id) || levels[1] || levels[0] }
    readonly property var currentLevel: levelById(level)

    readonly property var allPages: { const a = []; for (let i = 0; i < course.length; i++) a.push(i); return a }
    readonly property var overall: { host.visited; return tally(allPages) }
    readonly property var chapterTallies: { host.visited; return chapters.map(c => tally(c.all)) }
    readonly property var kindTallies: {
        const visited = host.visited || []
        const out = {}
        for (let i = 0; i < course.length; i++) {
            const kind = course[i].kind
            const count = out[kind] || (out[kind] = { total: 0, done: 0 })
            count.total++
            if (visited[i]) count.done++
        }
        return out
    }
    readonly property bool fresh: overall.done === 0

    // Where the learner stopped: the host's saved place, which exploring leaves alone.
    readonly property int resumePage: course.length
        ? Math.max(0, Math.min(typeof host.savedPage === "number" ? host.savedPage : host.page, course.length - 1)) : 0
    readonly property var resume: course.length ? course[resumePage] : null
    readonly property int resumeRow: resume
        ? Math.max(0, Math.min(typeof host.savedRow === "number" ? host.savedRow : host.chosen, resume.items.length - 1)) : 0
    readonly property int resumeChapter: chapterOf[resumePage] || 0
    readonly property int firstPage: chapters.length && chapters[0].pages.length ? chapters[0].pages[0] : 0
    // What Home shows: the first lesson for a new learner, otherwise where they stopped.
    readonly property int homePage: fresh ? firstPage : resumePage
    readonly property var homeLesson: course.length ? course[homePage] : null
    readonly property string homeGlyphs: {
        const l = homeLesson
        if (!l || l.checkpoint) return ""
        return l.items.every(i => String(i[0]).length < 3) ? l.items.map(i => i[0]).join("　") : String(l.items[resumeRow][0])
    }

    // Every item of the chosen subject, then the ones that pass the filter.
    readonly property var kindEntries: {
        host.progress; host.bookmarks
        const out = []
        if (view !== "category") return out
        for (let page = 0; page < course.length; page++) {
            const l = course[page]
            if (l.kind !== kind) continue
            for (let row = 0; row < l.items.length; row++) {
                const sentence = l.checkSentences && l.checkSentences[row]
                const item = sentence ? [sentence.answer, sentence.english] : l.items[row]
                out.push({ page: page, row: row, item, kana: sentence ? sentence.kana : (l.kana || [])[row], lesson: l, opened: opened(page, row), saved: isSaved(page, row) })
            }
        }
        return out
    }
    readonly property var filterCounts: ({ all: kindEntries.length, saved: kindEntries.filter(e => e.saved).length })
    // Grammar chapters from the course when it supplies them: core chapters by number, then reading help.
    readonly property var grammarChapters: {
        const out = []
        for (let page = 0; page < course.length; page++) {
            const l = course[page], g = l.grammarChapter
            if (l.kind !== "GRAMMAR" || !g || typeof g !== "object") continue
            const help = g.part === "reading-help"
            const n = Number(g.number)
            out.push({ page: page, row: 0, lesson: l, help: help, n: isFinite(n) ? n : 999,
                       topic: { detail: String(g.subtitle || "") },
                       item: [l.topic && l.topic.sample ? l.topic.sample : String(l.items[0][0]),
                              (help ? "Reading help  ·  " : isFinite(n) ? n + "   " : "") + String(g.title || l.title)] })
        }
        return out.sort((a, b) => (a.help - b.help) || (a.n - b.n) || (a.page - b.page))
    }
    // An entry point by communicative goal. Sound and spelling help stays within reach.
    readonly property var shownEntries: {
        if (grammarGuide && kind === "GRAMMAR") {
            if (grammarChapters.length) return grammarChapters
            return kindEntries.filter(e => e.row === 0 && e.lesson.topic)
                .sort((a,b) => a.lesson.topic.order - b.lesson.topic.order)
                .map(e => ({page:e.page, row:0, lesson:e.lesson, topic:e.lesson.topic,
                            item:[e.lesson.topic.sample, e.lesson.topic.title]}))
        }
        return filter === "saved" ? kindEntries.filter(e => e.saved) : kindEntries
    }
    // Saved items in course order. Keys are lesson.id + "/" + row; a checkpoint row is its own sentence.
    // Keys for lessons or rows this course no longer has are skipped, never removed.
    readonly property var savedEntries: {
        const b = host.bookmarks || {}
        const at = {}
        course.forEach((l, i) => at[l.id] = i)
        const out = []
        for (const key in b) {
            if (!b[key]) continue
            const cut = key.lastIndexOf("/")
            const page = cut > 0 ? at[key.slice(0, cut)] : undefined
            const row = Number(key.slice(cut + 1))
            if (page === undefined || !Number.isInteger(row) || row < 0) continue
            const l = course[page]
            const check = Array.isArray(l.checkSentences) ? l.checkSentences[row] : null
            if (check) out.push({ page: page, row: row, lesson: l, jp: String(check.answer || ""), kana: check.kana, en: String(check.english || "") })
            else if (row < l.items.length) out.push({ page: page, row: row, lesson: l, jp: String(l.items[row][0]), kana: (l.kana || [])[row], en: String(l.items[row][1] || "") })
        }
        return out.sort((x, y) => (x.page - y.page) || (x.row - y.row))
    }
    // The subject's lessons for the character chart, keeping only rows with at least one shown item.
    readonly property var gridRows: {
        const out = []
        for (const e of shownEntries) {
            if (!out.length || out[out.length - 1].page !== e.page) out.push({ page: e.page, lesson: e.lesson, cells: [] })
            out[out.length - 1].cells[e.row] = e
        }
        return out
    }
    readonly property int kindLessons: {
        const seen = {}
        for (const e of kindEntries) seen[e.page] = true
        return Object.keys(seen).length
    }

    // The entries of the open chapter: its lessons in order, then the checkpoint.
    readonly property var chapterEntries: {
        const c = chapters[chapterIndex]
        if (!c) return []
        return c.checkpoint >= 0 ? c.pages.concat([c.checkpoint]) : c.pages.slice()
    }

    // ---- Parts ------------------------------------------------------------------------------------------

    component T: Text {
        color: lib.ink
        font.pixelSize: Math.round(20 * lib.u)
        textFormat: Text.PlainText
        elide: Text.ElideRight
    }
    component Kicker: T {
        font.pixelSize: Math.round(14 * lib.u); font.bold: true; font.letterSpacing: 2 * lib.u; color: lib.soft
    }
    component JapaneseEntry: ColumnLayout {
        property string japanese: ""
        property string kana: ""
        property int typeSize: Math.round(32 * lib.u)
        spacing: 0
        T {
            Layout.fillWidth: true
            visible: parent.kana.length > 0 && /[一-龯々]/.test(parent.japanese)
            text: parent.kana
            font.family: lib.mincho; font.pixelSize: Math.round(17 * lib.u)
            fontSizeMode: Text.HorizontalFit; minimumPixelSize: Math.round(13 * lib.u)
        }
        T {
            Layout.fillWidth: true
            text: parent.japanese
            font.family: lib.mincho; font.pixelSize: parent.typeSize
            fontSizeMode: Text.HorizontalFit; minimumPixelSize: Math.round(14 * lib.u)
            wrapMode: Text.WrapAnywhere; maximumLineCount: 2
        }
    }
    component Title: T { font.family: lib.serif; font.pixelSize: Math.round(58 * lib.u); font.letterSpacing: -1 * lib.u }
    // A pressable patch of paper. Pressing greys it at once; release acts. No border, no card.
    component Tap: Rectangle {
        id: tap
        signal hit()
        property bool active: true
        // Spoken name on the desktop; "" leaves the control unnamed.
        property string name: ""
        readonly property bool down: lib.host.pressFeedback && area.pressed
        color: down ? lib.press : "transparent"
        MouseArea { id: area; anchors.fill: parent; enabled: tap.active; onClicked: tap.hit() }
        ActionSemantics { anchors.fill: parent; label: tap.name; onActivated: if (tap.active) tap.hit() }
    }
    // A text link: the caption, underlined when it is the main action.
    component Link: Tap {
        id: link
        property string caption
        property bool primary: false
        property bool chosen: false
        property real size: 20
        name: caption.replace(/[‹›→]/g, "").trim()
        implicitWidth: linkText.implicitWidth + Math.round(24 * lib.u)
        implicitHeight: Math.round(60 * lib.u)
        opacity: active ? 1 : 0.35
        T {
            id: linkText
            anchors.centerIn: parent
            text: link.caption
            font.pixelSize: Math.round(link.size * lib.u)
            font.bold: link.primary || link.chosen
            color: lib.ink
        }
        Rectangle {
            visible: link.primary || link.chosen
            anchors.top: linkText.bottom; anchors.topMargin: Math.round(4 * lib.u)
            x: linkText.x; width: linkText.width; height: Math.max(1, Math.round(2 * lib.u))
            color: lib.ink
        }
    }
    component HairRule: Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: lib.rule }
    component InkRule: Rectangle { Layout.fillWidth: true; implicitHeight: lib.line; color: lib.ink }
    // A short bar under an item: solid once opened, a faint outline before.
    component Mark: Rectangle {
        property bool opened: false
        width: Math.round(24 * lib.u); height: Math.round(5 * lib.u)
        color: opened ? lib.ink : "transparent"
        border.width: opened ? 0 : 1
        border.color: lib.rule
    }
    // A bookmark ribbon: filled when the item is saved.
    component Ribbon: Canvas {
        property bool filled: true
        width: Math.round(18 * lib.u); height: Math.round(24 * lib.u)
        onWidthChanged: requestPaint()
        onFilledChanged: requestPaint()
        onPaint: {
            const c = getContext("2d")
            c.reset()
            c.scale(width / 18, height / 24)
            c.strokeStyle = lib.ink; c.fillStyle = lib.ink; c.lineWidth = 1.6; c.lineJoin = "round"
            c.beginPath()
            c.moveTo(2, 1.5); c.lineTo(16, 1.5); c.lineTo(16, 22.5); c.lineTo(9, 16.5); c.lineTo(2, 22.5); c.closePath()
            if (filled) c.fill()
            c.stroke()
        }
    }
    // Lessons opened in ink over a hairline.
    component Meter: Item {
        id: meter
        property var t: ({ total: 0, done: 0 })
        implicitHeight: Math.round(4 * lib.u)
        Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 1; color: lib.rule }
        Rectangle {
            height: parent.height
            width: meter.t.total ? parent.width * meter.t.done / meter.t.total : 0
            color: lib.ink
        }
    }
    // A row on the page: a hairline under it and pressable across its width.
    component Line: Tap {
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: lib.rule }
    }
    // Previous / page n of m / Next. Hidden when everything fits.
    component Pager: RowLayout {
        id: pager
        property int current: 0
        property int count: 1
        signal go(int to)
        spacing: Math.round(14 * lib.u)
        visible: count > 1
        Link { objectName: "pagePrev"; caption: "‹  Previous"; active: pager.current > 0; onHit: pager.go(pager.current - 1) }
        T {
            Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter
            text: "Page " + (pager.current + 1) + " of " + pager.count
            font.family: lib.serif; font.italic: true; color: lib.soft
        }
        Link { objectName: "pageNext"; caption: "Next  ›"; active: pager.current < pager.count - 1; onHit: pager.go(pager.current + 1) }
    }
    function pageCount(n, per) { return Math.max(1, Math.ceil(n / Math.max(1, per))) }
    function slice(list, at, per, n) {
        const first = Math.min(at, pageCount(n, per) - 1) * per
        return list.slice(first, first + per)
    }

    Rectangle { anchors.fill: parent; color: lib.paper }
    // Swallow every press so nothing reaches the study page underneath.
    MouseArea { anchors.fill: parent }

    // ---- Top line: Back on inner pages ------------------------------------------------------------------
    RowLayout {
        id: topBar
        x: lib.margin - Math.round(12 * lib.u); width: parent.width - 2 * lib.margin + Math.round(24 * lib.u)
        y: Math.round(6 * lib.u); height: lib.topH - Math.round(6 * lib.u)
        spacing: Math.round(8 * lib.u)
        Link {
            objectName: "libraryBack"
            visible: lib.view !== "home" && lib.view !== "library"
            caption: "‹"; size: 32
            ActionSemantics { anchors.fill: parent; label: "Back"; onActivated: lib.back() }
            onHit: lib.back()
        }
        Item { Layout.fillWidth: true }
        Link {
            objectName: "prevChapter"
            visible: lib.view === "chapter" && lib.chapterIndex > 0
            caption: "‹  Chapter " + lib.chapterIndex; size: 18
            active: lib.chapterIndex > 0
            onHit: lib.openChapter(lib.chapterIndex - 1)
        }
        Link {
            objectName: "nextChapter"
            visible: lib.view === "chapter" && lib.chapterIndex + 1 < lib.chapters.length
            caption: "Chapter " + (lib.chapterIndex + 2) + "  ›"; size: 18
            active: lib.chapterIndex < lib.chapters.length - 1
            onHit: lib.openChapter(lib.chapterIndex + 1)
        }
    }

    Item {
        id: frame
        anchors.fill: parent
        anchors.leftMargin: lib.margin; anchors.rightMargin: lib.margin
        anchors.topMargin: lib.topH; anchors.bottomMargin: lib.host.navInset + Math.round(12 * lib.u)
        // Short desktop windows cut the page off above the bar rather than overlapping it.
        clip: true

        Loader {
            anchors.fill: parent
            // Retain the contents page between visits so its ribbon paints with the page.
            active: lib.visible || lib.view === "library"
            sourceComponent: {
                switch (lib.view) {
                case "home": return frame.homePage
                case "library": return frame.contentsPage
                case "saved": return frame.savedViewPage
                case "plan":
                case "planLessons": return frame.planViewPage
                case "level": return frame.levelViewPage
                case "chapter": return frame.chapterViewPage
                case "category": return frame.kindViewPage
                default: return null
                }
            }
        }

        // ---- Home: where to continue, and how far through the course ----------------------------------
        readonly property Component homePage: ColumnLayout {
            id: home
            spacing: 0
            readonly property var lang: lib.host.currentLanguage || ({ native: "", name: "", level: "" })

            RowLayout {
                Layout.fillWidth: true
                spacing: Math.round(14 * lib.u)
                T { text: home.lang.native; font.family: lib.mincho; font.pixelSize: Math.round(24 * lib.u) }
                Kicker {
                    Layout.fillWidth: true
                    text: (home.lang.name + (home.lang.level ? "  ·  " + home.lang.level : "")).toUpperCase()
                }
            }

            Item { Layout.fillHeight: true; Layout.minimumHeight: Math.round(24 * lib.u) }
            Kicker {
                objectName: "homePlace"
                Layout.fillWidth: true
                text: "CHAPTER " + lib.chapterLabel(lib.chapterOf[lib.homePage] || 0)
                      + (lib.homeLesson && lib.homeLesson.checkpoint ? "   ·   CHECKPOINT"
                         : "   ·   LESSON " + (Math.max(0, (lib.chapters[lib.chapterOf[lib.homePage] || 0] || { pages: [] }).pages.indexOf(lib.homePage)) + 1)
                           + " OF " + (lib.chapters[lib.chapterOf[lib.homePage] || 0] || { pages: [] }).pages.length)
                color: lib.accent
            }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(10 * lib.u)
                text: lib.homeLesson ? lib.homeLesson.title : ""
                font.family: lib.serif; font.pixelSize: Math.round(48 * lib.u)
            }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(28 * lib.u)
                visible: lib.homeGlyphs !== ""
                text: lib.homeGlyphs
                fontSizeMode: Text.HorizontalFit; minimumPixelSize: Math.round(28 * lib.u)
                font.family: lib.mincho; font.pixelSize: Math.round(64 * lib.u)
            }
            Rectangle {
                id: continueButton
                objectName: "continue"
                readonly property bool down: lib.host.pressFeedback && continueArea.pressed
                Layout.topMargin: Math.round(40 * lib.u)
                Layout.preferredWidth: Math.max(continueText.implicitWidth + Math.round(72 * lib.u), Math.round(260 * lib.u))
                Layout.preferredHeight: Math.round(76 * lib.u)
                radius: Math.round(6 * lib.u)
                color: down ? "#0d1511" : "#213c32"
                function go() {
                    if (!lib.homeLesson) return
                    if (lib.fresh) lib.host.openLesson(lib.firstPage, 0)
                    else lib.host.resumeStudy()
                }
                T {
                    id: continueText
                    anchors.centerIn: parent
                    text: lib.fresh ? "Begin  →" : "Continue  →"
                    color: lib.paper; font.bold: true; font.pixelSize: Math.round(24 * lib.u)
                }
                MouseArea { id: continueArea; anchors.fill: parent; onClicked: continueButton.go() }
                ActionSemantics { anchors.fill: parent; label: continueText.text; onActivated: continueButton.go() }
            }
            Item { Layout.fillHeight: true; Layout.minimumHeight: Math.round(24 * lib.u) }

            Meter { objectName: "homeMeter"; Layout.fillWidth: true; t: lib.overall; implicitHeight: Math.round(6 * lib.u) }
            T {
                objectName: "homeProgress"
                Layout.fillWidth: true; Layout.topMargin: Math.round(10 * lib.u)
                text: lib.tallyText(lib.overall)
                font.family: lib.serif; font.italic: true; font.pixelSize: Math.round(18 * lib.u); color: lib.soft
            }
        }

        // ---- Library: levels and the subject index ------------------------------------------------------
        readonly property Component contentsPage: ColumnLayout {
            id: contents
            spacing: 0

            Kicker { text: "CONTENTS" }
            Title { Layout.fillWidth: true; Layout.topMargin: Math.round(6 * lib.u); text: "Library" }

            InkRule { Layout.topMargin: Math.round(30 * lib.u) }
            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: Math.round(92 * lib.u)
                spacing: 0
                Repeater {
                    model: lib.levels
                    Tap {
                        id: levelTap
                        required property var modelData
                        objectName: "level-" + modelData.id
                        Layout.fillHeight: true
                        Layout.fillWidth: true
                        Layout.preferredWidth: levelText.implicitWidth + Math.round(20 * lib.u)
                        onHit: lib.openLevel(modelData.id)
                        T {
                            id: levelText
                            anchors.centerIn: parent
                            text: levelTap.modelData.label
                            font.family: lib.serif; font.pixelSize: Math.round(31 * lib.u)
                            font.italic: !!levelTap.modelData.shortcut
                            color: levelTap.modelData.outline ? lib.faint : lib.ink
                        }
                    }
                }
            }
            InkRule {}

            Line {
                objectName: "savedRow"
                Layout.fillWidth: true; Layout.topMargin: Math.round(24 * lib.u); Layout.preferredHeight: Math.round(80 * lib.u)
                name: "Saved, " + lib.savedEntries.length
                onHit: lib.showSaved()
                RowLayout {
                    anchors.fill: parent; spacing: Math.round(16 * lib.u)
                    Ribbon {}
                    T { text: "Saved"; font.family: lib.serif; font.pixelSize: Math.round(30 * lib.u) }
                    T {
                        Layout.fillWidth: true; horizontalAlignment: Text.AlignRight
                        text: lib.savedEntries.length + "   ›"
                        color: lib.soft
                    }
                }
            }

            Kicker { Layout.topMargin: Math.round(36 * lib.u); text: "INDEX" }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(4 * lib.u); Layout.bottomMargin: Math.round(10 * lib.u)
                text: "Look anything up. Home still continues where you stopped."
                font.family: lib.serif; font.italic: true; font.pixelSize: Math.round(18 * lib.u); color: lib.soft
            }
            HairRule {}
            Repeater {
                model: lib.view === "library" ? lib.kinds : []
                Line {
                    id: kindRow
                    required property var modelData
                    readonly property var t: lib.kindTallies[modelData] || ({ total: 0, done: 0 })
                    objectName: "kind-" + modelData
                    Layout.fillWidth: true; Layout.preferredHeight: Math.round(80 * lib.u)
                    onHit: lib.openKind(modelData)
                    RowLayout {
                        anchors.fill: parent; spacing: Math.round(16 * lib.u)
                        T { text: lib.kindName(kindRow.modelData); font.family: lib.serif; font.pixelSize: Math.round(30 * lib.u) }
                        T {
                            Layout.fillWidth: true; horizontalAlignment: Text.AlignRight
                            text: kindRow.t.done + " of " + kindRow.t.total + " lessons opened"
                            color: lib.soft
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }

        // ---- Saved: words, characters and sentences the learner chose to revisit -------------------------
        readonly property Component savedViewPage: ColumnLayout {
            id: savedView
            spacing: 0

            Kicker { text: "LIBRARY" }
            Title { Layout.fillWidth: true; Layout.topMargin: Math.round(6 * lib.u); text: "Saved" }
            HairRule { Layout.topMargin: Math.round(22 * lib.u) }
            Item {
                id: savedBox
                Layout.fillWidth: true; Layout.fillHeight: true
                readonly property real rowH: Math.round(88 * lib.u)
                readonly property int per: Math.max(1, Math.floor(height / rowH))
                readonly property int pages: lib.pageCount(lib.savedEntries.length, per)
                readonly property int at: Math.min(lib.sheet, pages - 1)
                T {
                    anchors.centerIn: parent
                    width: parent.width
                    visible: lib.view === "saved" && lib.savedEntries.length === 0
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    text: "Nothing saved yet. Tap the bookmark beside a word, character or sentence to keep it here."
                    font.family: lib.serif; font.italic: true; font.pixelSize: Math.round(22 * lib.u); color: lib.soft
                }
                Column {
                    width: parent.width
                    Repeater {
                        model: lib.view === "saved" ? lib.slice(lib.savedEntries, savedBox.at, savedBox.per, lib.savedEntries.length) : []
                        Line {
                            id: savedLine
                            required property var modelData
                            objectName: "saved" + modelData.page + "-" + modelData.row
                            width: savedBox.width; height: savedBox.rowH
                            name: modelData.jp + ", " + modelData.en
                            onHit: lib.explore(modelData.page, modelData.row)
                            RowLayout {
                                anchors.fill: parent; spacing: Math.round(20 * lib.u)
                                JapaneseEntry {
                                    Layout.preferredWidth: Math.round(savedBox.width * .42)
                                    japanese: savedLine.modelData.jp
                                    kana: savedLine.modelData.kana || ""
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: Math.round(3 * lib.u)
                                    T {
                                        Layout.fillWidth: true
                                        text: savedLine.modelData.en
                                        wrapMode: Text.Wrap; maximumLineCount: 2
                                        font.family: lib.serif; font.pixelSize: Math.round(21 * lib.u)
                                    }
                                    T {
                                        Layout.fillWidth: true
                                        text: lib.kindName(savedLine.modelData.lesson.checkpoint ? "CHECKPOINT" : savedLine.modelData.lesson.kind)
                                            + "  ·  " + savedLine.modelData.lesson.title
                                        font.pixelSize: Math.round(14 * lib.u); color: lib.soft
                                    }
                                }
                                // The filled ribbon removes the item from this list.
                                Tap {
                                    objectName: "unsave" + savedLine.modelData.page + "-" + savedLine.modelData.row
                                    Layout.preferredWidth: Math.round(56 * lib.u); Layout.fillHeight: true
                                    name: "Remove from saved"
                                    onHit: lib.unsave(savedLine.modelData.page, savedLine.modelData.row)
                                    Ribbon { anchors.centerIn: parent }
                                }
                            }
                        }
                    }
                }
            }
            Pager {
                Layout.fillWidth: true
                current: savedBox.at; count: savedBox.pages
                onGo: to => lib.sheet = to
            }
        }

        component N5Sections: RowLayout {
            Layout.fillWidth: true
            spacing: Math.round(12 * lib.u)
            Link { objectName: "n5Plan"; caption: "Study plan"; chosen: lib.view === "plan"; onHit: lib.openLevel("N5") }
            Link { objectName: "n5Grammar"; caption: "Grammar"; onHit: lib.openKind("GRAMMAR", true) }
            Link { objectName: "n5Chapters"; caption: "Chapters"; chosen: lib.view === "level"; onHit: lib.openChapters() }
            Item { Layout.fillWidth: true }
        }

        readonly property Component planViewPage: ColumnLayout {
            id: planView
            spacing: 0
            readonly property bool overview: lib.view === "plan"
            readonly property var stage: lib.studyPlan[lib.planStage] || null
            Kicker { text: "JLPT N5" }
            Title {
                Layout.fillWidth: true
                text: planView.overview ? "Study priorities" : planView.stage ? planView.stage.title : ""
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: Math.round(28 * lib.u)
            }
            N5Sections { visible: planView.overview }
            T {
                visible: !planView.overview
                Layout.fillWidth: true; Layout.topMargin: Math.round(10 * lib.u)
                text: planView.stage ? planView.stage.goal : ""
                wrapMode: Text.WordWrap; color: lib.soft
            }
            InkRule { Layout.topMargin: Math.round(12 * lib.u) }
            Item {
                id: planRows
                Layout.fillWidth: true; Layout.fillHeight: true
                readonly property int total: planView.overview ? lib.studyPlan.length : lib.stageLessons.length
                readonly property real rowHeight: Math.round((planView.overview ? 100 : 80) * lib.u)
                readonly property int per: Math.max(1, Math.floor(height / rowHeight))
                readonly property int pages: lib.pageCount(total, per)
                readonly property int offset: Math.min(lib.sheet, pages - 1) * per
                Column {
                    width: parent.width
                    Repeater {
                        model: planView.visible ? Math.max(0, Math.min(planRows.per, planRows.total - planRows.offset)) : 0
                        Line {
                            id: planLine
                            required property int index
                            readonly property int n: planRows.offset + index
                            readonly property var stage: lib.studyPlan[n]
                            readonly property int page: lib.stageLessons[n] ?? -1
                            readonly property var lesson: lib.course[page]
                            width: planRows.width; height: planRows.rowHeight
                            objectName: (planView.overview ? "n5Stage" : "n5Lesson") + n
                            name: planTitle.text
                            onHit: {
                                if (planView.overview) lib.openPlanStage(n)
                                else if (page >= 0) lib.host.openPlanLesson(page)
                            }
                            RowLayout {
                                anchors.fill: parent; spacing: Math.round(15 * lib.u)
                                T {
                                    Layout.preferredWidth: Math.round(36 * lib.u)
                                    text: planLine.n + 1; color: lib.soft
                                    font.family: lib.serif; font.pixelSize: Math.round(25 * lib.u)
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: Math.round(4 * lib.u)
                                    T {
                                        id: planTitle
                                        Layout.fillWidth: true
                                        text: planView.overview ? planLine.stage?.title || "" : planLine.lesson?.title || ""
                                        font.family: lib.serif; font.pixelSize: Math.round(27 * lib.u)
                                    }
                                    T {
                                        Layout.fillWidth: true; color: lib.soft
                                        font.pixelSize: Math.round(16 * lib.u); maximumLineCount: 2; wrapMode: Text.WordWrap
                                        text: planView.overview ? planLine.stage?.goal || "" : lib.lessonGoal(planLine.lesson)
                                    }
                                }
                                T { text: "›"; color: lib.soft }
                            }
                        }
                    }
                }
            }
            Pager { Layout.fillWidth: true; current: Math.min(lib.sheet, count - 1); count: planRows.pages; onGo: to => lib.sheet = to }
            T {
                visible: planView.overview
                Layout.fillWidth: true; Layout.topMargin: Math.round(12 * lib.u)
                text: "Alongside these lessons, practise listening for who, when and what to do next."
                wrapMode: Text.WordWrap; font.pixelSize: Math.round(17 * lib.u); color: lib.soft
            }
        }

        // ---- Level: its chapters, or an honest note that it is not written ------------------------------
        readonly property Component levelViewPage: ColumnLayout {
            id: levelView
            spacing: 0
            readonly property var lv: lib.currentLevel
            readonly property bool open: !lv.outline
            readonly property var t: { lib.host.visited; return open ? lib.tally([].concat(...lv.chapters.map(i => lib.chapters[i].all))) : ({ total: 0, done: 0 }) }

            Kicker { text: lib.host.language !== "ja" ? "WORKBOOK" : levelView.lv.shortcut ? "SHORTCUT INTO N5" : "LEVEL" }
            Title { Layout.fillWidth: true; Layout.topMargin: Math.round(6 * lib.u); text: levelView.lv.label }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(2 * lib.u)
                visible: levelView.open
                text: levelView.open && levelView.lv.chapters.length
                    ? levelView.lv.note + "  ·  Chapters " + (levelView.lv.chapters[0] + 1) + "–" + (levelView.lv.chapters[levelView.lv.chapters.length - 1] + 1)
                      + "  ·  " + lib.tallyText(levelView.t)
                    : ""
                font.pixelSize: Math.round(17 * lib.u); color: lib.soft
            }
            N5Sections { visible: lib.level === "N5" && lib.studyPlan.length > 0 }
            HairRule { visible: levelView.open; Layout.topMargin: Math.round(22 * lib.u) }

            Item {
                id: chapterBox
                visible: levelView.open
                Layout.fillWidth: true; Layout.fillHeight: true
                readonly property var list: levelView.open ? levelView.lv.chapters : []
                readonly property real rowH: Math.max(Math.round(76 * lib.u), Math.min(Math.round(96 * lib.u), Math.floor(height / Math.max(1, list.length))))
                readonly property int per: Math.max(1, Math.floor(height / rowH))
                readonly property int pages: lib.pageCount(list.length, per)
                readonly property int at: Math.min(lib.sheet, pages - 1)
                Column {
                    width: parent.width
                    Repeater {
                        model: lib.view === "level" ? lib.slice(chapterBox.list, chapterBox.at, chapterBox.per, chapterBox.list.length) : []
                        Line {
                            id: chapterRow
                            required property var modelData
                            readonly property var c: lib.chapters[modelData]
                            readonly property var t: lib.chapterTallies[modelData]
                            readonly property bool here: modelData === lib.resumeChapter && !lib.fresh
                            objectName: "chapter" + modelData
                            width: chapterBox.width; height: chapterBox.rowH
                            onHit: lib.openChapter(modelData)
                            RowLayout {
                                anchors.fill: parent; spacing: Math.round(20 * lib.u)
                                T {
                                    Layout.preferredWidth: Math.round(44 * lib.u)
                                    text: String(chapterRow.modelData + 1)
                                    font.family: lib.serif; font.pixelSize: Math.round(26 * lib.u)
                                    color: chapterRow.here ? lib.accent : lib.faint
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: Math.round(2 * lib.u)
                                    T {
                                        Layout.fillWidth: true
                                        text: lib.chapterTitle(chapterRow.c.name)
                                        font.family: lib.serif; font.pixelSize: Math.round(28 * lib.u)
                                    }
                                    T {
                                        Layout.fillWidth: true
                                        text: chapterRow.c.goal
                                        font.pixelSize: Math.round(15 * lib.u); color: lib.soft
                                    }
                                }
                                ColumnLayout {
                                    Layout.preferredWidth: Math.round(120 * lib.u)
                                    spacing: Math.round(6 * lib.u)
                                    T {
                                        Layout.alignment: Qt.AlignRight
                                        text: chapterRow.here ? "YOU ARE HERE" : chapterRow.t.done + " / " + chapterRow.t.total
                                        font.pixelSize: Math.round((chapterRow.here ? 12 : 16) * lib.u)
                                        font.bold: chapterRow.here; font.letterSpacing: chapterRow.here ? 1.4 * lib.u : 0
                                        color: chapterRow.here ? lib.accent : lib.soft
                                    }
                                    Meter { Layout.fillWidth: true; t: chapterRow.t }
                                }
                            }
                        }
                    }
                }
            }
            Pager {
                Layout.fillWidth: true
                visible: levelView.open && count > 1
                current: chapterBox.at; count: chapterBox.pages
                onGo: to => lib.sheet = to
            }

            // A level that is not part of this build.
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(16 * lib.u)
                visible: !levelView.open
                text: "Not available in this build."
                font.family: lib.serif; font.italic: true; font.pixelSize: Math.round(28 * lib.u)
            }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(10 * lib.u)
                visible: !levelView.open
                wrapMode: Text.WordWrap
                text: "The offline starter course covers N5 only. No " + levelView.lv.label + " lessons exist yet, so there is nothing to open or practise here."
                font.pixelSize: Math.round(19 * lib.u); color: lib.soft; lineHeight: 1.2
            }
            Kicker {
                Layout.topMargin: Math.round(40 * lib.u)
                visible: !levelView.open
                text: "ILLUSTRATIVE OUTLINE  ·  NOT IN THIS BUILD"; color: lib.faint
            }
            HairRule { visible: !levelView.open; Layout.topMargin: Math.round(10 * lib.u) }
            Repeater {
                model: lib.view === "level" && !levelView.open ? levelView.lv.outline : []
                Item {
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true; Layout.preferredHeight: Math.round(64 * lib.u)
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: lib.rule }
                    Row {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: Math.round(20 * lib.u)
                        T { width: Math.round(44 * lib.u); text: String(index + 1); color: lib.faint; font.family: lib.serif }
                        T { text: modelData; color: lib.faint; font.family: lib.serif; font.pixelSize: Math.round(24 * lib.u) }
                    }
                }
            }
            Link {
                objectName: "openN5"
                visible: !levelView.open
                Layout.topMargin: Math.round(28 * lib.u); Layout.leftMargin: -Math.round(12 * lib.u)
                primary: true; caption: "Open N5 instead  →"
                onHit: lib.openLevel("N5")
            }
            Item { Layout.fillHeight: true; visible: !levelView.open }
        }

        // ---- Chapter: lessons in order, then the checkpoint ---------------------------------------------
        readonly property Component chapterViewPage: ColumnLayout {
            id: chapterView
            spacing: 0
            readonly property var c: lib.chapters[lib.chapterIndex] || ({ name: "", goal: "", all: [], pages: [], checkpoint: -1 })
            readonly property var t: lib.chapterTallies[lib.chapterIndex] || ({ total: 0, done: 0 })

            Kicker { text: "CHAPTER " + lib.chapterLabel(lib.chapterIndex) + "   /   " + lib.currentLevel.label.toUpperCase() }
            Title { Layout.fillWidth: true; Layout.topMargin: Math.round(6 * lib.u); text: lib.chapterTitle(chapterView.c.name); font.pixelSize: Math.round(50 * lib.u) }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(6 * lib.u)
                wrapMode: Text.WordWrap; maximumLineCount: 2
                text: chapterView.c.goal
                font.family: lib.serif; font.italic: true; font.pixelSize: Math.round(21 * lib.u); lineHeight: 1.15
            }
            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: Math.round(14 * lib.u)
                spacing: Math.round(20 * lib.u)
                T {
                    Layout.fillWidth: true
                    text: chapterView.c.pages.length + (chapterView.c.pages.length === 1 ? " lesson" : " lessons")
                        + (chapterView.c.checkpoint >= 0 ? " and a checkpoint" : "") + "  ·  " + lib.tallyText(chapterView.t)
                    font.pixelSize: Math.round(16 * lib.u); color: lib.soft
                }
                Meter { Layout.preferredWidth: Math.round(140 * lib.u); t: chapterView.t }
            }
            HairRule { Layout.topMargin: Math.round(14 * lib.u) }

            Item {
                id: lessonBox
                Layout.fillWidth: true; Layout.fillHeight: true
                readonly property real rowH: Math.max(Math.round(80 * lib.u), Math.min(Math.round(92 * lib.u), Math.floor(height / Math.max(1, lib.chapterEntries.length))))
                readonly property int per: Math.max(1, Math.floor(height / rowH))
                readonly property int pages: lib.pageCount(lib.chapterEntries.length, per)
                readonly property int at: Math.min(lib.sheet, pages - 1)
                Column {
                    width: parent.width
                    Repeater {
                        model: lib.view === "chapter" ? lib.slice(lib.chapterEntries, lessonBox.at, lessonBox.per, lib.chapterEntries.length) : []
                        Line {
                            id: lessonRow
                            required property var modelData
                            readonly property var l: lib.course[modelData]
                            readonly property bool isCheck: modelData === chapterView.c.checkpoint
                            readonly property bool here: modelData === lib.resumePage && !lib.fresh
                            readonly property bool glyphs: lib.gridKind(l.kind)
                            readonly property var ct: { lib.host.visited; return lib.tally([modelData]) }
                            objectName: isCheck ? "checkpoint" : "lesson" + modelData
                            width: lessonBox.width; height: lessonBox.rowH
                            onHit: lib.host.openLesson(modelData, 0)
                            RowLayout {
                                anchors.fill: parent; spacing: Math.round(16 * lib.u)
                                T {
                                    Layout.preferredWidth: Math.round(36 * lib.u)
                                    text: lessonRow.isCheck ? "実" : String(chapterView.c.pages.indexOf(lessonRow.modelData) + 1)
                                    font.family: lessonRow.isCheck ? lib.mincho : lib.serif; font.pixelSize: Math.round(24 * lib.u)
                                    color: lessonRow.isCheck || lessonRow.here ? lib.accent : lib.faint
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: Math.round(2 * lib.u)
                                    Kicker {
                                        Layout.fillWidth: true
                                        text: (lessonRow.isCheck ? "CHECKPOINT" : lessonRow.l.kind) + (lessonRow.here ? "  ·  YOU ARE HERE" : "")
                                        font.pixelSize: Math.round(11 * lib.u)
                                        color: lessonRow.isCheck || lessonRow.here ? lib.accent : lib.soft
                                    }
                                    T {
                                        Layout.fillWidth: true
                                        text: lessonRow.isCheck ? lib.shortTitle(lessonRow.l.title) : lessonRow.l.title
                                        font.family: lib.serif; font.pixelSize: Math.round(25 * lib.u)
                                    }
                                    T {
                                        Layout.fillWidth: true
                                        text: lessonRow.isCheck ? lib.checkpointText(lessonRow.l) : lib.lessonGoal(lessonRow.l)
                                        font.pixelSize: Math.round(14 * lib.u); color: lib.soft
                                    }
                                }
                                // The checkpoint takes the whole chapter at once; its status, never its answers.
                                T {
                                    visible: lessonRow.isCheck
                                    text: lessonRow.ct.done ? "Opened   ›" : "Open   ›"
                                    font.pixelSize: Math.round(17 * lib.u); font.bold: true
                                }
                                // One cell per item: tap to open the lesson at that item.
                                Row {
                                    visible: !lessonRow.isCheck
                                    Layout.fillHeight: true
                                    Repeater {
                                        model: lessonRow.isCheck ? [] : lessonRow.l.items
                                        Tap {
                                            id: cell
                                            required property int index
                                            required property var modelData
                                            objectName: "cell" + lessonRow.modelData + "-" + index
                                            width: Math.round(50 * lib.u); height: lessonRow.height
                                            onHit: lib.host.openLesson(lessonRow.modelData, index)
                                            T {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                y: Math.round(14 * lib.u); width: parent.width - Math.round(4 * lib.u); height: Math.round(40 * lib.u)
                                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                                fontSizeMode: Text.Fit; minimumPixelSize: Math.round(12 * lib.u); elide: Text.ElideNone
                                                text: lessonRow.glyphs ? cell.modelData[0] : String(cell.index + 1)
                                                font.family: lessonRow.glyphs ? lib.mincho : lib.serif
                                                font.pixelSize: Math.round((lessonRow.glyphs ? 30 : 20) * lib.u)
                                                color: lessonRow.glyphs ? lib.ink : lib.soft
                                            }
                                            Mark {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(16 * lib.u)
                                                opened: lib.opened(lessonRow.modelData, cell.index)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Pager {
                Layout.fillWidth: true
                current: lessonBox.at; count: lessonBox.pages
                onGo: to => lib.sheet = to
            }
        }

        // ---- Subject index: every item, or only the saved ones ----------------------------------------
        readonly property Component kindViewPage: ColumnLayout {
            id: kindView
            spacing: 0
            readonly property bool chart: lib.gridKind(lib.kind)

            Kicker { text: "INDEX" }
            Title { Layout.fillWidth: true; Layout.topMargin: Math.round(6 * lib.u); text: lib.kindName(lib.kind) }
            T {
                Layout.fillWidth: true; Layout.topMargin: Math.round(2 * lib.u)
                text: lib.grammarGuide ? (lib.grammarChapters.length ? "Read the numbered chapters in order. Reading help comes last." : "Choose a grammar topic to begin.") : lib.filterCounts.all + " " + (lib.kindUnit[lib.kind] || "items") + "  ·  " + lib.kindLessons
                      + (lib.kindLessons === 1 ? " lesson" : " lessons")
                font.pixelSize: Math.round(17 * lib.u); color: lib.soft
            }
            // Learned-state filter, as words.
            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: Math.round(12 * lib.u)
                Layout.leftMargin: -Math.round(12 * lib.u)
                spacing: 0
                Link {
                    visible: lib.kind === "GRAMMAR"
                    objectName: "grammarGuide"
                    caption: "Start here"; size: 18; chosen: lib.grammarGuide
                    onHit: lib.openKind("GRAMMAR", lib.grammarFromN5)
                }
                Repeater {
                    model: lib.filters
                    Link {
                        required property var modelData
                        objectName: "filter-" + modelData.key
                        size: 18
                        caption: modelData.name + " " + lib.filterCounts[modelData.key]
                        chosen: !lib.grammarGuide && lib.filter === modelData.key
                        onHit: lib.setFilter(modelData.key)
                    }
                }
                Item { Layout.fillWidth: true }
            }
            HairRule { Layout.topMargin: Math.round(6 * lib.u) }

            Item {
                id: entryBox
                Layout.fillWidth: true; Layout.fillHeight: true
                // The chart keeps one line per lesson, shrinking rows to fit before it turns a page.
                readonly property int count: kindView.chart ? lib.gridRows.length : lib.shownEntries.length
                readonly property real rowH: kindView.chart
                    ? Math.max(Math.round(64 * lib.u), Math.min(Math.round(96 * lib.u), Math.floor(height / Math.max(1, count))))
                    : Math.round(84 * lib.u)
                readonly property int per: Math.max(1, Math.floor(height / rowH))
                readonly property int pages: lib.pageCount(count, per)
                readonly property int at: Math.min(lib.sheet, pages - 1)
                T {
                    anchors.centerIn: parent
                    visible: lib.view === "category" && entryBox.count === 0
                    text: lib.filter === "saved" ? "Nothing saved here yet." : "Nothing in this list yet."
                    font.family: lib.serif; font.italic: true; font.pixelSize: Math.round(24 * lib.u); color: lib.soft
                }
                // Kana and kanji: a chart, one lesson per line.
                Column {
                    width: parent.width
                    visible: kindView.chart
                    Repeater {
                        model: lib.view === "category" && kindView.chart ? lib.slice(lib.gridRows, entryBox.at, entryBox.per, lib.gridRows.length) : []
                        Item {
                            id: chartRow
                            required property var modelData
                            width: entryBox.width; height: entryBox.rowH
                            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: lib.rule }
                            T {
                                id: rowName
                                anchors.verticalCenter: parent.verticalCenter
                                width: Math.round(Math.min(200 * lib.u, chartRow.width * 0.3))
                                text: lib.shortTitle(chartRow.modelData.lesson.title)
                                font.pixelSize: Math.round(15 * lib.u); color: lib.soft
                            }
                            Row {
                                anchors.left: rowName.right; anchors.right: parent.right
                                height: parent.height
                                Repeater {
                                    model: chartRow.modelData.lesson.items.length
                                    Tap {
                                        id: glyphCell
                                        required property int index
                                        readonly property var e: chartRow.modelData.cells[index] || null
                                        objectName: "entry" + chartRow.modelData.page + "-" + index
                                        width: parent.width / Math.max(1, chartRow.modelData.lesson.items.length); height: parent.height
                                        active: e !== null
                                        onHit: lib.explore(e.page, e.row)
                                        T {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            y: Math.round(6 * lib.u); width: parent.width - Math.round(8 * lib.u)
                                            height: parent.height - Math.round(24 * lib.u)
                                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                            fontSizeMode: Text.Fit; minimumPixelSize: Math.round(14 * lib.u); elide: Text.ElideNone
                                            visible: glyphCell.e !== null
                                            text: glyphCell.e ? glyphCell.e.item[0] : ""
                                            font.family: lib.mincho; font.pixelSize: Math.round(38 * lib.u)
                                        }
                                        Mark {
                                            visible: glyphCell.e !== null
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(9 * lib.u)
                                            opened: glyphCell.e ? glyphCell.e.opened : false
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                // Words, grammar and sentences: one line per item.
                Column {
                    width: parent.width
                    visible: !kindView.chart
                    Repeater {
                        model: lib.view === "category" && !kindView.chart ? lib.slice(lib.shownEntries, entryBox.at, entryBox.per, lib.shownEntries.length) : []
                        Line {
                            id: entry
                            required property var modelData
                            objectName: "entry" + modelData.page + "-" + modelData.row
                            width: entryBox.width; height: entryBox.rowH
                            onHit: lib.explore(modelData.page, modelData.row)
                            RowLayout {
                                anchors.fill: parent; spacing: Math.round(20 * lib.u)
                                JapaneseEntry {
                                    Layout.preferredWidth: Math.round(entryBox.width * .38)
                                    japanese: entry.modelData.item[0]
                                    kana: entry.modelData.kana || ""
                                    typeSize: Math.round((entry.modelData.topic ? 24 : 32) * lib.u)
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: Math.round(3 * lib.u)
                                    T {
                                        Layout.fillWidth: true
                                        text: !entry.modelData.topic && entry.modelData.lesson.examples
                                            ? (entry.modelData.lesson.examples[entry.modelData.row].focus || entry.modelData.item[1]) : entry.modelData.item[1]
                                        fontSizeMode: Text.Fit; minimumPixelSize: Math.round(14 * lib.u)
                                        wrapMode: Text.Wrap; maximumLineCount: 2
                                        font.family: lib.serif; font.pixelSize: Math.round(22 * lib.u)
                                    }
                                    T {
                                        Layout.fillWidth: true
                                        text: entry.modelData.topic ? entry.modelData.topic.detail : (lib.chapterNumber(entry.modelData.lesson.chapter) ? "Chapter " + Number(lib.chapterNumber(entry.modelData.lesson.chapter)) + "  ·  " : "")
                                            + entry.modelData.lesson.title
                                        font.pixelSize: Math.round((entry.modelData.topic ? 17 : 14) * lib.u); color: lib.soft
                                        wrapMode: Text.Wrap; maximumLineCount: 2
                                    }
                                }
                                Ribbon { visible: !entry.modelData.topic && !!entry.modelData.saved }
                            }
                        }
                    }
                }
            }
            Pager {
                Layout.fillWidth: true
                current: entryBox.at; count: entryBox.pages
                onGo: to => lib.sheet = to
            }
        }
    }
}
