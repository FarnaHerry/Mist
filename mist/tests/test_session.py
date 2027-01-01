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
SESSION = ROOT / "integration/services/session.py"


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
                 self.kwin: "[Effect-blur]\nNoiseStrength=3\n\n[TabBox]\nLayoutName=big_icons\n",
                 self.splash: "[KSplash]\nTheme=org.kde.breeze.desktop\n"}
        for file, data in files.items():
            file.write_text(data)
        for package in ("local.mist.light", "org.kde.breeze.desktop"):
            self.sync(package)
            for file, data in files.items():
                self.assertEqual(file.read_text(), data)

    def test_noise_follows_theme_and_respects_personal_setting(self):
        personal = self.path / 'kwinrc'
        personal.write_text('[Effect-blur]\nBlurStrength=6\n')
        self.kwin.write_text('[TabBox]\nLayoutName=big_icons\n')
        env = dict(os.environ, HOME=str(self.path), XDG_CONFIG_HOME=str(self.path),
                   XDG_CONFIG_DIRS=str(self.defaults))
        def effective():
            return subprocess.check_output(['kreadconfig6', '--file', 'kwinrc',
                                            '--group', 'Effect-blur', '--key', 'NoiseStrength',
                                            '--default', '5'], env=env, text=True).strip()
        self.sync('local.mist.light')
        self.assertEqual(effective(), '0')
        self.assertEqual(personal.read_text(), '[Effect-blur]\nBlurStrength=6\n')
        personal.write_text('[Effect-blur]\nBlurStrength=6\nNoiseStrength=8\n')
        self.sync('local.mist.glass')
        self.assertEqual(effective(), '8')
        self.sync('org.kde.breeze.desktop')
        self.assertEqual(effective(), '8')
        self.assertEqual(self.kwin.read_text(), '[TabBox]\nLayoutName=big_icons\n')

    def test_do_not_claim_existing_zero_or_remove_new_value(self):
        self.kwin.write_text('[Effect-blur]\nNoiseStrength=0\n')
        self.sync('local.mist.glass')
        self.sync('other')
        self.assertEqual(self.kwin.read_text(), '[Effect-blur]\nNoiseStrength=0\n')
        self.kwin.unlink()
        self.sync('local.mist.glass')
        self.kwin.write_text(self.kwin.read_text().replace('NoiseStrength=0', 'NoiseStrength=4'))
        self.sync('other')
        self.assertEqual(self.kwin.read_text(), '[Effect-blur]\nNoiseStrength=4\n')

    def test_packages(self):
        for kind, name in [('tabbox', 'local.mist.switcher'), ('scripts', 'local.mist.desktops')]:
            path = ROOT / 'kwin' / kind / name
            self.assertEqual(json.loads((path / 'metadata.json').read_text())['KPlugin']['Id'], name)
            self.assertTrue((path / 'contents/ui/main.qml').is_file())
        for mode, suffix, images in [('glass', '', 'images_dark'), ('light', '-light', 'images')]:
            theme = 'local.mist.' + mode
            path = ROOT / 'plasma/look-and-feel' / theme / 'contents'
            defaults = (path / 'defaults').read_text()
            self.assertIn('LayoutName=local.mist.switcher', defaults)
            self.assertIn('[ksplashrc][KSplash]\nTheme=' + theme, defaults)
            self.assertIn('[kcminputrc][Mouse]\ncursorTheme=MistIce', defaults)
            splash = path / 'splash/Splash.qml'
            wallpaper = f'wallpapers/MistTide/contents/{images}/1536x1024.png'
            self.assertIn('../../../../../' + wallpaper, splash.read_text())
            self.assertTrue((ROOT / 'plasma' / wallpaper).is_file())
            meter = ROOT / f'plasma/desktoptheme/mist-glass{suffix}/widgets/bar_meter_horizontal.svg'
            ids = {node.get('id') for node in ElementTree.parse(meter).iter()}
            for state in ('active', 'inactive'):
                self.assertEqual(len([i for i in ids if i and i.startswith('bar-' + state + '-')]), 9)


if __name__ == '__main__':
    unittest.main()
