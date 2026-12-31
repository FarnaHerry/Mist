"""用离屏鼠标事件检查悬停、点击、折返和拖动。"""
import os
from pathlib import Path
from xml.etree import ElementTree
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
from PySide6.QtCore import QPoint, QUrl, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

app = QGuiApplication([])
view = QQuickView()
view.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("HoverTest.qml").resolve())))
assert not view.errors(), view.errors()
view.show()
root = view.rootObject()
get = root.property
wait = round(200 * get("speed")) + 80
inside, outside = QPoint(45,45), QPoint(170,75)

def move(point, delay):
    QTest.mouseMove(view,point)
    QTest.qWait(delay)

def rest():
    assert not get("raised")
    assert get("iconY") == 0
    assert get("containerScale") == 1

move(outside,wait)
rest()
move(inside,wait)
assert get("raised") and get("iconY") == -5
assert abs(get("containerScale")-1.09)<0.001
assert get("decorations") == 0
theme = Path(__file__).resolve().parents[1] / "share/plasma/desktoptheme/mist-glass"
frame = ElementTree.parse(theme / "widgets/tasks.svg").find(".//*[@id='launcher-hover-bottom']")
assert frame is not None and frame.get("height") == "8"
assert all(shape.get("fill") == "none" for shape in frame.iter())
root.setProperty("iconScale",0.89)
assert get("containerScale")>1 and get("iconScale")<1
QTest.mouseClick(view,Qt.LeftButton,Qt.NoModifier,inside)
assert get("clicked")==1
QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, inside)
root.setProperty("dragging", True)
QTest.qWait(35)
rest()
move(outside, 35)
QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, outside)
root.setProperty("dragging", False)
QTest.qWait(wait)
assert get("clicked") == 1
rest()
move(inside,65)
move(outside,wait)
rest()
QTest.keyClick(view, Qt.Key_Tab)
QTest.qWait(wait)
assert get("raised") and get("iconY") == -5
QTest.keyClick(view, Qt.Key_Backtab)
QTest.qWait(wait)
rest()
print("键盘焦点、悬停放大、上移、无底色和启动器横线、点击、拖动和快速移开测试通过")
