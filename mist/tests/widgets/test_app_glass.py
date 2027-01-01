"""Exercise Mist against KDE-style widget trees without changing a live session."""
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QAbstractTableModel, QPoint, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor, QImage, QPalette, QStandardItemModel
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QApplication, QDialog, QFrame, QLineEdit, QMainWindow, QMenu, QTreeView,
                               QPushButton, QListView, QTextEdit, QWidget, QHBoxLayout, QVBoxLayout,
                               QTabWidget, QToolButton)


class Results(QAbstractTableModel):
    def rowCount(self, parent):
        return 0 if parent.isValid() else 2

    def columnCount(self, parent):
        return 2

    def data(self, index, role):
        if role == Qt.DisplayRole:
            return str(index.row())


def result_view():
    tree = QTreeView()
    proxy = QSortFilterProxyModel(tree)
    proxy.setSourceModel(Results(proxy))
    tree.setModel(proxy)
    tree.setRootIsDecorated(False)
    tree.setSortingEnabled(True)
    return tree


class ArchiveView(QTreeView):
    pass


class KDirOperatorDetailView(QTreeView):
    pass


class KDirOperatorIconView(QListView):
    pass


class KCalculator(QMainWindow):
    pass


class SettingsBase(QMainWindow):
    pass


class KPageDialog(QDialog):
    pass


