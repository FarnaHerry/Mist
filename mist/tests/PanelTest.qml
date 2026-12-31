import QtQuick
import QtQml.Models
import "../share/plasma/plasmoids/local.mist.floating/contents/ui" as Top
import "../share/plasma/plasmoids/local.mist.hover/contents/ui" as Dock

Item {
    id: root
    Item {
        id: panel
        width: 316
        property bool floating: true
        property int leftFloatingPadding: 8
        property int rightFloatingPadding: 8
        property Item containment: Item {}
        property bool loading: false
        property Item taskList: list
        property Item fullRepresentationItem: trash
        function itemFor(applet) { return panel }
    }
    Item { id: frame; x: 8; width: 300 }
    Item { id: content; width: 300 }
    Top.RunnerAvoidance {
        id: avoid
        view: panel
        background: frame
        container: content
        active: false
        alignment: Qt.AlignRight
        // 229 px free. Trim three 30 px slots from the left of the tray.
        screenWidth: (searchRadius + 8 + 229) * 2
        traySlot: 30
    }
    function checkAvoidance(): bool {
        avoid.active = true
        if (!avoid.crop || avoid.trim !== 90 || frame.x !== 98 || frame.width !== 210
                || !content.clip || content.width !== 198 || panel.containment.anchors.leftMargin !== -96)
            return false
        avoid.screenWidth -= 420
        if (!avoid.park || avoid.crop || frame.x < panel.width) return false
        avoid.alignment = Qt.AlignLeft
        if (avoid.park || avoid.crop || frame.x !== 8) return false
        avoid.alignment = Qt.AlignHCenter
        if (!avoid.park || frame.x < panel.width) return false
        avoid.active = false
        if (avoid.park || frame.x !== 8 || frame.width !== 300 || content.clip
                || content.width !== 300 || panel.containment.anchors.leftMargin !== 0) return false
        panel.containment = null
        avoid.active = true
        return !avoid.park && !avoid.crop
    }

    Item {
        id: list
        Item { id: first; property bool tasksRoot: true; property bool inPopup: false }
        Item { id: second; property bool tasksRoot: true; property bool inPopup: true }
        Item {}
    }
    Item { id: trash }
    Dock.DockTasks {
        id: tasks
        panel: panel
        owner: ({ pluginName: "local.mist.hover", id: 1 })
        applets: [owner, {pluginName: "org.kde.plasma.icontasks"}, {pluginName: "org.kde.plasma.trash"}]
    }
    Instantiator {
        id: delegates
        model: tasks
        delegate: QtObject { required property Item button }
    }
    function checkTasks(): bool {
        const original = delegates.objectAt(0)
        if (tasks.count !== 1 || original?.button !== first) return false
        second.inPopup = false
        if (tasks.count !== 2 || delegates.objectAt(0) !== original) return false
        tasks.includeTrash = true
        if (tasks.count !== 3 || tasks.get(2).button !== trash) return false
        second.inPopup = true
        if (tasks.count !== 2 || delegates.objectAt(0) !== original) return false
        panel.taskList = null
        if (tasks.count !== 1 || tasks.get(0).button !== trash) return false
        panel.loading = true
        if (tasks.count !== 0) return false
        panel.loading = false
        tasks.applets = [{pluginName: tasks.owner.pluginName, id: 2}, ...tasks.applets]
        if (tasks.count !== 0) return false
        tasks.panel = content
        tasks.applets = [tasks.owner, {pluginName: "org.kde.plasma.icontasks"}]
        return tasks.count === 0
    }
}
