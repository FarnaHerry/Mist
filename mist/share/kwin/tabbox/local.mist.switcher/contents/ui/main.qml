import QtQuick
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC

KWin.TabBoxSwitcher {
    id: switcher
    Instantiator {
        active: switcher.visible
        delegate: PlasmaCore.Dialog {
            id: popup
            location: PlasmaCore.Types.Floating
            visible: switcher.visible
            flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
            x: Math.round(switcher.screenGeometry.x + (switcher.screenGeometry.width - width) / 2)
            y: Math.round(switcher.screenGeometry.y + (switcher.screenGeometry.height - height) / 2)
            onSceneGraphError: () => {}

            mainItem: FocusScope {
                id: surface
                focus: true
                readonly property int maxWidth: Math.max(160, switcher.screenGeometry.width * 0.88)
                readonly property int maxHeight: Math.max(128, switcher.screenGeometry.height * 0.74)
                readonly property int slots: Math.max(1, Math.floor(maxWidth / 256))
                readonly property int rows: Math.ceil(Math.max(1, windows.count) / slots)
                readonly property int columns: Math.ceil(Math.max(1, windows.count) / rows)
                readonly property bool dark: Kirigami.Theme.backgroundColor.hslLightness < 0.5
                readonly property color accent: dark ? "#8edcff" : "#1367ab"
                width: columns * windows.cellWidth
                height: Math.min(rows, Math.max(1, Math.floor(maxHeight / windows.cellHeight))) * windows.cellHeight

                GridView {
                    id: windows
                    anchors.fill: parent
                    clip: true
                    focus: true
                    cellWidth: Math.min(284, Math.floor(surface.maxWidth / surface.columns))
                    cellHeight: Math.min(surface.maxHeight, Math.round(cellWidth * 0.55) + 54)
                    model: switcher.model
                    currentIndex: switcher.currentIndex
                    keyNavigationWraps: true
                    highlightMoveDuration: 0
                    onCurrentIndexChanged: {
                        if (currentIndex >= 0 && currentIndex !== switcher.currentIndex)
                            switcher.currentIndex = currentIndex
                    }
                    delegate: MouseArea {
                        id: tile
                        width: windows.cellWidth
                        height: windows.cellHeight
                        hoverEnabled: true
                        readonly property bool chosen: GridView.isCurrentItem
                        Accessible.role: Accessible.ListItem
                        Accessible.name: model.caption
                        onClicked: switcher.model.activate(index)
                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: 4
                            radius: 13
                            color: Qt.alpha(surface.accent, tile.chosen ? 0.15 : tile.containsMouse ? 0.08 : 0)
                            border.width: 1
                            border.color: Qt.alpha(surface.accent, tile.chosen ? 0.88 : 0)
                            Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                            Behavior on border.color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                        }
                        Item {
                            anchors { fill: parent; margins: 15; bottomMargin: 52 }
                            KWin.WindowThumbnail {
                                anchors.fill: parent
                                wId: windowId
                            }
                        }
                        Kirigami.Icon {
                            id: badge
                            anchors { left: parent.left; leftMargin: 16; bottom: parent.bottom; bottomMargin: 17 }
                            width: 24; height: 24
                            source: model.icon
                        }
                        PC.Label {
                            anchors { left: badge.right; leftMargin: 9; right: parent.right; rightMargin: 14; verticalCenter: badge.verticalCenter }
                            text: model.caption
                            textFormat: Text.PlainText
                            elide: Text.ElideMiddle
                            font.weight: tile.chosen ? Font.DemiBold : Font.Normal
                        }
                        SelectionMark {
                            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 8 }
                            height: 3
                            selected: tile.chosen
                            selectedWidth: 22
                            restingWidth: 0
                            accent: surface.accent
                            easingType: Easing.OutCubic
                        }
                        PC.ToolButton {
                            id: closeButton
                            anchors { top: parent.top; right: parent.right; margins: 8 }
                            visible: model.closeable && typeof switcher.model.close === "function"
                                && (tile.containsMouse || hovered || Kirigami.Settings.tabletMode)
                            icon.name: "window-close-symbolic"
                            Accessible.name: i18nd("kwin", "Close")
                            onClicked: switcher.model.close(index)
                        }
                    }
                }
                PC.Label {
                    anchors.centerIn: parent
                    visible: windows.count === 0
                    text: i18ndc("kwin", "@info:placeholder no entries in the task switcher", "No open windows")
                }
                Keys.onPressed: event => {
                    switch (event.key) {
                    case Qt.Key_Left: windows.moveCurrentIndexLeft(); break
                    case Qt.Key_Right: windows.moveCurrentIndexRight(); break
                    case Qt.Key_Up: windows.moveCurrentIndexUp(); break
                    case Qt.Key_Down: windows.moveCurrentIndexDown(); break
                    default: return
                    }
                    event.accepted = true
                }
            }
        }
    }
}
