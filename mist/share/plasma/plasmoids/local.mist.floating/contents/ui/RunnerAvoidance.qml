pragma ComponentBehavior: Bound
import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: root
    // KWin's Slide effect elevates docks above layer-shell overlays during
    // the transition. Reserve the search area before the first slide frame.
    // Move the clock frame out of view. Only trim the part of the system
    // tray that would intersect the search field, without resizing the panel.
    required property Item view
    required property Item background
    required property Item container
    required property bool active
    required property int alignment
    required property int screenWidth
    required property real traySlot
    readonly property bool avoiding: active && !!view?.floating && !!view.containment
        && !!background && !!container
    readonly property real frameWidth: (view?.width ?? 0) - (view?.leftFloatingPadding ?? 0)
        - (view?.rightFloatingPadding ?? 0)
    // KRunner uses 25 grid units for its field. Allow for the three
    // toolbar buttons, margins and a small gap on either side.
    readonly property int searchRadius: Math.ceil(12.5 * Kirigami.Units.gridUnit
        + 1.5 * Kirigami.Units.iconSizes.smallMedium + 7 * Kirigami.Units.smallSpacing + 11)
    readonly property int trim: {
        if (!avoiding || traySlot <= 0 || alignment !== Qt.AlignRight) return 0
        const space = screenWidth / 2 - searchRadius - (view?.rightFloatingPadding ?? 0)
        // Round outwards to a whole tray slot. Keep the remaining icons
        // stationary, with their original spacing and input coordinates.
        const slot = Math.max(1, traySlot)
        return Math.max(0, Math.ceil((frameWidth - space) / slot)) * slot
    }
    readonly property bool park: avoiding && ((alignment & Qt.AlignHCenter) !== 0
        || (trim > 0 && frameWidth - trim < 30))
    readonly property bool crop: trim > 0 && !park
    readonly property int insetClip: 6

    // The blur region depends on both the SVG mask and its offset. Moving
    // the frame alone does not notify PanelView that the region has moved.
    function refreshMask() {
        if (typeof view?.panelMaskChanged === "function") view.panelMaskChanged()
    }
    onParkChanged: Qt.callLater(refreshMask)
    onTrimChanged: Qt.callLater(refreshMask)

    Binding {
        target: root.background
        property: "x"
        when: root.park || root.crop
        value: root.park ? (root.view?.width ?? 0) + 32 : (root.view?.leftFloatingPadding ?? 0) + root.trim
    }
    Binding {
        target: root.background
        property: "width"
        when: root.crop
        value: root.frameWidth - root.trim
    }
    Binding {
        target: root.container
        property: "width"
        when: root.crop
        value: root.frameWidth - root.trim - 2 * root.insetClip
    }
    Binding {
        target: root.container
        property: "clip"
        when: root.crop
        value: true
    }
    Binding {
        target: root.view?.containment?.anchors ?? null
        property: "leftMargin"
        when: root.crop
        value: -root.trim - root.insetClip
    }
    Binding {
        target: root.view?.containment?.anchors ?? null
        property: "rightMargin"
        when: root.crop
        value: -root.insetClip
    }
}
