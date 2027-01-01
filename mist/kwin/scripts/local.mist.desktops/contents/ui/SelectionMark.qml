// Generated from mist/qt/quick/components/SelectionMark.qml.
import QtQuick
import org.kde.kirigami as Kirigami

// The caller supplies the geometry and colors of each surface.
Rectangle {
    id: mark
    required property bool selected
    required property real selectedWidth
    required property color accent
    property real restingWidth: height
    property color restingColor: accent
    property int duration: Kirigami.Units.shortDuration
    property int easingType: Easing.Linear
    property bool animateWidth: true

    radius: height / 2
    width: selected ? selectedWidth : restingWidth
    color: selected ? accent : restingColor
    Behavior on width {
        enabled: mark.animateWidth
        NumberAnimation { duration: mark.duration; easing.type: mark.easingType }
    }
    Behavior on color {
        enabled: mark.restingColor !== mark.accent
        ColorAnimation { duration: mark.duration }
    }
}
