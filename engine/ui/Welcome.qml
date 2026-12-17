import QtQuick
import QtQuick.Layouts

// First run: a handwritten welcome, an optional name and the course to study, then Home.
// Study loads it full screen. It reads host.u, host.languages and host.editingName and reports back once,
// through host.finishSetup(name, languageId), with the trimmed name or "" when skipped. With host.editingName set
// it opens straight on the name page as a rename from Profile: Save returns the new name and no course, Cancel
// calls host.cancelRename(). The tablet has no system keyboard and no script font, so both are drawn here.
// Nothing leaves the tablet, nothing animates and the bottom 80 units stay empty for the bar's Exit button.
Rectangle {
    id: wel
    required property var host

    readonly property real u: Math.min(host.u, host.width / 810, host.height / 1080)
    readonly property color paper: wel.host.paper
    readonly property color ink: "#1c1b18"
    readonly property color soft: "#56544d"
    readonly property color faint: "#8f8c82"
    readonly property color rule: "#d6d3c7"
    readonly property color press: "#e6e3d6"
    readonly property color deep: "#213c32"
    readonly property real reserve: Math.round(80 * u)
    readonly property real margin: Math.round(64 * u)
    readonly property real line: Math.max(1, Math.round(1.5 * u))
    readonly property string serif: "Georgia"
    readonly property string mincho: "Hiragino Mincho ProN"
    readonly property int maxName: 24

    readonly property bool renaming: !!host.editingName
    // "welcome", "name" or "language".
    property string step: "welcome"
    property string name: ""
    property bool shift: false

    function start() {
        shift = false
        if (renaming) {
            name = host.learnerName.slice(0, maxName)
            step = "name"
        } else {
            name = ""
            step = "welcome"
        }
    }
    Component.onCompleted: start()
    onVisibleChanged: if (visible) start()
    Connections {
        target: wel.host
        ignoreUnknownSignals: true
        function onEditingNameChanged() { wel.start() }
    }

    function cleaned() { return name.replace(/\s+/g, " ").trim() }
    // Capitals at the start of each word unless the learner has chosen otherwise.
    readonly property bool caps: shift || name === "" || /[\s\-']$/.test(name)
    function type(ch) {
        if (name.length >= maxName) return
        if (ch === " " && (name === "" || name.endsWith(" "))) return
        name += /[a-z]/.test(ch) ? (caps ? ch.toUpperCase() : ch) : ch
        shift = false
    }
    function erase() { name = name.slice(0, -1) }

    function saveName(skip) {
        if (renaming) {
            if (skip) host.cancelRename()
            else host.finishSetup(cleaned())
            return
        }
        if (skip) name = ""
        step = "language"
    }
    function chooseLanguage(id) { host.finishSetup(cleaned(), id) }
    readonly property var courses: (host.languages || []).filter(l => l.available)
    function back() { step = step === "language" ? "name" : "welcome" }

    color: paper
    // Swallow every press so nothing reaches the page underneath.
    MouseArea { anchors.fill: parent }

    // ---- Parts ------------------------------------------------------------------------------------------

    component T: Text {
        color: wel.ink
        font.pixelSize: Math.round(17 * wel.u)
        textFormat: Text.PlainText
        elide: Text.ElideRight
    }
    // A pressable surface. Pressing darkens it at once; release acts.
    component Tap: Rectangle {
        id: tap
        signal hit()
        property bool dark: false
        property bool framed: true
        readonly property bool down: wel.host.pressFeedback && area.pressed
        color: dark ? (down ? "#0d1511" : wel.deep) : (down ? wel.press : "transparent")
        border.color: dark ? wel.deep : wel.ink
        border.width: framed ? wel.line : 0
        radius: Math.round(3 * wel.u)
        MouseArea { id: area; anchors.fill: parent; onClicked: tap.hit() }
    }
    // The flow's one brush stroke: a pressed entry, a body that thins as the brush lifts and a few dry hairs.
    component Brush: Canvas {
        implicitHeight: Math.round(width * 24 / 160)
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c = getContext("2d")
            c.reset()
            c.scale(width / 160, height / 24)
            c.fillStyle = wel.ink
            c.strokeStyle = wel.ink
            c.beginPath()
            c.moveTo(6, 13.4)
            c.bezierCurveTo(4.6, 8.6, 10.4, 5.6, 18.5, 7.2)
            c.bezierCurveTo(42, 10.2, 82, 9.4, 121, 8.2)
            c.bezierCurveTo(136, 7.7, 148, 7.1, 156.5, 9.1)
            c.bezierCurveTo(150, 10.2, 138, 11.6, 122, 13.1)
            c.bezierCurveTo(86, 16.2, 46, 17.6, 21, 17.1)
            c.bezierCurveTo(12, 17, 7.4, 16.2, 6, 13.4)
            c.closePath()
            c.fill()
            c.lineWidth = 0.55
            c.lineCap = "round"
            c.beginPath()
            c.moveTo(104, 14.6); c.bezierCurveTo(124, 13.2, 140, 11.8, 153, 10.4)
            c.moveTo(96, 15.6); c.bezierCurveTo(118, 14.8, 133, 13.6, 146, 12.4)
            c.stroke()
            c.beginPath()
            c.arc(158.6, 12.6, 0.7, 0, 2 * Math.PI)
            c.fill()
        }
    }
    component Heading: ColumnLayout {
        property alias text: head.text
        property alias note: lede.text
        spacing: 0
        T {
            id: head
            Layout.fillWidth: true
            font.family: wel.serif; font.pixelSize: Math.round(40 * wel.u)
            wrapMode: Text.WordWrap
        }
        Brush { Layout.topMargin: Math.round(16 * wel.u); Layout.preferredWidth: Math.round(110 * wel.u) }
        T {
            id: lede
            Layout.fillWidth: true; Layout.topMargin: Math.round(20 * wel.u)
            visible: text !== ""
            font.family: wel.serif; font.italic: true; font.pixelSize: Math.round(20 * wel.u); color: wel.soft
            wrapMode: Text.WordWrap
        }
    }
    component BackLink: Tap {
        objectName: "welcomeBack"
        framed: false
        implicitWidth: Math.round(130 * wel.u); implicitHeight: Math.round(56 * wel.u)
        onHit: wel.back()
        ActionSemantics { anchors.fill: parent; label: "Back"; onActivated: wel.back() }
        T { anchors.verticalCenter: parent.verticalCenter; x: Math.round(4 * wel.u); text: "‹"; font.pixelSize: Math.round(32 * wel.u) }
    }
    component Key: Tap {
        id: key
        property string label: ""
        property string glyph: label
        property real span: 1
        property bool lit: false
        objectName: "key-" + label
        Layout.fillWidth: true; Layout.preferredWidth: span * 100; Layout.fillHeight: true
        dark: lit
        framed: false
        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: wel.line
            color: "#c9c9bf"
        }
        T {
            anchors.centerIn: parent
            text: key.glyph
            color: key.lit ? wel.paper : wel.ink
            font.pixelSize: Math.round((key.glyph.length > 1 ? 18 : 26) * wel.u)
            font.bold: key.glyph.length > 1
        }
    }

    // ---- Welcome ----------------------------------------------------------------------------------------

    ColumnLayout {
        visible: wel.step === "welcome"
        anchors.fill: parent
        anchors.leftMargin: wel.margin; anchors.rightMargin: wel.margin
        anchors.topMargin: Math.round(48 * wel.u); anchors.bottomMargin: wel.reserve + Math.round(40 * wel.u)
        spacing: 0

        Item { Layout.fillHeight: true; Layout.preferredHeight: 3 }
        // "Welcome" in a joined monoline hand, drawn so it looks the same without a script font.
        Canvas {
            id: script
            objectName: "welcomeScript"
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Math.round(560 * wel.u)
            Layout.preferredHeight: Math.round(560 * wel.u * 104 / 312)
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                const c = getContext("2d")
                c.reset()
                c.scale(width / 312, height / 104)
                c.strokeStyle = wel.ink
                c.lineWidth = 3.2
                c.lineCap = "round"
                c.lineJoin = "round"
                const run = (x, y, curves) => {
                    c.beginPath()
                    c.moveTo(x, y)
                    for (const k of curves) c.bezierCurveTo(k[0], k[1], k[2], k[3], k[4], k[5])
                    c.stroke()
                }
                // W
                run(8, 30, [
                    [14, 20, 26, 24, 26, 40], [26, 58, 28, 84, 36, 88], [44, 92, 52, 66, 56, 48],
                    [58, 66, 62, 88, 72, 88], [84, 88, 94, 56, 96, 26], [97, 20, 102, 20, 102, 26]
                ])
                // e l c o m e, in one stroke
                run(96, 78, [
                    [104, 76, 118, 70, 118, 63], [118, 56, 106, 56, 103, 66], [100, 78, 106, 89, 116, 89],
                    [126, 89, 136, 68, 140, 44], [143, 26, 136, 16, 132, 28], [128, 42, 128, 80, 134, 87],
                    [138, 91, 145, 89, 150, 82],
                    [154, 72, 160, 62, 170, 62], [174, 62, 175, 67, 171, 68], [166, 66, 160, 66, 158, 74],
                    [156, 84, 162, 90, 172, 89],
                    [182, 88, 191, 70, 199, 62], [193, 60, 185, 70, 187, 80], [189, 90, 203, 90, 205, 76],
                    [207, 66, 203, 60, 199, 62], [205, 62, 211, 64, 217, 66],
                    [221, 68, 221, 80, 220, 88], [222, 70, 229, 60, 235, 62], [240, 64, 239, 78, 238, 88],
                    [240, 70, 247, 60, 253, 62], [258, 64, 257, 78, 257, 84], [257, 89, 261, 90, 265, 88],
                    [273, 84, 285, 72, 285, 65], [285, 58, 273, 58, 270, 68], [267, 80, 275, 90, 287, 89],
                    [293, 88, 299, 84, 303, 80]
                ])
            }
        }
        Brush {
            Layout.alignment: Qt.AlignHCenter
            Layout.leftMargin: Math.round(80 * wel.u)
            Layout.topMargin: Math.round(6 * wel.u)
            Layout.preferredWidth: Math.round(240 * wel.u)
        }
        T {
            Layout.alignment: Qt.AlignHCenter; Layout.topMargin: Math.round(44 * wel.u)
            text: "ようこそ"
            font.family: wel.mincho; font.pixelSize: Math.round(34 * wel.u); font.letterSpacing: Math.round(14 * wel.u)
        }
        Item { Layout.fillHeight: true; Layout.preferredHeight: 4 }
        Tap {
            objectName: "welcomeBegin"
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Math.round(340 * wel.u); Layout.preferredHeight: Math.round(76 * wel.u)
            framed: false
            onHit: wel.step = "name"
            T { anchors.centerIn: parent; text: "Begin"; font.underline: true; font.pixelSize: Math.round(22 * wel.u); font.bold: true }
        }
    }

    // ---- Name -------------------------------------------------------------------------------------------

    ColumnLayout {
        visible: wel.step === "name"
        anchors.fill: parent
        anchors.leftMargin: wel.margin; anchors.rightMargin: wel.margin
        anchors.topMargin: Math.round(26 * wel.u); anchors.bottomMargin: wel.reserve + Math.round(16 * wel.u)
        spacing: 0

        Item {
            Layout.fillWidth: true; Layout.preferredHeight: Math.round(56 * wel.u)
            BackLink { visible: !wel.renaming }
        }
        Heading {
            Layout.fillWidth: true; Layout.topMargin: Math.round(40 * wel.u)
            text: wel.renaming ? "Your name" : "What should we call you?"
            note: wel.renaming ? "Shown on Home and in Profile." : "Optional. You can change it later in Profile."
        }
        // The field: what has been typed, a resting caret and an underline. No blink on e-paper.
        Item {
            objectName: "welcomeName"
            property string text: wel.name
            Layout.fillWidth: true; Layout.topMargin: Math.round(56 * wel.u); Layout.preferredHeight: Math.round(72 * wel.u)
            T {
                id: typed
                anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(12 * wel.u)
                width: Math.min(implicitWidth, parent.width - Math.round(12 * wel.u))
                text: wel.name !== "" ? wel.name : "Your name"
                color: wel.name !== "" ? wel.ink : wel.faint
                font.family: wel.serif; font.italic: true; font.pixelSize: Math.round(40 * wel.u)
                elide: Text.ElideLeft
            }
            Rectangle {
                x: wel.name !== "" ? typed.width + Math.round(4 * wel.u) : 0
                anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(14 * wel.u)
                width: Math.max(2, Math.round(2 * wel.u)); height: Math.round(42 * wel.u)
                color: wel.ink
            }
            Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: wel.line; color: wel.ink }
        }
        T {
            Layout.alignment: Qt.AlignRight; Layout.topMargin: Math.round(8 * wel.u)
            text: wel.name.length + " / " + wel.maxName
            font.pixelSize: Math.round(13 * wel.u); color: wel.faint
        }
        Item { Layout.fillHeight: true }

        // ---- Keyboard: letters, then shift and delete, then clear, hyphen, space and apostrophe. ----
        ColumnLayout {
            Layout.fillWidth: true
            Layout.maximumHeight: Math.round(4 * 74 * wel.u + 3 * 10 * wel.u)
            Layout.preferredHeight: Math.round(4 * 66 * wel.u + 3 * 10 * wel.u)
            spacing: Math.round(10 * wel.u)
            Repeater {
                model: ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
                RowLayout {
                    id: keyRow
                    required property string modelData
                    required property int index
                    Layout.fillWidth: true; Layout.fillHeight: true
                    spacing: Math.round(8 * wel.u)
                    Item { visible: keyRow.index === 1; Layout.fillWidth: true; Layout.preferredWidth: 50 }
                    Key {
                        visible: keyRow.index === 2
                        label: "shift"; glyph: "⇧"; span: 1.5; lit: wel.shift
                        onHit: wel.shift = !wel.shift
                    }
                    Repeater {
                        model: keyRow.modelData.split("")
                        Key {
                            required property string modelData
                            label: modelData
                            glyph: wel.caps ? modelData.toUpperCase() : modelData
                            onHit: wel.type(modelData)
                        }
                    }
                    Key {
                        visible: keyRow.index === 2
                        label: "delete"; glyph: "⌫"; span: 1.5
                        onHit: wel.erase()
                    }
                    Item { visible: keyRow.index === 1; Layout.fillWidth: true; Layout.preferredWidth: 50 }
                }
            }
            RowLayout {
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: Math.round(8 * wel.u)
                Key { label: "clear"; glyph: "Clear"; span: 2; onHit: wel.name = "" }
                Key { label: "hyphen"; glyph: "-"; onHit: wel.type("-") }
                Key { label: "space"; glyph: "space"; span: 5; onHit: wel.type(" ") }
                Key { label: "apostrophe"; glyph: "'"; onHit: wel.type("'") }
            }
        }

        RowLayout {
            Layout.fillWidth: true; Layout.topMargin: Math.round(28 * wel.u)
            Tap {
                objectName: "welcomeSkip"
                framed: false
                Layout.preferredWidth: Math.round(150 * wel.u); Layout.preferredHeight: Math.round(72 * wel.u)
                onHit: wel.saveName(true)
                T { anchors.verticalCenter: parent.verticalCenter; x: Math.round(4 * wel.u)
                    text: wel.renaming ? "Cancel" : "Skip"; color: wel.soft; font.pixelSize: Math.round(19 * wel.u) }
            }
            Item { Layout.fillWidth: true }
            Tap {
                objectName: "welcomeContinue"
                Layout.preferredWidth: Math.round(240 * wel.u); Layout.preferredHeight: Math.round(72 * wel.u)
                dark: true
                onHit: wel.saveName(false)
                T { anchors.centerIn: parent; text: wel.renaming ? "Save" : "Continue  ›"; color: wel.paper
                    font.pixelSize: Math.round(20 * wel.u); font.bold: true }
            }
        }
    }

    // ---- Language ---------------------------------------------------------------------------------------

    ColumnLayout {
        visible: wel.step === "language"
        anchors.fill: parent
        anchors.leftMargin: wel.margin; anchors.rightMargin: wel.margin
        anchors.topMargin: Math.round(26 * wel.u); anchors.bottomMargin: wel.reserve + Math.round(40 * wel.u)
        spacing: 0

        Item {
            Layout.fillWidth: true; Layout.preferredHeight: Math.round(56 * wel.u)
            BackLink {}
        }
        Heading {
            Layout.fillWidth: true; Layout.topMargin: Math.round(40 * wel.u)
            text: "What would you like to study?"
            note: wel.cleaned() ? "Welcome, " + wel.cleaned() + "." : ""
        }
        Repeater {
            model: wel.courses
            Tap {
                id: course
                required property var modelData
                required property int index
                objectName: modelData.id === "ja" ? "welcomeJapanese" : "welcome-" + modelData.id
                framed: false
                Layout.fillWidth: true
                Layout.topMargin: Math.round((index ? 24 : 80) * wel.u); Layout.preferredHeight: Math.round(330 * wel.u)
                onHit: wel.chooseLanguage(modelData.id)
                ColumnLayout {
                    anchors.fill: parent; anchors.topMargin: Math.round(36 * wel.u)
                    spacing: 0
                    T {
                        text: course.modelData.native
                        font.family: wel.mincho; font.pixelSize: Math.round(84 * wel.u); font.letterSpacing: Math.round(8 * wel.u)
                    }
                    T {
                        Layout.topMargin: Math.round(14 * wel.u)
                        text: course.modelData.name
                        font.family: wel.serif; font.pixelSize: Math.round(30 * wel.u)
                    }
                    T {
                        Layout.fillWidth: true; Layout.topMargin: Math.round(6 * wel.u)
                        text: course.modelData.sample ? "Start with " + course.modelData.sample + "." : ""
                        font.family: wel.serif; font.italic: true; font.pixelSize: Math.round(18 * wel.u); color: wel.soft
                        wrapMode: Text.WordWrap
                    }
                    Item { Layout.fillHeight: true }
                    T {
                        text: "Start " + course.modelData.name + "  ›"
                        font.pixelSize: Math.round(20 * wel.u); font.bold: true
                    }
                }
            }
        }
        T {
            Layout.fillWidth: true; Layout.topMargin: Math.round(24 * wel.u)
            text: "You can add or switch courses later in Profile."
            font.family: wel.serif; font.italic: true; font.pixelSize: Math.round(16 * wel.u); color: wel.faint
            wrapMode: Text.WordWrap
        }
        Item { Layout.fillHeight: true }
    }
}
