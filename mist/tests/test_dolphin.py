"""Exercise look-and-feel changes without using the desktop session."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "share/mist/dolphin.py"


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

    def test_modes_and_cleanup(self):
        for package, style in [('local.mist.glass', 'kvantum-dark'),
                               ('local.mist.light', 'kvantum'),
                               ('local.mist.light', 'kvantum')]:
            self.sync(package)
            self.assertIn(f'widgetStyle={style}\n', self.defaults.read_text())
            self.assertEqual(self.chooser.read_text().count('MistGlass=dolphin'), 1)
            for program in ('ark', 'kdialog', 'kcalc', 'systemsettings', 'konsole',
                            'plasmashell', 'xdg-desktop-portal-kde'):
                rc = self.defaults.with_name(program + 'rc')
                self.assertIn(f'widgetStyle={style}\n', rc.read_text())
            mode = 'Dark' if style.endswith('-dark') else 'Light'
            self.assertIn(f'DefaultProfile=MistGlass{mode}.profile',
                          self.defaults.with_name('konsolerc').read_text())
        self.sync('org.kde.breeze.desktop')
        self.assertFalse(self.defaults.exists())
        self.assertEqual(list(self.defaults.parent.glob('*rc')), [])
        self.assertEqual(self.chooser.read_text(), "[General]\ntheme=WhiteSur\n")
        self.sync('local.mist.glass')
        self.sync('local.mist.glass', '--remove')
        self.assertFalse(self.defaults.exists())
        self.assertEqual(self.personal.read_text(), "[MainWindow]\nMenuBar=Disabled\n")

    def test_preserve_custom_styles(self):
        binding = "[Applications]\nOther=dolphin, kate\n"
        self.chooser.write_text(binding)
        self.assertNotEqual(self.sync('local.mist.light', check=False).returncode, 0)
        self.assertEqual(self.chooser.read_text(), binding)
        self.assertFalse(self.defaults.exists())
        self.defaults.write_text("[KDE]\nwidgetStyle=Fusion\n")
        self.sync('org.kde.breeze.desktop')
        self.assertIn("Fusion", self.defaults.read_text())

    def test_upgrade_dolphin_only(self):
        self.defaults.write_text("# Managed by Mist Glass\n[KDE]\nwidgetStyle=kvantum-dark\n")
        self.chooser.write_text("[Applications]\nMistGlass=dolphin\n\n[General]\ntheme=WhiteSur\n")
        self.sync("local.mist.glass")
        self.assertIn("MistMenus=konsole, plasmashell", self.chooser.read_text())
        self.assertIn("MistGlass=dolphin, systemsettings", self.chooser.read_text())
        self.sync("org.kde.breeze.desktop")
        self.assertEqual(self.chooser.read_text(), "[General]\ntheme=WhiteSur\n")

    def test_late_conflict_keeps_other_defaults_untouched(self):
        self.defaults.with_name('plasmashellrc').write_text('[KDE]\nwidgetStyle=Fusion\n')
        self.assertNotEqual(self.sync('local.mist.light', check=False).returncode, 0)
        self.assertFalse(self.defaults.exists())
        self.assertEqual(self.chooser.read_text(), "[General]\ntheme=WhiteSur\n")


if __name__ == "__main__":
    unittest.main()
