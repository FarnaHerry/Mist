"""Compare incremental file view painting with a clean full repaint."""
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QPalette, QStandardItem, QStandardItemModel
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QListView, QMainWindow, QTreeView


class ArchiveView(QTreeView):
    pass


class KDirOperatorIconView(QListView):
    pass


class PaintMeter(QObject):
    area = 0

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Paint:
            self.area += sum(r.width() * r.height() for r in event.region())
        return False


class FileScroll(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.app.setApplicationName("ark")
        if not self.app.setStyle("Mist"):
            raise RuntimeError("Set QT_PLUGIN_PATH to the Mist plugin root")
        self.window = QMainWindow()
        self.window.resize(520, 370)
        self.addCleanup(self.window.close)

    def show_view(self, view):
        model = QStandardItemModel(view)
        model.setHorizontalHeaderLabels(["Name", "Size"])
        for i in range(60):
            item = QStandardItem(f"Folder {i}")
            item.setSizeHint(QSize(150, 30))
            model.appendRow([item, QStandardItem(f"{i} MB")])
        view.setModel(model)
        view.setVerticalScrollMode(view.ScrollMode.ScrollPerPixel)
        view.setAlternatingRowColors(True)
        view.setCurrentIndex(model.index(6, 0))
        self.window.setCentralWidget(view)
        self.window.show()
        QTest.qWait(180)
        return view.viewport()

    def pixels(self, viewport):
        # QWidget.grab() repaints from scratch, which would hide scroll trails.
        scale = self.window.devicePixelRatioF()
        top = viewport.mapTo(self.window, QPoint()) * scale
        rect = QRect(top, viewport.size() * scale)
        return self.window.backingStore().paintDevice().copy(rect)

    def check_scroll(self, view):
        vp = self.show_view(view)
        meter = PaintMeter(vp)
        vp.installEventFilter(meter)
        for shade in ("#202326", "#eff0f1"):
            pal = self.window.palette()
            pal.setColor(QPalette.Window, QColor(shade))
            self.window.setPalette(pal)
            QTest.qWait(15)
            for y in (10, 20, 68, 107, 41, 0):
                meter.area = 0
                view.verticalScrollBar().setValue(y)
                QTest.qWait(10)
                self.assertGreater(meter.area, 0)
                if y == 10 and (vp.devicePixelRatioF() * y).is_integer():
                    self.assertLess(meter.area, vp.width() * vp.height() / 4)
                scrolled = self.pixels(vp)
                vp.repaint()
                self.assertEqual(scrolled, self.pixels(vp), (shade, y))
        self.window.setProperty("mistOpacity", .36)
        self.window.update()
        QTest.qWait(15)
        changed = self.pixels(vp)
        self.assertNotEqual(scrolled, changed)
        vp.repaint()
        self.assertEqual(changed, self.pixels(vp))
        self.app.setStyle("Fusion")
        self.assertFalse(vp.testAttribute(Qt.WA_OpaquePaintEvent))
        self.assertTrue(vp.autoFillBackground())

    def test_tree(self):
        self.check_scroll(ArchiveView())

    def test_list(self):
        self.check_scroll(KDirOperatorIconView())

    def test_ordinary_view_is_unchanged(self):
        vp = self.show_view(QTreeView())
        self.assertTrue(vp.autoFillBackground())
        self.assertFalse(vp.testAttribute(Qt.WA_OpaquePaintEvent))


if __name__ == "__main__":
    unittest.main()
