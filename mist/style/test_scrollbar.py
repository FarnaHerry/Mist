"""Exercise actual Qt mouse grabs, animations and native scrollbar geometry."""
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage, QRegion
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QScrollBar, QStyle, QStyleOptionSlider, QWidget


class ScrollBars(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setApplicationName("mist-scrollbar-test")
        if not cls.app.setStyle("Mist"):
            raise RuntimeError("Set QT_PLUGIN_PATH to the Mist plugin root")

    def test_hover_and_drag(self):
        for orientation in (Qt.Vertical, Qt.Horizontal):
            with self.subTest(orientation=orientation):
                self.check_bar(orientation)

    def check_bar(self, orientation):
        window = QWidget()
        window.resize(400, 400)
        bar = QScrollBar(orientation, window)
        vertical = orientation == Qt.Vertical
        bar.setGeometry(50, 50, 21 if vertical else 300, 300 if vertical else 21)
        bar.setPageStep(30)
        bar.setRange(0, 100)
        bar.setValue(34)
        window.show()
        handle = window.windowHandle()
        outside = QPoint(15, 15)
        QTest.mouseMove(handle, outside)
        QTest.qWait(210)

        def thumb():
            opt = QStyleOptionSlider()
            bar.initStyleOption(opt)
            return bar.style().subControlRect(QStyle.CC_ScrollBar, opt, QStyle.SC_ScrollBarSlider, bar)

        def thickness():
            # Sum the partial coverage of antialiased pixels at both edges.
            scale = bar.devicePixelRatioF()
            image = QImage(bar.size() * scale, QImage.Format_ARGB32_Premultiplied)
            image.setDevicePixelRatio(scale)
            image.fill(Qt.transparent)
            bar.render(image, QPoint(), QRegion(), QWidget.DrawChildren)
            at = thumb().center() * scale
            if vertical:
                row = [image.pixelColor(x, at.y()).alpha() for x in range(image.width())]
            else:
                row = [image.pixelColor(at.x(), y).alpha() for y in range(image.height())]
            return sum(row) / max(row) / scale

        initial = thumb()
        self.assertAlmostEqual(thickness(), 4, delta=.2)
        # The outer part of the original hit target still grabs the slider.
        edge = initial.center()
        if vertical:
            edge.setX(2)
        else:
            edge.setY(2)
        inside = bar.pos() + edge
        QTest.mouseMove(handle, inside)
        QTest.qWait(48)
        if bar.style().styleHint(QStyle.SH_Widget_Animate, None, bar):
            self.assertTrue(4.1 < thickness() < 7.99)
        QTest.mouseMove(handle, outside)
        QTest.qWait(25)
        QTest.mouseMove(handle, inside)
        QTest.qWait(210)
        self.assertAlmostEqual(thickness(), 8, delta=.2)
        self.assertEqual(thumb(), initial)
        QTest.mousePress(handle, Qt.LeftButton, Qt.NoModifier, inside)
        self.assertTrue(bar.isSliderDown())
        end = inside + (QPoint(-25, 40) if vertical else QPoint(40, -25))
        QTest.mouseMove(handle, end)
        QTest.qWait(200)
        self.assertAlmostEqual(thickness(), 8, delta=.2)
        self.assertGreater(bar.value(), 34)
        QTest.mouseRelease(handle, Qt.LeftButton, Qt.NoModifier, end)
        QTest.qWait(210)
        self.assertFalse(bar.isSliderDown())
        self.assertAlmostEqual(thickness(), 4, delta=.2)
        window.close()


if __name__ == "__main__":
    unittest.main()
