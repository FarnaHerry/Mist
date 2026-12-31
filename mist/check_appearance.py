#!/usr/bin/env python3
"""对照当前 雾璃 主题检查 KDE 和 GTK，默认只读。"""
import argparse
from configparser import ConfigParser
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def get(file, group, key):
    return run("kreadconfig6", "--file", file, "--group", group, "--key", key)


def active():
    return get("kdeglobals", "KDE", "LookAndFeelPackage")


def defaults(theme):
    source = ROOT / "share/plasma/look-and-feel" / theme / "contents/defaults"
    expected = ConfigParser(interpolation=None)
    expected.optionxform = str
    expected.read_string(source.read_text())
    return expected


def session_environment():
    """Do not propagate a test runner's C locale into the graphical session."""
    env = os.environ.copy()
    if env.get("LC_ALL", "").lower() not in ("c", "c.utf8", "c.utf-8", "posix"):
        return env
    env.pop("LC_ALL")
    # The systemd user manager inherits the KDE session's regional settings.
    if env.get("DBUS_SESSION_BUS_ADDRESS") and shutil.which("systemctl"):
        result = subprocess.run(["systemctl", "--user", "show-environment"], capture_output=True,
                                check=False, text=True)
        if result.returncode == 0:
            for entry in result.stdout.splitlines():
                key, sep, value = entry.partition("=")
                if sep and key != "LC_ALL" and (key in ("LANG", "LANGUAGE") or key.startswith("LC_")):
                    env[key] = value
    return env


def apply_appearance(theme):
    subprocess.run(["plasma-apply-lookandfeel", "-k", "-a", theme],
                   env=session_environment(), check=True)


def apply_blur(theme):
    strength = defaults(theme)["kwinrc][Effect-blur"]["BlurStrength"]
    if get("kwinrc", "Effect-blur", "BlurStrength") != strength:
        run("kwriteconfig6", "--file", "kwinrc", "--group", "Effect-blur",
            "--key", "BlurStrength", strength)
    run("qdbus-qt6", "org.kde.KWin", "/Effects",
        "org.kde.kwin.Effects.reconfigureEffect", "blur")


def differences(theme):
    expected = defaults(theme)
    for section in expected.sections():
        if section == "Wallpaper":
            continue  # A user-selected wallpaper takes precedence over the default.
        file, group = section.split("][")
        if (file, group) == ("kwinrc", "WindowSwitcher"):
            group = "TabBox"
        for key, target in expected[section].items():
            value = get(file, group, key)
            if value != target:
                yield f"{file} [{group}] {key}  当前 {value or '未设置'}，主题默认 {target}"
    for version in ("gtk-3.0", "gtk-4.0"):
        path = CONFIG / version / "settings.ini"
        if not path.is_file():
            continue
        for key, target in [
            ("gtk-icon-theme-name", expected["kdeglobals][Icons"]["Theme"]),
            ("gtk-cursor-theme-name", expected["kcminputrc][Mouse"]["cursorTheme"]),
        ]:
            value = get(str(path), "Settings", key)
            if value and value != target:
                yield f"{version} {key}  当前 {value}，主题默认 {target}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true",
                        help="重新应用当前 雾璃 外观并重启 Plasma 桌面外壳，保留面板布局")
    args = parser.parse_args()
    theme = active()
    if theme not in ("local.mist.light", "local.mist.glass"):
        raise SystemExit("当前使用的不是 雾璃，未修改任何设置。")
    if args.refresh:
        subprocess.run(["python3", str(ROOT / "install.py"), "--check"], check=True)
        if active() != theme:
            raise SystemExit("当前主题已更改，已停止刷新。")
        apply_appearance(theme)
        time.sleep(1)
        if active() == theme:
            apply_blur(theme)
            subprocess.run(["systemctl", "--user", "try-restart", "plasma-plasmashell.service"], check=True)
            time.sleep(2)
    issues = list(differences(theme))
    if active() != theme:
        raise SystemExit("检查期间主题已更改，请重新检查。")
    if issues:
        print(*issues, sep="\n")
        raise SystemExit("发现与 雾璃 默认值不同的配置，可能包含个人设置。")
    print(f"{theme} 外观配置一致。此检查不读取应用内部的图标缓存。")


if __name__ == "__main__":
    main()
