import QtQuick
import org.kde.kwin.decoration
import org.kde.kirigami as Kirigami
import org.kde.ksvg 1.0 as KSvg

Decoration {
    id: root
    DecorationOptions { id: options; deco: decoration }
    readonly property bool dark: options.titleBarColor.hslLightness < 0.5
    readonly property bool full: decoration.client.maximized
    readonly property bool active: decoration.client.active
    readonly property color ink: dark ? "#f4f8ff" : "#132940"
    readonly property color edge: dark ? "#4cdeeeff" : "#95ffffff"
    readonly property int inset: full ? 0 : 14
    readonly property int bar: Math.max(36, Math.ceil(metrics.height) + 10)
    FontMetrics { id: metrics; font: options.titleFont }
    property alias decorationMask: maskItem.mask
    readonly property bool supportsMask: true

    Component.onCompleted: {
        padding.setAllBorders(14)
        borders.setAllBorders(1)
        maximizedBorders.setAllBorders(0)
        extendedBorders.setAllBorders(5)
        borders.top = Qt.binding(() => bar)
        maximizedBorders.top = Qt.binding(() => bar)
        decoration.installTitleItem(header)
    }

    Item {
        id: frame
        anchors.fill: parent
        anchors.margins: root.inset
        KSvg.FrameSvgItem {
            id: maskItem
            anchors.fill: parent
            anchors.margins: 1
            imagePath: Qt.resolvedUrl("mask.svg").toString().replace(/^file:\/\//, "")
            opacity: 0
        }
        // Keep shadows outside the client area, including translucent windows.
        Repeater {
            model: root.full ? 0 : 11
            Rectangle {
                required property int index
                anchors.fill: parent
                anchors.margins: -index - 1
                topLeftRadius: 13 + index
                topRightRadius: topLeftRadius
                bottomLeftRadius: index + 1
                bottomRightRadius: bottomLeftRadius
                color: "transparent"
                border.width: 1
                border.color: Qt.rgba(0.01, 0.04, 0.09, (root.active ? 0.23 : 0.13) * Math.exp(-index / 3.7))
            }
        }
        Rectangle {
            anchors.fill: parent
            topLeftRadius: root.full ? 0 : 12
            topRightRadius: topLeftRadius
            color: "transparent"
            border.width: root.full ? 0 : 1
            border.color: root.edge
        }
        Rectangle {
            id: header
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: root.full ? 0 : 1 }
            height: root.bar - (root.full ? 0 : 1)
            topLeftRadius: root.full ? 0 : 11
            topRightRadius: topLeftRadius
            color: root.dark ? "#b0111c2b" : "#c4edf7ff"
            Controls {
                id: leading
                anchors.left: parent.left
                anchors.leftMargin: root.full ? 0 : 5
                buttons: options.titleButtonsLeft
            }
            Text {
                readonly property int safe: Math.max(leading.width, trailing.width) + 12
                anchors.centerIn: parent
                width: Math.max(0, parent.width - 2 * safe)
                horizontalAlignment: Text.AlignHCenter
                text: decoration.client.caption
                textFormat: Text.PlainText
                elide: Text.ElideMiddle
                font: options.titleFont
                color: root.ink
                opacity: root.active ? 1 : 0.62
            }
            Controls {
                id: trailing
                anchors.right: parent.right
                anchors.rightMargin: root.full ? 0 : 5
                buttons: options.titleButtonsRight
            }
        }
    }

    component Controls: Row {
        required property var buttons
        height: parent.height
        Repeater {
            model: parent.buttons
            delegate: DecorationButton {
                id: control
                required property int modelData
                buttonType: modelData
                readonly property bool close: buttonType === DecorationOptions.DecorationButtonClose
                readonly property bool menu: buttonType === DecorationOptions.DecorationButtonMenu
                readonly property bool pin: buttonType === DecorationOptions.DecorationButtonOnAllDesktops
                readonly property bool maximize: buttonType === DecorationOptions.DecorationButtonMaximizeRestore
                readonly property bool minimize: buttonType === DecorationOptions.DecorationButtonMinimize
                readonly property bool spacer: buttonType === DecorationOptions.DecorationButtonExplicitSpacer
                readonly property color stroke: close && hovered ? "white" : root.ink
                width: spacer ? 8 : 32
                height: parent.height
                visible: {
                    if (buttonType === DecorationOptions.DecorationButtonQuickHelp)
                        return decoration.client.providesContextHelp
                    if (buttonType === DecorationOptions.DecorationButtonApplicationMenu)
                        return decoration.client.hasApplicationMenu
                    return enabled || spacer
                }
                opacity: root.active || hovered ? 1 : 0.65
                Rectangle {
                    anchors.centerIn: parent
                    width: 25; height: 25; radius: 13
                    color: control.close ? "#e25360" : root.ink
                    opacity: control.hovered ? (control.close ? 1 : control.pressed ? 0.22 : 0.13) : 0
                    Behavior on opacity { NumberAnimation { duration: 105 } }
                }
                Rectangle {
                    visible: control.minimize || control.close
                    anchors.centerIn: parent
                    width: control.close ? 14 : 11
                    height: 1.5; radius: 1
                    color: control.stroke
                    rotation: control.close ? 45 : 0
                    Rectangle {
                        visible: control.close
                        anchors.fill: parent
                        rotation: 90
                        radius: 1
                        color: control.stroke
                    }
                }
                Rectangle {
                    visible: control.maximize
                    anchors.centerIn: parent
                    anchors.horizontalCenterOffset: root.full ? -1 : 0
                    anchors.verticalCenterOffset: root.full ? 1 : 0
                    width: root.full ? 9 : 11; height: width; radius: 2.5
                    border.width: 1; border.color: control.stroke
                    color: "transparent"
                    Rectangle {
                        visible: root.full
                        x: 2; y: -2; width: 9; height: 1
                        color: control.stroke
                        Rectangle { x: 8; width: 1; height: 9; color: control.stroke }
                    }
                }
                Item {
                    anchors.centerIn: parent
                    visible: control.pin
                    width: 14; height: 14
                    rotation: control.toggled ? 0 : 40
                    readonly property color tone: control.toggled ? "#3baaf2" : control.stroke
                    Rectangle {
                        x: 4; y: 1; width: 6; height: 7; radius: 1.5
                        color: control.toggled ? parent.tone : "transparent"
                        border.color: parent.tone
                    }
                    Rectangle { x: 2; y: 7; width: 10; height: 1.5; radius: 1; color: parent.tone }
                    Rectangle { x: 6.25; y: 8; width: 1.5; height: 5; radius: 1; color: parent.tone }
                }
                Kirigami.Icon {
                    anchors.centerIn: parent
                    visible: !control.close && !control.minimize && !control.maximize && !control.spacer && !control.pin
                    width: control.menu ? 19 : 15; height: width
                    color: control.toggled ? "#45b6f3" : control.stroke
                    source: {
                        switch (control.buttonType) {
                        case DecorationOptions.DecorationButtonMenu: return decoration.client.icon
                        case DecorationOptions.DecorationButtonApplicationMenu: return "application-menu"
                        case DecorationOptions.DecorationButtonQuickHelp: return "help-contextual"
                        case DecorationOptions.DecorationButtonKeepAbove: return "window-keep-above"
                        case DecorationOptions.DecorationButtonKeepBelow: return "window-keep-below"
                        case DecorationOptions.DecorationButtonShade: return control.toggled ? "window-unshade" : "window-shade"
                        default: return ""
                        }
                    }
                }
            }
        }
    }
}
