import QtQuick

// What a control is called and does, for assistive technology on the desktop. Place one inside a control with
// anchors.fill: parent. It draws nothing and takes no input, so the control keeps its own hit area.
// Interface, which a tablet build without Qt accessibility replaces with a plain Item of the same shape:
//   property string label     the control's name, read aloud ("Home", "Remove from saved")
//   property string detail    optional extra state ("Open now"), "" when there is none
//   signal activated()        an assistive "press"; connect it to what a tap does
// This is the only file that uses Accessible.* attached properties.
Item {
    id: semantics
    property string label: ""
    property string detail: ""
    signal activated()

    Accessible.role: Accessible.Button
    Accessible.name: semantics.label
    Accessible.description: semantics.detail
    Accessible.onPressAction: semantics.activated()
}
