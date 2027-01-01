# SPDX-License-Identifier: MIT
"""Mist preview backend. Stage only changed resources, never a panel or a profile."""
from dataclasses import replace
from datetime import datetime
from decimal import Decimal
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

if Path(__file__).with_name('settings.files').is_file():
    # Source checkout, including direct invocation of this backend.
    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from core.model import DEFAULTS, load
    from plasma.frames import frames
    from settings import experiments_status
else:
    # Installed as a standalone backend by settings.files.
    from frames import frames
    from theme.model import DEFAULTS, load
    import experiments_status

CONFIG = Path(os.getenv('XDG_CONFIG_HOME') or Path.home() / '.config')
DATA = Path(os.getenv('XDG_DATA_HOME') or Path.home() / '.local/share')
ROLES = {'Plasma': 'plasma', 'Notification': 'notification', 'Window': 'window',
         'Menu': 'qt_menu', 'Terminal': 'terminal', 'Settings': 'settings', 'Calculator': 'calculator'}
RADII = {'PanelRadius': 'panel_radius', 'DockRadius': 'dock_radius',
         'DialogRadius': 'dialog_radius', 'RunnerRadius': 'krunner_radius', 'MenuRadius': 'menu_radius'}
DESKTOP = Path('plasma/desktoptheme')


def schema(theme):
    defaults = {key: getattr(theme, field) for key, field in RADII.items()}
    limits = {key: [1, 15 if key == 'PanelRadius' else 32] for key in defaults}
    defaults['Motion'] = 100
    limits['Motion'] = [0, 200]
    colors = dict(AccentDark=theme.selection.dark, AccentLight=theme.selection.light)
    for key, field in ROLES.items():
        for mode in ('Dark', 'Light'):
            material = getattr(getattr(theme, field), mode.lower())
            defaults[key + mode] = int(material.opacity * 100)
            colors[key + mode] = material.background
            limits[key + mode] = [0, 100]
    return defaults, limits, colors


def validate(values, limits):
    if not isinstance(values, dict) or values.keys() != limits.keys():
        raise ValueError('参数列表与当前版本不符，请重新打开设置。')
    for key, (low, high) in limits.items():
        if type(values[key]) is not int or not low <= values[key] <= high:
            raise ValueError(f'{key} 需要 {low} 到 {high} 之间的整数。')


def effective(theme, values):
    changes = {field: values[key] for key, field in RADII.items()}
    for key, field in ROLES.items():
        modes = getattr(theme, field)
        overrides = {}
        for mode in ('Dark', 'Light'):
            material = getattr(modes, mode.lower())
            percent = values[key + mode]
            if percent != int(material.opacity * 100):
                overrides[mode.lower()] = replace(material, opacity=Decimal(percent) / 100)
        changes[field] = replace(modes, **overrides)
    return replace(theme, **changes)


def read(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f'保留非普通文件 {path}')
    return path.read_bytes() if path.exists() else None


def group_lines(raw, group, keys):
    """Locate only our plain KConfig keys. Never normalize unrelated KDE entries."""
    lines = (raw or b'').decode('utf-8').splitlines(keepends=True)
    header, end, found = None, len(lines), {}
    for i, line in enumerate(lines):
        text = line.strip()
        if not text or text.startswith(('#', ';')):
            continue
        if text.startswith('['):
            if not text.endswith(']') or text in ('[$i]', f'[{group}][$i]'):
                raise ValueError(f'无法安全修改 [{group}]。')
            if header is not None and end == len(lines):
                end = i
            if text == f'[{group}]':
                if header is not None:
                    raise ValueError(f'重复的配置组 [{group}]。')
                header = i
        elif header is not None and i < end:
            key, sep, value = text.partition('=')
            key = key.strip()
            if not sep or ('[' in key and key.split('[')[0] in keys):
                raise ValueError(f'请检查 [{group}] 中的 {key}。')
            if key in keys:
                if key in found:
                    raise ValueError(f'重复的设置 {key}。')
                found[key] = (i, value.strip())
    return lines, header, end, found


