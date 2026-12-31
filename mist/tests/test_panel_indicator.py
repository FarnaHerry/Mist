"""验证顶栏选中标记定位、滑动、淡出和原生回退。"""
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest

app = QGuiApplication([])
view = QQuickView()
view.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("PanelIndicatorTest.qml").resolve())))
assert not view.errors(), [error.toString() for error in view.errors()]
view.show()
QTest.qWait(100)
root = view.rootObject()
mark = root.findChild(QQuickItem, "indicator")
native = root.findChild(QQuickItem, "native")
duration = mark.property("duration")


def center():
    return mark.x() + mark.width() / 2


assert not native.isVisible() and not mark.isVisible()
assert (mark.width(), mark.height(), mark.y()) == (14, 2, 26)
root.select(1)
QTest.qWait(145)
assert mark.isVisible() and center() == 351
for index, end in [(2, 205), (3, 265), (1, 351)]:
    start = center()
    root.select(index)
    if duration >= 100:
        QTest.qWait(duration // 2)
        assert min(start, end) < center() < max(start, end)
    QTest.qWait(duration + 50)
    assert center() == end and mark.opacity() == 1

root.select(0)
QTest.qWait(45)
assert center() == 351 and 0 < mark.opacity() < 1
QTest.qWait(100)
assert not mark.isVisible()
root.select(2)
QTest.qWait(145)
assert center() == 205
root.detach()
assert native.isVisible() and not mark.isVisible()
root.changeFrame()
assert root.findChild(QQuickItem, "other").isVisible() and not mark.isVisible()
print("顶栏短圆线、展开箭头、图标切换、淡出与回退均通过")
