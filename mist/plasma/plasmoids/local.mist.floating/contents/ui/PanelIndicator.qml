pragma ComponentBehavior: Bound
import QtQuick
import "Mist.js" as Mist
import org.kde.kirigami as Kirigami

Rectangle {
    id: mark
    required property Item frame
    required property bool tray
    required property Item arrow

    // The hidden-items popup highlights the entire tray. Point at its
    // expander instead. For a visible applet, follow its actual grid cell.
    readonly property Item selected: tray ? frame?.highlightedItem ?? null : frame
    readonly property Item target: tray && selected === frame?.parent ? arrow : selected
    readonly property bool ready: !!frame && !!parent && (!tray || (!!arrow && "highlightedItem" in frame))
    readonly property int duration: Kirigami.Units.longDuration
    Binding {
        target: mark.frame
        property: "visible"
        when: mark.ready
        value: false
    }

    enabled: false
    z: 10
    width: 14
    height: 2
    radius: height / 2
    antialiasing: true
    color: Kirigami.Theme.backgroundColor.hslLightness < 0.5 ? Mist.accentDark : Mist.accentLight
    anchors.bottom: parent?.bottom
    anchors.bottomMargin: 2
    visible: ready && opacity > 0
    opacity: ready ? frame.opacity : 0
    scale: 0.55 + 0.45 * opacity

    // Hold the last position while Plasma fades the selection out. Position
    // a fresh selection immediately and slide only between visible icons.
    Binding {
        target: mark
        property: "x"
        when: mark.ready && !!mark.target
        restoreMode: Binding.RestoreNone
        value: mark.target && mark.parent
            ? Math.round(mark.target.Kirigami.ScenePosition.x - mark.parent.Kirigami.ScenePosition.x
                         + (mark.target.width - mark.width) / 2) : 0
    }
    Behavior on x {
        enabled: mark.tray && mark.visible && mark.duration > 0
        NumberAnimation { duration: mark.duration; easing.type: Easing.InOutCubic }
    }
}
