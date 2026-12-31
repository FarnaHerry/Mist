import QtQuick
import "../share/plasma/plasmoids/local.mist.floating/contents/ui"

Item {
    width: 430
    height: 30
    Item {
        id: trayRoot
        x: 8
        width: 370
        height: 22
        Item {
            id: nativeFrame
            objectName: "native"
            property Item highlightedItem
            opacity: highlightedItem ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 90 } }
        }
        Item {
            x: 2
            Item { id: bluetooth; x: 180; width: 30 }
            Item { id: network; x: 240; width: 30 }
            Item { id: expander; x: 330; width: 22 }
        }
    }
    PanelIndicator {
        id: mark
        objectName: "indicator"
        frame: nativeFrame
        tray: true
        arrow: expander
    }
    function select(index: int) {
        nativeFrame.highlightedItem = [null, trayRoot, bluetooth, network][index]
    }
    Item { id: other; objectName: "other" }
    function changeFrame() {
        mark.arrow = expander
        mark.frame = other
    }
    function detach() { mark.arrow = null }
}
