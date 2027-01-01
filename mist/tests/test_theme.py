"""Check generated desktop and standalone input method assets."""
from configparser import ConfigParser
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

MIST = Path(__file__).resolve().parents[1]
KONSOLE = MIST / 'konsole'
SOURCE = MIST / 'core/defaults.toml'
GENERATOR = MIST / 'core/generate.py'
HEADER = Path('mist/qt/widgets/generated/mist_theme.h')
FRAME = Path('mist/kwin/decorations/native/generated/mist_decoration.h')
UI = Path('mist/kwin/decorations/local.mist.window/contents/ui')
PLASMA = Path('mist/plasma/desktoptheme')
APPLETS = PLASMA.parent / 'plasmoids'
KWIN = Path('mist/kwin')
FCITX = Path('fcitx5-mist-glass')
GLASS = FCITX / 'themes/mist-glass-dark/glass.svg'
DARK = Path('mist/konsole/MistGlassDark.colorscheme')


class KonsoleBaseline(unittest.TestCase):
    def test_profiles_and_colors(self):
        for mode, opacity, background, foreground in (
                ('Dark', '0.55', '17,28,43', '241,247,255'),
                ('Light', '0.67', '237,247,255', '19,41,64')):
            with self.subTest(mode=mode):
                name = f'MistGlass{mode}'
                profile = ConfigParser()
                profile.read_string((KONSOLE / f'{name}.profile').read_text())
                self.assertEqual(dict(profile['General']), {'name': name, 'parent': 'FALLBACK/'})
                self.assertEqual(profile['Appearance']['ColorScheme'], name)
                scheme = ConfigParser()
                scheme.read_string((KONSOLE / f'{name}.colorscheme').read_text())
                self.assertEqual(scheme['General']['Description'], name)
                self.assertEqual(scheme['General']['Blur'], 'true')
                self.assertEqual(scheme['General']['Opacity'], opacity)
                for variant in ('', 'Intense', 'Faint'):
                    self.assertEqual(scheme['Background' + variant]['Color'], background)
                    self.assertEqual(scheme['Foreground' + variant]['Color'], foreground)
                    for index in range(8):
                        self.assertEqual(scheme[f'Color{index}{variant}']['Color'],
                                         scheme[f'Color{index}']['Color'])


