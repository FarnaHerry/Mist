# SPDX-License-Identifier: MIT
"""Read-only tests for the Kirigami preview launcher. No desktop is started."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import overlay
import run


class DialogTest(unittest.TestCase):
    def test_unknown_kirigami_leaves_output_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            module = base / overlay.MODULE
            module.mkdir(parents=True)
            (module / 'Dialog.qml').write_text('changed')
            with self.assertRaises(ValueError):
                overlay.generate(base, base / 'out')
            self.assertFalse((base / 'out').exists())

    def test_passthrough(self):
        source = Path(run.read('qtpaths6', '--query', 'QT_INSTALL_QML'))
        try:
            original = overlay.checked_sources(source)
        except (OSError, ValueError) as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            overlay.generate(source, target)
            module = target / overlay.MODULE
            self.assertEqual(overlay.checked_sources(source), original)
            for name in ('styles', 'controls', 'qmldir'):
                self.assertTrue((module.parent / name).samefile((source / overlay.MODULE).parent / name))
            self.assertFalse(module.is_symlink())
            qml = (module / 'Dialog.qml').read_text()
            self.assertIn('T.Popup.Window : T.Popup.Item', qml)
            self.assertIn('CloseOnEscape | QQC2.Popup.CloseOnReleaseOutside', qml)
            self.assertEqual(list(module.glob('*.qml')), [module / 'Dialog.qml'])
            index = (module / 'qmldir').read_text()
            self.assertIn('Dialog 2.0 Dialog.qml', index)
            self.assertIn('PromptDialog 2.0 qrc:/qt/qml/org/kde/kirigami/dialogs/PromptDialog.qml', index)

    def test_cached_preserves_dialog_and_uses_local_component(self):
        qml = Path(run.read('qtpaths6', '--query', 'QT_INSTALL_QML'))
        try:
            original = overlay.checked_sources(qml)['Dialog.qml']
        except (OSError, ValueError) as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            overlay.generate(qml, out, cached=True)
            module = out / overlay.MODULE
            dialog = (module / 'Dialog.qml').read_text()
            self.assertNotIn('popupType:', dialog)
            self.assertNotIn('MistBlur.prepare', dialog)
            self.assertIn('root.parent instanceof GridView', dialog)
            self.assertIn('MistBlur.canSample', dialog)
            self.assertIn('internal MistBackdrop MistBackdrop.qml', (module / 'qmldir').read_text())
            self.assertEqual((module / 'MistBackdrop.qml').read_bytes(), overlay.BACKDROP.read_bytes())
            # Removing the extra import and background layer must recover the
            # complete upstream controls, transitions and close policy.
            before, after = original.split('        id: rect\n')
            restored = dialog.replace('import Mist.Experiment 1.0\n', '')
            self.assertTrue(restored.startswith(before + '        id: rect\n'))
            self.assertTrue(restored.endswith(after))

    def test_missing_effects_does_not_write_module(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(overlay, 'checked_sources', return_value={}):
            qml = Path(folder)
            with self.assertRaisesRegex(ValueError, 'Qt Quick Effects'):
                overlay.generate(qml, qml / 'out', cached=True)
            self.assertFalse((qml / 'out').exists())

    def test_cached_session_skips_compositor_effect_check(self):
        env = {'XDG_SESSION_TYPE': 'wayland', 'WAYLAND_DISPLAY': 'test'}
        with patch.dict(os.environ, env, clear=True), patch.object(run, 'read', side_effect=['6.12.1', 'local.mist.glass']):
            run.check_session(cached=True)
            os.environ['MIST_DISABLE_APP_ADAPTERS'] = '1'
            with self.assertRaises(ValueError):
                run.check_session(cached=True)

    def test_fallback(self):
        with patch.dict(os.environ, {'XDG_SESSION_TYPE': 'wayland', 'WAYLAND_DISPLAY': 'test'}, clear=True):
            for replies in (['6.12.2'], ['6.12.1', 'breeze'], ['6.12.1', 'local.mist.light', 'false']):
                with self.subTest(replies=replies), patch.object(run, 'read', side_effect=replies):
                    with self.assertRaises(ValueError):
                        run.check_session()

    def test_build_failure_opens_unmodified_settings_once(self):
        with patch.object(run, 'check_session'), patch.object(run, 'build', side_effect=OSError('moc')), \
                patch.object(subprocess, 'call', return_value=0) as launch, patch('sys.stderr'):
            self.assertEqual(run.main(), 0)
            launch.assert_called_once_with(['systemsettings', 'kcm_lookandfeel'])

    def test_launcher_only_sets_child_import_path(self):
        with patch.object(run, 'check_session'), patch.object(run, 'build') as build, \
                patch.object(subprocess, 'call', return_value=0) as launch, \
                patch.dict(os.environ, {'QML_IMPORT_PATH': 'previous'}):
            self.assertEqual(run.main(), 0)
            folder = build.call_args.args[0]
            self.assertFalse(folder.exists())
            self.assertEqual(os.environ['QML_IMPORT_PATH'], 'previous')
            self.assertEqual(launch.call_args.args[0], ['systemsettings', 'kcm_lookandfeel'])
            self.assertEqual(launch.call_args.kwargs['env']['QML_IMPORT_PATH'], f'{folder}:previous')


if __name__ == '__main__':
    unittest.main()
