// Loaded by the user's plasma-krunner.service only. Keep KDE's native field,
// shortcuts, result rendering and focus/IME management.
import QtQuick
import org.kde.plasma.extras as Extras
import org.kde.ksvg as KSvg
import org.kde.layershell as LS
import org.kde.plasma.workspace.dbus as DBus

Extras.NativeSearchField {
    id: field
    readonly property var host: Window.window
    readonly property var surface: host?.LS.Window ?? null
    property bool mist: false
    readonly property bool attached: !!frame && !!host
    property Item frame: null
    readonly property int edges: Qt.LeftEdge | Qt.RightEdge | Qt.BottomEdge
    readonly property bool atTop: attached && mist && !!surface && surface.margins?.top === 0
    readonly property bool coveringPanels: atTop && !!host?.visible

    // Share visibility, not the active task. A virtual desktop change can
    // change the active task without ever hiding this window. The session
    // bus also releases the name if KRunner exits while the window is open.
    onCoveringPanelsChanged: {
        const name = "local.mist.KRunnerAtTop"
        DBus.SessionBus.asyncCall({
            service: "org.freedesktop.DBus", path: "/org/freedesktop/DBus",
            iface: "org.freedesktop.DBus",
            member: coveringPanels ? "RequestName" : "ReleaseName",
            arguments: coveringPanels ? [name, new DBus.uint32(4)] : [name]
        }, () => {}, reply => console.warn("Mist KRunner", reply.error.message))
    }

    // KRunner re-applies LayerTop whenever it positions itself.
    function syncLayer() {
        if (!attached || !surface) return
        const layer = atTop ? LS.Window.LayerOverlay : LS.Window.LayerTop
        if (surface.layer !== layer) surface.layer = layer
    }
    onAtTopChanged: syncLayer()

    KSvg.Svg {
        id: style
        imagePath: "dialogs/background"
        onRepaintNeeded: field.mist = hasElement("mist-hint-krunner")
    }
    // Keep the native top edge hit area. A gap lets the clock panel take
    // edge events while KRunner is open over a fullscreen window.
    function syncFrame() {
        if (!attached || !host || surface?.margins?.top !== 0) return
        const borders = mist ? edges | Qt.TopEdge : edges
        if (host.borders !== borders) host.borders = borders
    }
    onHostChanged: {
        frame = null
        if (host) Qt.callLater(function() {
            if (!field.host || !("borders" in field.host) || field.surface?.scope !== "krunner") return
            for (const item of field.host.contentItem?.children ?? []) {
                const bg = item.children.find(c => c.imagePath === "dialogs/background")
                if (bg) {
                    field.frame = bg
                    break
                }
            }
            field.mist = style.hasElement("mist-hint-krunner")
            field.syncLayer()
            field.syncFrame()
        })
    }
    onMistChanged: syncFrame()
    Connections {
        target: field.surface
        ignoreUnknownSignals: true
        function onLayerChanged() { field.syncLayer() }
        function onMarginsChanged() { field.syncFrame() }
    }
    Connections {
        target: field.attached ? field.host : null
        function onBordersChanged() { field.syncFrame() }
    }
    Binding {
        target: field.frame
        property: "imagePath"
        when: field.attached && field.mist
        value: field.atTop ? "dialogs/mist-runner-top" : "dialogs/mist-runner"
    }
}
