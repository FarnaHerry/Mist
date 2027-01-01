# SPDX-License-Identifier: MIT
"""Isolated theme changes, including writes that race with Plasma."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from integration.services import dolphin, theme_sync


class SwitchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.defaults = self.home / 'kdedefaults'
        self.defaults.mkdir()
        self.package = self.defaults / 'package'
        self.rc = self.defaults / 'systemsettingsrc'
        self.dark, self.light = 'local.mist.glass', 'local.mist.light'
        self.enterContext(patch.object(dolphin, 'DEFAULTS', self.defaults))
        self.enterContext(patch.dict(os.environ, DBUS_SESSION_BUS_ADDRESS='test'))
        self.which = self.enterContext(patch.object(dolphin.shutil, 'which', side_effect=lambda name: name))
        self.send = self.enterContext(patch.object(theme_sync.subprocess, 'run'))

    def follow(self):
        theme_sync.follow(self.defaults, dolphin.sync, notify=True)

    def test_transient_empty_then_final_choice(self):
        self.package.write_text(self.dark)
        self.follow()
        self.send.reset_mock()
        self.package.write_text('')
        changes = iter([self.light, self.dark, '', self.light])
        def fill(_):
            self.package.write_text(next(changes, self.light))
        with patch.object(theme_sync.time, 'sleep', fill):
            self.follow()
        self.assertEqual(self.rc.read_text(), dolphin.contents('systemsettings', False))
        self.assertEqual(self.send.call_count, 4)
        self.follow()
        self.assertEqual(self.send.call_count, 4)

    def test_switch_before_notify(self):
        self.package.write_text(self.light)
        original = dolphin.write_default
        def change_after_write(path, data):
            original(path, data)
            if path == self.rc:
                self.package.write_text(self.dark)
        def verify(command, **kwargs):
            self.assertEqual(self.rc.read_text(), dolphin.contents('systemsettings', True))
            self.assertIn('MistGlassDark.profile', (self.defaults/'konsolerc').read_text())
        self.send.side_effect = verify
        with patch.object(dolphin, 'write_default', change_after_write):
            self.follow()
        commands = [call.args[0] for call in self.send.call_args_list]
        gtk, *qt = commands
        self.assertEqual(gtk[:10], (
            'busctl', '--user', '--auto-start=no', '--destination=org.kde.GtkConfig',
            'emit', '/kdeglobals', 'org.kde.kconfig.notify', 'ConfigChanged', 'a{saay}', '2'))
        self.assertEqual(gtk[10:13], ('General', '1', '11'))
        self.assertEqual(bytes(map(int, gtk[13:24])), b'ColorScheme')
        self.assertEqual(gtk[24:27], ('Icons', '1', '5'))
        self.assertEqual(bytes(map(int, gtk[27:])), b'Theme')
        self.assertEqual([(c[2], c[-2], c[-1]) for c in qt], [
            ('--dest=org.kde.systemsettings', 'int32:0', 'int32:0'),
            ('--dest=org.kde.plasmashell', 'int32:2', 'int32:0'),
            ('--dest=org.freedesktop.impl.portal.desktop.kde', 'int32:2', 'int32:0')])

    def test_missing_notification_tools(self):
        for tool, package, count in [('dbus-send', self.dark, 3), ('busctl', self.light, 1)]:
            self.which.side_effect = lambda name: name if name == tool else None
            self.send.reset_mock()
            self.package.write_text(package)
            self.follow()
            self.assertEqual([c.args[0][0] for c in self.send.call_args_list], [tool] * count)

    def test_switch_during_notify(self):
        self.package.write_text(self.dark)
        def switch(command, **kwargs):
            if self.send.call_count == 1:
                self.package.write_text('org.kde.breeze.desktop')
            else:
                self.assertFalse(self.rc.exists())
        self.send.side_effect = switch
        self.follow()
        self.assertEqual(self.send.call_count, 5)
        self.assertFalse((self.defaults/'konsolerc').exists())


class AppearanceTest(unittest.TestCase):
    def test_appearance_only_and_session_locale(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            env = dict(HOME=temp, XDG_CONFIG_HOME=temp, PATH=temp + ':/usr/bin',
                       DBUS_SESSION_BUS_ADDRESS='test', LANG='C', LC_ALL='C.UTF-8')
            for program, script in {
                'systemctl': 'echo LANG=de_DE.UTF-8; echo LANGUAGE=de; echo OTHER=ignore',
                'plasma-apply-lookandfeel': 'echo "$*|$LANG|$LANGUAGE|$LC_ALL|$OTHER" >> "$HOME/calls"',
                'qdbus-qt6': 'exit 12',
            }.items():
                tool = root / program
                tool.write_text('#!/bin/sh\n' + script + '\n')
                tool.chmod(0o755)
            modes = {'mist': 'local.mist.glass', 'light': 'local.mist.light',
                     'dark': 'local.mist.glass', 'breeze': 'org.kde.breeze.desktop',
                     'yanmo': 'local.yanmo.night'}
            for mode in modes:
                subprocess.run([sys.executable, '-B', ROOT/'switch.py', mode], check=True, env=env)
            self.assertEqual((root/'calls').read_text().splitlines(),
                             [f'-k -a {name}|de_DE.UTF-8|de||' for name in modes.values()])


if __name__ == '__main__':
    unittest.main()
