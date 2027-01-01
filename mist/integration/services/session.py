"""Keep the session chooser and KWin defaults in sync with Plasma's global theme."""
from pathlib import Path
import os
import subprocess
import tempfile

if __package__:
    from . import theme_sync
else:
    import theme_sync

DEFAULTS = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'kdedefaults'
THEMES = theme_sync.THEMES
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


def noise_edits(path, active):
    """Change only our fallback in kdedefaults. Personal kwinrc has priority."""
    if path.is_symlink():
        return

    def read(key):
        if not path.exists():
            return ''
        return subprocess.check_output(['kreadconfig6', '--file', str(path),
                                        '--group', 'Effect-blur', '--key', key], text=True).strip()

    marker = 'MistNoiseDefault'
    key = 'NoiseStrength'
    if active:
        # With zero noise KWin skips the extra additive pass after blur.
        if not read(key) and read(marker) in ('', 'true'):
            yield marker, ('',), 'true'
            yield key, ('',), '0'
    elif read(marker) == 'true':
        if read(key) == '0':
            yield key, ('0',), None
        yield marker, ('true',), None


RELOAD_BLUR = ('qdbus-qt6', 'org.kde.KWin', '/Effects',
               'org.kde.kwin.Effects.reconfigureEffect', 'blur')


def reload_blur():
    subprocess.run(RELOAD_BLUR, check=False)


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


def sync(package):
    active = package in THEMES
    update_logout(active)
    notifications = []
    kwin = DEFAULTS / 'kwinrc'
    blur_changed = False
    for key, _, value in noise_edits(kwin, active):
        subprocess.run(['kwriteconfig6', '--file', str(kwin), '--group', 'Effect-blur',
                        '--key', key, value or '--delete'], check=True)
        blur_changed |= key == 'NoiseStrength'
    if blur_changed:
        notifications.append(RELOAD_BLUR)
    if not active:
        changed = release_default('kwinrc', 'TabBox', 'LayoutName', ('local.mist.switcher',))
        release_default('ksplashrc', 'KSplash', 'Theme', THEMES)
        if changed:
            notifications.append(('qdbus-qt6', 'org.kde.KWin', '/KWin', 'reconfigure'))
    return notifications


if __name__ == '__main__':
    theme_sync.main(DEFAULTS, sync)
