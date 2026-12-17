import QtQuick

// The Paper Pro SDK builds Qt Quick without the Accessible attached type.
Item {
    property string label: ""
    property string detail: ""
    signal activated()
}
