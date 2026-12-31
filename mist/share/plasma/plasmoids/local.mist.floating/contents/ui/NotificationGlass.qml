import QtQuick
import org.kde.ksvg as KSvg
import plasma.applet.org.kde.plasma.notifications as Notifications

// Plasma uses the same DialogBackground for notifications and tray dialogs.
// Track only its existing notification windows and leave positioning, timing,
// focus, content and the native blur mask to Plasma.
Item {
    id: root
    readonly property var factory: Notifications.Globals.popupInstantiator ?? null

    function background(popup) {
        for (const item of popup?.contentItem?.children ?? []) {
            for (const part of item.children) {
                if (part instanceof KSvg.FrameSvgItem &&
                    (part.imagePath === "dialogs/background" ||
                     part.imagePath === "dialogs/mist-notification")) return part
            }
        }
        return null
    }

    function update(popup, enable) {
        const frame = background(popup)
        if (frame) frame.imagePath = enable ? "dialogs/mist-notification" : "dialogs/background"
    }
    function updateAll(enable) {
        for (let i = 0; i < (factory?.count ?? 0); ++i)
            update(factory.objectAt(i), enable)
    }
    Component.onCompleted: updateAll(true)
    Component.onDestruction: updateAll(false)
    Connections {
        target: root.factory
        function onObjectAdded(index, object) { Qt.callLater(root.update, object, true) }
    }
}
