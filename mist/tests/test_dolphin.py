"""Exercise look-and-feel changes without using the desktop session."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "integration/services/dolphin.py"


class DolphinTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.chooser = self.path / "Kvantum/kvantum.kvconfig"
        self.chooser.parent.mkdir()
        self.chooser.write_text("[General]\ntheme=WhiteSur\n")
        self.defaults = self.path / "kdedefaults/dolphinrc"
        self.defaults.parent.mkdir()
        self.personal = self.path / "dolphinrc"
        self.personal.write_text("[MainWindow]\nMenuBar=Disabled\n")

    def sync(self, package, *args, check=True):
        (self.defaults.parent / "package").write_text(package)
        env = dict(os.environ, HOME=str(self.path), XDG_CONFIG_HOME=str(self.path),
                   XDG_CONFIG_DIRS=str(self.defaults.parent))
        return subprocess.run([sys.executable, SCRIPT, *args], check=check,
                              capture_output=True, env=env)

    def test_native_defaults(self):
        for package, mode in (("local.mist.glass", "Dark"), ("local.mist.light", "Light")):
            theme = ROOT / "plasma/look-and-feel" / package / "contents/defaults"
            self.assertIn("[kdeglobals][KDE]\nwidgetStyle=Mist\n", theme.read_text())
            self.sync(package)
            self.sync(package)
            self.assertEqual(self.chooser.read_text(), "[General]\ntheme=WhiteSur\n")
            self.assertFalse(self.defaults.exists())
            self.assertIn(f"MistGlass{mode}.profile",
                          self.defaults.with_name("konsolerc").read_text())
            self.assertIn("[Colors:Window]", self.defaults.with_name("systemsettingsrc").read_text())
            for rc in self.defaults.parent.glob("*rc"):
                self.assertNotIn("widgetStyle", rc.read_text())
        self.sync("org.kde.breeze.desktop")
        self.assertEqual(list(self.defaults.parent.glob("*rc")), [])
        self.assertEqual(self.personal.read_text(), "[MainWindow]\nMenuBar=Disabled\n")

    def test_without_legacy_config(self):
        self.chooser.unlink()
        self.chooser.parent.rmdir()
        self.sync("local.mist.glass")
        self.sync("local.mist.glass", "--remove")
        self.assertFalse(self.chooser.parent.exists())
        self.assertEqual(list(self.defaults.parent.glob("*rc")), [])

    def test_refresh_after_palette_write(self):
        tool = self.path / "dbus-send"
        log = self.path / "notifications"
        tool.write_text('#!/bin/sh\necho "$*" >> "$XDG_CONFIG_HOME/notifications"\n'
                        'cat "$XDG_CONFIG_HOME/kdedefaults/systemsettingsrc" >> "$XDG_CONFIG_HOME/notifications"\n')
        tool.chmod(0o755)
        self.sync("local.mist.glass")
        with patch.dict(os.environ, PATH=str(self.path) + os.pathsep + os.environ["PATH"],
                        DBUS_SESSION_BUS_ADDRESS="test"):
            self.sync("", "--notify")
            self.assertFalse(log.exists())
            self.sync("local.mist.light", "--notify")
            self.sync("local.mist.light", "--notify")
        text = log.read_text()
        self.assertEqual(text.count("--dest=org.kde.systemsettings "), 1)
        self.assertIn("notifyChange int32:0 int32:0", text.splitlines()[0])
        self.assertIn("BackgroundNormal=227,241,252,208", text)
        self.assertNotIn("BackgroundNormal=12,23,41,242", text)

    def test_preserve_custom_defaults(self):
        rc = self.defaults.with_name("systemsettingsrc")
        rc.write_text("[KDE]\nwidgetStyle=Fusion\n")
        self.sync("local.mist.light")
        self.sync("other")
        self.assertEqual(rc.read_text(), "[KDE]\nwidgetStyle=Fusion\n")


if __name__ == "__main__":
    unittest.main()
