"""Render actual Qt Widgets and exercise keyboard and pointer interaction."""
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QApplication, QComboBox, QDial, QGroupBox, QMenu,
                               QPlainTextEdit, QSpinBox, QStyle, QStyleOption, QStyleOptionSpinBox,
                               QStyleOptionToolButton, QToolButton, QTreeWidget, QTreeWidgetItem, QWidget)


class Controls(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.app.setApplicationName("mist-style-preview")
        if not self.app.setStyle("Mist"):
            raise RuntimeError("Set QT_PLUGIN_PATH to the Mist plugin root")
        self.window = QWidget()
        self.window.resize(450, 310)
        self.addCleanup(self.window.close)

    def shade(self, dark):
        pal = self.window.palette()
        paper, ink = (QColor("#122033"), QColor("#eff6ff"))
        if not dark:
            paper, ink = ink, paper
        for role in (QPalette.Window, QPalette.Base, QPalette.HighlightedText):
            pal.setColor(role, paper)
        for role in (QPalette.Text, QPalette.WindowText):
            pal.setColor(role, ink)
        self.window.setPalette(pal)
        self.app.processEvents()

    def test_field_and_unchecked_indicator_opacity(self):
        # Sample the style layer before Qt composites it over the window.
        def opacity(primitive):
            image = QImage(32, 32, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            option = QStyleOption()
            option.initFrom(self.window)
            option.rect = image.rect()
            option.state = QStyle.State_Enabled | QStyle.State_Off
            with QPainter(image) as painter:
                self.window.style().drawPrimitive(primitive, option, painter, self.window)
            return image.pixelColor(16, 16).alpha()

        for dark, field, indicator in ((False, 89, 155), (True, 61, 61)):
            self.shade(dark)
            self.assertEqual(opacity(QStyle.PE_PanelLineEdit), field)
            self.assertEqual(opacity(QStyle.PE_IndicatorCheckBox), indicator)
            self.assertEqual(opacity(QStyle.PE_IndicatorRadioButton), indicator)

    def test_row_contrast_and_continuity(self):
        tree = QTreeWidget(self.window)
        tree.setGeometry(10, 10, 420, 230)
        tree.setHeaderLabels(["Name", "Type", "Size"])
        tree.setColumnWidth(0, 160)
        item = QTreeWidgetItem(tree, ["Mist", "SVG", ""])
        tree.setCurrentItem(item)
        self.window.show()
        for dark in (True, False):
            self.shade(dark)
            image = tree.viewport().grab().toImage()
            scale = image.devicePixelRatio()
            row = tree.visualItemRect(item)
            edge = tree.columnViewportPosition(1)
            # Measure glyphs against the selected row, not just the palette.
            text = image.copy(round(30*scale), round(row.y()*scale),
                              round(90*scale), round(row.height()*scale))
            levels = [text.pixelColor(x, y).lightness() for x in range(text.width())
                      for y in range(text.height())]
            self.assertGreater(max(levels) - min(levels), 120)
            y = row.top() + 3
            colors = [image.pixelColor(QPoint(x, y)*scale)
                      for x in (edge-14, edge-1, edge)]
            self.assertEqual(len(set(c.rgba() for c in colors)), 1)

    def test_split_button(self):
        button = QToolButton(self.window)
        button.setGeometry(10, 10, 150, 38)
        button.setAutoRaise(True)
        button.setText("Sort")
        button.setPopupMode(QToolButton.MenuButtonPopup)
        menu = QMenu(button)
        menu.addAction("Order")
        button.setMenu(menu)
        events = []
        button.clicked.connect(lambda: events.append("click"))
        menu.aboutToShow.connect(lambda: events.append("menu"))
        self.window.show()
        for direction in (Qt.LeftToRight, Qt.RightToLeft):
            button.setLayoutDirection(direction)
            self.app.processEvents()
            opt = QStyleOptionToolButton()
            button.initStyleOption(opt)
            def center(part):
                return button.style().subControlRect(QStyle.CC_ToolButton, opt, part, button).center()
            arrow = center(QStyle.SC_ToolButtonMenu)
            self.assertEqual(arrow.x() < button.width()/2, direction == Qt.RightToLeft)
            QTest.mouseClick(button, Qt.LeftButton, Qt.NoModifier, center(QStyle.SC_ToolButton))
            QTimer.singleShot(20, menu.close)
            QTest.mouseClick(button, Qt.LeftButton, Qt.NoModifier, arrow)
            menu.close()
            self.app.processEvents()
            self.assertEqual(events, ["click", "menu"])
            events.clear()

    def test_combo_surface(self):
        combo = QComboBox(self.window)
        combo.setGeometry(10, 10, 240, 36)
        combo.addItems(["Mist", "Ice", "Lake"])
        self.window.show()
        for dark, opacity in ((True, 145), (False, 176)):
            self.shade(dark)
            combo.setCurrentIndex(0)
            combo.showPopup()
            self.app.processEvents()
            popup = combo.view().window()
            image = popup.grab().toImage()
            self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
            self.assertEqual(image.pixelColor(image.width()//2, image.height()//2).alpha(), opacity)
            QTest.keyClick(combo.view(), Qt.Key_Down)
            QTest.keyClick(combo.view(), Qt.Key_Return)
            self.assertEqual(combo.currentIndex(), 1)

    def test_spin_button_hits_follow_layout(self):
        spin = QSpinBox(self.window)
        spin.setButtonSymbols(QSpinBox.PlusMinus)
        spin.resize(150, 38)
        spin.setValue(20)
        self.window.show()
        for direction in (Qt.LeftToRight, Qt.RightToLeft):
            spin.setLayoutDirection(direction)
            option = QStyleOptionSpinBox()
            spin.initStyleOption(option)
            style = spin.style()
            for part, value in ((QStyle.SC_SpinBoxUp, 21), (QStyle.SC_SpinBoxDown, 20)):
                point = style.subControlRect(QStyle.CC_SpinBox, option, part, spin).center()
                self.assertEqual(point.x() > spin.width() // 2,
                                 (part == QStyle.SC_SpinBoxUp) == (direction == Qt.LeftToRight))
                self.assertEqual(style.hitTestComplexControl(QStyle.CC_SpinBox, option, point, spin), part)
                QTest.mouseClick(spin, Qt.LeftButton, pos=point)
                self.assertEqual(spin.value(), value)

    def test_group_keyboard_and_dial(self):
        group = QGroupBox("Export", self.window)
        group.setCheckable(True)
        group.setGeometry(10, 10, 350, 240)
        edit = QPlainTextEdit(group)
        edit.setGeometry(10, 42, 220, 100)
        dial = QDial(group)
        dial.setGeometry(250, 42, 76, 76)
        dial.setRange(0, 100)
        dial.setValue(25)
        self.window.show()
        self.app.processEvents()
        self.assertTrue(edit.viewport().autoFillBackground())
        self.assertGreater(edit.frameWidth(), 0)
        group.setFocus()
        QTest.keyClick(group, Qt.Key_Space)
        self.assertFalse(edit.isEnabled())
        self.assertFalse(dial.isEnabled())
        QTest.keyClick(group, Qt.Key_Space)
        self.assertTrue(edit.isEnabled())
        first = dial.grab().toImage()
        dial.setInvertedAppearance(True)
        self.assertNotEqual(first, dial.grab().toImage())
        dial.setValue(75)
        dial.setNotchesVisible(True)
        self.assertNotEqual(first, dial.grab().toImage())


if __name__ == "__main__":
    unittest.main()
