# SPDX-License-Identifier: MIT
"""Merge Mist's Konsole keys without reserializing personal KConfig entries."""
from configparser import ConfigParser, Error
from pathlib import Path


def entries(text):
    cfg = ConfigParser(interpolation=None, delimiters=('=',))
    cfg.optionxform = str
    cfg.read_string(text)
    return {section: dict(cfg[section]) for section in cfg.sections()}


def merge(template, current):
    """New profiles get all defaults. Only their scheme binding follows Mist."""
    owned = entries(template.read_text())
    if template.suffix == '.profile':
        owned = {'Appearance': {'ColorScheme': owned['Appearance']['ColorScheme']}}
    # Reject ambiguous/duplicate keys before planning any replacement.
    try:
        text = current.read_bytes().decode('utf-8')
        entries(text)
    except (Error, UnicodeError) as exc:
        raise SystemExit(f'已保留无法安全合并的配置 {current}，请检查格式。') from exc

    # KConfig rewrites can drop comments and reorder unrelated groups. Preserve
    # the original lines (including [$e] paths, localized keys and escapes).
    lines = []
    group = None
    newline = '\r\n' if '\r\n' in text else '\n'

    def append_missing(values):
        if values and lines and not lines[-1].endswith('\n'):
            lines.append(newline)
        lines.extend(f'{key}={value}{newline}' for key, value in values.items())

    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            append_missing(owned.pop(group, {}))
            group = stripped[1:-1]
        else:
            key, sep, value = stripped.partition('=')
            key = key.strip()
            if sep and key in owned.get(group, {}):
                expected = owned[group].pop(key)
                if value.strip() != expected:
                    line = f'{key}={expected}{newline}'
        lines.append(line)
    append_missing(owned.pop(group, {}))
    for group, values in owned.items():
        lines.append(f'{newline}[{group}]{newline}')
        append_missing(values)
    return ''.join(lines).encode('utf-8')


def prepare(source, target, stage, remove):
    changes, retained = {}, []
    for mode in ('Dark', 'Light'):
        pair = [Path('konsole') / f'MistGlass{mode}.{suffix}'
                for suffix in ('profile', 'colorscheme')]
        for rel in pair:
            path = target / rel
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise SystemExit(f'已保留非普通文件，请检查 {path}')
        if remove:
            # Keep the corresponding scheme usable when a profile was edited.
            existing = [rel for rel in pair if (target / rel).exists()]
            if any((target / rel).read_bytes() != (source / rel).read_bytes() for rel in existing):
                retained.extend(target / rel for rel in existing)
            else:
                changes.update({target / rel: None for rel in existing})
            continue
        for rel in pair:
            dst, template = target / rel, source / rel
            if not dst.exists():
                changes[dst] = template
                continue
            merged = merge(template, dst)
            if merged != dst.read_bytes():
                candidate = stage / rel
                candidate.parent.mkdir(exist_ok=True)
                candidate.write_bytes(merged)
                candidate.chmod(dst.stat().st_mode & 0o777)
                changes[dst] = candidate
    return changes, retained
