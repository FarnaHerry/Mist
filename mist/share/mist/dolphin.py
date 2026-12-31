"""Sync Mist's application defaults. Keep the original Dolphin service entry point."""
import argparse
from configparser import ConfigParser
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
DEFAULTS = CONFIG / "kdedefaults"
CHOOSER = CONFIG / "Kvantum/kvantum.kvconfig"
STYLES = {"local.mist.light": "kvantum", "local.mist.glass": "kvantum-dark"}
MARKER = "# Managed by Mist Glass\n"
GROUPS = {
    "MistGlass": ("dolphin", "systemsettings"),
    "MistFiles": ("ark", "kdialog", "xdg-desktop-portal-kde"),
    "MistCalc": ("kcalc",),
    "MistMenus": ("konsole", "plasmashell"),
}


def contents(program, style):
    dark = style == "kvantum-dark"
    text = f"{MARKER}[KDE]\nwidgetStyle={style}\n"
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


def set_mapping(key, value):
    subprocess.run(["kwriteconfig6", "--file", str(CHOOSER), "--group", "Applications",
                    "--key", key, value or "--delete"], check=True)


def sync(package):
    style = STYLES.get(package)
    config = ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    config.read(CHOOSER)
    apps = dict(config.items("Applications")) if config.has_section("Applications") else {}
    changes, mappings = {}, {}
    for key, programs in GROUPS.items():
        owned = []
        for program in programs:
            path = DEFAULTS / (program + "rc")
            old = path.read_text() if path.is_file() else None
            if path.is_symlink() or (path.exists() and old not in
                                     [contents(program, s) for s in STYLES.values()]):
                if style:
                    raise SystemExit(f"保留已有配置 {path}，未更新雾璃应用样式")
                continue
            if old is not None:
                owned.append(program)
            new = contents(program, style) if style else None
            if old != new:
                changes[path] = new

        # The original release owned only MistGlass=dolphin. Upgrade in place
        # only if the defaults and mapping agree. Leave personal rules intact.
        current = apps.get(key)
        if current is not None and current != ", ".join(owned):
            if style:
                raise SystemExit(f"Kvantum 已有应用分配 {key}，保留原设置")
            continue
        if style:
            for other, values in apps.items():
                if other == key:
                    continue
                if any(re.fullmatch(rule.strip(), app, re.I)
                       for rule in values.split(",") for app in programs):
                    raise SystemExit(f"Kvantum 已有应用分配 {other}，保留原设置")
        new = ", ".join(programs) if style else None
        if current != new:
            mappings[key] = new

    # Finish all conflict checks before touching any file.
    for path, value in changes.items():
        if value is not None:
            write_default(path, value)
    for key, value in mappings.items():
        set_mapping(key, value)
    for path, value in changes.items():
        if value is None:
            path.unlink()
    return bool(changes or mappings)


def refresh():
    # Only these long-running clients need a nudge when the application
    # defaults change after Plasma has already broadcast the new palette.
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS") or not shutil.which("dbus-send"):
        return
    for name in ("org.kde.plasmashell", "org.freedesktop.impl.portal.desktop.kde"):
        subprocess.run(["dbus-send", "--session", "--dest=" + name, "--type=signal",
                        "/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange",
                        "int32:2", "int32:0"], check=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remove", action="store_true")
    parser.add_argument("--notify", action="store_true")
    opts = parser.parse_args()
    active = DEFAULTS / "package"
    if sync("" if opts.remove or not active.exists() else active.read_text().strip()) and opts.notify:
        refresh()
