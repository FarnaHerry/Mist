pragma ComponentBehavior: Bound
import QtQuick
import "Mist.js" as Mist
import org.kde.kirigami as Kirigami

Item {
    id: mark
    required property string prefix
    required property bool grouped
    required property bool hovered
    readonly property int duration: Math.round(Kirigami.Units.longDuration * 1.1)
    property real progress: prefix === "focus" ? 1 : 0
    property real spread: grouped ? 1 : 0
    property real hover: hovered ? 1 : 0
    property real dim: prefix === "minimized" ? 1 : 0
    Behavior on progress {
        enabled: mark.visible && mark.duration > 0
        NumberAnimation { duration: mark.duration; easing.type: Easing.InOutQuad }
    }
    Behavior on spread {
        enabled: mark.visible && mark.duration > 0
        NumberAnimation { duration: mark.duration; easing.type: Easing.InOutQuad }
    }
    Behavior on hover {
        NumberAnimation { duration: Kirigami.Units.shortDuration; easing.type: Easing.OutQuad }
    }
    Behavior on dim { NumberAnimation { duration: Kirigami.Units.shortDuration } }

    // 沿用 Breeze Dots 的尺寸。窗口数量和焦点独立过渡，前台始终是一条横线。
    readonly property real diameter: 4 + hover
    readonly property real barWidth: 16 + 4 * hover
    readonly property real barHeight: 3 + hover
    readonly property real separation: (diameter + 3) * spread * (1 - progress)
    readonly property real thickness: diameter + (barHeight - diameter) * progress
    readonly property bool split: 2 * separation > width - thickness
    readonly property bool dark: Kirigami.Theme.backgroundColor.hslLightness < 0.5
    readonly property color resting: dark ? "#eff5ff" : Mist.textLight
    readonly property color ink: Qt.tint(resting,
        Qt.alpha(dark ? Mist.accentDark : Mist.accentLight, progress))
    width: diameter + separation + (barWidth - diameter) * progress
    height: 8
    readonly property real dotOpacity: 0.82 + 0.18 * hover - (0.34 - 0.19 * hover) * dim
    opacity: dotOpacity + (1 - dotOpacity) * Math.min(1, progress * 5)
    layer.enabled: split && 2 * separation < width && opacity < 1

    // 双点向内延伸。圆头中心重合后只绘制一个胶囊，避免接缝。
    component Piece: Rectangle {
        y: (mark.height - height) / 2
        width: mark.split ? mark.width - mark.separation : mark.width
        height: mark.thickness
        radius: height / 2
        antialiasing: true
        color: mark.ink
    }
    Piece {}
    Piece { visible: mark.split; x: mark.separation }
}
