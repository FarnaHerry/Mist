# SPDX-License-Identifier: GPL-2.0-or-later
import os
import subprocess
import sys
from pathlib import Path
from time import perf_counter as wall
from time import process_time as cpu

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QMainWindow,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

import counts

task = sys.argv[1]
rate = 120 if task in ("fast", "stress") else 60


def usage():
    return counts.snapshot(), cpu()


def stats(case, a, b, frames, meta):
    counts.save(
        case,
        a[0],
        b[0],
        100 * (b[1] - a[1]) / (b[0][0] - a[0][0]),
        memory()["pss"],
        frames,
        meta,
    )


def memory():
    d = Path("/proc/self/smaps_rollup").read_text().splitlines()
    return {
        k: round(sum(int(s.split()[1]) for s in d if s.split(":")[0] in keys) / 1024, 2)
        for k, keys in [("pss", ["Pss"]), ("uss", ["Private_Dirty", "Private_Clean"])]
    }


QCoreApplication.setApplicationName("mist-style-preview")
app = QApplication([])
if app.setStyle("Mist") is None:
    raise RuntimeError("Mist Qt style is unavailable")
mist = True


class View(QTreeWidget):
    paints = 0

    def paintEvent(self, ev):
        self.paints += 1
        super().paintEvent(ev)


wins = []


def new(num):
    win = QMainWindow()

    win.resize(1000, 680)
    bar = win.addToolBar("Main")
    for i in ["Back", "Forward", "View", "Open", "Details", "Sort", "Settings"]:
        bar.addAction(i)
    search = QLineEdit()
    search.setPlaceholderText("Search")
    bar.addWidget(search)
    tree = View()
    tree.setProperty("mistFileView", True)
    tree.setHeaderLabels(["Name", "Size", "Date", "Type"])
    tree.setUniformRowHeights(True)
    tree.setRootIsDecorated(False)
    tree.setSortingEnabled(False)
    tree.setAlternatingRowColors(True)
    tree.setColumnWidth(0, 360)
    tree.setColumnWidth(1, 170)
    tree.setColumnWidth(2, 230)
    tree.setVerticalScrollMode(QTreeWidget.ScrollPerPixel)
    icon = app.style().standardIcon(app.style().StandardPixmap.SP_DirIcon)
    for j in range(450):
        item = QTreeWidgetItem(
            tree, [f"Project-{j:04d}", f"{j + 1} MB", "2026-12-30  13:32", "Folder"]
        )
        item.setSizeHint(0, QSize(215, 32))
        item.setIcon(0, icon)
    tree.setCurrentItem(tree.topLevelItem(6))
    win.setCentralWidget(tree)
    win.setWindowTitle("StackTest" + str(num))
    win.show()
    app.processEvents()
    assert bool(win.property("_mistGlass")) == mist, (
        "Mist",
        win.property("_mistGlass"),
        win.testAttribute(Qt.WA_TranslucentBackground),
    )
    assert tree.viewport().autoFillBackground() != mist
    if task != "multi":
        assert win.devicePixelRatioF() == 2
    wins.append((win, tree))
    QTest.qWait(390)


def shot(title):
    subprocess.run(
        ["spectacle", "-b", "-n", "-f", "-o", str(Path.cwd() / (title + ".png"))],
        check=True,
        timeout=18,
    )


def db(*args):
    return subprocess.check_output(
        ["qdbus-qt6", "org.kde.KWin", *args], text=True
    ).strip()


def place():
    f = str(Path(os.environ["BASE"]) / "place.js")
    k = db(
        "/Scripting", "org.kde.kwin.Scripting.loadScript", f, "stack" + str(len(wins))
    )
    db("/Scripting/Script" + k, "org.kde.kwin.Script.run")
    for w, t in wins:
        t.setFocus()
    QTest.qWait(700)


def stepper(what, k):
    for j, (_, t) in enumerate(wins):
        if (
            what == "all"
            or (what == "front" and j == len(wins) - 1)
            or (what == "back" and j == 0)
        ):
            t.verticalScrollBar().setValue(50 * j + 10 * (k + 25))


