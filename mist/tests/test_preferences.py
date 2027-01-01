"""Test personal overrides and transactional saves without a desktop session."""
from pathlib import Path
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from settings import preferences as prefs
from settings import experiments_status as experiments
import resize_defaults


class Settings(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        self.config = home / 'config'
        self.data = home / 'data'
        self.config.mkdir()
        self.rc = self.config / 'mistrc'
        self.kwin = self.config / 'kwinrc'
        self.kwin.write_text('# leave this alone\n[Effect-blur]\nBlurStrength=11\nNoiseStrength=3\n')
        self.enterContext(patch.dict(os.environ, dict(HOME=str(home), XDG_CONFIG_HOME=str(self.config),
                          XDG_DATA_HOME=str(self.data), PATH=os.environ['PATH']), clear=True))
        self.enterContext(patch.multiple(prefs, CONFIG=self.config, DATA=self.data))
        for folder in ('konsole', 'plasma/desktoptheme'):
            shutil.copytree(ROOT / folder, self.data / folder)
        self.panel = self.data / 'plasma/desktoptheme/mist-glass/widgets/panel-background.svg'
        self.scheme = self.data / 'konsole/MistGlassDark.colorscheme'
        self.profile = self.scheme.with_suffix('.profile')
        self.profile.write_text('[General]\nCommand=/bin/zsh\nDirectory[$e]=$HOME/项目\n')
        self.initial = self.read()

    def read(self):
        return prefs.state(prefs.load(prefs.DEFAULTS), prefs.read(self.rc), prefs.native_blur())

    def request(self, **values):
        return dict(revision=self.initial['revision'], values={**self.initial['values'], **values})

    def test_scope_reset_and_backup(self):
        self.assertFalse(self.rc.exists())
        self.rc.write_text('# mine\n[Other]\nEnabled=true\n[Mist]\nFutureOption=42\n')
        self.initial = self.read()
        self.scheme.write_bytes(self.scheme.read_bytes()+b'Wallpaper=/keep\n')
        originals = {p: p.read_bytes() for p in (self.panel, self.scheme, self.profile, self.rc, self.kwin)}
        state = prefs.apply(self.request(PlasmaDark=48, TerminalDark=60, Motion=0))
        self.assertIn(b'fill-opacity="0.48"', self.panel.read_bytes())
        self.assertIn('Opacity=0.6\n', self.scheme.read_text())
        self.assertIn('Wallpaper=/keep', self.scheme.read_text())
        self.assertEqual(self.profile.read_bytes(), originals[self.profile])
        self.assertEqual(self.kwin.read_bytes(), originals[self.kwin])
        self.assertEqual((Path(state['backup']) / '_config/mistrc').read_bytes(), originals[self.rc])
        self.assertNotIn('TerminalLight', self.rc.read_text())
        self.assertEqual(self.read()['values'], state['values'])
        prefs.apply(dict(values=state['defaults'], revision=state['revision']))
        for file, original in originals.items():
            self.assertEqual(file.read_bytes(), original, file)

    def test_reject_corruption_stale_writes_and_symlinks(self):
        for bad in (101, -1, True, '50', None):
            with self.assertRaises(ValueError):
                prefs.apply(self.request(WindowLight=bad))
        with self.assertRaises(ValueError):
            prefs.apply(self.request(PanelRadius=16))
        self.rc.write_text('[Mist]\nMotion=0\n')
        with self.assertRaises(ValueError):
            prefs.apply(self.request(WindowLight=44))
        self.rc.write_text('[Mist]\nMotion=0\nMotion=200\n')
        with self.assertRaises(ValueError):
            self.read()
        self.rc.unlink()
        self.rc.symlink_to(self.kwin)
        with self.assertRaises(ValueError):
            prefs.apply(self.request(Motion=70))
        self.assertEqual(prefs.native_blur(), 11)

    def test_blur_is_an_explicit_independent_change(self):
        self.assertEqual(self.initial['blur'], 11)
        with self.assertRaises(ValueError):
            prefs.apply(dict(self.request(), blur=7, oldBlur=4))
        state = prefs.apply(dict(self.request(), blur=7, oldBlur=11))
        self.assertIn('# leave this alone\n[Effect-blur]\nBlurStrength=7\nNoiseStrength=3', self.kwin.read_text())
        self.assertFalse(self.rc.exists())
        self.assertFalse(state['reload'])
        self.assertEqual(prefs.native_blur(), 7)

    def test_conflict_and_rollback(self):
        original = self.panel.read_bytes()
        self.scheme.write_text('[General]\nOpacity=0.9\n')
        with self.assertRaises(ValueError):
            prefs.apply(self.request(TerminalDark=60, PlasmaDark=40))
        self.assertEqual(self.panel.read_bytes(), original)
        replace = os.replace
        def fail(src, dst):
            if dst == self.rc:
                raise OSError('simulated storage failure')
            replace(src, dst)
        with patch.object(os, 'replace', fail), self.assertRaises(OSError):
            prefs.apply(self.request(PlasmaDark=40, Motion=70))
        self.assertEqual(self.panel.read_bytes(), original)
        self.assertFalse(self.rc.exists())
        self.panel.write_bytes(b'personal SVG')
        with self.assertRaises(ValueError):
            prefs.apply(self.request(PlasmaDark=40))
        self.assertEqual(self.panel.read_bytes(), b'personal SVG')

    def test_resize_only_removes_owned_entries(self):
        path, personal, _ = resize_defaults.entries(self.data).values()
        path.parent.mkdir()
        path.write_text(resize_defaults.stamp('Exec=example\n'))
        personal.write_text('# personal\n')
        with patch.object(experiments, 'processes', return_value=[]):
            self.assertEqual(experiments.status(self.data)['configured'], ['dolphin'])
            experiments.disable('disable-resize', self.data, prefs.commit)
        self.assertFalse(path.exists())
        self.assertEqual(personal.read_text(), '# personal\n')
        self.assertFalse(self.rc.exists())

    def test_mapped_plugin_and_cache_status(self):
        proc = self.data / 'proc'
        pid = proc / '1234'
        pid.mkdir(parents=True)
        (pid/'comm').write_text('ark\n')
        (pid/'maps').write_text('1-2 r--p 0 00:00 1 /tmp/qt/platforms/libmistwayland.so\n')
        self.assertIn('已加载', experiments.processes(proc)[0])
        (pid/'maps').write_text('1-2 r--p 0 00:00 1 /tmp/qt/styles/libmiststyle.so\n')
        self.assertIn('未加载', experiments.processes(proc)[0])
        effects = {'mistcache'}
        def effect(method, name):
            if method == 'unloadEffect':
                effects.remove(name)
            if method == 'loadEffect':
                effects.add(name)
            return str(name in effects).lower()
        with patch.object(experiments, 'effect', effect), patch.object(experiments, 'processes', return_value=[]):
            experiments.disable('disable-cache', self.data, prefs.commit)
        self.assertEqual(effects, {'blur'})


if __name__ == '__main__':
    unittest.main()
