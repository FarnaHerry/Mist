"""Verify the style reads personal overrides once, with compiled fallbacks."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QMainWindow


class KCalculator(QMainWindow):
    pass


with TemporaryDirectory() as folder:
    os.environ.update(HOME=folder, XDG_CONFIG_HOME=folder, XDG_DATA_HOME=folder,
                      XDG_CACHE_HOME=folder, XDG_RUNTIME_DIR=folder)
    os.environ.pop('DBUS_SESSION_BUS_ADDRESS', None)
    rc = Path(folder) / 'mistrc'
    rc.write_text('[Mist]\nCalculatorDark=60\nCalculatorLight=111\n')
    QApplication.setApplicationName("kcalc")
    app = QApplication([])
    assert app.setStyle("Mist")
    window = KCalculator()
    window.show()

    def alpha(dark):
        palette = window.palette()
        palette.setColor(QPalette.Window, QColor('#202326' if dark else '#eff0f1'))
        window.setPalette(palette)
        app.processEvents()
        return window.grab().toImage().pixelColor(20, 20).alpha()

    assert alpha(True) == 153
    assert alpha(False) == 161
    rc.write_text('[Mist]\nCalculatorDark=15\n')
    assert alpha(True) == 153
    window.setProperty("mistOpacity", 0.4)
    assert alpha(True) == 102
    window.close()
    print('Qt 进程快照、越界回退与控件覆盖通过')
