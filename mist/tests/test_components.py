"""Check standalone KPackages, native layout defaults and optional panel bindings."""
import os
from pathlib import Path
import shutil
from unittest.mock import patch
from tempfile import TemporaryDirectory

os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine

TESTS = Path(__file__).resolve().parent
SHARE = TESTS.parent / 'share'
PLASMA = SHARE / 'plasma'


def compile_qml(engine, path):
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(path)))
    assert component.isReady(), component.errorString()
    return component


def check_layout(engine):
    def run(source):
        result = engine.evaluate(source)
        assert not result.isError(), result.toString()
        return result.toVariant()

    run("""
        var panels = []
        function Panel() {
            panels.push(this)
            this.widgets = []
            this.addWidget = function(name) {
                const widget = {name, writeConfig(key, value) { this[key] = value }}
                this.widgets.push(widget)
                return widget
            }
        }
    """)
    for package in ('local.mist.top', 'local.mist.dock'):
        run((PLASMA / 'layout-templates' / package / 'contents/layout.js').read_text())
    panels = run('JSON.parse(JSON.stringify(panels))')
    assert [(p['alignment'], p['height']) for p in panels] == [
        ('left', 30), ('center', 30), ('right', 46), ('center', 68)]
    assert all(p['lengthMode'] == 'fit' and p['floating'] and p['hiding'] == 'dodgewindows' for p in panels)
    assert [p['location'] for p in panels] == ['top', 'top', 'top', 'bottom']
    assert [[w['name'].removeprefix('org.kde.plasma.') for w in p['widgets']] for p in panels] == [
        ['kickoff', 'local.mist.floating'],
        ['panelspacer', 'digitalclock', 'panelspacer', 'local.mist.floating'],
        ['systemtray', 'showdesktop', 'local.mist.floating'],
        ['icontasks', 'local.mist.indicators', 'local.mist.hover']]
    assert panels[0]['widgets'][0]['icon'] == 'mist-launcher-symbolic'
    assert panels[2]['widgets'][0]['shownItems'] == [
        'org.kde.plasma.battery', 'org.kde.plasma.networkmanagement', 'org.kde.plasma.volume']
    for name in ('local.mist.glass', 'local.mist.light'):
        layout = PLASMA / 'look-and-feel' / name / 'contents/layouts/org.kde.plasma.desktop-layout.js'
        assert 'writeEntry("PopupPosition", "TopRight")' in layout.read_text()
        assert 'writeEntry("RemainActiveOnFullscreen", true)' in layout.read_text()


def check_packages(engine, temp):
    # KWin registers org.kde.kwin in process. Load its reusable UI separately.
    for package in [*(PLASMA / 'plasmoids').glob('local.mist.*'),
                    SHARE / 'kwin/scripts/local.mist.desktops',
                    SHARE / 'kwin/tabbox/local.mist.switcher']:
        with TemporaryDirectory(dir=temp) as folder:
            ui = shutil.copytree(package, Path(folder) / package.name) / 'contents/ui'
            entry = {'local.mist.switcher': 'SelectionMark.qml',
                     'local.mist.desktops': 'DesktopPill.qml'}.get(package.name, 'main.qml')
            compile_qml(engine, ui / entry)


with TemporaryDirectory() as folder, patch.dict(os.environ):
    temp = Path(folder)
    os.environ.update(HOME=folder, XDG_RUNTIME_DIR=folder, XDG_CONFIG_HOME=str(temp / 'config'),
                      XDG_DATA_HOME=str(temp / 'data'), XDG_CACHE_HOME=str(temp / 'cache'))
    os.environ.pop('DBUS_SESSION_BUS_ADDRESS', None)
    app = QGuiApplication([])
    engine = QQmlEngine()
    check_layout(engine)
    check_packages(engine, temp)
    component = compile_qml(engine, TESTS / 'PanelTest.qml')
    panel = component.create()
    assert panel is not None, component.errorString()
    assert panel.checkTasks()
    assert panel.checkAvoidance()
    print("独立包导入、布局、Dock 代理复用和 KRunner 避让与恢复通过")
