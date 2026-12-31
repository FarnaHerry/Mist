import QtQuick
import "../share/plasma/plasmoids/local.mist.hover/contents/ui"

Item {
    id: root
    width: 200
    height: 100
    property alias dragging: motion.dragging
    property alias zoom: motion.zoom
    property alias lift: motion.lift
    property alias speed: motion.speed
    readonly property int decorations: motion.children.length
    property alias raised: motion.raised
    property alias iconScale: art.scale
    property alias containerScale: box.scale
    property alias iconY: art.y
    property int clicked: 0
    Item { focus: true; activeFocusOnTab: true }
    MouseArea {
        id: hitBox
        x: 10; y: 16
        width: 76; height: 68
        activeFocusOnTab: true
        hoverEnabled: true
        onClicked: root.clicked++
        Item {
            id: box
            anchors.centerIn: parent
            width: 60; height: 60
            Rectangle { id: art; anchors.fill: parent; color: "#907763" }
        }
        HoverEffect {
            id: motion
            button: hitBox
            icon: art
            scaleTarget: box
            night: true
            hovered: hitBox.containsMouse
        }
    }
}
