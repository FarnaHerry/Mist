"""One-time migration of files made by the early Mist installers."""
from configparser import ConfigParser, Error
import hashlib
import shutil
import subprocess

from share.mist import dolphin as apps

GROUPS = {
    'MistGlass': ('dolphin', 'systemsettings'),
    'MistFiles': ('ark', 'kdialog', 'xdg-desktop-portal-kde'),
    'MistCalc': ('kcalc',),
    'MistMenus': ('konsole', 'plasmashell'),
}

# Published and pre-migration builds. Never remove modified theme files.
KNOWN = {
    'MistCalc': {
        '7889193bd59a2051162c48d7f348f77be6dce8ad88360d6552b4a0c456daa97c',
        'a52ff40c08e3ad6431d27e0d05a350c0a1857f25e20b672cf300ed82b33ed929',
    },
    'MistFiles': {
        '786ef2f5ee2c4fab6d4d12ba571c3fb78aecc24e419b281c9ce90ce719c0c32f',
        '30645a06d60c93541228ea444909fbf288249547ab07f9d4d3b41d61af5e4f4c',
    },
    'MistGlass': {
        '21feff5e22f040786964ff20de43ea2bc3b07c8dd5cf64cd3bb8b5d245c794d4',
        'b14df660ac2ed0828c7fcf8c8c21d0abe846d88f2f1fe14fd5209a8c0d616bbc',
    },
    'MistMenus': {
        '2c8536f8740e2454fe3fcf7a83656512e602e2c4c7bcab5e6d4c009d697b99a7',
        '650fe6ef0a36fa65617afcff4e2763c0c9832af2d19ecaff9b8d14a293c8cb29',
    },
}


def original(folder):
    assets = folder / 'Kvantum'
    if not assets.is_dir() or assets.is_symlink() or list(folder.iterdir()) != [assets]:
        return False
    sha = hashlib.sha256()
    for file in sorted(assets.iterdir()):
        if file.is_symlink() or not file.is_file():
            return False
        sha.update(file.name.encode() + b'\0' + file.read_bytes())
    return sha.hexdigest() in KNOWN[folder.name]


def old_defaults(name):
    for dark, style in [(False, 'kvantum'), (True, 'kvantum-dark')]:
        tail = apps.contents(name, dark)[len(apps.MARKER):] if name in apps.PROGRAMS else ''
        for pin in ('', f'widgetStyle={style}\n'):
            yield apps.MARKER + '[KDE]\n' + pin + tail


def migration(data, config, stage):
    changes = {}
    for programs in GROUPS.values():
        for name in programs:
            rc = config / 'kdedefaults' / (name + 'rc')
            if rc.is_file() and not rc.is_symlink() and rc.read_text() in old_defaults(name):
                changes[rc] = None
    # A native-only install has no reason to read the user's legacy theme choices.
    if not changes and not any((data/'themes'/key).exists() for key in GROUPS):
        return changes
    chooser = config / 'Kvantum/kvantum.kvconfig'
    cfg = ConfigParser(interpolation=None, strict=False)
    cfg.optionxform = str
    if chooser.is_symlink():
        return changes
    if chooser.is_file():
        try:
            with chooser.open() as stream:
                cfg.read_file(stream)
        except (Error, UnicodeError, OSError):
            print(f'保留无法解析的旧配置 {chooser}')
            return changes
    copy = stage / 'legacy.kvconfig'
    for family, programs in GROUPS.items():
        folder = data / 'themes' / family
        owned = [name for name in programs if config/'kdedefaults'/(name+'rc') in changes]
        # Early releases only managed Dolphin. Match both the rule and its rc files.
        rule = cfg.get('Applications', family, fallback=None)
        if rule and rule == ', '.join(owned) and (tuple(owned) == programs or
                                                  (family == 'MistGlass' and owned == ['dolphin'])):
            if not copy.exists():
                shutil.copy2(chooser, copy)
            subprocess.run(['kwriteconfig6', '--file', copy, '--group', 'Applications',
                            '--key', family, '--delete'], check=True)
            changes[chooser] = copy
        elif rule:
            continue
        if cfg.get('General', 'theme', fallback='') in (family, family + 'Dark'):
            continue
        if folder.is_dir() and not folder.is_symlink() and original(folder):
            changes[folder] = None
    return changes
