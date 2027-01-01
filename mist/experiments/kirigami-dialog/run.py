#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Try the global theme dialog in one new System Settings process."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import overlay

HERE = Path(__file__).resolve().parent


def read(*args):
    return subprocess.check_output(args, text=True, timeout=5).strip()


def check_session(cached=False):
    if (os.getenv('XDG_SESSION_TYPE') != 'wayland' or not os.getenv('WAYLAND_DISPLAY')
            or os.getenv('QT_QPA_PLATFORM', 'wayland') != 'wayland'
            or 'MIST_DISABLE_APP_ADAPTERS' in os.environ):
        raise ValueError('需要启用应用适配的 Wayland 会话')
    if read('qtpaths6', '--qt-version') != '6.12.1':
        raise ValueError('仅验证过 Qt 6.12.1')
    if read('kreadconfig6', '--file', 'kdeglobals', '--group', 'KDE', '--key',
            'LookAndFeelPackage') not in ('local.mist.light', 'local.mist.glass'):
        raise ValueError('当前未使用 Mist 全局主题')
    if not cached and read('qdbus-qt6', 'org.kde.KWin', '/Effects',
                           'org.kde.kwin.Effects.isEffectLoaded', 'blur') != 'true':
        raise ValueError('KWin 内置模糊未启用')


def build(out, cached=False):
    qml = Path(read('qtpaths6', '--query', 'QT_INSTALL_QML'))
    plugin = overlay.generate(qml, out, cached=cached)
    qt = Path(os.getenv('QT_HEADERS') or read('qtpaths6', '--query', 'QT_INSTALL_HEADERS'))
    kf = Path(os.getenv('KF_HEADERS') or '/usr/include/KF6')
    moc = os.getenv('QT_MOC') or Path(read('qtpaths6', '--query', 'QT_INSTALL_LIBEXECS')) / 'moc'
    includes = [f'-I{qt}', f'-I{kf}/KWindowSystem']
    includes += [f'-I{qt}/{module}' for module in ('QtCore', 'QtGui', 'QtQml', 'QtQuick', 'QtNetwork', 'QtWidgets')]
    source = HERE / 'bridge.cpp'
    subprocess.run([moc, *includes, source, '-o', out / 'bridge.moc'], check=True)
    libraries = ['Qt6Widgets', 'Qt6Core', 'Qt6Gui', 'Qt6Qml', 'Qt6Quick', 'KF6WindowSystem']
    subprocess.run([os.getenv('CXX', 'g++'), '-std=c++17', '-O2', '-fPIC', '-shared', '-Wl,-z,defs',
                    f'-I{out}', *includes, source, '-o', plugin / 'libmistpopup.so',
                    *(f'-l:lib{lib}.so.6' for lib in libraries)], check=True)


def main(cached=False):
    command = ['systemsettings', 'kcm_lookandfeel']
    with tempfile.TemporaryDirectory(prefix='mist-dialog-') as folder:
        try:
            check_session(cached)
            build(Path(folder), cached=cached)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f'保留原生弹窗。{exc}', file=sys.stderr)
            return subprocess.call(command)
        paths = [folder, os.getenv('QML_IMPORT_PATH')]
        env = dict(os.environ, QML_IMPORT_PATH=os.pathsep.join(filter(None, paths)))
        return subprocess.call(command, env=env)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cached', action='store_true', help='在原弹窗内缓存局部模糊，默认使用 KWin')
    sys.exit(main(cached=parser.parse_args().cached))