def patch(raw, group, edits):
    lines, header, end, found = group_lines(raw, group, edits)
    newline = '\r\n' if b'\r\n' in (raw or b'') else '\n'
    added = []
    for key, value in edits.items():
        line = f'{key}={value}{newline}' if value is not None else ''
        if key in found:
            index, old = found[key]
            if old != str(value):
                lines[index] = line
        elif line:
            added.append(line)
    if added:
        if header is None:
            added.insert(0, f'[{group}]{newline}')
        if end and lines[end-1] and not lines[end-1].endswith('\n'):
            added.insert(0, newline)
        lines[end:end] = added
    elif header is not None and not any(line.strip() for line in lines[header+1:end]):
        del lines[header:end]
    return ''.join(lines).encode('utf-8')


def values_from(raw, theme):
    defaults, limits, _ = schema(theme)
    entries = group_lines(raw, 'Mist', defaults)[3]
    for key, (_, value) in entries.items():
        if not value.isascii() or not value.isdecimal():
            raise ValueError(f'mistrc 中的 {key} 无效。')
        defaults[key] = int(value)
    validate(defaults, limits)
    return defaults


def state(theme, raw, blur):
    defaults, limits, colors = schema(theme)
    return dict(defaults=defaults, limits=limits, colors=colors, values=values_from(raw, theme),
                revision=hashlib.sha256(raw or b'').hexdigest(), blur=blur)


def native_blur():
    value = subprocess.check_output(['kreadconfig6', '--file', 'kwinrc', '--group', 'Effect-blur',
                                     '--key', 'BlurStrength', '--default', '6'], text=True).strip()
    if not value.isdecimal() or not 1 <= int(value) <= 15:
        raise ValueError('请先在 KDE 系统设置中检查模糊强度。')
    return int(value)


def material_files(theme):
    return {path: text.encode() for path, text in frames(theme, DESKTOP).items()
            if path.name != 'tasks.svg'}


def install_source(source, stage, config):
    """Personalize a private copy for install and --check, leaving the checkout intact."""
    raw = read(config / 'mistrc')
    if not raw:
        return source
    theme = load(DEFAULTS)
    current = effective(theme, values_from(raw, theme))
    if current == theme:
        return source
    out = stage / 'personal'
    for folder in (DESKTOP, Path('konsole')):
        shutil.copytree(source / folder, out / folder)
    for rel, content in material_files(current).items():
        (out / rel).write_bytes(content)
    for mode in ('Dark', 'Light'):
        scheme = out / f'konsole/MistGlass{mode}.colorscheme'
        opacity = getattr(current.terminal, mode.lower()).opacity
        scheme.write_bytes(patch(scheme.read_bytes(), 'General', {'Opacity': opacity}))
    return out


def verify_key(path, group, key, value):
    actual = subprocess.check_output(['kreadconfig6', '--file', str(path), '--group', group,
                                      '--key', key], text=True).strip()
    if actual != str(value):
        raise ValueError(f'KConfig 校验失败 [{group}] {key}。')


