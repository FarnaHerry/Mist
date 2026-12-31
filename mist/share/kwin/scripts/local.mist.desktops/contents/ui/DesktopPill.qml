import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC
import org.kde.kirigami as Kirigami

PlasmaCore.Window {
    id: pill
    flags: Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    visible: false
    width: content.implicitWidth + leftPadding + rightPadding
    height: content.implicitHeight + topPadding + bottomPadding
    property int selected: 0
    property int total: 0
    property string caption
    function present(area, number, count, name) {
        total = count
        selected = number
        caption = name
        x = Math.round(area.x + (area.width - width) / 2)
        y = Math.round(area.y + area.height * 0.78 - height / 2)
        visible = true
        timeout.restart()
    }
    mainItem: Row {
        id: content
        leftPadding: 6
        rightPadding: 6
        spacing: 13
        PC.Label {
            anchors.verticalCenter: parent.verticalCenter
            text: pill.caption
            textFormat: Text.PlainText
            elide: Text.ElideRight
            width: Math.min(170, implicitWidth)
        }
        Row {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 5
            visible: pill.total <= 12
            Repeater {
                model: Math.min(12, pill.total)
                Rectangle {
                    required property int index
                    height: 6
                    width: index === pill.selected ? 20 : 6
                    radius: 3
                    color: index === pill.selected ? (Kirigami.Theme.backgroundColor.hslLightness < 0.5 ? "#86daff" : "#1267ad") : Qt.alpha(Kirigami.Theme.textColor, 0.36)
                    Behavior on width { enabled: pill.visible; NumberAnimation { duration: Kirigami.Units.shortDuration } }
                    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                }
            }
        }
        PC.Label {
            visible: pill.total > 12
            text: (pill.selected + 1) + " / " + pill.total
        }
        Timer { id: timeout; interval: 760; onTriggered: pill.visible = false }
    }
}
