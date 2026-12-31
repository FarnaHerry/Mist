#!/usr/bin/env python3
"""安装或移出当前用户的雾璃主题文件，不调用 Plasma 配置接口。"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from datetime import datetime

SOURCE = Path(__file__).resolve().parent / 'share'
TARGET = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
PARTS = sorted(path.parent.relative_to(SOURCE) for path in (SOURCE/'plasma').glob('*/*/metadata.json'))
if len(PARTS) != 10:
    raise SystemExit("雾璃主题组件不完整")
PARTS.extend([Path('kwin/tabbox/local.mist.switcher'), Path('kwin/scripts/local.mist.desktops')])
PARTS.extend([Path('kwin/decorations/local.mist.window'), Path('themes/MistGlass')])
PARTS.extend(Path('themes') / name for name in ('MistFiles', 'MistCalc', 'MistMenus'))
PARTS.extend(Path('konsole') / f'MistGlass{mode}.{suffix}'
             for mode in ('Dark', 'Light') for suffix in ('profile', 'colorscheme'))
PARTS.extend([Path('mist/dolphin.py'), Path('systemd/user/mist-dolphin.path')])
PARTS.extend([Path("mist/session.py"), Path("systemd/user/mist-session.path")])
SERVICES = [Path(f"systemd/user/mist-{name}.service") for name in ("dolphin", "session")]
PARTS.append(Path('icons/MistSession'))
PARTS.append(Path('icons/hicolor/scalable/apps/mist-launcher-symbolic.svg'))
for name in ('MistTide', 'MistVeil'):
    wallpaper = Path('wallpapers')/name
    for asset in ('metadata.json', 'contents/images/1536x1024.png', 'contents/images_dark/1536x1024.png'):
        if not (SOURCE/wallpaper/asset).is_file():
            raise SystemExit(f'缺少壁纸文件 {wallpaper/asset}')
    PARTS.append(wallpaper)

# Plasma falls back to the default bottom panel if a global theme omits its layout.
for variant in ('glass', 'light'):
    layout = SOURCE/'plasma/look-and-feel'/f'local.mist.{variant}'/'contents/layouts/org.kde.plasma.desktop-layout.js'
    if not layout.is_file():
        raise SystemExit(f'缺少全局主题布局 {layout}')
    script = layout.read_text()
    for name in ('local.mist.top', 'local.mist.dock'):
        template = SOURCE/'plasma/layout-templates'/name/'contents/layout.js'
        if not template.is_file() or f'loadTemplate("{name}")' not in script:
            raise SystemExit(f'请检查 {layout} 中的面板模板 {name}')


def same(a, b):
    if a.is_symlink():
        return b.is_symlink() and a.readlink() == b.readlink()
    if b.is_symlink() or not b.exists():
        return False
    if a.is_file():
        return b.is_file() and a.read_bytes() == b.read_bytes()
    return (b.is_dir() and {x.name for x in a.iterdir()} == {x.name for x in b.iterdir()}
            and all(same(x,b/x.name) for x in a.iterdir()))


RUNNER = Path('mist/krunner')
DROP_IN = Path('systemd/user/plasma-krunner.service.d/60-mist-style.conf')
CURSOR = Path('icons/MistIce')


def ice_cursors(stage):
    archive = SOURCE.parent / "vendor/MistIce.tar.xz"
    if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != (
            "e084735db9c98c2aa9a675ac3661e33b1ea47a46d231988e482047f7d06e3be4"):
        raise SystemExit("缺少冰璃指针包或校验失败")
    with tarfile.open(archive) as bundle:
        bundle.extractall(stage / "icons", filter="data")


def cursor_link(remove):
    """Some Plasma versions enumerate ~/.icons but skip XDG_DATA_HOME/icons."""
    link = Path.home() / ".icons" / CURSOR.name
    target = TARGET / CURSOR
    if link.parent.resolve() == target.parent.resolve():
        return None
    if link.is_symlink() and Path(os.path.abspath(link.parent / link.readlink())) == target:
        return link if remove else None
    if remove:
        return None
    if link.exists() or link.is_symlink():
        raise SystemExit(f"已有同名指针，已保留原文件，请检查 {link}")
    return link


def runner_style(stage):
    """Forward the installed Plasma Extras module, styling only KRunner's field."""
    qtpaths = shutil.which('qtpaths6') or shutil.which('qtpaths-qt6')
    if not qtpaths:
        raise SystemExit('生成 KRunner 样式需要 qtpaths6')
    qt = Path(subprocess.check_output([qtpaths, '--query', 'QT_INSTALL_QML'], text=True).strip())
    module = Path('org/kde/plasma/extras')
    native = qt/module
    qml = RUNNER/'qml'
    local = stage/qml/module
    local.mkdir(parents=True)
    target = (TARGET/qml).resolve()
    plugin = os.path.relpath(native, target/module)
    if any(c in str(target) for c in '\n\r:"\\') or any(c.isspace() for c in plugin):
        raise SystemExit('KRunner 的 QML 路径不支持当前目录名')
    lines = (native/'qmldir').read_text().splitlines()
    prefix = next((s.split()[1] for s in lines if s.startswith('prefer :/')), None)
    if not prefix or not (native/'SearchField.qml').is_file():
        raise SystemExit('当前 Plasma Extras 模块不兼容 雾璃搜索样式')
    # Resolve the original controls from KDE's compiled Qt resources. Do not
    # copy system QML files or change the global Qt module search path.
    entries = []
    for line in lines:
        if line.startswith(('prefer ', 'typeinfo ')):
            continue
        if line.startswith(('optional plugin ', 'plugin ')):
            name = line.split('plugin ', 1)[1].split()[0]
            if not (native/f'lib{name}.so').is_file():
                raise SystemExit(f'缺少 Plasma Extras 插件 {name}')
            line = line.split('plugin ', 1)[0] + f'plugin {name} {plugin}'
        elif line.endswith('.qml'):
            decl, file = line.rsplit(None, 1)
            if decl.startswith('SearchField '):
                entries.append(decl + ' MistField.qml')
                decl = 'Native' + decl
            line = f'{decl} qrc{prefix}{file}'
        entries.append(line)
    if not any(s.startswith('NativeSearchField ') for s in entries):
        raise SystemExit('未找到 Plasma 的原生搜索框')
    (local/'qmldir').write_text('\n'.join(entries) + '\n')
    shutil.copy2(SOURCE.parent/'krunner/MistField.qml', local)
    drop = stage/DROP_IN
    drop.parent.mkdir(parents=True)
    path = str(target).replace('%', '%%')
    drop.write_text(f'[Service]\nEnvironment="QML_IMPORT_PATH={path}"\n')


