"""End-to-end install, migrate and remove in a private HOME. Needs build dependencies."""
import hashlib
import json
import mmap
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from integration import konsole


class KonsoleTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.data = self.root / 'data'
        self.stage = self.root / 'stage'
        self.stage.mkdir()
        self.profile = self.data / 'konsole/MistGlassDark.profile'
        self.profile.parent.mkdir(parents=True)

    def prepare(self):
        return konsole.prepare(ROOT, self.data, self.stage, False)

    def test_add_missing_binding_preserving_other_lines(self):
        original = b'[General]\r\nCommand=/bin/zsh\r\nName[fr]=Mon profil\r\n[Appearance]\r\nFont=Mono,11'
        self.profile.write_bytes(original)
        self.profile.chmod(0o600)
        changes, _ = self.prepare()
        merged = changes[self.profile]
        self.assertEqual(merged.read_bytes(), original + b'\r\nColorScheme=MistGlassDark\r\n')
        self.assertEqual(merged.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.profile.read_bytes(), original)
        self.profile.write_bytes(merged.read_bytes())
        self.assertNotIn(self.profile, self.prepare()[0])

    def test_ambiguous_or_linked_profile_is_not_replaced(self):
        text = '[General]\nCommand=/bin/sh\nCommand=/bin/zsh\n'
        self.profile.write_text(text)
        with self.assertRaises(SystemExit):
            self.prepare()
        self.assertEqual(self.profile.read_text(), text)
        target = self.profile.rename(self.root/'other.profile')
        self.profile.symlink_to(target)
        with self.assertRaises(SystemExit):
            self.prepare()
        self.assertTrue(self.profile.is_symlink())
        self.assertEqual(target.read_text(), text)


