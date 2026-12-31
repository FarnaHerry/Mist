"""Follow the Mist palette without overriding any application's Qt style."""
import os
from pathlib import Path
import shutil
import tempfile

if __package__:
    from . import theme_sync
else:
    import theme_sync

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
DEFAULTS = CONFIG / "kdedefaults"
THEMES = theme_sync.THEMES
MARKER = "# Managed by Mist Glass\n"
PROGRAMS = ("konsole", "systemsettings")


def contents(program, dark):
    text = MARKER
    if program == "konsole":
        variant = "Dark" if dark else "Light"
        text += f"\n[Desktop Entry]\nDefaultProfile=MistGlass{variant}.profile\n"
    if program == "systemsettings":
        # Kirigami's navigation view renders over a light backing surface.
        # A denser tint here keeps the active page and labels readable.
        background = "17,28,43" if dark else "237,247,255"
        side = "12,23,41,242" if dark else "227,241,252,208"
        for group, rgba in [("Window", background + ",26"), ("View", side),
                            ("Header", background + ",20")]:
            text += f"\n[Colors:{group}]\nBackgroundNormal={rgba}\n"
    return text


def write_default(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        tmp.write(value)
    os.replace(tmp.name, path)


def sync(package):
    changed = False
    for program in PROGRAMS:
        path = DEFAULTS / (program + "rc")
        old = path.read_text() if path.is_file() and not path.is_symlink() else None
        if path.is_symlink() or (path.exists() and old not in
                                 (contents(program, True), contents(program, False))):
            print(f"保留个人配置 {path}")
            continue
        new = contents(program, package == "local.mist.glass") if package in THEMES else None
        if old == new:
            continue
        if new is None:
            path.unlink()
        else:
            write_default(path, new)
        changed = True
    return notifications() if changed else []


def notifications():
    # Only these long-running clients need a nudge when the application
    # defaults change after Plasma has already broadcast the new palette.
    if not shutil.which("dbus-send"):
        return []
    # Only System Settings must reload the style (0, 0). Plasma and the
    # portal need the palette notification (2, 0), never a global broadcast.
    clients = (("org.kde.systemsettings", 0), ("org.kde.plasmashell", 2),
               ("org.freedesktop.impl.portal.desktop.kde", 2))
    return [("dbus-send", "--session", "--dest=" + name, "--type=signal",
             "/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange",
             f"int32:{change}", "int32:0") for name, change in clients]


if __name__ == "__main__":
    theme_sync.main(DEFAULTS, sync)
