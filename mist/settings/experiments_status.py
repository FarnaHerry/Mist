# SPDX-License-Identifier: MIT
"""Report observed runtime state separately from managed launchers."""
import os
from pathlib import Path
import subprocess
import tempfile

import resize_defaults as resize


def query(*args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=3).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def effect(method, *args):
    if os.getenv('DBUS_SESSION_BUS_ADDRESS'):
        return query('qdbus-qt6', 'org.kde.KWin', '/Effects', 'org.kde.kwin.Effects.' + method, *args)
    return None


def processes(proc=Path('/proc')):
    """A launcher is not evidence that the replacement platform plugin was loaded."""
    lines = []
    for pid in proc.iterdir():
        if not pid.name.isdecimal():
            continue
        try:
            if pid.stat().st_uid != os.getuid():
                continue
            name = (pid / 'comm').read_text().strip()
            if name not in resize.APPS:
                continue
            maps = (pid / 'maps').read_text()
            plugin = next((line.split(None, 5)[5] for line in maps.splitlines()
                           if '/platforms/libmistwayland.so' in line), None)
            state = f'已加载 {plugin}' if plugin else '未加载'
        except (OSError, UnicodeError):
            continue
        lines.append(f'{name} · {pid.name}  {state}')
    return lines


def status(data):
    apps = [name for name, path in resize.entries(data).items() if resize.managed(path)]
    loaded = effect('isEffectLoaded', 'mistcache')
    info = (query('qdbus-qt6', 'org.kde.KWin', '/KWin', 'supportInformation')
            if os.getenv('DBUS_SESSION_BUS_ADDRESS') else None)
    version = next((s.split(':', 1)[1].strip() for s in (info or '').splitlines()
                    if s.startswith('KWin version:')), '未知')
    return dict(kwin=version, configured=apps, processes=processes(), qt=resize.VERSION,
                cache={'true': '已加载', 'false': '未加载'}.get(loaded, '无法查询'),
                canStop=loaded == 'true')


def disable(action, data, commit):
    if action == 'disable-resize':
        with tempfile.TemporaryDirectory() as temp:
            paths = resize.prepare(data, Path(temp), False)
            plan = {path: (path.read_bytes(), None) for path in paths}
            if not all(resize.managed(path) for path in plan):
                raise ValueError('启动项已变化，请刷新状态。')
            commit(plan)
        if paths and os.getenv('DBUS_SESSION_BUS_ADDRESS'):
            query('kbuildsycoca6')
    elif action == 'disable-cache':
        # Only switch the running session. Never change autostart files or [Plugins].
        if effect('isEffectLoaded', 'mistcache') == 'true':
            effect('unloadEffect', 'mistcache')
            if effect('isEffectLoaded', 'mistcache') != 'false':
                raise ValueError('未能卸载实验特效，请检查 KWin。')
            if effect('isEffectLoaded', 'blur') != 'true':
                effect('loadEffect', 'blur')
            if effect('isEffectLoaded', 'blur') != 'true':
                raise ValueError('实验已停止，未能确认内置模糊，请在系统设置中检查。')
    else:
        raise ValueError('未知操作。')
    return status(data)
