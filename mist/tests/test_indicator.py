"""用离屏 Qt Quick 验证单点、双点与前台横线的双向过渡。"""
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

app = QGuiApplication([])
view = QQuickView()
view.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("IndicatorTest.qml").resolve())))
assert not view.errors(), [error.toString() for error in view.errors()]
view.show()
QTest.qWait(100)
root = view.rootObject()
mark = root.childItems()[0]
duration = mark.property("duration")


def check_shape(pieces):
    visible = [item for item in mark.childItems() if item.isVisible()]
    assert len(visible) == pieces
    left = min(item.x() for item in visible)
    right = max(item.x() + item.width() for item in visible)
    assert abs(mark.x() + (left + right) / 2 - root.width() / 2) < 0.01
    assert all(item.width() >= item.height() > 0 for item in visible)
    for item in visible:
        assert abs(item.y() + item.height() / 2 - mark.height() / 2) < 0.01
    if mark.property("progress") == 0:
        assert all(item.width() == item.height() == 4 for item in visible)
        assert mark.width() == (11 if pieces == 2 else 4)
    if mark.property("progress") == 1:
        assert pieces == 1
        assert (visible[0].width(), visible[0].height()) == (
            (20, 4) if root.property("hovered") else (16, 3))


def transition(prefix, target):
    start = mark.property("progress")
    root.setProperty("prefix", prefix)
    if duration >= 100:
        QTest.qWait(duration // 2)
        assert min(start, target) < mark.property("progress") < max(start, target)
        check_shape(2 if mark.property("split") else 1)
    QTest.qWait(duration + 60)
    assert mark.property("progress") == target


for grouped in (False, True):
    root.setProperty("grouped", grouped)
    QTest.qWait(duration + 60)
    pieces = 2 if grouped else 1
    check_shape(pieces)
    resting = mark.width()
    transition("focus", 1)
    check_shape(1)
    assert mark.width() == 16
    root.setProperty("hovered", True)
    QTest.qWait(duration + 60)
    check_shape(1)
    assert mark.width() == 20
    root.setProperty("hovered", False)
    transition("minimized", 0)
    check_shape(pieces)
    assert mark.width() == resting and mark.property("dim") == 1
    assert abs(mark.opacity() - 0.48) < 0.001
    root.setProperty("prefix", "normal")
    if duration >= 100:
        root.setProperty("prefix", "focus")
        QTest.qWait(duration // 2)
        position = mark.property("progress")
        assert 0 < position < 1
        root.setProperty("prefix", "normal")
        assert mark.property("progress") == position
        QTest.qWait(duration + 60)
        assert mark.property("progress") == 0
        check_shape(pieces)
root.setProperty("grouped", False)
QTest.qWait(duration + 60)
check_shape(1)
transition("focus", 1)
root.setProperty("grouped", True)
QTest.qWait(duration + 60)
check_shape(1)
transition("normal", 0)
check_shape(2)
print("任务标记选中、取消选中、悬停、最小化与中途反向测试通过")