def tela_icons(stage, check):
    """Install missing variants only. Existing Tela themes are shared with other desktops."""
    paths = [Path("icons") / name for name in ("Tela", "Tela-light", "Tela-dark")]
    missing = []
    for part in paths:
        folder = TARGET / part
        if not folder.exists() and not folder.is_symlink():
            missing.append(part)
        elif not (folder/"index.theme").is_file():
            raise SystemExit(f"已有图标目录不完整，已保留原文件，请检查 {folder}")
    if missing:
        if check:
            raise SystemExit("缺少图标主题 " + ", ".join(p.name for p in missing))
        archive = SOURCE.parent / "vendor/Tela-icon-theme.tar.gz"
        if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != (
                "56af48d4f0b995377f25e9594380b366fa947c9f7adc3b90150f9e54bdfa6167"):
            raise SystemExit("缺少 Tela 源码包或校验失败")
        with tarfile.open(archive) as bundle:
            bundle.extractall(stage, filter="data")
        subprocess.run(["bash", "./install.sh", "-d", str(stage / "icons"), "standard"],
                       cwd=stage / "Tela-icon-theme-master", check=True)
    for part in paths:
        base = (stage if part in missing else TARGET) / part
        if not all((base / name).is_file() for name in (
                "index.theme", "scalable/apps/org.kde.dolphin.svg", "scalable/apps/utilities-terminal.svg")):
            raise SystemExit(f"Tela 图标不完整，请检查 {base}")
    return {p: stage / p for p in missing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--remove',action='store_true',help='将已安装的组件移到备份目录')
    modes.add_argument('--check',action='store_true',help='逐个比对安装文件')
    args = parser.parse_args()
    if not TARGET.is_absolute() or TARGET.resolve() == SOURCE:
        raise SystemExit('请使用独立的绝对路径作为 XDG_DATA_HOME')
    with tempfile.TemporaryDirectory(prefix='mist-runner-') as temp:
        stage = Path(temp)
        if not args.remove:
            ice_cursors(stage)
            runner_style(stage)
            location = str(TARGET).replace('%', '%%').replace('$', '$$')
            for service in SERVICES:
                unit = (SOURCE/service).read_text()
                (stage/service).write_text(unit.replace("@DATA@", location))
        sources = {part: SOURCE/part for part in PARTS}
        sources.update({part: stage/part for part in (RUNNER, DROP_IN, CURSOR, *SERVICES)})
        if not args.remove:
            sources.update(tela_icons(stage, args.check))
        install(args, sources)


def install(args, sources):
    link = cursor_link(args.remove)
    changed=[]
    for part,src in sources.items():
        dst = TARGET/part
        if not args.remove and (not src.exists() or src.is_symlink()):
            raise SystemExit(f'安装包不完整 {part}')
        if dst.is_symlink():
            raise SystemExit(f'请先检查目标软链接 {dst}')
        if args.remove:
            if dst.exists():
                changed.append(part)
        elif not same(src,dst):
            changed.append(part)
    if args.check:
        if changed or link:
            issues = changed + ([link] if link else [])
            raise SystemExit('缺少或有差异的组件\n' + '\n'.join(map(str,issues)))
        print(f'已核对 {len(sources)} 个组件（含冰璃指针）和 Tela 图标')
        return
    if not changed and not link:
        print('无需变更')
        return
    TARGET.mkdir(parents=True,exist_ok=True)
    saved=[]
    placed=[]
    with tempfile.TemporaryDirectory(prefix='.mist-',dir=TARGET) as temp:
        if not args.remove:
            for part in changed:
                dst = Path(temp)/part
                dst.parent.mkdir(parents=True,exist_ok=True)
                src = sources[part]
                if src.is_dir():
                    shutil.copytree(src, dst, symlinks=True)
                else:
                    shutil.copy2(src, dst)
        backup = TARGET/'mist-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        try:
            for part in changed:
                dst = TARGET/part
                dst.parent.mkdir(parents=True,exist_ok=True)
                if dst.exists():
                    old = backup/part
                    old.parent.mkdir(parents=True,exist_ok=True)
                    dst.rename(old)
                    saved.append(part)
                if not args.remove:
                    (Path(temp)/part).rename(dst)
                    placed.append(part)
            # Update the compatibility link last so a failure rolls back the files.
            if link:
                if args.remove:
                    link.unlink()
                else:
                    link.parent.mkdir(parents=True, exist_ok=True)
                    link.symlink_to(TARGET / CURSOR, target_is_directory=True)
        except BaseException:
            for part in reversed(placed):
                (TARGET/part).rename(Path(temp)/part)
            for part in reversed(saved):
                (backup/part).rename(TARGET/part)
            raise
    if saved:
        print('已保留原文件', backup)
    if placed:
        print(f'已安装 {len(placed)} 个组件到 {TARGET}')
    if link:
        print('已移除冰璃兼容链接' if args.remove else '已建立冰璃兼容链接', link)
    if RUNNER in changed or DROP_IN in changed:
        print('下次登录时更新 KRunner 样式，立即刷新可执行 systemctl --user daemon-reload && systemctl --user restart plasma-krunner.service')
    print('当前全局主题和桌面布局未改动')


if __name__ == '__main__':
    main()
