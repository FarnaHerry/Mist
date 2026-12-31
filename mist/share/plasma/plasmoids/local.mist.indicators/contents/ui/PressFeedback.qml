import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: feedback
    required property Item button
    parent: button
    anchors.fill: parent

    // Plasma 将应用图标放在 Loader 下。只缩放它，徽章、标记和点击区域都不动。
    readonly property Item icon: {
        if (!button) return null
        for (const box of button.children) {
            if (!(box instanceof Loader)) continue
            const item = box.children.find(child => child instanceof Kirigami.Icon)
            if (item) return item
        }
        return null
    }
    property real factor: 1

    Binding {
        target: feedback.icon
        property: "scale"
        when: !!feedback.icon && feedback.factor !== 1
        value: feedback.factor
    }

    function reset() {
        squeeze.stop()
        rebound.stop()
        factor = 1
    }

    // DragThreshold 只被动观察按压，原生任务按钮继续处理点击和拖动。
    TapHandler {
        id: tap
        acceptedButtons: Qt.LeftButton
        gesturePolicy: TapHandler.DragThreshold
        enabled: feedback.enabled && feedback.visible && !!feedback.icon && Kirigami.Units.shortDuration > 0
        onEnabledChanged: if (!enabled) feedback.reset()
        onCanceled: feedback.reset()
        onPressedChanged: {
            if (pressed) {
                rebound.stop()
                squeeze.restart()
            } else if (!squeeze.running && feedback.factor !== 1) {
                rebound.restart()
            }
        }
    }

    NumberAnimation {
        id: squeeze
        target: feedback
        property: "factor"
        to: 0.89
        duration: 65
        easing.type: Easing.OutCubic
        // 快速点击也完成按下阶段，无需延迟系统的点击动作。
        onFinished: if (!tap.pressed) rebound.restart()
    }
    NumberAnimation {
        id: rebound
        target: feedback
        property: "factor"
        to: 1
        duration: 155
        easing.type: Easing.OutBack
        easing.overshoot: 1.8
    }
}
