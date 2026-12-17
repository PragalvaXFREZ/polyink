import QtQuick
import QtQuick.Layouts

// Profile: the learner's name, how far they are through their course, each subject, and the courses they study.
// Study loads it full screen. It reads host.profileName, host.course, host.visited, host.languages, host.enrolled
// and host.language; renaming, opening a subject and adding or switching a course go back to the host.
// One learner per tablet. Progress counts lessons opened, the only thing the app records for every lesson, and
// is measured against this build's starter course, not the whole of a JLPT level.
// Nothing animates and nothing scrolls. The bottom host.navInset stays free for the bar.
Rectangle {
    id: prof
    required property var host

    readonly property real u: Math.min(host.u, host.height / 1080, host.width / 810)
    readonly property color paper: prof.host.paper
    readonly property color ink: "#212e28"
    readonly property color soft: "#5b665f"
    readonly property color faint: "#8d958c"
    readonly property color rule: "#cfd1c6"
    readonly property color press: "#e2e0d3"
    readonly property color mid: "#a7ada3"
    readonly property real margin: Math.round(Math.min(64 * u, width * 0.08))
    readonly property real line: Math.max(1, Math.round(1.5 * u))
    readonly property string serif: "Georgia"
    readonly property string mincho: "Hiragino Mincho ProN"

    color: paper

    // ---- Data -------------------------------------------------------------------------------------------

    readonly property var course: host.course || []
    readonly property var visited: host.visited || []
    readonly property var kindOrder: ["HIRAGANA", "KATAKANA", "KANJI", "VOCABULARY", "GRAMMAR", "SENTENCES"]
    readonly property var jp: ({
        HIRAGANA: "ひらがな", KATAKANA: "カタカナ", KANJI: "漢字",
        VOCABULARY: "ことば", GRAMMAR: "文法", SENTENCES: "文"
    })
    function kindName(kind) { const k = host.activityLabel(kind); return k ? k.charAt(0) + k.slice(1).toLowerCase() : "" }

    // Lessons opened out of lessons in the course, overall and per subject.
    readonly property var tallies: {
        const out = { all: { total: 0, done: 0 } }
        for (let i = 0; i < course.length; i++) {
            const k = course[i].kind
            if (!(k in out)) out[k] = { total: 0, done: 0 }
            for (const t of [out[k], out.all]) {
                t.total++
                if (visited[i]) t.done++
            }
        }
        return out
    }
    readonly property var overall: tallies.all
    readonly property var subjects: {
        const out = kindOrder.filter(k => k in tallies)
        for (const k in tallies) if (k !== "all" && out.indexOf(k) < 0) out.push(k)
        return out
    }
    readonly property var chapterNames: {
        const out = []
        for (const l of course) if (out.indexOf(l.chapter) < 0) out.push(l.chapter)
        return out
    }
    readonly property int chapterAt: {
        const p = typeof host.savedPage === "number" ? host.savedPage : 0
        return course[p] ? Math.max(0, chapterNames.indexOf(course[p].chapter)) : 0
    }
    readonly property var current: host.currentLanguage || ({ name: "", native: "", level: "" })
    // The same items the Library's Saved list shows: keys for lessons or rows this course lacks are not counted.
    readonly property int savedCount: {
        const b = host.bookmarks || {}
        const at = {}
        course.forEach((l, i) => at[l.id] = i)
        let n = 0
        for (const key in b) {
            const cut = key.lastIndexOf("/")
            const l = b[key] && cut > 0 ? course[at[key.slice(0, cut)]] : null
            const row = Number(key.slice(cut + 1))
            if (!l || !Number.isInteger(row) || row < 0) continue
            if (Array.isArray(l.checkSentences) ? row < l.checkSentences.length || row < l.items.length : row < l.items.length) n++
        }
        return n
    }

    // ---- Parts ------------------------------------------------------------------------------------------

    component T: Text {
        color: prof.ink
        font.pixelSize: Math.round(15 * prof.u)
        textFormat: Text.PlainText
        elide: Text.ElideRight
    }
    component Kicker: T {
        font.pixelSize: Math.round(12 * prof.u); font.bold: true; font.letterSpacing: 1.6 * prof.u; color: prof.soft
    }
    // A pressable surface. Pressing darkens it at once; release acts.
    component Tap: Rectangle {
        id: tap
        signal hit()
        property bool active: true
        property string name: ""
        readonly property bool down: prof.host.pressFeedback && area.pressed
        color: down ? prof.press : "transparent"
        radius: Math.round(3 * prof.u)
        MouseArea { id: area; anchors.fill: parent; enabled: tap.active; onClicked: tap.hit() }
        ActionSemantics { anchors.fill: parent; label: tap.name; onActivated: if (tap.active) tap.hit() }
    }
    // Lessons opened, in ink over a framed track.
    component Meter: Rectangle {
        id: meter
        property var t: ({ total: 0, done: 0 })
        implicitHeight: Math.round(8 * prof.u)
        color: "transparent"; border.color: prof.ink; border.width: 1
        Rectangle {
            x: 1; y: 1; height: parent.height - 2
            width: meter.t.total ? (parent.width - 2) * meter.t.done / meter.t.total : 0
            color: prof.ink
        }
    }
    // Swallow every press so nothing reaches the page underneath.
    MouseArea { anchors.fill: parent }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: prof.margin; anchors.rightMargin: prof.margin
        anchors.topMargin: Math.round(36 * prof.u); anchors.bottomMargin: prof.host.navInset + Math.round(12 * prof.u)
        spacing: 0

        // ---- Name -------------------------------------------------------------------------------------------
        Kicker { text: "PROFILE" }
        RowLayout {
            Layout.fillWidth: true; Layout.topMargin: Math.round(6 * prof.u)
            spacing: Math.round(12 * prof.u)
            T {
                objectName: "learnerName"
                Layout.fillWidth: true
                text: prof.host.profileName
                font.family: prof.serif; font.pixelSize: Math.round(52 * prof.u)
            }
            // A pencil: rename.
            Tap {
                id: edit
                objectName: "editName"
                name: "Edit name"
                Layout.alignment: Qt.AlignVCenter
                Layout.preferredWidth: Math.round(56 * prof.u); Layout.preferredHeight: Math.round(56 * prof.u)
                onHit: prof.host.editName()
                Canvas {
                    anchors.centerIn: parent
                    width: Math.round(26 * prof.u); height: width
                    onWidthChanged: requestPaint()
                    onPaint: {
                        const c = getContext("2d")
                        c.reset()
                        c.scale(width / 24, height / 24)
                        c.strokeStyle = prof.ink; c.lineWidth = 1.7; c.lineJoin = "round"; c.lineCap = "round"
                        c.beginPath()
                        c.moveTo(4, 20); c.lineTo(5, 15.5); c.lineTo(16, 4.5); c.lineTo(19.5, 8); c.lineTo(8.5, 19); c.closePath()
                        c.moveTo(13.5, 7); c.lineTo(17, 10.5)
                        c.moveTo(3, 21.5); c.lineTo(21, 21.5)
                        c.stroke()
                    }
                }
            }
        }

        // ---- The course -------------------------------------------------------------------------------------
        RowLayout {
            Layout.fillWidth: true; Layout.topMargin: Math.round(40 * prof.u)
            spacing: Math.round(16 * prof.u)
            T { text: prof.current.native; font.family: prof.mincho; font.pixelSize: Math.round(30 * prof.u) }
            T {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignBaseline
                text: prof.current.name + (prof.current.level ? "  ·  " + prof.current.level : "")
                font.family: prof.serif; font.pixelSize: Math.round(22 * prof.u); color: prof.soft
            }
        }
        Meter { objectName: "courseMeter"; Layout.fillWidth: true; Layout.topMargin: Math.round(14 * prof.u); t: prof.overall; implicitHeight: Math.round(12 * prof.u) }
        T {
            objectName: "courseProgress"
            Layout.fillWidth: true; Layout.topMargin: Math.round(8 * prof.u)
            text: prof.overall.done + " of " + prof.overall.total + " lessons opened  ·  chapter "
                + (prof.chapterAt + 1) + " of " + prof.chapterNames.length
            font.family: prof.serif; font.italic: true; font.pixelSize: Math.round(17 * prof.u); color: prof.soft
        }

        // ---- Subjects -----------------------------------------------------------------------------------------
        Rectangle { Layout.fillWidth: true; Layout.topMargin: Math.round(28 * prof.u); implicitHeight: prof.line; color: prof.ink }
        Repeater {
            model: prof.subjects
            Tap {
                id: subject
                required property var modelData
                readonly property var t: prof.tallies[modelData]
                objectName: "subject-" + modelData
                name: prof.kindName(modelData) + ", " + t.done + " of " + t.total + " lessons opened"
                radius: 0
                Layout.fillWidth: true; Layout.preferredHeight: Math.round(58 * prof.u)
                onHit: prof.host.browseKind(modelData)
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: Math.round(4 * prof.u); anchors.rightMargin: Math.round(4 * prof.u)
                    spacing: Math.round(14 * prof.u)
                    T {
                        Layout.preferredWidth: Math.round(150 * prof.u)
                        text: prof.kindName(subject.modelData)
                        font.family: prof.serif; font.pixelSize: Math.round(22 * prof.u)
                    }
                    T {
                        Layout.preferredWidth: Math.round(70 * prof.u)
                        text: prof.host.language === "ja" ? prof.jp[subject.modelData] || "" : ""
                        font.family: prof.mincho; font.pixelSize: Math.round(16 * prof.u); color: prof.soft
                    }
                    Item { Layout.fillWidth: true }
                    T {
                        text: subject.t.done + " / " + subject.t.total
                        font.family: prof.serif; font.pixelSize: Math.round(18 * prof.u)
                    }
                    Meter { Layout.preferredWidth: Math.round(130 * prof.u); t: subject.t }
                    T { text: "›"; font.pixelSize: Math.round(20 * prof.u); font.bold: true }
                }
                Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: prof.rule }
            }
        }
        Tap {
            objectName: "profileSaved"
            name: "Saved, " + prof.savedCount
            radius: 0
            Layout.fillWidth: true; Layout.preferredHeight: Math.round(58 * prof.u)
            onHit: prof.host.showSaved()
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: Math.round(4 * prof.u); anchors.rightMargin: Math.round(4 * prof.u)
                spacing: Math.round(14 * prof.u)
                T { text: "Saved"; font.family: prof.serif; font.pixelSize: Math.round(22 * prof.u) }
                Item { Layout.fillWidth: true }
                T { text: String(prof.savedCount); font.family: prof.serif; font.pixelSize: Math.round(18 * prof.u) }
                T { text: "›"; font.pixelSize: Math.round(20 * prof.u); font.bold: true }
            }
        }

        // ---- Courses: enrol in another or switch ------------------------------------------------------------
        Kicker { Layout.topMargin: Math.round(36 * prof.u); text: "COURSES" }
        Rectangle { Layout.fillWidth: true; Layout.topMargin: Math.round(8 * prof.u); implicitHeight: 1; color: prof.rule }
        Repeater {
            model: (prof.host.languages || []).filter(l => l.available)
            Tap {
                id: lang
                required property var modelData
                readonly property bool enrolled: (prof.host.enrolled || []).indexOf(modelData.id) >= 0
                readonly property bool studying: prof.host.language === modelData.id
                objectName: "course-" + modelData.id
                name: modelData.name + (studying ? ", studying now" : enrolled ? ", switch to this course" : ", add this course")
                active: !studying
                radius: 0
                Layout.fillWidth: true; Layout.preferredHeight: Math.round(66 * prof.u)
                onHit: enrolled ? prof.host.switchLanguage(modelData.id) : prof.host.enrollLanguage(modelData.id)
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: Math.round(4 * prof.u); anchors.rightMargin: Math.round(4 * prof.u)
                    spacing: Math.round(16 * prof.u)
                    T { text: lang.modelData.native; font.family: prof.mincho; font.pixelSize: Math.round(24 * prof.u) }
                    T { Layout.fillWidth: true; text: lang.modelData.name; font.family: prof.serif; font.pixelSize: Math.round(20 * prof.u) }
                    // A drawn tick while studying it; otherwise the action, as a word.
                    Canvas {
                        visible: lang.studying
                        objectName: "studyingTick"
                        Layout.preferredWidth: Math.round(24 * prof.u); Layout.preferredHeight: Math.round(24 * prof.u)
                        onWidthChanged: requestPaint()
                        onPaint: {
                            const c = getContext("2d")
                            c.reset()
                            c.scale(width / 24, height / 24)
                            c.strokeStyle = prof.ink; c.lineWidth = 2.6; c.lineCap = "round"; c.lineJoin = "round"
                            c.beginPath(); c.moveTo(4, 12.5); c.lineTo(9.5, 18); c.lineTo(20, 6); c.stroke()
                        }
                    }
                    T {
                        visible: !lang.studying
                        text: lang.enrolled ? "Switch  ›" : "Add  +"
                        font.pixelSize: Math.round(17 * prof.u); font.bold: true
                    }
                }
                Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: prof.rule }
            }
        }
        T {
            Layout.fillWidth: true; Layout.topMargin: Math.round(8 * prof.u)
            visible: (prof.host.languages || []).filter(l => l.available).length < 2
            text: "Japanese is the only course in this build."
            font.family: prof.serif; font.italic: true; font.pixelSize: Math.round(14 * prof.u); color: prof.faint
        }

        Item { Layout.fillHeight: true }
    }
}
