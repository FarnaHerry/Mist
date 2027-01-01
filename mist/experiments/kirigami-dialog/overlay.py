# SPDX-License-Identifier: MIT
"""Build a process-local Kirigami import, keeping all other components upstream."""
import hashlib
import os
from pathlib import Path


BACKDROP = Path(__file__).resolve().parents[2] / 'qt/quick/kirigami/MistBackdrop.qml'
MODULE = Path('org/kde/kirigami/dialogs')
# Fedora 45, Kirigami 6.33.0. Review the QML and the anchor code before updating.
FILES = {
    'Dialog.qml': 'fbb87a27e89d1b4f6c3e01d87ecad371873f62ff35fdafa24d2ba155e6b2d300',
    'qmldir': 'e59e0d45eb6e0605a3b1a83801a521be01b23300cb375c7306297199b91075c1',
}


def checked_sources(qml):
    source = qml / MODULE
    result = {}
    for name, digest in FILES.items():
        raw = (source / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'未验证的 Kirigami 文件 {name}')
        result[name] = raw.decode()
    return result


def module_index(index, source, target):
    lines = []
    for line in index.splitlines():
        if line.startswith(('prefer ', 'typeinfo ')):
            continue
        if line.startswith('optional plugin '):
            line += ' ' + os.path.relpath(source, target)
        elif line.endswith('.qml') and not line.startswith('Dialog '):
            entry, file = line.rsplit(' ', 1)
            line = f'{entry} qrc:/qt/qml/{MODULE}/{file}'
        lines.append(line)
    return '\n'.join(lines) + '\n'


def cached_dialog(source):
    # The grid belongs to the page. The dialog background belongs to the overlay.
    return source.replace('        id: rect\n', '''        id: rect
        Loader {
            anchors.fill: parent
            z: -1
            active: root.visible && root.popupType === T.Popup.Item
                && root.parent instanceof GridView && MistBlur.canSample(root, root.parent, rect)
            sourceComponent: MistBackdrop {
                grid: root.parent
                base: rect.color
                corner: rect.radius
            }
        }
''')


def dialog(source, cached=False):
    # Keep the upstream header, buttons, close policy, overlay and transitions.
    source = source.replace('import QtQuick\n', 'import QtQuick\nimport Mist.Experiment 1.0\n')
    if cached:
        return cached_dialog(source)
    source = source.replace('    id: root\n', '''    id: root
    property bool mistPopup: false
    function checkPopup() {
        if (!visible && parent) mistPopup = MistBlur.supported(root, parent)
    }
    Component.onCompleted: Qt.callLater(checkPopup)
    property Connections mistFocus: Connections {
        target: Qt.application
        function onStateChanged() { Qt.callLater(root.checkPopup) }
    }
    popupType: mistPopup ? T.Popup.Window : T.Popup.Item
    function syncBlur() {
        if (mistPopup && visible && parent) MistBlur.apply(background, parent, rect.radius)
    }
    onOpened: syncBlur()
    onAboutToShow: Qt.callLater(syncBlur)
    onWidthChanged: Qt.callLater(syncBlur)
    onHeightChanged: Qt.callLater(syncBlur)
''')
    source = source.replace('!root.hasOwnProperty("popupType") || root.popupType === T.Popup.Item',
                            'root.mistPopup || root.popupType === T.Popup.Item')
    # The shadow and the outside stroke need space inside the Wayland buffer.
    source = source.replace('        id: rect\n', '''        id: rect
        Rectangle {
            visible: root.mistPopup
            anchors.fill: parent
            anchors.margins: -1
            color: "transparent"
            border.color: rect.border.color
            radius: rect.radius + 1
        }
        onWindowChanged: if (root.mistPopup && root.parent) MistBlur.prepare(rect, root.parent)
''')
    source = source.replace('    horizontalPadding: __borderWidth + padding', '''    readonly property int mistPad: mistPopup ? 12 : 0
    leftInset: mistPad
    rightInset: mistPad
    topInset: mistPad
    bottomInset: mistPad
    horizontalPadding: __borderWidth + padding + mistPad''')
    source = source.replace('    header: KDialogs.DialogHeader {', '''    header: KDialogs.DialogHeader {
        horizontalPadding: padding + root.mistPad
        topPadding: padding + root.mistPad''')
    return source.replace('        id: footerToolBar', '''        id: footerToolBar
        horizontalPadding: padding + root.mistPad
        bottomPadding: padding + root.mistPad''')


def generate(qml, out, cached=False):
    files = checked_sources(qml)
    if cached and not (qml / 'QtQuick/Effects/libeffectsplugin.so').is_file():
        raise ValueError('缺少 Qt Quick Effects')
    target = out / MODULE
    target.mkdir(parents=True)
    # Kirigami resolves style components relative to the first module root.
    # An incomplete root shadows upstream controls even outside this dialog.
    for sibling in (qml / MODULE).parent.iterdir():
        if sibling.name != MODULE.name:
            (target.parent / sibling.name).symlink_to(sibling.resolve())
    index = module_index(files['qmldir'], qml / MODULE, target)
    if cached:
        index += 'internal MistBackdrop MistBackdrop.qml\n'
        (target / 'MistBackdrop.qml').write_bytes(BACKDROP.read_bytes())
    (target / 'qmldir').write_text(index)
    (target / 'Dialog.qml').write_text(dialog(files['Dialog.qml'], cached))
    plugin = out / 'Mist/Experiment'
    plugin.mkdir(parents=True)
    (plugin / 'qmldir').write_text('module Mist.Experiment\nplugin mistpopup\n')
    return plugin