def commit(plan):
    """Validate all staged bytes before publishing. Roll back a partial multi-file update."""
    backup = DATA / 'mist-backups' / datetime.now().strftime('settings-%Y%m%d-%H%M%S-%f')
    staged, saved, placed = {}, {}, []
    try:
        for path, (old, new) in plan.items():
            root = CONFIG if path.is_relative_to(CONFIG) else DATA
            if not root.is_absolute() or not path.parent.resolve().is_relative_to(root.resolve()):
                raise ValueError(f'目标目录不安全 {path}')
            path.parent.mkdir(parents=True, exist_ok=True)
            if new is not None:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                    staged[path] = Path(stream.name)
                    stream.write(new)
                tmp = staged[path]
                if old is not None:
                    shutil.copymode(path, tmp)
                if tmp.read_bytes() != new:
                    raise ValueError(f'写入校验失败 {path}')
                if path.suffix == '.svg':
                    ElementTree.parse(tmp)
                if path == CONFIG / 'mistrc':
                    values_from(new, load(DEFAULTS))
                elif path == CONFIG / 'kwinrc':
                    key = 'BlurStrength'
                    verify_key(tmp, 'Effect-blur', key, group_lines(new, 'Effect-blur', {key})[3][key][1])
                elif path.suffix == '.colorscheme':
                    verify_key(tmp, 'General', 'Opacity', group_lines(new, 'General', {'Opacity'})[3]['Opacity'][1])
            if old is not None:
                backup.mkdir(mode=0o700, parents=True, exist_ok=True)
                copy = backup / ('_config' if root == CONFIG else 'data') / path.relative_to(root)
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, copy)
                saved[path] = copy
        for path, (old, new) in plan.items():
            if read(path) != old:
                raise ValueError(f'文件已被其他程序修改，请重新打开设置。{path}')
            if new is None:
                path.unlink()
            else:
                os.replace(staged[path], path)
            placed.append(path)
    except BaseException:
        for path in reversed(placed):
            if path in saved:
                # Backups and config may be on different filesystems.
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                    restored = Path(stream.name)
                shutil.copy2(saved[path], restored)
                os.replace(restored, path)
            else:
                path.unlink()
        raise
    finally:
        for tmp in staged.values():
            tmp.unlink(missing_ok=True)
    return str(backup) if saved else ''


def apply(request):
    theme = load(DEFAULTS)
    path = CONFIG / 'mistrc'
    raw = read(path)
    previous = state(theme, raw, native_blur())
    if request['revision'] != previous['revision']:
        raise ValueError('设置已在别处更新，请重新打开设置中心。')
    values = request['values']
    validate(values, previous['limits'])
    before, after = (effective(theme, v) for v in (previous['values'], values))
    plan = {}
    original = material_files(before)
    for rel, content in material_files(after).items():
        if content == original[rel]:
            continue
        if read(DATA / rel) != original[rel]:
            raise ValueError(f'资源已被修改或尚未安装，已保留 {rel}')
        plan[DATA / rel] = original[rel], content
    for mode in ('Dark', 'Light'):
        old, new = (getattr(t.terminal, mode.lower()).opacity for t in (before, after))
        if old == new:
            continue
        scheme = DATA / f'konsole/MistGlass{mode}.colorscheme'
        text = read(scheme)
        entry = group_lines(text, 'General', {'Opacity'})[3].get('Opacity')
        if not entry or entry[1] != str(old):
            raise ValueError(f'终端配色已被修改或尚未安装，已保留 {scheme}')
        plan[scheme] = text, patch(text, 'General', {'Opacity': new})

    blur = request.get('blur')
    if blur is not None:
        if type(blur) is not int or not 1 <= blur <= 15 or request['oldBlur'] != previous['blur']:
            raise ValueError('模糊强度无效或已被修改，请重新打开设置中心。')
        kwin = CONFIG / 'kwinrc'
        text = read(kwin)
        if native_blur() != previous['blur']:
            raise ValueError('全局模糊刚刚发生变化，请重新打开设置。')
        plan[kwin] = text, patch(text, 'Effect-blur', {'BlurStrength': blur})

    edits = {k: v if v != previous['defaults'][k] else None for k, v in values.items()}
    updated = patch(raw, 'Mist', edits) or None
    if values_from(updated, theme) != values:
        raise ValueError('个人设置校验失败。')
    if updated != raw:
        plan[path] = raw, updated
    backup = commit(plan)
    result = state(theme, updated, blur if blur is not None else previous['blur'])
    result['backup'] = backup
    if blur is not None:
        result['reload'] = experiments_status.effect('reconfigureEffect', 'blur') is not None
    return result


def main():
    action = sys.argv[1]
    if action == 'read':
        return state(load(DEFAULTS), read(CONFIG / 'mistrc'), native_blur())
    if action == 'experiments':
        return experiments_status.status(DATA)
    CONFIG.mkdir(parents=True, exist_ok=True)
    with (CONFIG / '.mist-settings.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == 'apply':
            return apply(json.load(sys.stdin))
        return experiments_status.disable(action, DATA, commit)


if __name__ == '__main__':
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError, ElementTree.ParseError) as exc:
        sys.exit(str(exc))
