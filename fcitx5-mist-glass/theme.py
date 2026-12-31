"""Install or roll back Mist Glass for the current user's Fcitx 5."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config") / "fcitx5/conf/classicui.conf"
THEMES = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share") / "fcitx5/themes"
BACKUPS = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state") / "fcitx5-mist-glass"
ASSETS = ("theme.conf", "glass.svg", "mask.svg", "panel.svg", "focus.svg", "prev.svg", "next.svg", "check.svg")
TARGETS = {"classicui.conf": CONFIG}
for mode in ("dark", "light"):
    for name in ASSETS:
        key = f"mist-glass-{mode}/{name}"
        TARGETS[key] = THEMES/key


def merge_config(old):
    # Classic UI's options are top-level. Keep comments and unrelated sections.
    settings = dict(line.split("=", 1) for line in (ROOT/"classicui.conf").read_text().splitlines()
                    if line.strip() and not line.startswith("#"))
    lines = old.decode("utf-8").splitlines(keepends=True)
    end = next((i for i, line in enumerate(lines) if line.lstrip().startswith("[")), len(lines))
    missing = settings.copy()
    for i, line in enumerate(lines[:end]):
        key = line.partition("=")[0].strip()
        if key in settings and "=" in line:
            lines[i] = key + "=" + settings[key] + "\n"
            missing.pop(key, None)
    if missing:
        if end and not lines[end-1].endswith("\n"):
            lines[end-1] += "\n"
        lines[end:end] = [f"{key}={value}\n" for key, value in missing.items()]
    return "".join(lines).encode()


def read(path):
    if path.is_symlink():
        raise ValueError(f"请先检查符号链接，未覆盖 {path}")
    return path.read_bytes() if path.exists() else None


def write(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            tmp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o600)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def apply(before, after):
    done = []
    try:
        for key in sorted(after, key=lambda k: k == "classicui.conf"):
            write(TARGETS[key], after[key])
            done.append(key)
    except BaseException:
        for key in reversed(done):
            write(TARGETS[key], before[key])
        raise


def install(args):
    old = {key: read(path) for key, path in TARGETS.items()}
    new = {"classicui.conf": merge_config(old["classicui.conf"] or b"")}
    for key in TARGETS:
        if key == "classicui.conf":
            continue
        data = (ROOT/"themes"/key).read_bytes()
        if key.endswith("/glass.svg"):
            percent = args.dark if "-dark/" in key else args.light
            if percent is not None:
                data, count = re.subn(rb'fill-opacity="[^"]+"',
                                      f'fill-opacity="{(100-percent)/100:.2f}"'.encode(), data)
                if count != 1:
                    raise ValueError(f"无法识别 {key} 中的透明度")
        new[key] = data
    changes = {key: value for key, value in new.items() if value != old[key]}
    if not changes:
        print("当前已是这套设置，无需改动。")
        return
    BACKUPS.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = BACKUPS/str(time.time_ns())
    backup.mkdir(mode=0o700)
    for key, data in changes.items():
        if old[key] is not None:
            write(backup/"before"/key, old[key])
        write(backup/"after"/key, data)
    manifest = {key: str(TARGETS[key]) for key in changes}
    write(backup/"targets.json", json.dumps(manifest).encode())
    apply(old, changes)
    (backup/"installed").touch()
    print(f"薄雾玻璃已安装。备份目录为 {backup}")


def restore():
    records = sorted(BACKUPS.glob("*/installed"))
    if not records:
        raise ValueError("没有可撤销的安装记录。")
    record = records[-1]
    backup = record.parent
    manifest = json.loads((backup/"targets.json").read_text())
    current, previous = {}, {}
    for key, target in manifest.items():
        if key not in TARGETS or str(TARGETS[key]) != target:
            raise ValueError("目标路径与备份记录不符，请检查 XDG 目录设置。")
        current[key] = read(TARGETS[key])
        if current[key] != (backup/"after"/key).read_bytes():
            raise ValueError(f"{target} 已被其他程序或手动修改，停止恢复。备份位于 {backup}")
        previous[key] = read(backup/"before"/key)
    apply(current, previous)
    record.rename(backup/"restored")
    print("已撤销上一次安装或透明度调整。")


def reload_ui():
    commands = [
        ["gdbus", "call", "--session", "--dest", "org.fcitx.Fcitx5",
         "--object-path", "/controller", "--method", "org.fcitx.Fcitx.Controller1.ReloadAddonConfig", "classicui"],
        ["fcitx5-remote", "-r"],
    ]
    for cmd in commands:
        if shutil.which(cmd[0]):
            try:
                if subprocess.run(cmd, timeout=5, capture_output=True).returncode == 0:
                    print("已请求 Fcitx 5 重新加载。")
                    return
            except (OSError, subprocess.TimeoutExpired):
                pass
    print("文件已就绪。请启动 Fcitx 5 或重新登录桌面。")


def percent(value):
    n = int(value)
    if not 0 <= n <= 100:
        raise argparse.ArgumentTypeError("透明度范围为 0 到 100")
    return n


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="薄雾玻璃 · Fcitx 5 候选框主题")
    action = parser.add_subparsers(dest="action", required=True)
    setup = action.add_parser("install")
    setup.add_argument("--dark", type=percent, help="深色背景透明度百分比，默认使用包内 glass.svg")
    setup.add_argument("--light", type=percent, help="浅色背景透明度百分比，默认使用包内 glass.svg")
    action.add_parser("restore")
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("请用桌面用户运行，无需 sudo。")
    try:
        if args.action == "install":
            install(args)
        else:
            restore()
        reload_ui()
    except (OSError, ValueError) as exc:
        parser.exit(1, f"操作未完成。{exc}\n")
