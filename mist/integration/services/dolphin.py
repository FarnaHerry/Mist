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


def gtk_notification():
    # KConfigWatcher expects a{saay}: group -> list of byte-array keys.
    # Send keys only. KDE's GTK bridge rereads the user's effective values.
    args = ["busctl", "--user", "--auto-start=no", "--destination=org.kde.GtkConfig",
            "emit", "/kdeglobals", "org.kde.kconfig.notify", "ConfigChanged", "a{saay}", "2"]
    for group, key in (("General", b"ColorScheme"), ("Icons", b"Theme")):
        args.extend((group, "1", str(len(key)), *map(str, key)))
    return tuple(args)


def notifications():
    # The initial KDE signal may precede the final kdeglobals writes. Refresh
    # just the GTK bridge after the package settles, never the entire session.
    commands = [gtk_notification()] if shutil.which("busctl") else []
    if shutil.which("dbus-send"):
        clients = (("org.kde.systemsettings", 0), ("org.kde.plasmashell", 2),
                   ("org.freedesktop.impl.portal.desktop.kde", 2))
        commands.extend(("dbus-send", "--session", "--dest=" + name, "--type=signal",
                         "/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange",
                         f"int32:{change}", "int32:0") for name, change in clients)
    return commands


if __name__ == "__main__":
    theme_sync.main(DEFAULTS, sync)
