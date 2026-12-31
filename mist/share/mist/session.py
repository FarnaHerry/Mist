"""Keep the session chooser and KWin defaults in sync with Plasma's global theme."""
from pathlib import Path
import argparse
import os
import subprocess
import tempfile

DEFAULTS = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'kdedefaults'
THEMES = ('local.mist.glass', 'local.mist.light')
LOGOUT = DEFAULTS / 'ksmserver-logout-greeterrc'
PALETTE = """# Managed by Mist Glass
[Icons]
Theme=MistSession

[Colors:Complementary]
ForegroundNormal=226,243,255
"""


def update_logout(active):
    if LOGOUT.is_symlink():
        return
    if active:
        if not LOGOUT.exists():
            with tempfile.NamedTemporaryFile('w', dir=DEFAULTS, delete=False) as tmp:
                tmp.write(PALETTE)
            os.replace(tmp.name, LOGOUT)
    elif LOGOUT.is_file() and LOGOUT.read_text() == PALETTE:
        LOGOUT.unlink()


def release_default(filename, group, key, owned):
    """Some look-and-feel packages don't reset entries they don't ship."""
    path = DEFAULTS / filename
    if not path.is_file() or path.is_symlink():
        return False
    args = ['--file', str(path), '--group', group, '--key', key]
    if subprocess.check_output(['kreadconfig6', *args], text=True).strip() not in owned:
        return False
    subprocess.run(['kwriteconfig6', *args, '--delete'], check=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remove', action='store_true')
    parser.add_argument('--notify', action='store_true')
    args = parser.parse_args()
    package = DEFAULTS / 'package'
    if not args.remove and (not package.is_file() or not package.read_text().strip()):
        return
    active = not args.remove and package.read_text().strip() in THEMES
    update_logout(active)
    if not active:
        changed = release_default('kwinrc', 'TabBox', 'LayoutName', ('local.mist.switcher',))
        release_default('ksplashrc', 'KSplash', 'Theme', THEMES)
        if changed and args.notify and os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
            subprocess.run(['qdbus-qt6', 'org.kde.KWin', '/KWin', 'reconfigure'], check=False)


if __name__ == '__main__':
    main()
