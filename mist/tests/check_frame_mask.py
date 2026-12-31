"""Compare tiled and full KSvg masks using an installed UI or a temporary build."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine


def check(directory):
    app = QGuiApplication([])
    engine = QQmlEngine()
    component = QQmlComponent(engine)
    component.setData(b'''
        import QtQuick
        import org.kde.ksvg 1.0 as KSvg
        Item {
            Shape { id: shape }
            FrameMask {
                id: tile
                helper: shape
                pixelRatio: Qt.application.screens[0].devicePixelRatio
            }
            KSvg.FrameSvgItem {
                id: whole
                anchors.fill: parent
                imagePath: tile.imagePath
            }
            readonly property var original: whole.mask
            readonly property var fast: tile.region
            readonly property real tileWidth: tile.width
            readonly property real tileHeight: tile.height
        }
    ''', QUrl.fromLocalFile(str(directory.resolve() / 'CheckMask.qml')))
    obj = component.create()
    assert obj, component.errorString()
    for w, h in [(32, 32), (33, 80), (1000, 716), (815, 627), (1200, 800), (500, 999)]:
        obj.setProperty('width', w)
        obj.setProperty('height', h)
        app.processEvents()
        original, fast = obj.property('original'), obj.property('fast')
        assert not original.isEmpty() and original == fast, (w, h, original, fast)
        assert max(obj.property('tileWidth'), obj.property('tileHeight')) <= 35


def check_build(build):
    source = Path(__file__).resolve().parents[1] / 'share/kwin/decorations/local.mist.window/contents/ui'
    with TemporaryDirectory() as temp:
        ui = shutil.copytree(source, Path(temp) / 'ui')
        shutil.copy2(build / 'libmistcorners.so', ui / 'frame')
        # Qt fixes its scale when the application starts.
        for scale in ('1', '1.25', '1.5', '1.75', '2'):
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR=scale,
                       XDG_CACHE_HOME=temp)
            subprocess.run([sys.executable, '-B', __file__, ui], env=env, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--build', type=Path, help='CMake build directory containing libmistcorners.so')
    source.add_argument('directory', type=Path, nargs='?', help='installed decoration UI directory')
    args = parser.parse_args()
    if args.build:
        check_build(args.build)
    else:
        check(args.directory)