class InstallTest(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            config = home / '.config'
            defaults = config / 'kdedefaults'
            defaults.mkdir(parents=True)
            data = home / '.local/share'
            runtime = home / 'run'
            runtime.mkdir(mode=0o700)
            env = dict(os.environ, HOME=temp, XDG_CONFIG_HOME=str(config), XDG_DATA_HOME=str(data),
                       XDG_CONFIG_DIRS=f'{defaults}:/etc/xdg', XDG_RUNTIME_DIR=str(runtime),
                       XDG_CACHE_HOME=str(home/'.cache'), XDG_STATE_HOME=str(home/'.local/state'),
                       QT_QPA_PLATFORM='offscreen', GSETTINGS_BACKEND='memory')
            for key in ('DBUS_SESSION_BUS_ADDRESS', 'DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH'):
                env.pop(key, None)

            # Mutate build inputs only in a private tree, even in a dirty checkout.
            project = home / 'source/mist'
            shutil.copytree(ROOT, project, symlinks=True, ignore=shutil.ignore_patterns('__pycache__'))

            def install(*args):
                subprocess.run([sys.executable, project/'install.py', *args], env=env, check=True)

            def reject(*args, **overrides):
                result = subprocess.run([sys.executable, project/'install.py', *args],
                                        env={**env, **overrides}, text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                return result.stderr

            profiles = data / 'konsole'
            profiles.mkdir(parents=True)
            dark = profiles / 'MistGlassDark.profile'
            custom_profile = profiles / 'Personal.profile'
            personal_profile = ('# keep comment\n[General]\nName=My terminal\nParent=Base/\n'
                                'Command=/bin/zsh\nDirectory[$e]=$HOME/项目\n\n[Appearance]\n'
                                'Font=Monospace,12\nColorScheme=Old\n')
            dark.write_text(personal_profile)
            custom_profile.write_text('[General]\nName=Personal\nCommand=/bin/sh\n')
            personal_rc = '[Desktop Entry]\nDefaultProfile=Personal.profile\n'
            (config/'konsolerc').write_text(personal_rc)
            scheme = profiles / 'MistGlassDark.colorscheme'
            scheme.write_text('[General]\nOpacity=0.01\nWallpaper=/my/background.png\n')

            plugin = home / '.local/lib/mist/qt6/plugins/styles/libmiststyle.so'
            decoration = home / '.local/lib/mist/qt6/plugins/org.kde.kdecoration3/local.mist.frame.so'
            frame = data / 'kwin/decorations/local.mist.window'
            corners = frame / 'contents/ui/frame/libmistcorners.so'
            env_file = config / 'plasma-workspace/env/60-mist-qt6.sh'
            path = config / 'systemd/user/graphical-session.target.wants/mist-dolphin.path'
            install()
            install('--check')
            # The splash URL is relative to the installed package, not the checkout.
            for mode, images in (('glass', 'images_dark'), ('light', 'images')):
                splash = data / f'plasma/look-and-feel/local.mist.{mode}/contents/splash/Splash.qml'
                wallpaper = f'wallpapers/MistTide/contents/{images}/1536x1024.png'
                relative = '../../../../../' + wallpaper
                self.assertIn(relative, splash.read_text())
                self.assertEqual((splash.parent / relative).read_bytes(),
                                 (ROOT / 'plasma' / wallpaper).read_bytes())
            applets = data / 'plasma/plasmoids'
            for name in ('indicators', 'hover', 'floating', 'spaces'):
                ui = applets / f'local.mist.{name}/contents/ui'
                self.assertTrue((ui / 'Mist.js').is_file())
                if name in ('indicators', 'hover'):
                    self.assertTrue((ui / 'DockTasks.qml').is_file())
            for package in ('plasma/plasmoids/local.mist.spaces', 'kwin/tabbox/local.mist.switcher',
                            'kwin/scripts/local.mist.desktops'):
                self.assertTrue((data / package / 'contents/ui/SelectionMark.qml').is_file())
            extras = data / 'mist/krunner/qml/org/kde/plasma/extras'
            self.assertIn('NativeSearchField ', (extras / 'qmldir').read_text())
            self.assertEqual((extras / 'MistField.qml').read_bytes(), (ROOT / 'krunner/MistField.qml').read_bytes())
            merged = personal_profile.replace('ColorScheme=Old', 'ColorScheme=MistGlassDark')
            self.assertEqual(dark.read_text(), merged)
            self.assertIn('Wallpaper=/my/background.png', scheme.read_text())
            self.assertIn('Opacity=0.55', scheme.read_text())
            self.assertEqual(next((data/'mist-backups').glob('*/konsole/MistGlassDark.profile')).read_text(),
                             personal_profile)
            dark.write_text(merged.replace('12', '14'))
            install('--check')
            dark.write_text(personal_profile)
            self.assertIn(dark.name, reject('--check'))
            self.assertEqual(dark.read_text(), personal_profile)
            install()
            self.assertEqual(dark.read_text(), merged)
            scheme.write_text(scheme.read_text().replace('Opacity=0.55', 'Opacity=0.12'))
            self.assertIn(scheme.name, reject('--check'))
            install()
            install('--check')
            receipt = json.loads((data / 'mist/native-style.json').read_text())
            sources = (ROOT / 'qt/widgets/miststyle.sources').read_text().splitlines()
            inputs = receipt['inputs']
            self.assertIn('-DCMAKE_BUILD_TYPE=Release', inputs['options'])
            self.assertTrue({'Qt', 'Qt6Qml', 'KF6WindowSystem', 'KF6CoreAddons',
                             'kdecorations3'} <= inputs['abi'].keys())
            self.assertIn('generated/mist_theme.h', sources)
            for folder in ('adapters', 'controls', 'materials', 'surfaces'):
                for source_path in (ROOT / 'qt/widgets' / folder).iterdir():
                    if source_path.suffix in ('.cpp', '.h'):
                        self.assertIn(str(source_path.relative_to(ROOT / 'qt/widgets')), sources)
            native = ['CMakeLists.txt', 'kwin/decorations/native/generated/mist_decoration.h',
                      'kwin/decorations/native/mistframe.cpp', 'settings/settings.cpp', 'settings/settings.files']
            native.extend('qt/widgets/' + name for name in ['miststyle.sources', *sources])
            for source in native:
                self.assertEqual(inputs[source], hashlib.sha256((ROOT / source).read_bytes()).hexdigest(), source)
            self.assertTrue((frame / 'contents/ui/MistDecoration.js').is_file())
            self.assertTrue(path.is_symlink() and path.exists())
            self.assertTrue(corners.is_file() and (frame / "contents/ui/Shape.qml").is_file())
            self.assertTrue(decoration.is_file())
            self.assertTrue(plugin.is_file() and env_file.is_file())
            self.assertFalse((config/'Kvantum').exists())
            self.assertFalse((data/'themes/MistGlass').exists())
            files = (plugin, decoration, corners, dark, scheme, data/'mist/native-style.json')

            def snapshot():
                return [(f.stat().st_ino, f.read_bytes()) for f in files]

            before = snapshot()
            install()
            self.assertEqual(before, snapshot())
            header = project / 'qt/widgets/materials/preferences.h'
            original = header.read_bytes()
            header.write_bytes(original + b'\n#error cache invalidation test\n')
            self.assertIn('与源码不符', reject('--check'))
            self.assertIn('编译或加载失败', reject())
            self.assertEqual(before, snapshot())
            header.write_bytes(original)
            self.assertIn('与源码不符', reject('--check', CXXFLAGS='-DMIST_TEST_OPTION'))
            qtpaths = home/'qtpaths6'
            qtpaths.write_text('#!/bin/sh\nif [ "$1" = --qt-version ]; then echo 6.99.1; '
                               'else exec ' + shutil.which('qtpaths6') + ' "$@"; fi\n')
            qtpaths.chmod(0o755)
            self.assertIn('与源码不符', reject('--check', PATH=str(home)+os.pathsep+env['PATH']))
            install('--check')
            self.assertEqual(before, snapshot())

            # A mapped library must remain readable while a successful build
            # replaces the pathname with a new inode.
            with plugin.open('rb') as old, mmap.mmap(old.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
                # A comment alone can produce identical binaries. Change the
                # compiled radius only in this private copy.
                updated = original.replace(b'MistTheme::menuRadius;', b'MistTheme::menuRadius + 1;')
                self.assertNotEqual(updated, original)
                header.write_bytes(updated)
                install()
                self.assertNotEqual(plugin.stat().st_ino, before[0][0])
                self.assertEqual(mapped[:], before[0][1])
            install('--check')
            self.assertEqual((config/'konsolerc').read_text(), personal_rc)
            self.assertEqual(custom_profile.read_text(), '[General]\nName=Personal\nCommand=/bin/sh\n')

            custom = '[org.kde.kdecoration2]\nlibrary=org.kde.kwin.aurorae\ntheme=other.theme\n'
            (defaults/'kwinrc').write_text(custom)
            install()
            self.assertIn('theme=other.theme', (defaults/'kwinrc').read_text())
            self.assertIn('library=org.kde.kwin.aurorae', (defaults/'kwinrc').read_text())
            (defaults/'kwinrc').write_text('[org.kde.kdecoration2]\nlibrary=org.kde.kwin.aurorae\n'
                                          'theme=local.mist.window\n')
            (defaults/'package').write_text('local.mist.glass')
            (defaults/'kdeglobals').write_text('[KDE]\nwidgetStyle=Breeze\n')
            (config/'kdeglobals').write_text('[KDE]\nLookAndFeelPackage=local.mist.glass\nwidgetStyle=Mist\n')
            (defaults/'dolphinrc').write_text('# Managed by Mist Glass\n[KDE]\nwidgetStyle=kvantum-dark\n')
            chooser = config/'Kvantum/kvantum.kvconfig'
            chooser.parent.mkdir()
            chooser.write_text('[Applications]\nMistGlass=dolphin\nOther=kate\nMistCalc=kcalc,personal\n'
                               '\n[General]\ntheme=WhiteSur\n')
            (defaults/'arkrc').write_text('[KDE]\nwidgetStyle=Fusion\n')
            install()
            install('--check')
            self.assertIn('widgetStyle=Mist', (defaults/'kdeglobals').read_text())
            self.assertIn('library=local.mist.frame', (defaults/'kwinrc').read_text())
            self.assertNotIn('theme=local.mist.window', (defaults/'kwinrc').read_text())
            self.assertIn('NoiseStrength=0', (defaults/'kwinrc').read_text())
            self.assertIn('MistNoiseDefault=true', (defaults/'kwinrc').read_text())
            self.assertFalse((config/'kwinrc').exists())
            self.assertNotIn('widgetStyle', (config/'kdeglobals').read_text())
            self.assertIn('MistGlassDark.profile', (defaults/'konsolerc').read_text())
            self.assertNotIn('MistGlass=', chooser.read_text())
            self.assertFalse((defaults/'dolphinrc').exists())
            self.assertIn('theme=WhiteSur', chooser.read_text())
            self.assertIn('Other=kate', chooser.read_text())
            self.assertIn('MistCalc=kcalc,personal', chooser.read_text())
            # Installed settings must work without the original checkout.
            backend = data / 'mist/settings/preferences.py'
            entry = data / 'applications/mist-settings.desktop'
            self.assertIn('mist-style-preview --settings', entry.read_text())
            def settings(action, payload=None):
                output = subprocess.check_output([sys.executable, '-B', backend, action], cwd=home,
                                                 env=env, text=True, input=json.dumps(payload))
                return json.loads(output)
            state = settings('read')
            state['values'].update(TerminalDark=60, PlasmaLight=70, DockRadius=9)
            result = settings('apply', {'values': state['values'], 'revision': state['revision']})
            self.assertIn('Opacity=0.6', scheme.read_text())
            self.assertEqual(dark.read_text(), merged)
            self.assertTrue(Path(result['backup']).is_dir())
            rc = config / 'mistrc'
            self.assertEqual(rc.read_text(), '[Mist]\nDockRadius=9\nPlasmaLight=70\nTerminalDark=60\n')
            install('--check')
            install()
            self.assertEqual(settings('read')['values'], state['values'])
            self.assertEqual(dark.read_text(), merged)
            personal = chooser.read_bytes()
            dark.write_text(merged.replace('/bin/zsh', '/bin/fish'))
            kept = {file: file.read_bytes() for file in (rc, dark, scheme, custom_profile, config/'konsolerc')}
            install('--remove')
            install('--remove')
            for file in (path, frame, decoration, plugin, env_file, backend, entry, home/'.local/bin/mist-style-preview',
                         data/'mist/native-style.json', data/'kstyle/themes/mist.themerc',
                         data/'applications/mist-style-preview.desktop', defaults/'konsolerc'):
                self.assertFalse(os.path.lexists(file), file)
            for file, expected in kept.items():
                self.assertEqual(file.read_bytes(), expected)
            for file in (dark, scheme):
                copies = (data/'mist-backups').glob('*/konsole/' + file.name)
                self.assertTrue(any(f.read_bytes() == kept[file] for f in copies))
            self.assertFalse((profiles/'MistGlassLight.profile').exists())
            self.assertFalse((profiles/'MistGlassLight.colorscheme').exists())
            self.assertIn('widgetStyle=Breeze', (defaults/'kdeglobals').read_text())
            kwin = defaults/'kwinrc'
            self.assertIn('library=org.kde.breeze', kwin.read_text())
            self.assertNotIn('Noise', kwin.read_text() if kwin.is_file() else '')
            self.assertIn('org.kde.breezedark.desktop', (defaults/'package').read_text())
            self.assertIn('Fusion', (defaults/'arkrc').read_text())
            self.assertEqual(personal, chooser.read_bytes())
            self.assertTrue((data/'icons/Tela/index.theme').exists())


if __name__ == '__main__':
    unittest.main()
