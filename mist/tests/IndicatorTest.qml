import QtQuick
import "../share/plasma/plasmoids/local.mist.indicators/contents/ui"

Rectangle {
    width: 100; height: 40
    color: "#242830"
    property alias prefix: mark.prefix
    property alias grouped: mark.grouped
    property alias hovered: mark.hovered
    TaskIndicator {
        id: mark
        anchors.centerIn: parent
        anchors.alignWhenCentered: false
        prefix: "normal"
        grouped: false
        hovered: false
    }
}
