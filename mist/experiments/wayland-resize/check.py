# SPDX-License-Identifier: MIT
"""Compare actual Qt raster backing stores under Wayland. Requires PySide6."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent


def sample(enabled):
    from PySide6.QtCore import QCoreApplication, QProcessEnvironment, QSize, Qt
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMainWindow, QTreeWidget, QTreeWidgetItem

    QCoreApplication.setApplicationName("mist-style-preview")
    app = QApplication([])
    assert app.platformName() == "wayland"
    assert bool(app.property("_mistResizeStore")) == enabled
    assert not QProcessEnvironment.systemEnvironment().contains("MIST_RESIZE_ORIGINAL_PATH")
    if app.setStyle("Mist") is None:
        raise RuntimeError("Mist style is unavailable")
    win = QMainWindow()
    win.resize(840, 575)
    tree = QTreeWidget()
    tree.setProperty("mistFileView", True)
    tree.setUniformRowHeights(True)
    tree.setAlternatingRowColors(True)
    tree.setVerticalScrollMode(tree.ScrollMode.ScrollPerPixel)
    tree.setHeaderLabels(["Folder", "Size", "Kind"])
    tree.setColumnWidth(0, 350)
    tree.setColumnWidth(1, 185)
    for n in range(140):
        item = QTreeWidgetItem(tree, [f"Project {n}", f"{n} MB", "Folder"])
        item.setSizeHint(0, QSize(185, 32))
    tree.setCurrentItem(tree.topLevelItem(3))
    win.setCentralWidget(tree)
    win.show()
    QTest.qWait(320)
    assert win.devicePixelRatioF() in (1, 2)
    assert tree.viewport().testAttribute(Qt.WA_StaticContents) == enabled

    def mappings():
        return Path("/proc/self/maps").read_text().count("memfd:mist-resize")

    samples = {}
    for shade in ("#1a1e26", "#eef3fa"):
        palette = win.palette()
        palette.setColor(QPalette.Window, QColor(shade))
        win.setPalette(palette)
        QTest.qWait(80)
        for i, size in enumerate([(785, 536), (738, 517), (754, 553), (846, 577),
                                  (841, 574), (841, 506), (841, 565), (790, 565),
                                  (840, 575), (840, 575)]):
            win.resize(*size)
            if i == 1:
                tree.topLevelItem(6).setText(0, "Renamed " + shade)
            if i == 2:
                tree.verticalScrollBar().setValue(88)
            if i == 3:
                tree.setCurrentItem(tree.topLevelItem(10))
            if i == 4:
                tree.setColumnWidth(0, 333)
            if i == 5:
                win.setProperty("mistOpacity", .48)
            if i == 6:
                tree.verticalScrollBar().setValue(0)
            if i == 7:
                tree.setCurrentItem(tree.topLevelItem(3))
            QTest.qWait(340 if i == 9 else 55)
            if i == 9:
                assert not mappings(), "idle pool not retired"
            elif enabled:
                assert 0 < mappings() <= 4, "pool missing or over budget"
            # grab() would force a new paint and erase the evidence of stale pixels.
            image = win.backingStore().paintDevice().copy()
            assert image.size() == win.size() * win.devicePixelRatioF()
            if os.environ.get("MIST_CAPTURE_TEST"):
                image.save(f"{enabled}-{shade}-{i}.png")
            samples[f"{shade}-{i}"] = hashlib.sha256(image.constBits()).hexdigest()
    app.setStyle("Fusion")
    assert not tree.viewport().testAttribute(Qt.WA_StaticContents)
    win.close()
    return samples


def compare():
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    root = Path(os.environ.get("MIST_RESIZE_ROOT", data / "mist-resize")) / "6.12.1"
    with TemporaryDirectory() as tmp:
        (Path(tmp) / "styles").symlink_to(root / "styles", target_is_directory=True)
        env = dict(os.environ, QT_QPA_PLATFORM="wayland", QT_PLUGIN_PATH=tmp)
        command = [sys.executable, str(Path(__file__).resolve())]
        base = json.loads(subprocess.check_output([*command, "base"], env=env))
        pool = json.loads(subprocess.check_output([here / "run.sh", *command, "pool"], env=env))
        changed = [key for key in base if base[key] != pool.get(key)]
        if changed:
            raise RuntimeError(f"mismatched window buffers {changed}")
        print(f"{len(base)} matching buffers, idle mappings released")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        compare()
    else:
        print(json.dumps(sample(sys.argv[1] == "pool")))
