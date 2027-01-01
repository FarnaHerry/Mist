import QtQuick
import org.kde.ksvg 1.0 as KSvg

KSvg.FrameSvgItem {
    required property var helper
    required property real pixelRatio

    // Keep the SVG's corner pixels and stretch only its solid middle.
    // At fractional scale, match the far edge's rounding on a 1/4 scale grid.
    readonly property bool tiled: helper !== null && parent.width >= 32 && parent.height >= 32
    readonly property bool fractional: !Number.isInteger(pixelRatio)
    readonly property int inset: helper ? 0 : 1
    x: inset
    y: inset
    width: tiled ? (fractional ? 32 + parent.width % 4 : 32) : Math.max(0, parent.width - 2 * inset)
    height: tiled ? (fractional ? 32 + parent.height % 4 : 32) : Math.max(0, parent.height - 2 * inset)
    imagePath: Qt.resolvedUrl("mask.svg").toString().replace(/^file:\/\//, "")
    opacity: 0
    readonly property var region: tiled ? helper.expandMask(mask, parent.width, parent.height) : mask
}
