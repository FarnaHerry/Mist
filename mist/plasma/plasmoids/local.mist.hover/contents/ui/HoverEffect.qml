pragma ComponentBehavior: Bound
import QtQuick
import "Mist.js" as Mist
import org.kde.kirigami as K

// 图标在自己的容器内升起。按钮、窗口圆点、拖放范围和相邻应用不参与变换。
Item {
    id: effect
    required property Item button
    required property Item icon
    required property Item scaleTarget
    required property bool night
    required property bool hovered
    property bool dragging: false
    property bool keyboard: false
    Connections {
        target: effect.button
        function onActiveFocusChanged() {
            effect.keyboard = !!effect.button?.activeFocus && !effect.hovered
        }
    }
    onHoveredChanged: if (hovered) keyboard = false
    readonly property bool raised: !!button && !!icon && !!scaleTarget && enabled && visible
        && (hovered || keyboard) && !dragging
    readonly property real speed: K.Units.longDuration / 200
    readonly property real unit: Math.min(1, (button?.height ?? 0) / 60)
    parent: button
    anchors.fill: parent
    z: -1
    property real lift: raised ? 5 * unit : 0
    property real zoom: raised ? 1.09 : 1
    component Ease: NumberAnimation {
        easing.type: Easing.BezierSpline
        easing.bezierCurve: [0.25,0.1,0.25,1,1,1]
    }
    component EaseOut: NumberAnimation {
        easing.type: Easing.BezierSpline
        easing.bezierCurve: [0,0,0.58,1,1,1]
    }
    readonly property bool animate: enabled && visible && !dragging && speed > 0
    Behavior on lift { enabled: effect.animate; Ease { duration: Math.round(Mist.transitionMs * effect.speed) } }
    Behavior on zoom { enabled: effect.animate; EaseOut { duration: Math.round(200 * effect.speed) } }

    // 应用图标已有独立的按压缩放。缩放上一级 Loader，让两个动画可叠加。
    Binding {
        target: effect.scaleTarget
        property: "scale"
        when: !!effect.scaleTarget && effect.zoom !== 1 && effect.enabled && !effect.dragging
        value: effect.zoom
    }
    Binding {
        target: effect.icon?.anchors ?? null
        property: "topMargin"
        when: !!effect.icon && effect.lift !== 0 && effect.enabled && !effect.dragging
        value: -effect.lift
    }
    Binding {
        target: effect.icon?.anchors ?? null
        property: "bottomMargin"
        when: !!effect.icon && effect.lift !== 0 && effect.enabled && !effect.dragging
        value: effect.lift
    }
}
