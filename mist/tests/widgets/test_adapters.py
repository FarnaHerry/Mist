# SPDX-License-Identifier: MIT
"""Exercise adapter boundaries and style teardown without KDE applications."""
import os
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QEvent, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QImage, QPainter, QPalette
from PySide6.QtWidgets import (QApplication, QDialog, QFrame, QLineEdit, QMainWindow,
                               QPushButton, QStyle, QStyleFactory, QStyleOptionButton,
                               QTreeView, QWidget)


TerminalDisplay = type("Konsole::TerminalDisplay", (QWidget,), {})
FindBar = type("Konsole::IncrementalSearchBar", (QWidget,), {})


class ArchiveView(QTreeView):
    pass


class KPageDialog(QDialog):
    pass


class KCalcButton(QPushButton):
    pass


class Adapters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def start(self, name, disabled=False):
        self.app.setApplicationName(name)
        with patch.dict(os.environ, MIST_DISABLE_APP_ADAPTERS=str(int(disabled))):
            self.assertTrue(self.app.setStyle("Mist"))
        self.addCleanup(self.app.setStyle, "Fusion")

    def test_disabled_keeps_native_backgrounds(self):
        for name, kind in (("ark", QMainWindow), ("konsole", KPageDialog),
                           ("systemsettings", QMainWindow), ("unlisted", QDialog)):
            with self.subTest(name=name):
                self.start(name, disabled=True)
                window = kind()
                window.setWindowTitle("Settings")
                tree = ArchiveView(window)
                window.show()
                self.assertIsNone(window.property("_mistGlass"))
                self.assertFalse(window.testAttribute(Qt.WA_TranslucentBackground))
                self.assertTrue(tree.viewport().autoFillBackground())
                self.assertEqual(window.grab().toImage().pixelColor(2, 2).alpha(), 255)
                window.close()

    def test_wrong_application_and_ordinary_tree(self):
        self.start("dolphin")
        window = QMainWindow()
        self.addCleanup(window.close)
        views = [ArchiveView(window), QTreeView(window)]
        window.show()
        self.assertEqual(window.property("_mistGlass"), 1)
        for view in views:
            self.assertTrue(view.viewport().autoFillBackground())
            self.assertTrue(view.header().viewport().autoFillBackground())
        dialog = KPageDialog()
        self.addCleanup(dialog.close)
        header = QWidget(dialog)
        header.setObjectName("KPageView::Search")
        dialog.show()
        self.assertIsNone(header.property("_mistPageHeader"))

    def test_only_calculator_buttons_get_custom_bevel(self):
        def bevel(button):
            option = QStyleOptionButton()
            option.initFrom(button)
            image = QImage(button.size(), QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            with QPainter(image) as painter:
                button.style().drawControl(QStyle.CE_PushButtonBevel, option, painter, button)
            return image

        for name in ("kcalc", "ark"):
            self.start(name)
            window = QMainWindow()
            special, regular = KCalcButton(window), QPushButton(window)
            for button in (special, regular):
                button.resize(90, 40)
                button.setFocusPolicy(Qt.NoFocus)
            window.show()
            self.assertEqual(bevel(special) == bevel(regular), name != "kcalc")
            window.close()

    def test_terminal_find_bar(self):
        self.start("konsole")
        window = QMainWindow()
        self.addCleanup(window.close)
        window.setAttribute(Qt.WA_TranslucentBackground)
        window.resize(400, 180)
        terminal = TerminalDisplay()
        terminal.setAutoFillBackground(True)
        palette = terminal.palette()
        palette.setColor(QPalette.Window, QColor("red"))
        terminal.setPalette(palette)
        bar = FindBar(terminal)
        bar.setAutoFillBackground(True)
        bar.setGeometry(20, 10, 320, 44)
        edit = QLineEdit(bar)
        edit.setGeometry(10, 5, 190, 34)
        # Konsole polishes this subtree before attaching it to the main window.
        bar.ensurePolished()
        window.setCentralWidget(terminal)
        window.show()
        for dark, opacity in ((True, 145), (False, 176)):
            palette = window.palette()
            palette.setColor(QPalette.Window, QColor("black" if dark else "white"))
            window.setPalette(palette)
            self.app.processEvents()
            self.assertFalse(bar.autoFillBackground())
            image = window.grab().toImage()
            def pixel(x, y):
                return image.pixelColor(round(x * image.devicePixelRatio()), round(y * image.devicePixelRatio()))
            self.assertEqual(pixel(20, 10), QColor("red"))
            self.assertEqual(pixel(305, 30).alpha(), opacity)
            self.assertEqual(pixel(100, 30).lightness() < 128, dark)
        feedback = QColor("#faeced")
        palette.setColor(QPalette.Base, feedback)
        palette.setColor(QPalette.Window, feedback)
        edit.setPalette(palette)
        image = window.grab().toImage()
        self.assertEqual(pixel(100, 30), feedback)
        bar.setParent(window)
        self.assertTrue(bar.autoFillBackground())
        bar.setParent(terminal)
        bar.show()
        self.assertFalse(bar.autoFillBackground())
        self.app.setStyle("Fusion")
        self.assertTrue(bar.autoFillBackground())

    def test_terminal_find_bar_fallbacks(self):
        for name, disabled, translucent, parent, fill in (
                ("other", False, True, TerminalDisplay, True),
                ("konsole", True, True, TerminalDisplay, True),
                ("konsole", False, False, TerminalDisplay, True),
                ("konsole", False, True, QWidget, True),
                ("konsole", False, True, TerminalDisplay, False)):
            with self.subTest(name=name, disabled=disabled, translucent=translucent, parent=parent, fill=fill):
                self.start(name, disabled)
                window = QMainWindow()
                self.addCleanup(window.close)
                window.setAttribute(Qt.WA_TranslucentBackground, translucent)
                window.setCentralWidget(parent())
                bar = FindBar(window.centralWidget())
                bar.setAutoFillBackground(fill)
                window.show()
                self.assertEqual(bar.autoFillBackground(), fill)
                self.assertIsNone(bar.property("_mistFindBar"))
                window.close()

    def test_hidden_search_panel_rechecks_shape(self):
        self.start("konsole")
        window = QMainWindow()
        self.addCleanup(window.close)
        window.setAttribute(Qt.WA_TranslucentBackground)
        panel = QFrame(window)
        panel.setFrameShape(QFrame.StyledPanel)
        edit = QLineEdit(panel)
        edit.setFrame(False)
        tree = QTreeView(panel)
        tree.setHeaderHidden(True)
        tree.setRootIsDecorated(False)
        window.show()
        self.assertTrue(panel.property("_mistTabSearch"))
        self.assertFalse(tree.viewport().autoFillBackground())
        panel.hide()
        edit.setFrame(True)
        panel.show()
        self.assertIsNone(panel.property("_mistTabSearch"))
        self.assertTrue(tree.viewport().autoFillBackground())

    def test_application_owned_and_existing_surfaces(self):
        self.app.setStyle("Fusion")
        opaque = QMainWindow()
        custom = QMainWindow()
        custom.setAttribute(Qt.WA_TranslucentBackground)
        for window in (opaque, custom):
            window.show()
            self.addCleanup(window.close)
        self.start("ark")
        for window in (opaque, custom):
            self.assertIsNone(window.property("_mistGlass"))
            self.assertIsNone(window.property("_mistAlphaSurface"))
        self.assertFalse(opaque.testAttribute(Qt.WA_TranslucentBackground))
        self.assertTrue(custom.testAttribute(Qt.WA_TranslucentBackground))

    def test_terminal_and_search_lookalikes(self):
        for name, translucent, framed in (("konsole", False, False), ("konsole", True, True),
                                          ("other", True, False)):
            with self.subTest(name=name, translucent=translucent, framed=framed):
                self.start(name)
                window = QMainWindow()
                window.setAttribute(Qt.WA_TranslucentBackground, translucent)
                panel = QFrame(window)
                panel.setFrameShape(QFrame.StyledPanel)
                edit = QLineEdit(panel)
                edit.setFrame(framed)
                tree = QTreeView(panel)
                tree.setHeaderHidden(True)
                tree.setRootIsDecorated(False)
                window.show()
                self.assertIsNone(window.property("_mistGlass"))
                self.assertIsNone(panel.property("_mistTabSearch"))
                self.assertTrue(tree.viewport().autoFillBackground())
                window.close()

    def test_unpolish_stops_hover_and_removes_filter(self):
        self.app.setStyle("Fusion")
        window = QWidget()
        button = QPushButton(window)
        window.show()
        self.addCleanup(window.close)
        style = QStyleFactory.create("Mist")
        for original in (False, True):
            button.setAttribute(Qt.WA_Hover, original)
            style.polish(button)
            self.assertTrue(button.testAttribute(Qt.WA_Hover))
            self.app.sendEvent(button, QEvent(QEvent.Leave))
            if style.styleHint(QStyle.SH_Widget_Animate, None, button):
                self.assertTrue(style.findChildren(QVariantAnimation))
            style.unpolish(button)
            self.assertEqual(button.testAttribute(Qt.WA_Hover), original)
            self.assertIsNone(button.property("_mistPreviousHover"))
            self.app.sendPostedEvents(None, QEvent.DeferredDelete)
            self.app.sendEvent(button, QEvent(QEvent.Leave))
            self.assertFalse(style.findChildren(QVariantAnimation))

    def test_unpolish_before_native_surface(self):
        self.app.setStyle("Fusion")
        self.app.setApplicationName("ark")
        style = QStyleFactory.create("Mist")
        window = QMainWindow()
        style.polish(window)
        self.assertEqual(window.property("_mistGlass"), 1)
        style.unpolish(window)
        self.assertFalse(window.testAttribute(Qt.WA_TranslucentBackground))
        self.assertFalse(window.testAttribute(Qt.WA_NoSystemBackground))
        for prop in ("_mistGlass", "_mistAlphaSurface", "_mistNoBackground"):
            self.assertIsNone(window.property(prop))


if __name__ == "__main__":
    unittest.main()