class AppGlass(unittest.TestCase):
    def start(self, name):
        self.app = QApplication.instance() or QApplication([])
        self.app.setApplicationName(name)
        if not self.app.setStyle("Mist"):
            raise RuntimeError("Set QT_PLUGIN_PATH to the Mist plugin root")

    @staticmethod
    def shade(widget, dark):
        pal = widget.palette()
        pal.setColor(QPalette.Window, QColor("#202326" if dark else "#eff0f1"))
        widget.setPalette(pal)

    def test_file_views(self):
        for app, view_type in (("ark", ArchiveView), ("unlisted", result_view),
                               ("kdialog", KDirOperatorDetailView),
                               ("xdg-desktop-portal-kde", KDirOperatorIconView)):
            with self.subTest(app=app):
                self.start(app)
                if view_type is result_view:
                    window = QDialog()
                    window.setWindowTitle("查找")
                    layout = QHBoxLayout(window)
                else:
                    window = QMainWindow()
                    body = QWidget()
                    window.setCentralWidget(body)
                    layout = QHBoxLayout(body)
                view = view_type()
                if app == "ark":
                    view.setFrameShape(view_type.NoFrame)
                layout.addWidget(view)
                other = QTreeView()
                layout.addWidget(other)
                if view.model() is None:
                    view.setModel(QStandardItemModel(2, 1, window))
                model = view.model()
                view.setAlternatingRowColors(True)
                window.resize(720, 360)
                window.show()
                for dark, expected in ((True, 143), (False, 171)):
                    self.shade(window, dark)
                    self.app.processEvents()
                    self.assertTrue(other.viewport().autoFillBackground())
                    self.assertFalse(view.viewport().autoFillBackground())
                    img = window.grab().toImage()
                    point = view.viewport().mapTo(window, view.viewport().rect().center())
                    self.assertEqual(img.pixelColor(point * img.devicePixelRatio()).alpha(), expected)
                    if isinstance(view, QTreeView):
                        header = view.header().viewport()
                        self.assertFalse(header.autoFillBackground())
                        self.assertTrue(other.header().viewport().autoFillBackground())
                        pos = header.mapTo(window, QPoint(24, header.height() // 2))
                        self.assertLess(img.pixelColor(pos * img.devicePixelRatio()).alpha(), 255)
                        stripe = view.visualRect(model.index(1, 0)).center()
                        pos = view.viewport().mapTo(window, stripe)
                        self.assertLess(img.pixelColor(pos * img.devicePixelRatio()).alpha(), 255)
                self.app.setStyle("Fusion")
                self.assertTrue(view.viewport().autoFillBackground())
                if isinstance(view, QTreeView):
                    self.assertTrue(view.header().viewport().autoFillBackground())
                window.close()

    def test_standard_dialog(self):
        self.start("unlisted")
        parent = QMainWindow()
        self.addCleanup(parent.close)
        parent.show()
        self.assertIsNone(parent.property("_mistGlass"))
        for kind in (QDialog, KPageDialog):
            with self.subTest(dialog=kind):
                window = kind(parent)
                layout = QVBoxLayout(window)
                edit = QLineEdit()
                editor = QTextEdit()
                layout.addWidget(edit)
                layout.addWidget(editor)
                window.setWindowTitle("设置")
                window.show()
                self.app.processEvents()
                self.assertEqual(window.property("_mistGlass"), 1)
                self.assertTrue(editor.viewport().autoFillBackground())
                edit.setFocus()
                QTest.keyClicks(edit, "query")
                self.assertEqual(edit.text(), "query")
                QTest.keyClick(edit, Qt.Key_Tab)
                self.assertIs(window.focusWidget(), editor)
                QTest.keyClick(editor, Qt.Key_Escape)
                self.assertFalse(window.isVisible())

        # Early polish also works without a title or any children.
        dialog = QDialog()
        dialog.ensurePolished()
        dialog.show()
        self.assertEqual(dialog.property("_mistGlass"), 1)
        for style, expected in (("Fusion", None), ("Mist", 1)):
            self.app.setStyle(style)
            self.assertEqual(dialog.property("_mistGlass"), expected)
        dialog.close()

    def test_dialog_menu_scope(self):
        self.start("unlisted")
        window = QMainWindow()
        self.addCleanup(window.close)
        dialog = QDialog(window)
        dialog.setWindowTitle("设置")
        window.show()
        dialog.show()
        for owner, alpha in ((window, 237), (dialog, 145)):
            menu = QMenu(owner)
            self.shade(menu, True)
            menu.addAction("菜单")
            menu.show()
            image = menu.grab().toImage()
            self.assertEqual(image.pixelColor(image.width() // 2, image.height() // 2).alpha(), alpha)
            menu.close()

    def test_dialog_fallbacks(self):
        self.start("unlisted")
        for attr in (Qt.WA_TranslucentBackground, Qt.WA_NoSystemBackground, Qt.WA_OpaquePaintEvent):
            with self.subTest(attr=attr):
                window = QDialog()
                QLineEdit(window)
                window.setAttribute(attr)
                window.setWindowTitle("设置")
                window.show()
                self.assertIsNone(window.property("_mistGlass"))
                self.assertIsNone(window.property("_mistAlphaSurface"))
                self.assertTrue(window.testAttribute(attr))
                window.close()

        for setup in (lambda w: w.setWindowFlag(Qt.FramelessWindowHint),
                      lambda w: w.setAutoFillBackground(True),
                      lambda w: w.setStyleSheet("background: red"),
                      lambda w: w.winId()):
            window = QDialog()
            setup(window)
            window.setWindowTitle("设置")
            window.show()
            self.assertIsNone(window.property("_mistGlass"))
            window.close()

        late = QDialog()
        late.setWindowTitle("设置")
        late.setAutoFillBackground(True)
        late.show()
        self.assertIsNone(late.property("_mistGlass"))
        self.assertTrue(late.autoFillBackground())
        self.assertFalse(late.testAttribute(Qt.WA_NoSystemBackground))
        late.close()

    def test_dialog_result_scope(self):
        self.start("unlisted")
        for change in (lambda v: v.setRootIsDecorated(True),
                       lambda v: v.setHeaderHidden(True),
                       lambda v: v.setSortingEnabled(False),
                       lambda v: v.setModel(QStandardItemModel(2, 2, v)),
                       lambda v: v.viewport().setAutoFillBackground(False),
                       lambda v: v.viewport().setAttribute(Qt.WA_OpaquePaintEvent),
                       lambda v: v.viewport().setStyleSheet("background: red")):
            window = QDialog()
            window.setWindowTitle("结果")
            view = result_view()
            change(view)
            QVBoxLayout(window).addWidget(view)
            window.show()
            self.assertEqual(window.property("_mistGlass"), 1)
            self.assertIsNone(view.viewport().property("_mistFileViewport"))
            self.assertTrue(view.header().viewport().autoFillBackground())
            window.close()

    def test_backdrops(self):
        for app, widget, values in (("kcalc", KCalculator, (128, 161)),
                                    ("systemsettings", SettingsBase, (130, 161))):
            self.start(app)
            window = widget()
            window.show()
            for dark, expected in zip((True, False), values):
                self.shade(window, dark)
                self.app.processEvents()
                self.assertEqual(window.grab().toImage().pixelColor(20, 20).alpha(), expected)
            window.close()

    def test_local_opacity_and_accent(self):
        self.start("kcalc")
        window = KCalculator()
        self.addCleanup(window.close)
        window.resize(320, 180)
        button = QPushButton(window)
        button.setGeometry(30, 40, 120, 40)
        button.setProperty("mistPrimary", True)
        accent = QColor("#b126d8")
        palette = window.palette()
        palette.setColor(QPalette.Highlight, accent)
        window.setPalette(palette)
        window.show()
        for dark, default in ((True, 128), (False, 161)):
            self.shade(window, dark)
            for opacity, expected in ((0.0, 0), (0.4, 102), (None, default)):
                window.setProperty("mistOpacity", opacity)
                self.app.processEvents()
                image = window.grab().toImage()
                scale = image.devicePixelRatio()
                self.assertEqual(image.pixelColor(QPoint(10, 10) * scale).alpha(), expected)
                self.assertEqual(image.pixelColor(button.geometry().center() * scale), accent)

    def test_settings_live_style_reload(self):
        self.start("systemsettings")
        window = SettingsBase()
        self.addCleanup(window.close)
        window.show()
        for dark, expected in ((True, 130), (False, 161), (True, 130)):
            self.app.setStyle("Fusion")
            self.assertIsNone(window.property("_mistGlass"))
            self.shade(window, dark)
            self.app.setStyle("Mist")
            self.app.processEvents()
            self.assertEqual(window.property("_mistGlass"), 1)
            self.assertTrue(window.testAttribute(Qt.WA_NoSystemBackground))
            self.assertEqual(window.grab().toImage().pixelColor(20, 20).alpha(), expected)
        self.app.setStyle("Fusion")
        custom = SettingsBase()
        self.addCleanup(custom.close)
        custom.setAttribute(Qt.WA_TranslucentBackground)
        custom.show()
        self.app.setStyle("Mist")
        self.app.processEvents()
        self.assertIsNone(custom.property("_mistGlass"))

    def test_konsole_settings(self):
        self.start("konsole")
        terminal = QMainWindow()
        self.addCleanup(terminal.close)
        terminal.show()
        settings = KPageDialog(terminal)
        self.addCleanup(settings.close)
        layout = QVBoxLayout(settings)
        headers = []
        for name in ("KPageView::TitleWidget", "KPageView::Search"):
            header = QWidget()
            header.setObjectName(name)
            header.setAutoFillBackground(True)
            header.setFixedHeight(40)
            layout.addWidget(header)
            headers.append(header)
        sidebar, profiles = QListView(), QTreeView()
        for view in (sidebar, profiles):
            layout.addWidget(view)
            view.setModel(QStandardItemModel(3, 2, view))
        profiles.setAlternatingRowColors(True)
        settings.resize(640, 600)
        settings.show()
        self.assertIsNone(terminal.property("_mistGlass"))
        self.assertEqual(settings.property("_mistGlass"), 1)
        self.assertTrue(settings.testAttribute(Qt.WA_TranslucentBackground))
        for dark, expected in ((True, 143), (False, 171)):
            self.shade(settings, dark)
            self.app.processEvents()
            image = settings.grab().toImage()
            for part in (*headers, sidebar.viewport(), profiles.viewport()):
                at = part.mapTo(settings, part.rect().center())
                self.assertEqual(image.pixelColor(at * image.devicePixelRatio()).alpha(), expected)
            self.assertFalse(profiles.header().viewport().autoFillBackground())
        self.app.setStyle("Fusion")
        for part in (sidebar.viewport(), profiles.viewport(), profiles.header().viewport()):
            self.assertTrue(part.autoFillBackground())
        for header in headers:
            self.assertIsNone(header.property("_mistPageHeader"))

    def test_konsole_tab_strip(self):
        self.start("konsole")
        window = QMainWindow()
        self.addCleanup(window.close)
        window.setAttribute(Qt.WA_TranslucentBackground)
        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.setTabsClosable(True)
        corner = QWidget()
        QHBoxLayout(corner).addSpacing(28)
        tabs.setCornerWidget(corner)
        window.setCentralWidget(tabs)
        window.resize(550, 320)
        for i in range(15):
            page = QWidget()
            pal = page.palette()
            pal.setColor(QPalette.Window, QColor("#517293"))
            page.setPalette(pal)
            page.setAutoFillBackground(True)
            tabs.addTab(page, f"Terminal {i}")
        window.show()
        bar = tabs.tabBar()
        for position in (QTabWidget.North, QTabWidget.South):
            tabs.setTabPosition(position)
            for dark, expected in ((True, 140), (False, 171)):
                self.shade(window, dark)
                tabs.setCurrentIndex(14 if dark else 0)
                self.app.processEvents()
                img = window.grab().toImage()
                def pixel(widget, point):
                    return img.pixelColor(widget.mapTo(window, point) * img.devicePixelRatio())
                self.assertEqual(pixel(corner, corner.rect().center()).alpha(), expected)
                self.assertEqual(pixel(bar, QPoint(24, 0)).alpha(), expected)
                arrows = [b for b in bar.findChildren(QToolButton) if b.isVisible()]
                self.assertEqual(len(arrows), 2)
                for arrow in arrows:
                    self.assertEqual(pixel(arrow, QPoint(5, 5)).alpha(), expected)
                self.assertEqual(pixel(tabs.currentWidget(), QPoint(8, 8)), QColor("#517293"))
                self.assertIsNone(window.property("_mistGlass"))

    def test_konsole_tab_search(self):
        self.start("konsole")
        window = QMainWindow()
        self.addCleanup(window.close)
        window.setAttribute(Qt.WA_TranslucentBackground)
        window.resize(560, 400)
        terminal = QWidget()
        terminal.setStyleSheet("background: red")
        window.setCentralWidget(terminal)
        panel = QFrame(window)
        panel.setFrameShape(QFrame.StyledPanel)
        panel.setGeometry(280, 48, 210, 250)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        search = QLineEdit()
        search.setFrame(False)
        layout.addWidget(search)
        tree = QTreeView()
        tree.setHeaderHidden(True)
        tree.setRootIsDecorated(False)
        layout.addWidget(tree)
        model = QStandardItemModel(20, 1, tree)
        tree.setModel(model)
        window.show()
        panel.raise_()
        for dark, expected in ((True, 145), (False, 176)):
            self.shade(window, dark)
            self.app.processEvents()
            self.assertFalse(tree.viewport().autoFillBackground())
            for rows in (20, 0, 2):
                model.setRowCount(rows)
                for i in range(rows):
                    model.setData(model.index(i, 0), f"Tab {i}")
                tree.doItemsLayout()
                self.app.processEvents()
                img = window.grab().toImage()
                def pixel(widget, point):
                    return img.pixelColor(widget.mapTo(window, point) * img.devicePixelRatio())
                self.assertEqual(pixel(panel, QPoint(0, 0)), QColor("red"))
                for part in (search, tree.viewport()):
                    self.assertEqual(pixel(part, part.rect().center()).alpha(), expected)
                bar = tree.verticalScrollBar()
                if rows == 20:
                    self.assertTrue(bar.isVisible())
                    self.assertEqual(pixel(bar, QPoint(2, 6)).alpha(), expected)
        self.app.setStyle("Fusion")
        self.assertTrue(tree.viewport().autoFillBackground())

    def test_konsole_toolbars(self):
        self.start("konsole")
        window = QMainWindow()
        window.setAttribute(Qt.WA_TranslucentBackground)
        window.resize(800, 360)
        bars = [window.addToolBar(name) for name in ("mainToolBar", "sessionToolbar")]
        bars[0].addAction("New Tab")
        bars[1].addAction("Copy")
        window.show()
        for dark, expected in ((True, (17, 28, 43, 140)), (False, (237, 247, 255, 171))):
            self.shade(window, dark)
            self.app.processEvents()
            self.assertIsNone(window.property("_mistGlass"))
            image = window.grab().toImage()
            # Match the 8-bit premultiplied backing store used by Konsole.
            reference = QImage(1, 1, QImage.Format_ARGB32_Premultiplied)
            reference.fill(QColor(*expected))
            for bar in bars:
                point = bar.mapTo(window, QPoint(3, 3))
                pixel = image.pixelColor(point * image.devicePixelRatio())
                self.assertEqual(pixel, reference.pixelColor(0, 0))
        window.close()

    def test_menu_only(self):
        for app in ("plasmashell", "konsole"):
            self.start(app)
            window = QMainWindow()
            window.show()
            self.assertIsNone(window.property("_mistGlass"))
            for dark, expected in ((True, 145), (False, 176)):
                menu = QMenu(window)
                self.shade(menu, dark)
                menu.addAction("Open")
                menu.addAction("Copy")
                menu.show()
                self.app.processEvents()
                image = menu.grab().toImage()
                self.assertEqual(image.pixelColor(image.width() // 2, image.height() // 2).alpha(), expected)
                for x in (0, image.width() - 1):
                    for y in (0, image.height() - 1):
                        self.assertEqual(image.pixelColor(x, y).alpha(), 0)
                menu.close()
            window.close()


if __name__ == "__main__":
    unittest.main()
