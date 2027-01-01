pragma ComponentBehavior: Bound
import QtQuick
import "Mist.js" as Mist
import org.kde.plasma.core as Core

Core.Dialog {
    id: tip
    required property string label
    required property bool night
    location: Core.Types.BottomEdge
    type: Core.Dialog.Tooltip
    flags: Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    outputOnly: true
    backgroundHints: Core.Dialog.NoBackground
    visible: !!visualParent && label.length > 0
    mainItem: Item {
        width: Math.round(Math.min(316, Math.max(96, caption.implicitWidth + 36)))
        height: 43
        Rectangle {
            width: parent.width
            height: 34
            radius: 12
            color: tip.night ? "#db151b2a" : "#eff7fbff"
            border.color: tip.night ? "#46ffffff" : "#30173663"
            Text {
                id: caption
                anchors.centerIn: parent
                width: parent.width - 24
                text: tip.label
                textFormat: Text.PlainText
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                color: tip.night ? "#f5f8ff" : Mist.textLight
                font { pixelSize: 14; weight: Font.DemiBold }
            }
        }
    }
}
