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

    readonly property Item panel: {
        for (let item = parent; item; item = item.parent) {
            if (item instanceof ContainmentItem) return item
        }
        return null
    }

    // itemFor 取得同一面板的原生任务管理器。只监听图标任务栏的顶层按钮。
    readonly property var tasks: {
        if (!panel || panel.loading || Plasmoid.location !== PlasmaCore.Types.BottomEdge) return []
        if (Plasmoid.containment?.applets.find(a => a.pluginName === Plasmoid.pluginName)?.id !== Plasmoid.id)
            return []
        const result = []
        for (const applet of Plasmoid.containment?.applets ?? []) {
            if (applet.pluginName !== "org.kde.plasma.icontasks") continue
            const list = panel.itemFor(applet)?.taskList
            if (!list) continue
            for (const task of list.children) {
                if (task?.tasksRoot && !task.inPopup) result.push(task)
            }
        }
        return result
    }

    // 仅增删变化的按钮。若每次都重建全部代理，旧 Binding 在销毁时会
    // 恢复原图的不透明度，导致已有窗口组上同时出现新旧两套标记。
    ListModel { id: tracked }
    onTasksChanged: {
        const added = new Set(tasks)
        for (let i = tracked.count - 1; i >= 0; --i) {
            if (!added.delete(tracked.get(i).task)) tracked.remove(i)
        }
        for (const task of added) tracked.append({ task: task })
    }

    Instantiator {
        model: tracked
        delegate: PressFeedback {
            id: feedback
            // 其他主题没有这组图形，保持原生外观和交互。
            visible: mark.naturalSize.height === 8 && mark.naturalSize.width > 0
            enabled: Plasmoid.containment?.corona?.editMode === false
            readonly property Item frame: task?.children.find(c =>
                c instanceof KSvg.FrameSvgItem && c.imagePath === "widgets/tasks" && "basePrefix" in c) ?? null
            readonly property Item expander: task?.children.find(c =>
                c instanceof KSvg.SvgItem && c.elementId === "group-expander-bottom") ?? null
            readonly property string prefix: frame?.basePrefix ?? ""
            readonly property bool grouped: !!task?.model?.IsGroupParent
            readonly property bool hovered: !!frame?.isHovered

            TaskIndicator {
                id: indicator
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.alignWhenCentered: false
                anchors.bottom: parent.bottom
                prefix: feedback.prefix
                grouped: feedback.grouped
                hovered: feedback.hovered
                visible: prefix === "normal" || prefix === "minimized" || prefix === "focus"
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
                when: (indicator.visible || mark.visible) && !!feedback.frame
                value: 0
            }
            Binding {
                target: feedback.expander
                property: "opacity"
                when: feedback.grouped && (indicator.visible || mark.visible) && !!feedback.expander
                value: 0
            }
        }
    }
}