class Generation(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / 'stage'
        self.source = self.root / 'theme.toml'
        self.defaults = SOURCE.read_text()
        self.source.write_text(self.defaults)

    def generate(self, *args, success=True, script=GENERATOR):
        result = subprocess.run([sys.executable, '-B', script, '--source', self.source,
                                 '--out', self.out, *args], cwd=self.root, text=True,
                                capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stderr

    def files(self):
        return {f.relative_to(self.out): f.read_bytes()
                for f in self.out.rglob('*') if f.is_file()}

    def test_defaults_and_compatibility(self):
        self.generate()
        files = self.files()
        expected = {HEADER, FRAME, UI / 'MistDecoration.js', UI / 'mask.svg',
                    KWIN / 'scripts/local.mist.desktops/contents/ui/SelectionMark.qml',
                    KWIN / 'tabbox/local.mist.switcher/contents/ui/SelectionMark.qml'}
        for name in ('indicators', 'hover', 'floating', 'spaces'):
            ui = APPLETS / f'local.mist.{name}/contents/ui'
            expected.add(ui / 'Mist.js')
            if name in ('indicators', 'hover'):
                expected.add(ui / 'DockTasks.qml')
            if name == 'spaces':
                expected.add(ui / 'SelectionMark.qml')
        expected.update(p.relative_to(MIST.parent) for p in KONSOLE.glob('MistGlass*'))
        for mode, name in (('dark', 'mist-glass'), ('light', 'mist-glass-light')):
            expected.add(PLASMA / name / 'widgets/tasks.svg')
            expected.add(FCITX / f'themes/mist-glass-{mode}/glass.svg')
            for variant in ('', 'opaque'):
                base = PLASMA / name / variant
                expected.add(base / 'widgets/panel-background.svg')
                for dialog in ('background', 'mist-notification', 'mist-runner', 'mist-runner-top'):
                    expected.add(base / f'dialogs/{dialog}.svg')
        self.assertEqual(set(files), expected)
        for path, content in files.items():
            self.assertEqual(content, (MIST.parent / path).read_bytes(), path)
        self.assertIn(b'terminalDark{17, 28, 43, 140}', files[HEADER])
        self.assertIn(b'terminalLight{237, 247, 255, 171}', files[HEADER])
        self.assertIn(b'decorationDark{17, 28, 43, 163}', files[FRAME])
        self.assertIn(b'decorationLight{237, 247, 255, 183}', files[FRAME])
        self.assertIn(b'decorationRadius = 11', files[FRAME])
        self.assertIn(b'var radius = 11', files[UI / 'MistDecoration.js'])
        self.assertIn(b'M0 11A11 11', files[UI / 'mask.svg'])
        self.generate()
        self.assertEqual(files, self.files())
        (self.out / DARK).unlink()
        self.generate(script=MIST / 'glass.py')
        self.assertEqual(files, self.files())
        self.generate('--check')

    def test_pre_selection_source(self):
        self.generate()
        self.source.write_text(self.defaults.split('[selection]')[0])
        self.generate('--check')

    def test_dark_opacity_only(self):
        self.generate()
        before = self.files()
        self.source.write_text(self.defaults.replace('0.55', '0.60'))
        self.generate()
        before[DARK] = before[DARK].replace(b'Opacity=0.55', b'Opacity=0.60')
        before[HEADER] = before[HEADER].replace(b'43, 140}', b'43, 153}')
        self.assertEqual(self.files(), before)

    def test_background_and_rounding(self):
        for opacity, alpha in (('0', 0), ('0.50', 128), ('0.125', 32), ('1', 255)):
            with self.subTest(opacity=opacity):
                self.source.write_text(self.defaults.replace('#111c2b', '#aABb00', 1)
                                       .replace('0.55', opacity, 1))
                self.generate()
                self.assertIn(f'terminalDark{{170, 187, 0, {alpha}}}',
                              (self.out / HEADER).read_text())
                scheme = (self.out / DARK).read_text()
                self.assertEqual(scheme.count('Color=170,187,0\n'), 3)
                self.assertIn(f'Opacity={opacity}', scheme)

    def test_check_reports_all_differences_without_writing(self):
        self.generate('--check', success=False)
        self.assertFalse(self.out.exists())
        self.generate()
        (self.out / HEADER).unlink()
        (self.out / DARK).write_bytes(b'stale')
        before = self.files()
        errors = self.generate('--check', success=False)
        self.assertIn(str(HEADER), errors)
        self.assertIn(str(DARK), errors)
        self.assertEqual(self.files(), before)

    def test_output_cannot_follow_a_link_into_user_profiles(self):
        profiles = self.root / 'personal'
        profiles.mkdir()
        profile = profiles / 'MistGlassDark.profile'
        profile.write_text('[General]\nCommand=/bin/zsh\n')
        target = self.out / 'mist/konsole'
        target.parent.mkdir(parents=True)
        target.symlink_to(profiles)
        self.generate(success=False)
        self.assertEqual(profile.read_text(), '[General]\nCommand=/bin/zsh\n')
        self.assertEqual(list(profiles.iterdir()), [profile])

    def test_invalid_source_preserves_outputs(self):
        self.generate()
        before = self.files()
        for old, new, key in [
                ('radius = 11', 'radius = false', 'qt_menu.radius'),
                ('[decoration]\nradius = 11', '[decoration]\nradius = 16', 'decoration.radius'),
                ('panel_radius = 15', 'panel_radius = 16', 'plasma.panel_radius'),
                ('opaque_opacity = 0.95', 'opaque_opacity = nan', 'plasma.opaque_opacity'),
                ('#85dcff', 'navy', 'selection.dark'),
                ('light = "#1255ae"', '', 'selection.light'),
                ('#FAFBFD', '#123', 'fcitx.light.background'),
                ('= 1', '= 2', 'schema_version'),
                ('= 1', '= true', 'schema_version'),
                ('= 1', '= 1.0', 'schema_version'),
                ('[terminal.light]', '[terminal.sun]', 'terminal.light'),
                ('[terminal.dark]', '[terminal.dark]\nextra = 1', 'terminal.dark.extra'),
                ('#111c2b', '111c2b', 'terminal.dark.background'),
                ('#edf7ff', '#fffffg', 'terminal.light.background'),
                ('opacity = 0.55', '', 'terminal.dark.opacity'),
                *(('0.67', value, 'terminal.light.opacity')
                  for value in ('true', '"0.67"', 'nan', '+inf', '-inf', '-0.1', '1.01'))]:
            with self.subTest(old=old, new=new):
                self.source.write_text(self.defaults.replace(old, new, 1))
                errors = self.generate(success=False)
                self.assertIn(str(self.source), errors)
                self.assertIn(key, errors)
                self.assertEqual(self.files(), before)

    def test_affected_outputs(self):
        self.generate()
        before = self.files()
        base = PLASMA / 'mist-glass'
        for role, key, value, paths in (
                ('selection', 'dark', '"#00abcd"', {base / 'widgets/tasks.svg',
                    APPLETS / 'local.mist.floating/contents/ui/Mist.js',
                    APPLETS / 'local.mist.indicators/contents/ui/Mist.js'}),
                ('selection', 'light', '"#0055aa"', {PLASMA / 'mist-glass-light/widgets/tasks.svg',
                    *(APPLETS / f'local.mist.{name}/contents/ui/Mist.js'
                      for name in ('floating', 'indicators', 'spaces'))}),
                ('qt_menu.dark', 'opacity', '0.42', {HEADER}),
                ('window.dark', 'background', '"#ABCDEF"', {HEADER}),
                ('calculator.light', 'opacity', '0.25', {HEADER}),
                ('settings.light', 'opacity', '0.25', {HEADER}),
                ('decoration.light', 'opacity', '0.75', {FRAME, UI / 'MistDecoration.js'}),
                ('decoration', 'radius', '10', {FRAME, UI / 'MistDecoration.js', UI / 'mask.svg'}),
                ('notification.dark', 'opacity', '0.50', {base / 'dialogs/mist-notification.svg'}),
                ('plasma.dark', 'opacity', '0.52', {base / path for path in (
                    'widgets/panel-background.svg', 'dialogs/background.svg',
                    'dialogs/mist-runner.svg', 'dialogs/mist-runner-top.svg')}),
                ('fcitx.dark', 'opacity', '0.54', {GLASS})):
            with self.subTest(role=role, key=key):
                start = self.defaults.index(f'{key} = ', self.defaults.index(f'[{role}]'))
                end = self.defaults.index('\n', start)
                self.source.write_text(self.defaults[:start] + f'{key} = {value}' + self.defaults[end:])
                self.generate()
                after = self.files()
                self.assertEqual({p for p in after if after[p] != before[p]}, paths)

    def test_north_and_dock_use_independent_slices(self):
        for key, north, dock in (('panel_radius = 15', '12', '13'), ('dock_radius = 13', '15', '12')):
            self.source.write_text(self.defaults.replace(key, key.split('=')[0] + '= 12'))
            self.generate('--target', 'frames')
            for path in self.out.rglob('panel-background.svg'):
                root = ElementTree.parse(path)
                for prefix in ('', 'mask-'):
                    self.assertEqual(root.find(f'.//*[@id="{prefix}north-center"]')[0].get('x'), north)
                    self.assertEqual(root.find(f'.//*[@id="{prefix}center"]')[0].get('x'), dock)

    def test_frame_geometry(self):
        self.generate()
        for mode, opacity, notification in (('mist-glass', '0.33', '0.45'),
                                             ('mist-glass-light', '0.59', '0.63')):
            for variant in ('', 'opaque'):
                base = self.out / PLASMA / mode / variant
                for path in [base / 'widgets/panel-background.svg', *(base / 'dialogs').glob('*.svg')]:
                    ids = {e.get('id'): e for e in ElementTree.parse(path).iter() if e.get('id')}
                    panel = path.stem == 'panel-background'
                    expected = notification if path.stem == 'mist-notification' else opacity
                    for prefix in (('', 'north-') if panel else ('',)):
                        for part in ('center', 'top', 'bottom', 'left', 'right', 'topleft',
                                     'topright', 'bottomleft', 'bottomright'):
                            piece = prefix + part
                            self.assertEqual(ids[piece][0].get('fill-opacity'),
                                             '0.95' if variant else expected)
                            self.assertEqual(ids['mask-' + piece][0].get('fill-opacity'), '1')
                        gap = 8 if path.stem == 'mist-runner-top' else 0
                        if gap:
                            for part in ('top', 'topleft', 'topright'):
                                for layer in ('', 'mask-'):
                                    spacer = ids[layer + part][1]
                                    self.assertEqual(spacer.get('y'), '-8')
                                    self.assertEqual(spacer.get('height'), '8')
                                    self.assertEqual(spacer.get('fill'), 'none')
                        self.assertEqual(ids[prefix + 'hint-top-margin'].get('height'),
                                         str((4 if panel else 11) + gap))
                    if panel:
                        self.assertEqual(ids['north-center'][0].get('x'), '15')
                        self.assertEqual(ids['center'][0].get('x'), '13')
                    else:
                        self.assertIn('mist-hint-krunner', ids)

    def test_separate_package_checks(self):
        self.generate('--target', 'desktop')
        self.generate('--target', 'desktop', '--check')
        self.assertFalse((self.out / FCITX).exists())
        self.generate('--target', 'fcitx')
        self.generate('--check')
        (self.out / FRAME).unlink()
        self.generate('--target', 'fcitx', '--check')
        errors = self.generate('--target', 'desktop', '--check', success=False)
        self.assertIn(str(FRAME), errors)

    def test_frames_import_and_cli(self):
        package = self.root / 'mist'
        package.mkdir()
        (package / 'plasma').mkdir()
        shutil.copy(MIST / 'plasma/frames.py', package / 'plasma')
        subprocess.run([sys.executable, '-B', '-c', 'import mist.plasma.frames'], cwd=self.root, check=True)
        self.assertFalse((package / 'plasma/desktoptheme').exists())
        self.generate(script=MIST / 'frames.py')
        self.assertEqual(len(self.files()), 22)
        self.assertTrue(all(p.is_relative_to(PLASMA) for p in self.files()))

    def test_standalone_fcitx(self):
        package = shutil.copytree(MIST.parent / FCITX, self.root / FCITX)
        home = self.root / 'home'
        # Never reload the desktop user's input method.
        env = dict(HOME=str(home), PATH=str(self.root))
        def run(*args):
            subprocess.run([sys.executable, '-B', package / 'theme.py', *args],
                           cwd=package, env=env, check=True, capture_output=True)
        installed = home / '.local/share/fcitx5/themes'
        dark = installed / 'mist-glass-dark/glass.svg'
        light = installed / 'mist-glass-light/glass.svg'
        run('install')
        self.assertEqual(dark.read_bytes(), (MIST.parent / GLASS).read_bytes())
        run('install', '--dark', '25', '--light', '100')
        self.assertIn('fill-opacity="0.75"', dark.read_text())
        self.assertIn('fill-opacity="0.00"', light.read_text())
        run('restore')
        self.assertIn('fill-opacity="0.33"', dark.read_text())
        self.assertIn('fill-opacity="0.59"', light.read_text())
        run('restore')
        self.assertFalse(dark.exists())


if __name__ == '__main__':
    unittest.main()
