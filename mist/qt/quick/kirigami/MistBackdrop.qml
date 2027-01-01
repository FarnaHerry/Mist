// SPDX-License-Identifier: MIT
import QtQuick
import QtQuick.Effects
import org.kde.kirigami.primitives as Primitives

Item {
    id: layerRoot
    required property GridView grid
    required property color base
    required property real corner

    // Use the resting position of the centered sheet, ignoring its entry slide.
    // Overscan keeps the blur kernel away from the edge of the final crop.
    readonly property int pad: 32
    readonly property rect area: Qt.rect(Math.round((grid.width - width) / 2) - pad,
                                         Math.round((grid.height - height) / 2) - pad,
                                         width + pad * 2, height + pad * 2)
    function refresh() {
        capture.scheduleUpdate()
        frozen.scheduleUpdate()
    }
    // Capture again only on geometry, palette or grid changes. An ordinary
    // pointer move over the dialog must not invalidate the two textures.
    onAreaChanged: Qt.callLater(refresh)
    onBaseChanged: Qt.callLater(refresh)
    Connections {
        target: layerRoot.grid
        function onContentYChanged() { Qt.callLater(layerRoot.refresh) }
        function onContentXChanged() { Qt.callLater(layerRoot.refresh) }
        function onCountChanged() { Qt.callLater(layerRoot.refresh) }
    }
    ShaderEffectSource {
        id: capture
        visible: false
        live: false
        sourceItem: layerRoot.grid
        sourceRect: layerRoot.area
        width: Math.ceil(sourceRect.width / 2)
        height: Math.ceil(sourceRect.height / 2)
        textureSize: Qt.size(width, height)
    }
    // Flatten transparent gaps in the grid against the page color and the
    // same 30% dimmer as the modal overlay, underneath the unmodified glass.
    Rectangle {
        id: composition
        width: capture.width
        height: capture.height
        visible: false
        color: Qt.rgba(layerRoot.base.r, layerRoot.base.g, layerRoot.base.b, 1)
        MultiEffect {
            anchors.fill: parent
            source: capture
            autoPaddingEnabled: false
            blurEnabled: true
            blurMax: 32
            blur: 1
        }
        Rectangle { anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.3) }
    }
    // Cache the *output* too, so button repaints only sample a texture.
    ShaderEffectSource {
        id: frozen
        visible: false
        live: false
        sourceItem: composition
        sourceRect: Qt.rect(layerRoot.pad / 2, layerRoot.pad / 2, layerRoot.width / 2, layerRoot.height / 2)
        textureSize: Qt.size(Math.ceil(sourceRect.width), Math.ceil(sourceRect.height))
    }
    Primitives.ShadowedTexture {
        anchors.fill: parent
        source: frozen
        radius: layerRoot.corner
    }
}
