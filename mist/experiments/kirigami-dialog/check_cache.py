# SPDX-License-Identifier: MIT
"""Optional PySide6 rendering check. Only inspect the test window's own pixels."""
import os
import unittest

from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlComponent
from PySide6.QtQuick import QQuickView, QSGRendererInterface
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from overlay import BACKDROP


SCENE = b"""
import QtQuick

Item {
    id: page
    width: 400
    height: 300
    property bool blue: false
    property bool shown: true
    property bool split: false
    property int sheetWidth: 240
    GridView {
        id: tiles
        anchors.fill: parent
        Rectangle { anchors.fill: parent; color: page.blue ? "blue" : "red" }
        Rectangle {
            visible: page.split
            x: parent.width / 2
            width: parent.width / 2
            height: parent.height
            color: "blue"
        }
    }
    Loader {
        active: page.shown
        anchors.centerIn: parent
        width: page.sheetWidth
        height: 160
        sourceComponent: MistBackdrop {
            grid: tiles
            base: "black"
            corner: 24
        }
    }
}
"""


class CacheTest(unittest.TestCase):
    def test_freeze_resize_and_reopen(self):
        view = QQuickView()
        self.addCleanup(view.close)
        url = QUrl.fromLocalFile(str(BACKDROP.with_name('Scene.qml')))
        component = QQmlComponent(view.engine())
        component.setData(SCENE, url)
        self.assertTrue(component.isReady(), component.errorString())
        page = component.create()
        view.setContent(url, component, page)
        view.show()
        self.assertTrue(QTest.qWaitForWindowExposed(view))
        if view.rendererInterface().graphicsApi() == QSGRendererInterface.GraphicsApi.Software:
            self.skipTest('Qt Quick software backend does not support shader effects')

        def sample(x=200, y=150):
            QTest.qWait(150)
            image = view.grabWindow()
            self.assertFalse(image.isNull())
            return image.pixelColor(round(x * image.width() / 400), round(y * image.height() / 300))

        red = sample()
        self.assertGreater(red.red(), 100)
        self.assertLess(red.red(), 240)  # modal dimmer
        self.assertEqual(sample(81, 71).red(), 255)  # outside the rounded corner
        page.setProperty('blue', True)
        self.assertEqual(sample(), red)
        page.setProperty('sheetWidth', 260)
        self.assertGreater(sample().blue(), 100)
        page.setProperty('shown', False)
        page.setProperty('blue', False)
        self.assertEqual(sample().red(), 255)
        page.setProperty('shown', True)
        self.assertEqual(sample(), red)
        page.setProperty('split', True)
        page.setProperty('sheetWidth', 240)
        edge = sample()
        self.assertGreater(min(edge.red(), edge.blue()), 30)  # both sides contribute


if __name__ == '__main__':
    # Avoid a threaded render loop waiting for the Python GIL during readback.
    os.environ['QSG_RENDER_LOOP'] = 'basic'
    app = QApplication([])
    unittest.main()
