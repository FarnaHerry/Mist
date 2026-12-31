pragma ComponentBehavior: Bound

import QtQuick
import QtQml.Models
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    preferredRepresentation: fullRepresentation

    // 仅在面板编辑模式下占据一个位置，方便移除。
    fullRepresentation: Item {
        Row {
            anchors.centerIn: parent
            spacing: 3
            Repeater {
                model: 2
                Rectangle { width: 5; height: 5; radius: 2.5; color: Kirigami.Theme.textColor }
            }
        }
    }

    DockTasks {
        id: tracked
        panel: {
            if (Plasmoid.location !== PlasmaCore.Types.BottomEdge) return null
            for (let item = root.parent; item; item = item.parent) {
                if (item instanceof ContainmentItem) return item
            }
            return null
        }
        applets: Plasmoid.containment?.applets ?? []
        owner: Plasmoid
    }
    Instantiator {
        model: tracked
        delegate: PressFeedback {
            id: feedback
            // 其他主题没有这组图形，保持原生外观和交互。
            visible: mark.naturalSize.height === 8 && mark.naturalSize.width > 0
            enabled: Plasmoid.containment?.corona?.editMode === false
            readonly property Item frame: button?.children.find(c =>
                c instanceof KSvg.FrameSvgItem && c.imagePath === "widgets/tasks" && "basePrefix" in c) ?? null
            readonly property Item expander: button?.children.find(c =>
                c instanceof KSvg.SvgItem && c.elementId === "group-expander-bottom") ?? null
            readonly property string prefix: frame?.basePrefix ?? ""
            readonly property bool grouped: !!button?.model?.IsGroupParent
            readonly property bool hovered: !!frame?.isHovered

            TaskIndicator {
                id: indicator
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.alignWhenCentered: false
                anchors.bottom: parent.bottom
                prefix: feedback.prefix
                grouped: feedback.grouped
                hovered: feedback.hovered
                visible: !feedback.button?.model?.IsLauncher
                    && (prefix === "normal" || prefix === "minimized" || prefix === "focus")
            }
            // 继续使用主题的提醒标记。未打开的启动器由原生任务按钮绘制。
            KSvg.SvgItem {
                id: mark
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                imagePath: "widgets/tasks"
                readonly property bool attention: feedback.grouped && feedback.prefix === "attention"
                elementId: attention
                    ? "mist-group-attention" + (feedback.hovered ? "-hover" : "")
                    : "mist-group-normal"
                width: Math.min(naturalSize.width, parent?.width ?? 0)
                height: naturalSize.height
                visible: attention
            }
            Binding {
                target: feedback.frame
                property: "opacity"
                when: feedback.visible && (indicator.visible || mark.visible) && !!feedback.frame
                value: 0
            }
            Binding {
                target: feedback.expander
                property: "opacity"
                when: feedback.visible && feedback.grouped && (indicator.visible || mark.visible) && !!feedback.expander
                value: 0
            }
        }
    }
}
