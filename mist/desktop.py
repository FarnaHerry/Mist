"""Plan only Mist-owned desktop settings. Do not apply or reset a panel layout."""
import os
from pathlib import Path
import shutil
import subprocess

from native_style import PLUGINS
from share.mist import dolphin, session, theme_sync

UNITS = ('mist-dolphin', 'mist-session')


def settings(config, stage, changes, remove):
    defaults = config / 'kdedefaults'
    package = defaults / 'package'
    active = theme_sync.stable_package(defaults) if package.is_file() else ''
    if not active and not remove:
        # No global theme yet, or a Plasma write is still in progress.
        return
    dark = active == 'local.mist.glass'
    mist = active in dolphin.THEMES

    def replace(path, group, key, owned, value=None):
        if path.is_symlink():
            return
        args = ['--group', group, '--key', key]
        source = changes.get(path, path)
        current = subprocess.check_output(['kreadconfig6', '--file', source, *args], text=True).strip()
        if current not in owned or current == (value or ''):
            return
        if path not in changes:
            source = stage / 'settings' / path.relative_to(config)
            source.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                shutil.copy2(path, source)
            changes[path] = source
        subprocess.run(['kwriteconfig6', '--file', source, *args, value or '--delete'], check=True)

    kwin = defaults / 'kwinrc'
    for key, owned, value in session.noise_edits(kwin, mist and not remove):
        replace(kwin, 'Effect-blur', key, owned, value)

    # Upgrade only the Aurorae pair supplied by Mist. Leave user-selected
    # decorations (including other Aurorae themes) alone.
    group = 'org.kde.kdecoration2'
    if mist and kwin.is_file() and not kwin.is_symlink():
        pair = [subprocess.check_output(['kreadconfig6', '--file', kwin, '--group', group,
                                         '--key', key], text=True).strip()
                for key in ('library', 'theme')]
        if pair == ['org.kde.kwin.aurorae', 'local.mist.window']:
            library = 'org.kde.breeze' if remove else 'local.mist.frame'
            replace(kwin, group, 'library', (pair[0],), library)
            replace(kwin, group, 'theme', (pair[1],))

    # Remove the trial override only when the look-and-feel supplies the style.
    if mist and not remove:
        replace(defaults/'kdeglobals', 'KDE', 'widgetStyle', ('', 'Breeze'), 'Mist')
        if not (defaults/'kdeglobals').is_symlink():
            replace(config/'kdeglobals', 'KDE', 'widgetStyle', ('Mist', 'mist'))
    if remove:
        # Release explicit trial settings and day/night bindings even after a theme switch.
        for root in (config, defaults):
            fallback_style = 'Breeze' if mist and root == defaults else None
            replace(root/'kdeglobals', 'KDE', 'widgetStyle', ('Mist', 'mist'), fallback_style)
            for key in ('DefaultLightLookAndFeel', 'DefaultDarkLookAndFeel'):
                replace(root/'kdeglobals', 'KDE', key, dolphin.THEMES)
            replace(root/'kwinrc', 'TabBox', 'LayoutName', ('local.mist.switcher',))
            replace(root/'ksplashrc', 'KSplash', 'Theme', dolphin.THEMES)
            replace(root/'plasmarc', 'Theme', 'name', ('mist-glass', 'mist-glass-light'))
            replace(root/'kcminputrc', 'Mouse', 'cursorTheme', ('MistIce',))
            replace(root/'kwinrc', group, 'library', ('local.mist.frame',),
                    'org.kde.breeze' if mist and root == defaults else None)
            replace(root/'kwinrc', group, 'theme', ('local.mist.window',))
        if mist:
            fallback = 'org.kde.breezedark.desktop' if dark else 'org.kde.breeze.desktop'
            replace(config/'kdeglobals', 'KDE', 'LookAndFeelPackage', dolphin.THEMES, fallback)
            changes[package] = stage / 'fallback'
            changes[package].write_text(fallback)
    # Also prepare the palettes for offline installs, before any systemd watcher starts.
    for name in (*dolphin.PROGRAMS, 'ksmserver-logout-greeter'):
        rc = defaults / (name + 'rc')
        values = ([session.PALETTE] * 2 if name == 'ksmserver-logout-greeter'
                  else [dolphin.contents(name, mode) for mode in (False, True)])
        if rc.is_symlink() or (rc.exists() and rc not in changes and rc.read_text() not in values):
            continue
        if mist and not remove:
            changes[rc] = stage / rc.name
            changes[rc].write_text(values[dark])
        elif rc.exists():
            changes[rc] = None

    if theme_sync.read_package(defaults) != active:
        raise SystemExit('主题已切换，未写入安装计划，请稍后重试。')


def links(config, data, stage, changes, remove):
    wants = config / 'systemd/user/graphical-session.target.wants'
    for name in UNITS:
        link = wants / (name + '.path')
        target = data / 'systemd/user' / link.name
        if link.is_symlink() and link.resolve() == target.resolve():
            if remove:
                changes[link] = None
        elif link.is_symlink() or link.exists():
            if not remove:
                raise SystemExit(f'已有其他服务链接，保留原配置 {link}')
        elif not remove:
            changes[link] = stage / link.name
            changes[link].symlink_to(target)


def live():
    # Never contact the desktop from staged installs in another HOME.
    import pwd
    return (Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir)
            and os.environ.get('DBUS_SESSION_BUS_ADDRESS') and shutil.which('systemctl')
            and subprocess.run(['systemctl', '--user', 'is-active', '--quiet',
                                'graphical-session.target']).returncode == 0)


def stop():
    subprocess.run(['systemctl', '--user', 'stop',
                    *(s + suffix for s in UNITS for suffix in ('.path', '.service'))], check=False)


def activate(remove):
    system = ['systemctl', '--user']
    subprocess.run(system + ['daemon-reload'], check=True)
    env = subprocess.check_output(system + ['show-environment'], text=True).splitlines()
    old = next((s.partition('=')[2] for s in env if s.startswith('QT_PLUGIN_PATH=')),
               os.getenv('QT_PLUGIN_PATH', ''))
    plugin = str(Path.home()/'.local'/PLUGINS)
    parts = [p for p in old.split(':') if p and p != plugin]
    if not remove:
        parts.insert(0, plugin)
    path = ':'.join(parts)
    if path != old:
        subprocess.run(['dbus-update-activation-environment', '--systemd',
                        'QT_PLUGIN_PATH=' + path], check=True)
        if not path:
            subprocess.run(system + ['unset-environment', 'QT_PLUGIN_PATH'], check=True)
    if not remove:
        subprocess.run(system + ['start', *(s + '.path' for s in UNITS)], check=True)
