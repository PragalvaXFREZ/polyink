import QtQuick

// The fixed bottom bar: Home, Library, Profile and Exit as icons with no captions. Study places one above every
// page and overlay. It sits centred on the footer line where pages already keep the middle free, so worksheets
// keep their writing area and the list pages end above host.navInset. During setup only Exit shows.
// The icons are drawn here because the tablet has no symbol font. A colored underline marks the open destination. Each button names itself through ActionSemantics.
Item {
    id: bar
    objectName: "navBar"
    required property var host

    readonly property real u: Math.min(host.u, host.height / 1080, host.width / 810)
    readonly property color paper: bar.host.paper
    readonly property color ink: "#212e28"
    readonly property color press: "#e2e0d3"
    readonly property color rule: "#cfd1c6"
    readonly property real buttonW: Math.max(44, Math.round(62 * u))
    readonly property real buttonH: Math.max(Math.round(52 * u), 44)
    readonly property real gap: Math.round(6 * u)
    readonly property real gutter: typeof host.gutter === "number" ? host.gutter : Math.round(16 * u)

    width: row.implicitWidth + 2 * gap
    height: buttonH + 2 * gap
    x: Math.round((host.width - width) / 2)
    // Centred where the footer row of every page leaves room.
    y: Math.round(host.height - gutter - 21 * host.u - height / 2)

    Rectangle {
        anchors.fill: parent
        color: bar.paper
        radius: Math.round(10 * bar.u)
        border.color: bar.rule; border.width: 1
    }
    // Presses between the buttons stop here rather than reaching a page below.
    MouseArea { anchors.fill: parent }

    component NavButton: Rectangle {
        id: button
        signal hit()
        property string name: ""
        // "home", "library", "profile" or "exit".
        property string icon: ""
        property bool current: false
        width: bar.buttonW; height: bar.buttonH
        radius: Math.round(6 * bar.u)
        color: bar.host.pressFeedback && area.pressed ? bar.press : "transparent"
        Canvas {
            id: glyph
            readonly property real side: Math.round(30 * bar.u)
            width: side; height: side
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: -Math.round(3 * bar.u)
            onWidthChanged: requestPaint()
            onPaint: {
                const c = getContext("2d")
                c.reset()
                c.scale(width / 24, height / 24)
                c.strokeStyle = bar.ink
                c.fillStyle = bar.ink
                c.lineWidth = 1.8
                c.lineCap = "round"
                c.lineJoin = "round"
                c.beginPath()
                if (button.icon === "home") {
                    c.moveTo(2.5, 11.5); c.lineTo(12, 3); c.lineTo(21.5, 11.5)
                    c.moveTo(5, 9.5); c.lineTo(5, 21); c.lineTo(19, 21); c.lineTo(19, 9.5)
                    c.moveTo(10, 21); c.lineTo(10, 15); c.lineTo(14, 15); c.lineTo(14, 21)
                } else if (button.icon === "library") {
                    c.moveTo(12, 6.5)
                    c.bezierCurveTo(9, 4.5, 5.5, 4.3, 2.5, 5.2); c.lineTo(2.5, 19.5)
                    c.bezierCurveTo(5.5, 18.6, 9, 18.8, 12, 20.8)
                    c.bezierCurveTo(15, 18.8, 18.5, 18.6, 21.5, 19.5); c.lineTo(21.5, 5.2)
                    c.bezierCurveTo(18.5, 4.3, 15, 4.5, 12, 6.5)
                    c.lineTo(12, 20.8)
                } else if (button.icon === "profile") {
                    c.moveTo(16, 8)
                    c.arc(12, 8, 4, 0, 2 * Math.PI)
                    c.moveTo(4, 21)
                    c.bezierCurveTo(4, 16.5, 7.5, 13.8, 12, 13.8)
                    c.bezierCurveTo(16.5, 13.8, 20, 16.5, 20, 21)
                } else if (button.icon === "exit") {
                    c.moveTo(13, 3.5); c.lineTo(4.5, 3.5); c.lineTo(4.5, 20.5); c.lineTo(13, 20.5)
                    c.moveTo(10, 12); c.lineTo(21, 12)
                    c.moveTo(17, 8); c.lineTo(21, 12); c.lineTo(17, 16)
                }
                c.stroke()
            }
        }
        Rectangle {
            visible: button.current
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(4 * bar.u)
            width: Math.round(26 * bar.u); height: Math.max(2, Math.round(3 * bar.u))
            radius: height / 2
            color: bar.host.accent
        }
        MouseArea { id: area; anchors.fill: parent; onClicked: button.hit() }
        ActionSemantics { anchors.fill: parent; label: button.name; detail: button.current ? "Open now" : ""; onActivated: button.hit() }
    }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: bar.gap
        NavButton {
            objectName: "navHome"; name: "Home"; icon: "home"
            visible: !bar.host.setupOpen
            current: bar.host.navCurrent === "home"
            onHit: bar.host.navHome()
        }
        NavButton {
            objectName: "navLibrary"; name: "Library"; icon: "library"
            visible: !bar.host.setupOpen
            current: bar.host.navCurrent === "library"
            onHit: bar.host.navLibrary()
        }
        NavButton {
            objectName: "navProfile"; name: "Profile"; icon: "profile"
            visible: !bar.host.setupOpen
            current: bar.host.navCurrent === "profile"
            onHit: bar.host.navProfile()
        }
        NavButton {
            objectName: "navExit"; name: "Exit to notebooks"; icon: "exit"
            onHit: bar.host.exitApp()
        }
    }
}
