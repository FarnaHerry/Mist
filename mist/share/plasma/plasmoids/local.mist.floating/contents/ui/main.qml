pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg
import org.kde.layershell as LS
import org.kde.plasma.shell as Shell
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.components as Workspace
import org.kde.plasma.workspace.dbus as DBus

PlasmoidItem {
    id: root
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    preferredRepresentation: fullRepresentation
    fullRepresentation: Item {
        Rectangle {
            anchors.centerIn: parent
            width: 16
            height: 7
            radius: 3.5
            border.color: "white"
            color: "transparent"
        }
    }

    // Only override automatic defloating on this top panel. If Plasma changes its
    // view properties, fall back to the native floating behavior.
    property Item view
    Binding {
        target: root
        property: "view"
        // Let the shell finish parenting the applet before resizing its host.
        delayed: true
        value: {
            if (Plasmoid.location !== PlasmaCore.Types.TopEdge) return null
            for (let item = root.parent; item; item = item.parent) {
                if ("touchingWindowDirect" in item && "floatingnessTarget" in item
                    && "floating" in item && "touchingWindow" in item) return item
            }
            return null
        }
    }
    Binding {
        target: root.view
        property: "touchingWindowDirect"
        when: !!root.view?.floating && root.Window.window?.visibilityMode === Shell.Panel.NormalPanel
        value: false
    }

    // Plasma adds a trailing spacer even for a lone launcher. Its grid gap
    // would leave extra padding on one side of the icon.
    readonly property Item panelGrid: {
        for (let item = parent; item; item = item.parent) {
            if (item instanceof GridLayout && "horizontalDisplacement" in item) return item
        }
        return null
    }
    readonly property bool launcherOnly: {
        const applets = Plasmoid.containment?.applets ?? []
        return applets.length === 2 && applets.some(a => a.pluginName === "org.kde.plasma.kickoff")
    }
    Binding {
        target: root.panelGrid
        property: "columnSpacing"
        when: !!root.panelGrid && !!root.view && root.launcherOnly && !Plasmoid.containment.corona.editMode
        value: 0
    }

    // Plasma normally reserves just the panel thickness for maximized windows.
    // Include both gaps in that reservation and center the controls in the frame.
    readonly property Item container: view?.containment?.parent ?? null
    readonly property Item background: {
        const frame = container?.anchors.centerIn
        return frame?.anchors.fill ?? frame ?? null
    }
    readonly property int thickness: Window.window?.thickness ?? 0
    readonly property bool inset: !!background && !!view?.floating && thickness >= 46
    Binding {
        target: root.background
        property: "height"
        when: root.inset
        value: root.thickness - 16
    }
    Binding {
        target: root.container
        property: "height"
        when: root.inset
        value: root.thickness - 16
    }

    // The tray can grow into the search area. Keep every top segment below
    // KRunner until it closes, even across virtual desktop switches.
    DBus.DBusServiceWatcher {
        id: search
        busType: DBus.BusType.Session
        watchedService: "local.mist.KRunnerAtTop"
    }
    readonly property var surface: Window.window ? Window.window.LS.Window : null
    Binding {
        target: root.surface
        property: "layer"
        when: !!root.surface && !!root.view && root.Window.window?.visibilityMode === Shell.Panel.DodgeWindows
        value: search.registered ? LS.Window.LayerTop : LS.Window.LayerOverlay
    }

    // KWin's Slide effect elevates docks above layer-shell overlays during
    // the transition. Reserve the search area before the first slide frame.
    // Move the clock frame out of view. Only trim the part of the system
    // tray that would intersect the search field, without resizing the panel.
    readonly property var panel: Window.window
    readonly property bool avoiding: search.registered && !!view && !!background
        && !!container && !!view.floating && !Plasmoid.containment.corona.editMode
    readonly property real frameWidth: (view?.width ?? 0) - (view?.leftFloatingPadding ?? 0)
        - (view?.rightFloatingPadding ?? 0)
    // KRunner uses 25 grid units for its field. Allow for the three
    // toolbar buttons, margins and a small gap on either side.
    readonly property int searchRadius: Math.ceil(12.5 * Kirigami.Units.gridUnit
        + 1.5 * Kirigami.Units.iconSizes.smallMedium + 7 * Kirigami.Units.smallSpacing + 11)
    readonly property int trim: {
        if (!avoiding || !tray || panel?.alignment !== Qt.AlignRight) return 0
        const space = Screen.width / 2 - searchRadius - (view?.rightFloatingPadding ?? 0)
        // Round outwards to a whole tray slot. Keep the remaining icons
        // stationary, with their original spacing and input coordinates.
        const slot = Math.max(1, trayGrid?.cellWidth || (thickness - 16))
        return Math.max(0, Math.ceil((frameWidth - space) / slot)) * slot
    }
    readonly property bool park: avoiding && ((panel?.alignment & Qt.AlignHCenter) !== 0
        || (trim > 0 && frameWidth - trim < 30))
    readonly property bool crop: trim > 0 && !park
    readonly property int insetClip: 6

    // The blur region depends on both the SVG mask and its offset. Moving
    // the frame alone does not notify PanelView that the region has moved.
    function refreshMask() {
        if (typeof view?.panelMaskChanged === "function") view.panelMaskChanged()
    }
    onParkChanged: Qt.callLater(refreshMask)
    onTrimChanged: Qt.callLater(refreshMask)

    Binding {
        target: root.background
        property: "x"
        when: root.park || root.crop
        value: root.park ? (root.view?.width ?? 0) + 32 : (root.view?.leftFloatingPadding ?? 0) + root.trim
    }
    Binding {
        target: root.background
        property: "width"
        when: root.crop
        value: root.frameWidth - root.trim
    }
    Binding {
        target: root.container
        property: "width"
        when: root.crop
        value: root.frameWidth - root.trim - 2 * root.insetClip
    }
    Binding {
        target: root.container
        property: "clip"
        when: root.crop
        value: true
    }
    Binding {
        target: root.view?.containment?.anchors ?? null
        property: "leftMargin"
        when: root.crop
        value: -root.trim - root.insetClip
    }
    Binding {
        target: root.view?.containment?.anchors ?? null
        property: "rightMargin"
        when: root.crop
        value: -root.insetClip
    }

    // Only replace selection marks in Mist's top panels. Leave keyboard focus
    // and the tab bars inside popups to Plasma.
    KSvg.Svg {
        id: theme
        imagePath: "widgets/tasks"
        property bool mist: false
        function checkTheme() { mist = hasElement("mist-group-normal") }
        Component.onCompleted: checkTheme()
        onRepaintNeeded: checkTheme()
    }
    Instantiator {
        active: theme.mist && !!root.container && !root.view?.containment?.loading
            && Plasmoid.containment?.corona?.editMode === false
        model: Plasmoid.containment?.applets.filter(a => [
            "org.kde.plasma.systemtray", "org.kde.plasma.kickoff", "org.kde.plasma.digitalclock",
            "org.kde.plasma.showdesktop", "org.kde.plasma.minimizeall"
        ].includes(a.pluginName)) ?? []
        delegate: PanelIndicator {
            required property var modelData
            parent: root.container
            readonly property Item applet: root.view?.containment?.itemFor(modelData) ?? null
            tray: modelData === root.tray
            arrow: tray ? root.trayGrid?.parent?.children.find(c => "arrowAnimationDuration" in c) ?? null : null
            frame: {
                if (!applet) return null
                if (tray) return applet.children.find(c => "highlightedItem" in c
                    && c.imagePath === "widgets/tabbar") ?? null
                // Show Desktop draws its own active mark inside a MouseArea.
                if (modelData.pluginName === "org.kde.plasma.showdesktop"
                        || modelData.pluginName === "org.kde.plasma.minimizeall") {
                    const area = applet.children.find(c => c instanceof MouseArea)
                    return area?.children.find(c => c instanceof KSvg.FrameSvgItem
                        && c.imagePath === "widgets/tabbar") ?? null
                }
                // CompactApplet exposes its expandedFeedback directly.
                for (let p = applet.compactRepresentationItem?.parent; p && p !== applet; p = p.parent) {
                    if (p.expandedFeedback?.imagePath === "widgets/tabbar") return p.expandedFeedback
                }
                return null
            }
        }
    }

    // PowerDevil may register the native battery after the layout script finishes.
    readonly property var tray: Plasmoid.containment?.applets.find(a => a.pluginName === "org.kde.plasma.systemtray") ?? null
    Loader {
        active: theme.mist && !!root.tray
        source: "NotificationGlass.qml"
    }
    // ConfigFile writes the layout setting but does not notify KWin. Only the
    // tray segment requests a reload, after Plasma finishes creating panels.
    readonly property bool trayReady: !!tray && !!view?.containment && !view.containment.loading && theme.mist
    onTrayReadyChanged: if (trayReady) Qt.callLater(reloadBlur)
    function reloadBlur() {
        if (!trayReady) return
        DBus.SessionBus.asyncCall({
            service: "org.kde.KWin", path: "/Effects", iface: "org.kde.kwin.Effects",
            member: "reconfigureEffect", arguments: ["blur"]
        }, () => {}, reply => console.warn("Mist blur", reply.error.message))
    }
    readonly property Item trayGrid: {
        if (!tray || !view?.containment || view.containment.loading) return null
        const queue = [view.containment.itemFor(tray)]
        for (let item of queue) {
            if (!item) continue
            if (item instanceof GridView) return item
            queue.push(...item.children)
        }
        return null
    }
    readonly property var battery: tray?.applets?.find(a => a.pluginName === "org.kde.plasma.battery") ?? null
    readonly property Item batteryIcon: {
        if (!battery) return null
        for (let p = parent; p; p = p.parent) {
            if (p instanceof ContainmentItem && !p.loading)
                return p.itemFor(tray)?.itemFor(battery)?.compactRepresentationItem ?? null
        }
        return null
    }
    onBatteryIconChanged: {
        if (!batteryIcon || Plasmoid.configuration.initializedBatteryId === battery.id) return
        battery.configuration.showPercentage = true
        Plasmoid.configuration.initializedBatteryId = battery.id
    }

    // Plasma hides its percentage when plugged in and fully charged.
    // Restore the native binding as soon as that exception no longer applies.
    readonly property Item badge: {
        if (!batteryIcon) return null
        for (const item of batteryIcon.children) {
            const label = item.children.find(child => child instanceof Workspace.BadgeOverlay)
            if (label) return label
        }
        return null
    }
    Binding {
        target: root.badge
        property: "visible"
        when: !!root.badge && !!root.batteryIcon?.isSomehowFullyCharged
              && root.batteryIcon.batteryPercent >= 0 && !!root.battery?.configuration.showPercentage
        value: true
    }
}
