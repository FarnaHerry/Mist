import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: stageView
    property int stage: 0
    readonly property bool dark: true
    readonly property color ink: dark ? "#f3fbff" : "#113551"
    readonly property real progress: Math.max(0.07, Math.min(1, stage / 6))
    color: dark ? "#0d2234" : "#d3eaf5"
    Image {
        anchors.fill: parent
        source: "../../../../../wallpapers/MistTide/contents/images_dark/1536x1024.png"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        opacity: status === Image.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.longDuration } }
    }
    Rectangle {
        anchors.fill: parent
        color: stageView.dark ? "#5c06131f" : "#52ebf8ff"
    }
    Column {
        anchors.centerIn: parent
        width: Math.min(220, parent.width * 0.42)
        spacing: 22
        opacity: stageView.stage >= 6 ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.longDuration } }
        Item {
            width: 84; height: width
            anchors.horizontalCenter: parent.horizontalCenter
            Repeater {
                model: 4
                Item {
                    required property int index
                    anchors.fill: parent
                    rotation: index * 90
                    Rectangle {
                        width: parent.width * 0.44; height: width
                        radius: width / 2
                        bottomRightRadius: 1
                        color: stageView.ink
                        opacity: stageView.stage >= index + 1 ? 1 : 0.42
                        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.longDuration } }
                    }
                }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.horizontalCenterOffset: 4
            text: "雾璃"
            color: stageView.ink
            font { pixelSize: 23; letterSpacing: 8; weight: Font.Medium }
        }
        Item {
            height: 4
            width: parent.width
            Rectangle { anchors.fill: parent; radius: 2; color: Qt.alpha(stageView.ink, 0.24) }
            Rectangle {
                width: parent.width * stageView.progress
                height: parent.height; radius: 2; color: stageView.ink
                Behavior on width {
                    NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
                }
            }
        }
    }
}
