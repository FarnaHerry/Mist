pragma ComponentBehavior: Bound
import QtQuick
import QtQml.Models
import org.kde.kirigami as K
import org.kde.plasma.core as Core
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root
    Plasmoid.status: Core.Types.HiddenStatus
    preferredRepresentation: fullRepresentation
    fullRepresentation: K.Icon { source: "draw-brush-symbolic" }
    SystemPalette { id: colors }
    readonly property Item panel: {
        for (let item = parent; item; item = item.parent)
            if (item instanceof ContainmentItem) return item
        return null
    }
    readonly property bool activeDock: !!panel && !panel.loading
        && Plasmoid.location === Core.Types.BottomEdge
        && Plasmoid.containment?.applets.find(a => a.pluginName === Plasmoid.pluginName)?.id === Plasmoid.id
    readonly property var buttons: {
        if (!activeDock) return []
        const items = []
        for (const applet of Plasmoid.containment.applets) {
            const host = panel.itemFor(applet)
            if (applet.pluginName === "org.kde.plasma.icontasks") {
                const list = host?.taskList
                if (!list) continue
                for (const task of list.children)
                    if (task?.tasksRoot && !task.inPopup) items.push(task)
            } else if (applet.pluginName === "org.kde.plasma.trash") {
                if (host?.fullRepresentationItem) items.push(host.fullRepresentationItem)
            }
        }
        return items
    }

    // 保持现有代理，避免增减窗口时中断悬停，或把旧变换留在任务上。
    ListModel { id: tracked }
    onButtonsChanged: {
        const pending = new Set(buttons)
        for (let i = tracked.count - 1; i >= 0; --i)
            if (!pending.delete(tracked.get(i).button)) tracked.remove(i)
        for (const button of pending) tracked.append({button})
    }
    Instantiator {
        model: tracked
        delegate: HoverEffect {
            id: effect
            enabled: root.activeDock && Plasmoid.containment?.corona?.editMode === false
            night: colors.window.hslLightness < 0.5
            readonly property bool task: !!button?.tasksRoot
            readonly property Item area: task ? button :
                (button?.children.find(child => child instanceof Core.ToolTipArea) ?? null)
            readonly property Item container: task ? (button?.children.find(
                child => child instanceof Loader && child.children.some(c => c instanceof K.Icon)) ?? null) : button
            icon: container?.children.find(c => c instanceof K.Icon) ?? null
            scaleTarget: task ? container : icon
            HoverHandler {
                id: pointer
                parent: effect.button
                blocking: false
                enabled: effect.enabled
            }
            readonly property bool underPointer: !!pointer?.hovered || !!button?.containsMouse
            // 只替换纯文字提示。窗口缩略图、预览按钮和媒体控制继续由 Plasma 管理。
            readonly property bool replaceTip: !task || (!!button?.model?.IsLauncher && !button?.mainItem?.playerData)
            Binding {
                target: effect.area
                property: "active"
                when: effect.enabled && !!effect.area && effect.replaceTip
                value: false
            }
            property bool keyboard: false
            Connections {
                target: effect.button
                function onActiveFocusChanged() {
                    effect.keyboard = !!effect.button?.activeFocus && !effect.underPointer
                }
            }
            onUnderPointerChanged: if (underPointer) keyboard = false
            hovered: underPointer || keyboard
            dragging: !!button?.tasksRoot?.dragSource
            readonly property string title: task ? (button?.appName || button?.model?.display || "")
                                                 : (area?.mainText || "回收站")
            property bool nativeTip: false
            Connections {
                target: effect.area
                function onToolTipVisibleChanged(shown) { effect.nativeTip = shown }
            }
            // 有窗口的应用在原生预览出现时收起名称标签。
            Loader {
                active: effect.raised && !!effect.title && !effect.nativeTip
                    && !effect.button?.toolTipOpen && !effect.button?.tasksRoot?.groupDialog
                    && !effect.button?.contextMenu
                sourceComponent: Caption {
                    visualParent: effect.button
                    label: effect.title
                    night: effect.night
                }
            }
        }
    }
}
