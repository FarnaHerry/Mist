"""Check the native plugin on an isolated Qt surface, without a compositor."""
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QPainter, QPalette
from PySide6.QtWidgets import (QAbstractScrollArea, QApplication, QGraphicsView, QGraphicsScene,
                               QMainWindow, QWidget, QHBoxLayout, QLabel)


class DolphinMainWindow(QMainWindow):
    pass


class KItemListContainer(QAbstractScrollArea):
    pass


class DolphinStatusBar(QWidget):
    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), self.palette().window())


class KItemListContainerViewport(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setFrameShape(QGraphicsView.NoFrame)


class FileGlass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setApplicationName("dolphin")

    def setUp(self):
        if not self.app.setStyle("Mist"):
            raise RuntimeError("Set QT_PLUGIN_PATH to the Mist plugin root")

    def test_scrollbar_gutter(self):
        window = DolphinMainWindow()
        pane = KItemListContainer()
        window.setCentralWidget(pane)
        window.resize(450, 350)
        pane.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        bar = pane.verticalScrollBar()
        bar.setRange(0, 100)
        bar.parentWidget().setAutoFillBackground(True)
        window.show()
        for shade, expected in (("#202326", 143), ("#eff0f1", 171)):
            palette = window.palette()
            palette.setColor(QPalette.Window, QColor(shade))
            window.setPalette(palette)
            self.app.processEvents()
            image = window.grab().toImage()
            point = bar.mapTo(window, QPoint(1, bar.height() // 2))
            self.assertEqual(image.pixelColor(point * image.devicePixelRatio()).alpha(), expected)
        window.close()

    def test_status_overlay(self):
        window = DolphinMainWindow()
        window.resize(400, 200)
        pane = QWidget()
        window.setCentralWidget(pane)
        # Simulate a file tile scrolling underneath the compact counter.
        tile = QWidget(pane)
        tile.setGeometry(0, 140, 170, 60)
        tile.setStyleSheet("background: red")
        bar = DolphinStatusBar(pane)
        label = QLabel("2 folders", bar)
        label.setGeometry(8, 0, 90, 34)
        window.show()
        for shade, expected in (("#202326", 143), ("#eff0f1", 171)):
            palette = window.palette()
            palette.setColor(QPalette.Window, QColor(shade))
            window.setPalette(palette)
            for width in (150, 400):
                bar.setGeometry(0, 166, width, 34)
                self.app.processEvents()
                img = window.grab().toImage()
                scale = img.devicePixelRatio()
                base = img.pixelColor(QPoint(300, 80) * scale)
                self.assertEqual(base.alpha(), expected)
                self.assertEqual(img.pixelColor(QPoint(125, 180) * scale), base)
                self.assertTrue(any(img.pixelColor(QPoint(x, y) * scale).alpha() > expected
                                    for x in range(8, 96) for y in range(170, 196)))
        self.app.setStyle("Fusion")
        self.assertEqual(window.grab().toImage().pixelColor(QPoint(125, 180) * scale).alpha(), 255)
        window.close()

    def test_viewports(self):
        window = DolphinMainWindow()
        window.resize(720, 360)
        content = QWidget()
        window.setCentralWidget(content)
        panes = QHBoxLayout(content)
        left = KItemListContainerViewport()
        panes.addWidget(left)
        window.ensurePolished()
        window.show()
        right = KItemListContainerViewport()
        right.ensurePolished()
        panes.addWidget(right)
        other = QGraphicsView()
        panes.addWidget(other)
        for shade, expected in (("#202326", 143), ("#eff0f1", 171)):
            palette = window.palette()
            palette.setColor(QPalette.Window, QColor(shade))
            window.setPalette(palette)
            self.app.processEvents()
            img = window.grab().toImage()
            for pane in (left, right):
                self.assertFalse(pane.viewport().autoFillBackground())
                pos = pane.mapTo(window, pane.rect().center()) * img.devicePixelRatio()
                self.assertEqual(img.pixelColor(pos).alpha(), expected)
            self.assertTrue(other.viewport().autoFillBackground())
        self.app.setStyle("Fusion")
        self.assertTrue(left.viewport().autoFillBackground())
        self.assertTrue(right.viewport().autoFillBackground())
        window.close()


if __name__ == "__main__":
    unittest.main()
