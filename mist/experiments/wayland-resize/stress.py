# SPDX-License-Identifier: MIT
"""Exercise transitions during a live resize, including disabled updates and new surfaces."""
from pathlib import Path
from PySide6.QtCore import QCoreApplication, Qt, QEvent
from PySide6.QtWidgets import QApplication, QMainWindow, QTreeWidget, QTreeWidgetItem, QWidget
from PySide6.QtTest import QTest


def mappings():
    return Path('/proc/self/maps').read_text().count('memfd:mist-resize')


def make():
    w = QMainWindow()
    tree = QTreeWidget()
    tree.setProperty('mistFileView', True)
    tree.setHeaderLabels(['Name', 'Value'])
    tree.setColumnWidth(0, 180)
    for i in range(90):
        QTreeWidgetItem(tree, [str(i), f'Item {i}'])
    w.setCentralWidget(tree)
    w.resize(640, 440)
    w.show()
    QTest.qWait(140)
    return w


def check(w, case):
    tree = w.centralWidget()
    w.resize(655, 476)
    QTest.qWait(60)
    assert 0 < mappings() <= 4, (case, mappings())
    if case == 'disabled':
        w.setUpdatesEnabled(False)
    elif case == 'minimize':
        w.showMinimized()
    elif case == 'hide':
        w.hide()
    elif case == 'destroy':
        w.hide()
        w.windowHandle().destroy()
    elif case == 'close':
        w.setAttribute(Qt.WA_DeleteOnClose)
        w.close()
    elif case == 'native-child':
        tree.viewport().winId()
    elif case == 'style':
        app.setStyle('Fusion')
    elif case == 'burst':
        for i in range(180):
            w.resize(650 + i % 130, 458 + i % 37)
            tree.verticalScrollBar().setValue(i % 35)
            tree.topLevelItem(2).setText(0, str(i))
            tree.viewport().repaint()
    elif case == 'limit':
        w.resize(1537, 1130)
    QTest.qWait(520)
    print(case, 'idle mappings', mappings(), flush=True)
    assert not mappings(), case
    if case == 'close':
        return
    w.setUpdatesEnabled(True)
    w.showNormal()
    if case == 'style':
        app.setStyle('Mist')
    w.resize(655, 460)
    QTest.qWait(60)
    tree.verticalScrollBar().setValue(4)
    QTest.qWait(45)
    if case not in ('native-child',):
        before = w.backingStore().paintDevice().copy()
        w.repaint()
        tree.viewport().repaint()
        QTest.qWait(50)
        assert before == w.backingStore().paintDevice(), case
    w.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    QTest.qWait(80)
    assert not mappings()


def multiple():
    # At 2x each window requests 12-14 MiB per slot. Trigger the process
    # limit, then change size again while some stores are on the Qt path.
    windows = [make() for _ in range(10)]
    peak = 0
    for step in range(8):
        for w in windows:
            w.resize(1000 + step, 740 - step)
        QTest.qWait(38)
        size = 0
        for line in Path('/proc/self/maps').read_text().splitlines():
            if 'memfd:mist-resize' in line:
                a, b = line.split()[0].split('-')
                size += int(b, 16) - int(a, 16)
        peak = max(peak, size)
        assert size <= 96 * 1024**2
    assert peak > 0
    QTest.qWait(620)
    assert not mappings()
    for w in windows:
        assert w.backingStore().paintDevice().size() == w.size() * w.devicePixelRatioF()
        w.close()
    print('10 windows, peak pool MiB', peak / 1024**2, flush=True)


if __name__ == '__main__':
    QCoreApplication.setApplicationName('mist-style-preview')
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    assert app.property('_mistResizeStore') and app.setStyle('Mist')
    assert app.primaryScreen().devicePixelRatio() in (1, 2)
    for name in ('disabled', 'minimize', 'hide', 'destroy', 'close', 'burst', 'limit', 'style', 'native-child'):
        check(make(), name)
    multiple()