def run(what, n, offset=0):
    start = wall()
    loop = QEventLoop()
    timer = QTimer()
    timer.setTimerType(Qt.PreciseTimer)
    timer.setSingleShot(True)
    i = 0

    def step():
        nonlocal i
        if i == n:
            loop.quit()
            return
        stepper(what, i + offset)
        i += 1
        timer.start(max(1, round(1000 * (start + i / rate - wall()))))

    timer.timeout.connect(step)
    timer.start(0)
    loop.exec()


def paints():
    return sum(t.paints for w, t in wins)


def measure(what, r, enabled, frames=96):
    meta = {"windows": len(wins), "rep": r, "cache": enabled, "frames": frames}
    run(what, 20, -20)
    a = usage()
    p = paints()
    run(what, frames)
    stats(what, a, usage(), paints() - p, meta)
    QTest.qWait(130)


def cache(on):
    subprocess.run(
        [
            "kwriteconfig6",
            "--file",
            "kwinrc",
            "--group",
            "MistExperiment",
            "--key",
            "Cache",
            str(int(on)),
        ],
        check=True,
    )
    db("/Effects", "org.kde.kwin.Effects.reconfigureEffect", "mistcache")
    QTest.qWait(270)


if task in ("bench", "smoke", "fast", "stress"):
    frames = {"fast": 180, "stress": 420}.get(task, 96)
    for n in {"smoke": (1,), "stress": (4,)}.get(task, (1, 2, 4)):
        while len(wins) < n:
            new(len(wins) + 1)
        place()
        cache(False)
        run("all", 34)
        QTest.qWait(400)
        scenarios = ["front", "back", "all"] if n == 4 else ["front"]
        for what in ["all"] if task == "stress" else scenarios:
            order = [0] if task == "smoke" else [0, 1, 1, 0, 0, 1]
            for rep, first in enumerate(order, 1):
                for enabled in [first, 1 - first]:
                    cache(enabled)
                    measure(what, rep, enabled, frames)
    cache(False)

if task == "visual":
    # Run each mutation with cache hits first, then force a fresh pass without caching.
    def compare(name, action):
        cache(True)
        run("front", 12)
        action()
        QTest.qWait(470)
        shot(name + "-reuse")
        cache(False)
        QTest.qWait(250)
        shot(name + "-fresh")

    def reposition(x, y):
        path = Path.cwd() / f"test{x}.js"
        path.write_text(
            'for(const w of workspace.windowList()){if(w.caption.startsWith("StackTest2")) '
            f"w.frameGeometry={{x:{x},y:{y},width:w.frameGeometry.width,height:w.frameGeometry.height}};}}"
        )
        k = db(
            "/Scripting",
            "org.kde.kwin.Scripting.loadScript",
            str(path),
            "move" + str(x),
        )
        db("/Scripting/Script" + k, "org.kde.kwin.Script.run")

    new(1)
    place()
    compare("single", lambda: run("front", 33))
    new(2)
    place()
    compare("front", lambda: run("front", 33))
    compare("under", lambda: run("back", 60))

    class Stripes(QWidget):
        shift = 0

        def paintEvent(self, ev):
            p = QPainter(self)
            for x in range(0, 1100, 100):
                color = ("#ff6221", "#0047ea")[(x // 100 + self.shift) % 2]
                p.fillRect(x, 0, 100, self.height(), QColor(color))
            p.end()

    bg = Stripes()
    # Keep the test tree alive for the scroll helper.
    old = wins[0][0].takeCentralWidget()
    wins[0][0].setCentralWidget(bg)
    QTest.qWait(350)

    def change():
        bg.shift ^= 1
        bg.update()

    compare("pattern", change)
    compare("return", change)
    compare("move", lambda: reposition(315, 175))
    compare("resize", lambda: wins[-1][0].resize(870, 570))
    compare("hide", lambda: wins[0][0].hide())
    compare("restore", lambda: wins[0][0].show())
    compare("close", lambda: wins[0][0].close())
