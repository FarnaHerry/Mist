// Generated from mist/qt/quick/components/DockTasks.qml.
import QtQuick
import QtQml.Models

// Only the first instance of each enhancement owns bindings on this Dock.
ListModel {
    required property Item panel
    required property var applets
    required property var owner
    property bool includeTrash: false
    readonly property var buttons: {
        if (!panel || panel.loading || typeof panel.itemFor !== "function" || !owner || !applets
                || applets.find(a => a.pluginName === owner.pluginName)?.id !== owner.id) return []
        const result = []
        for (const applet of applets) {
            if (applet.pluginName === "org.kde.plasma.icontasks") {
                const list = panel.itemFor(applet)?.taskList
                if (!(list instanceof Item)) continue
                for (const task of list.children) {
                    if (task.tasksRoot && !task.inPopup) result.push(task)
                }
            } else if (includeTrash && applet.pluginName === "org.kde.plasma.trash") {
                const trash = panel.itemFor(applet)?.fullRepresentationItem
                if (trash instanceof Item) result.push(trash)
            }
        }
        return result
    }

    // Keep surviving delegates. Destroying a binding restores its original
    // value, which would interrupt a hover or briefly show both indicators.
    onButtonsChanged: {
        const added = new Set(buttons)
        for (let i = count - 1; i >= 0; --i) {
            if (!added.delete(get(i).button)) remove(i)
        }
        for (const button of added) append({button})
    }
}
