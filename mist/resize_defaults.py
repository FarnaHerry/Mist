#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manage current-user entry points for the tested Mist Wayland store."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent / "experiments/wayland-resize"
VERSION = "6.12.1"
APPS = ("dolphin", "ark", "kcalc")
SHEBANG = "#!/usr/bin/env bash\n"
MARK = "# Mist resize v1 "


def stamp(body):
    return MARK + sha256(body.encode()).hexdigest() + "\n" + body


def managed(path):
    if path.is_symlink() or not path.is_file():
        return False
    header, _, body = path.read_text().removeprefix(SHEBANG).partition("\n")
    return header.startswith(MARK) and stamp(body) == header + "\n" + body


def entries(data):
    return {app: data / f"applications/org.kde.{app}.desktop" for app in APPS}


def prepare(data, stage, enable):
    root = data / "mist-resize"
    launcher = root / "launch"
    targets = entries(data)
    if not enable:
        # Never remove a customized entry. Its launcher must remain usable.
        changes = {p: None for p in targets.values() if managed(p)}
        if (managed(launcher) and
                all(p in changes or not p.exists() for p in targets.values())):
            changes[launcher] = None
        return changes

    if not re.fullmatch(r"/[\w./ -]+", str(launcher)):
        raise SystemExit("启动器需要安全的绝对路径")
    if (subprocess.check_output(["qtpaths6", "--qt-version"], text=True).strip() != VERSION
            or not all((root / VERSION / rel).is_file() for rel in
                       ("ready", "platforms/libmistwayland.so", "styles/libmiststyle.so"))):
        raise SystemExit(f"需要匹配 Qt {VERSION} 的已验证构建，请先运行 {SOURCE}/build.sh")
    if launcher.is_symlink() or (launcher.exists() and not managed(launcher)):
        raise SystemExit(f"保留已有文件 {launcher}")
    if any(path.is_symlink() or (path.exists() and not managed(path)) for path in targets.values()):
        raise SystemExit("已有自定义启动项，未覆盖任何文件")
    script = stage / "launch"
    script.write_text(SHEBANG + stamp((SOURCE / "run.sh").read_text().removeprefix(SHEBANG)))
    script.chmod(0o755)
    changes = {launcher: script}
    for name, target in targets.items():
        original = Path("/usr/share/applications") / target.name
        body, count = re.subn(rf"^Exec=(?:/usr/bin/)?{name}(?= |$)",
                              f'Exec="{launcher}" --auto /usr/bin/{name}',
                              original.read_text(), flags=re.M)
        if count != 1:
            raise SystemExit(f"系统启动项有变化，请重新检查 {original}")
        new = stage / target.name
        new.write_text(stamp(body))
        changes[target] = new
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("enable", "disable", "status"))
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    from integration import install
    data = install.TARGET
    if args.action == "status":
        for name, path in entries(data).items():
            print(name, "已配置" if managed(path) else "未配置")
        return
    with tempfile.TemporaryDirectory() as tmp:
        changes = prepare(data, Path(tmp), args.action == "enable")
        install.commit(list(install.pending(changes)))
    if install.desktop.live():
        subprocess.run(["kbuildsycoca6"], check=True)
    print("已更新缓冲复用启动项，新启动的进程生效。")


if __name__ == "__main__":
    main()
