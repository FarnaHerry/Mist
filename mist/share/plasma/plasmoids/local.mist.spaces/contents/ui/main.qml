pragma ComponentBehavior: Bound
import QtQuick
import "Mist.js" as Mist
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.kirigami as K
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.dbus as DBus
import org.kde.taskmanager as Tasks

PlasmoidItem {
    id: root
    Tasks.VirtualDesktopInfo { id: desktops }
    readonly property bool dark: K.Theme.backgroundColor.hslLightness < 0.5
    readonly property int span: 28 + desktops.numberOfDesktops * 38
    Layout.minimumWidth: span
    Layout.maximumWidth: span
    preferredRepresentation: fullRepresentation
    fullRepresentation: Item {
        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: root.dark ? "#1affffff" : "#16173663"
            border.color: root.dark ? "#20ffffff" : "#1c173663"
        }
        Row {
            anchors.centerIn: parent
            Repeater {
                model: desktops.desktopIds
                delegate: QQC.AbstractButton {
                    id: space
                    required property int index
                    required property var modelData
                    readonly property bool active: desktops.currentDesktop === modelData
                    width: 38
                    height: Math.min(24, parent.parent.height)
                    hoverEnabled: true
                    Accessible.name: desktops.desktopNames[index] || "工作区 " + (index+1)
                    Accessible.checked: active
                    QQC.ToolTip.visible: hovered
                    QQC.ToolTip.text: Accessible.name
                    QQC.ToolTip.delay: 500
                    onClicked: DBus.SessionBus.asyncCall({
                        service: "org.kde.KWin", path: "/KWin", iface: "org.kde.KWin",
                        member: "setCurrentDesktop", arguments: [new DBus.int32(index+1)]
                    })
                    background: Item {
                        SelectionMark {
                            anchors.centerIn: parent
                            height: 7
                            selected: space.active
                            selectedWidth: 24
                            restingWidth: space.hovered || space.visualFocus ? 14 : 7
                            accent: root.dark ? "#a7e1ff" : Mist.accentLight
                            restingColor: Qt.alpha(root.dark ? "#ffffff" : "#19304e", space.hovered ? 1 : 0.6)
                            duration: Mist.transitionMs
                            easingType: Easing.OutCubic
                        }
                    }
                    contentItem: Item {}
                }
            }
        }
    }
}
