"""Check the session defaults in an isolated config directory, without DBus."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / "share"
SESSION = SHARE / "mist/session.py"


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.defaults = self.path / "kdedefaults"
        self.defaults.mkdir()
        self.logout = self.defaults / "ksmserver-logout-greeterrc"
        self.kwin = self.defaults / "kwinrc"
        self.splash = self.defaults / "ksplashrc"

    def sync(self, package):
        (self.defaults / "package").write_text(package)
        env = dict(os.environ, HOME=str(self.path), XDG_CONFIG_HOME=str(self.path),
                   XDG_CONFIG_DIRS=str(self.defaults))
        subprocess.run([sys.executable, SESSION], check=True, env=env)

    def test_switch_back(self):
        personal = self.path / "kwinrc"
        personal.write_text("[TabBox]\nLayoutName=compact\n")
        self.kwin.write_text("[TabBox]\nLayoutName=local.mist.switcher\nOther=keep\n")
        self.splash.write_text("[KSplash]\nTheme=local.mist.glass\n")
        self.sync("local.mist.glass")
        self.sync("local.mist.light")
        self.assertIn("Theme=MistSession", self.logout.read_text())
        self.assertIn("local.mist.switcher", self.kwin.read_text())
        self.sync("org.kde.breeze.desktop")
        self.assertFalse(self.logout.exists())
        self.assertIn("Other=keep", self.kwin.read_text())
        self.assertNotIn("LayoutName", self.kwin.read_text())
        self.assertNotIn("local.mist", self.splash.read_text() if self.splash.exists() else "")
        self.assertEqual(personal.read_text(), "[TabBox]\nLayoutName=compact\n")

    def test_foreign_defaults_survive(self):
        files = {self.logout: "[Icons]\nTheme=mine\n",
                 self.kwin: "[TabBox]\nLayoutName=big_icons\n",
                 self.splash: "[KSplash]\nTheme=org.kde.breeze.desktop\n"}
        for file, data in files.items():
            file.write_text(data)
        for package in ("local.mist.light", "org.kde.breeze.desktop"):
            self.sync(package)
            for file, data in files.items():
                self.assertEqual(file.read_text(), data)

    def test_packages(self):
        for kind, name in [('tabbox', 'local.mist.switcher'), ('scripts', 'local.mist.desktops')]:
            path = SHARE / 'kwin' / kind / name
            self.assertEqual(json.loads((path / 'metadata.json').read_text())['KPlugin']['Id'], name)
            self.assertTrue((path / 'contents/ui/main.qml').is_file())
        for mode, suffix, images in [('glass', '', 'images_dark'), ('light', '-light', 'images')]:
            theme = 'local.mist.' + mode
            path = SHARE / 'plasma/look-and-feel' / theme / 'contents'
            defaults = (path / 'defaults').read_text()
            self.assertIn('LayoutName=local.mist.switcher', defaults)
            self.assertIn('[ksplashrc][KSplash]\nTheme=' + theme, defaults)
            self.assertIn('[kcminputrc][Mouse]\ncursorTheme=MistIce', defaults)
            splash = path / 'splash/Splash.qml'
            src = f'../../../../../wallpapers/MistTide/contents/{images}/1536x1024.png'
            self.assertIn(src, splash.read_text())
            self.assertTrue((splash.parent / src).is_file())
            meter = SHARE / f'plasma/desktoptheme/mist-glass{suffix}/widgets/bar_meter_horizontal.svg'
            ids = {node.get('id') for node in ElementTree.parse(meter).iter()}
            for state in ('active', 'inactive'):
                self.assertEqual(len([i for i in ids if i and i.startswith('bar-' + state + '-')]), 9)


if __name__ == '__main__':
    unittest.main()
