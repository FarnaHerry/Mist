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
    DockTasks {
        id: tracked
        panel: {
            if (Plasmoid.location !== Core.Types.BottomEdge) return null
            for (let item = root.parent; item; item = item.parent) {
                if (item instanceof ContainmentItem) return item
            }
            return null
        }
        applets: Plasmoid.containment?.applets ?? []
        owner: Plasmoid
        includeTrash: true
    }
    Instantiator {
        model: tracked
        delegate: HoverEffect {
            id: effect
            enabled: !!icon && !!scaleTarget && Plasmoid.containment?.corona?.editMode === false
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
                when: effect.enabled && !!effect.area && "active" in effect.area
                    && effect.replaceTip && !!effect.title && !effect.dragging
                value: false
            }
            hovered: underPointer
            dragging: !!button?.tasksRoot?.dragSource
            readonly property string title: task ? (button?.appName || button?.model?.display || "")
                                                 : (area?.mainText || "回收站")
            property bool nativeTip: false
            Connections {
                target: effect.area
                ignoreUnknownSignals: true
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
