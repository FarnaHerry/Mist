# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

# These scripts move windows or change the wallpaper only inside run.sh.
if (
    Path.cwd() != Path(os.environ["BASE"])
    or Path.home() != Path.cwd() / "home"
    or os.environ.get("WAYLAND_DISPLAY") != "bench"
):
    raise RuntimeError("Run inside the virtual test session")
from workload import *


def js(body, name):
    path = Path.cwd() / (name + ".js")
    path.write_text(body)
    k = db("/Scripting", "org.kde.kwin.Scripting.loadScript", str(path), name)
    db("/Scripting/Script" + k, "org.kde.kwin.Script.run")


def jump(pos):
    js(
        'for(const w of workspace.windowList()){if(w.caption.startsWith("StackTest1")) w.frameGeometry={x:%d,y:150,width:w.frameGeometry.width,height:w.frameGeometry.height};}'
        % pos,
        "pos" + str(pos),
    )
    QTest.qWait(700)
    print("dpr", wins[0][0].devicePixelRatioF())


def check(name):
    cache(True)
    run("front", 40)
    QTest.qWait(300)
    shot(name + "-reuse")
    cache(False)
    shot(name + "-fresh")
    cache(True)
    print("done", name)


def out(*args):
    subprocess.run(["kscreen-doctor", *args], check=True)
    QTest.qWait(700)


def overview():
    subprocess.run(
        [
            "qdbus-qt6",
            "org.kde.kglobalaccel",
            "/component/kwin",
            "org.kde.kglobalaccel.Component.invokeShortcut",
            "Overview",
        ],
        check=True,
    )
    QTest.qWait(950)
    return (
        "overview" in db("/Effects", "org.kde.kwin.Effects.activeEffects").splitlines()
    )


out("output.1.position.0,0", "output.2.position.1560,0")
print(
    "screens", [(s.name(), s.geometry(), s.devicePixelRatio()) for s in app.screens()]
)
new(1)
place()
check("left")
jump(1160)
check("split")
jump(1790)
assert wins[0][0].devicePixelRatioF() == 1.5
check("right")
out("output.2.scale.1.25")
assert wins[0][0].devicePixelRatioF() == 1.25
check("scaled")
jump(138)
db(
    "/VirtualDesktopManager",
    "org.kde.KWin.VirtualDesktopManager.createDesktop",
    "1",
    "Test2",
)
initial = db("/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager.current")
js("workspace.currentDesktop=workspace.desktops[1];", "nextdesk")
QTest.qWait(55)
print("slide", db("/Effects", "org.kde.kwin.Effects.activeEffects"))
QTest.qWait(750)
other = db("/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager.current")
assert initial != other
js("workspace.currentDesktop=workspace.desktops[0];", "prevdesk")
QTest.qWait(800)
assert initial == db(
    "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager.current"
)
check("desktop")
assert overview()
assert not overview()
check("overview")
cache(False)
