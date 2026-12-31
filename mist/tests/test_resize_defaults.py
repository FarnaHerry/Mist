# SPDX-License-Identifier: MIT
"""Exercise launcher installation without changing the real desktop."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "resize_defaults.py"


class ResizeDefaultsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        data = home / '.local/share'
        self.env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(data),
                        XDG_CONFIG_HOME=str(home / '.config'), PATH=f'{home}:/usr/bin')
        self.env.pop('DBUS_SESSION_BUS_ADDRESS', None)
        self.qt = home / 'qtpaths6'
        self.qt.write_text('#!/bin/sh\necho 6.12.1\n')
        self.qt.chmod(0o755)
        self.entry = data / 'applications/org.kde.dolphin.desktop'
        self.launch = data / 'mist-resize/launch'
        for name in ('ready', 'platforms/libmistwayland.so', 'styles/libmiststyle.so'):
            path = self.launch.parent / '6.12.1' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def invoke(self, action, success=True):
        proc = subprocess.run([sys.executable, SCRIPT, action], env=self.env,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode == 0, success, proc.stderr)
        return proc.stdout

    def test_lifecycle(self):
        self.invoke('enable')
        inode = self.entry.stat().st_ino
        self.invoke('enable')
        self.assertEqual(self.entry.stat().st_ino, inode)
        self.assertEqual(self.invoke('status').count('已配置'), 3)
        self.assertIn('--auto /usr/bin/dolphin %u', self.entry.read_text())
        self.assertTrue(os.access(self.launch, os.X_OK))
        self.invoke('disable')
        self.assertFalse(self.launch.exists())
        self.assertFalse(self.entry.exists())
        self.invoke('disable')

    def test_custom_entry(self):
        self.invoke('enable')
        self.entry.write_text(self.entry.read_text() + '# custom\n')
        self.invoke('enable', False)
        self.invoke('disable')
        self.assertTrue(self.entry.read_text().endswith('# custom\n'))
        self.assertTrue(self.launch.exists())

    def test_custom_script(self):
        self.invoke('enable')
        self.launch.write_text(self.launch.read_text() + '# custom\n')
        self.invoke('enable', False)
        self.invoke('disable')
        self.assertTrue(self.launch.read_text().endswith('# custom\n'))

    def test_wrong_qt(self):
        self.qt.write_text('#!/bin/sh\necho 6.12.2\n')
        self.invoke('enable', False)
        self.assertFalse(self.launch.exists())
        self.assertFalse(self.entry.exists())


if __name__ == '__main__':
    unittest.main()
