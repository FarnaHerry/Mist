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
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel


def pair(t):
    QTest.qWait(300)
    shot(t + "-reuse")
    cache(False)
    shot(t + "-fresh")
    cache(True)


def wall(name):
    subprocess.check_call(
        [
            "qdbus-qt6",
            "org.kde.plasmashell",
            "/PlasmaShell",
            "org.kde.PlasmaShell.evaluateScript",
            'for (const d of desktops()) {d.wallpaperPlugin="'
            + name
            + '";print(d.wallpaperPlugin);}',
        ]
    )


# Use a temporary Plasma wallpaper that animates once and holds its last frame.
package = Path(os.environ["XDG_DATA_HOME"]) / "plasma/wallpapers/local.mist.test"
ui = package / "contents/ui"
ui.mkdir(parents=True, exist_ok=True)
(package / "metadata.json").write_text(
    '{"KPackageStructure":"Plasma/Wallpaper","KPlugin":{"Id":"local.mist.test","Name":"Test","License":"GPL-2.0-or-later"}}'
)
(ui / "main.qml").write_text("""import QtQuick
import org.kde.plasma.plasmoid
WallpaperItem {
    Rectangle {
        anchors.fill: parent
        ColorAnimation on color { from: "#0030af"; to: "#ff7000"; duration: 2700 }
    }
}
""")
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=640x360:rate=30",
        "-frames:v",
        "90",
        "-c:v",
        "ffv1",
        "video.mkv",
    ],
    check=True,
)
new(1)
place()
cache(True)
run("front", 45)
shot("before")
wall("local.mist.test")
run("front", 210)
pair("wall")
wall("org.kde.image")
QTest.qWait(900)
w = QLabel()
w.setWindowFlag(Qt.FramelessWindowHint)
w.setScaledContents(True)
w.resize(1380, 875)
w.show()
QTest.qWait(350)
wins[0][0].raise_()
Path("top.js").write_text(
    'for(const w of workspace.windowList()){if(w.caption.startsWith("StackTest1")) workspace.activeWindow=w;}'
)
k = db(
    "/Scripting",
    "org.kde.kwin.Scripting.loadScript",
    str(Path("top.js").absolute()),
    "top",
)
db("/Scripting/Script" + k, "org.kde.kwin.Script.run")
QTest.qWait(400)
proc = subprocess.Popen(
    [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        "video.mkv",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ],
    stdout=subprocess.PIPE,
)
for j in range(90):
    buf = proc.stdout.read(640 * 360 * 3)
    assert len(buf) == 640 * 360 * 3
    w.setPixmap(QPixmap.fromImage(QImage(buf, 640, 360, QImage.Format_RGB888)))
    stepper("front", j)
    QTest.qWait(33)
    if j == 30:
        pair("movie1")
assert proc.wait() == 0
pair("movie2")
