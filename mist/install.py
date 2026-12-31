#!/usr/bin/env python3
"""安装、校验或卸载当前用户的雾璃主题、原生 Qt 样式与同步服务。"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from datetime import datetime
import sys

sys.dont_write_bytecode = True
import desktop
import konsole
import legacy
import native_style
import resize_defaults
import preferences

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')

SOURCE = Path(__file__).resolve().parent / 'share'
TARGET = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
PARTS = sorted(path.parent.relative_to(SOURCE) for path in (SOURCE/'plasma').glob('*/*/metadata.json'))
if len(PARTS) != 10:
    raise SystemExit("雾璃主题组件不完整")
PARTS.extend([Path('kwin/tabbox/local.mist.switcher'), Path('kwin/scripts/local.mist.desktops')])
PARTS.append(Path('mist/theme_sync.py'))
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
    modes.add_argument('--rebuild',action='store_true',help='强制重新编译 Mist Qt 插件并安装')
    args = parser.parse_args()
    if not CONFIG.is_absolute() or not TARGET.is_absolute() or TARGET.resolve() == SOURCE:
        raise SystemExit('请使用独立的绝对路径作为 XDG_DATA_HOME')
    with tempfile.TemporaryDirectory(prefix='mist-install-') as temp:
        stage = Path(temp)
        changes = native_style.prepare(stage, TARGET, CONFIG, args)
        personal = SOURCE
        settings = Path('mist/settings')
        sources = {part: SOURCE/part for part in PARTS}
        sources[settings] = stage/settings
        sources[Path('applications/mist-settings.desktop')] = SOURCE.parent/'style/mist-settings.desktop'
        if not args.remove:
            personal = preferences.install_source(SOURCE, stage, CONFIG)
            for part in PARTS:
                if part.is_relative_to(preferences.DESKTOP):
                    sources[part] = personal/part
            for name in (SOURCE.parent/'style/settings.files').read_text().splitlines():
                path = stage/settings/name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(SOURCE.parent/name, path)
            ice_cursors(stage)
            runner_style(stage)
            location = str(TARGET).replace('%', '%%').replace('$', '$$')
            for service in SERVICES:
                unit = (SOURCE/service).read_text()
                (stage/service).write_text(unit.replace("@DATA@", location))
        sources.update({part: stage/part for part in (RUNNER, DROP_IN, CURSOR, *SERVICES)})
        if not args.remove:
            sources.update(tela_icons(stage, args.check))
        changes.update({TARGET / part: None if args.remove else src for part,src in sources.items()})
        changes.update(legacy.migration(TARGET, CONFIG, stage))
        desktop.settings(CONFIG, stage, changes, args.remove)
        desktop.links(CONFIG, TARGET, stage, changes, args.remove)
        if args.remove:
            changes.update(resize_defaults.prepare(TARGET, stage, False))
        link = cursor_link(args.remove)
        if link:
            changes[link] = None if args.remove else stage/'cursor-link'
            if not args.remove:
                changes[link].symlink_to(TARGET/CURSOR, target_is_directory=True)
        profiles, retained = konsole.prepare(personal, TARGET, stage, args.remove)
        changes.update(profiles)
        install(args, changes, retained)


def pending(changes):
    for dst, src in changes.items():
        if dst.is_symlink() and dst != Path.home()/'.icons'/CURSOR.name and not (
                dst.parent == CONFIG/'systemd/user/graphical-session.target.wants'):
            raise SystemExit(f'请先检查目标软链接 {dst}')
        if src is None:
            if dst.exists() or dst.is_symlink():
                yield dst, src
        elif not src.exists() and not src.is_symlink():
            raise SystemExit(f'安装包不完整 {src}')
        elif not same(src, dst):
            yield dst, src


def backup_path(backup, path):
    if path.is_relative_to(TARGET):
        return backup / path.relative_to(TARGET)
    if path.is_relative_to(CONFIG):
        return backup / '_config' / path.relative_to(CONFIG)
    return backup / '_home' / path.relative_to(Path.home())


def commit(plan, retained=()):
    backup = TARGET/'mist-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    if plan and retained:
        backup.mkdir(mode=0o700, parents=True)
        for path in retained:
            copy = backup_path(backup, path)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, copy)
            print('保留个人配置', path)
    saved, placed = [], []
    try:
        for dst, src in plan:
            dst.parent.mkdir(parents=True, exist_ok=True)
            # Stage on the target filesystem. Never truncate a mapped Qt library.
            with tempfile.TemporaryDirectory(dir=dst.parent, prefix='.mist-') as temp:
                new = Path(temp)/dst.name
                if src is not None:
                    if src.is_symlink():
                        new.symlink_to(src.readlink())
                    elif src.is_dir():
                        shutil.copytree(src, new, symlinks=True)
                    else:
                        shutil.copy2(src, new)
                if dst.exists() or dst.is_symlink():
                    old = backup_path(backup, dst)
                    backup.mkdir(mode=0o700, parents=True, exist_ok=True)
                    old.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(dst, old)
                    saved.append((dst, old))
                if src is not None:
                    new.rename(dst)
                    placed.append(dst)
    except BaseException:
        for dst in reversed(placed):
            if dst.is_symlink() or dst.is_file():
                dst.unlink()
            else:
                shutil.rmtree(dst)
        for dst, old in reversed(saved):
            shutil.move(old, dst)
        raise
    if saved or (plan and retained):
        print('已保留原文件', backup)


def install(args, changes, retained):
    plan = list(pending(changes))
    if args.check:
        if plan:
            raise SystemExit('缺少或有差异的组件\n' + '\n'.join(str(dst) for dst, _ in plan))
        print('已核对雾璃组件、原生 Qt 插件、同步服务和 Tela 图标')
        return
    live = desktop.live()
    if live and args.remove and plan:
        desktop.stop()
    try:
        commit(plan, retained)
    except BaseException:
        if live and args.remove and plan:
            desktop.activate(False)
        raise
    if live:
        desktop.activate(args.remove)
        if args.remove and any(dst.parent == TARGET / 'applications' for dst, _ in plan):
            subprocess.run(['kbuildsycoca6'], check=False)
        if any(dst == CONFIG/'kdedefaults/kwinrc' for dst, _ in plan):
            desktop.session.reload_blur()
    if not plan:
        print('无需变更')
        return
    print('已卸载雾璃，保留共享图标和桌面布局。' if args.remove else
          '已安装雾璃和原生 Qt 样式，未重建桌面布局。')
    print('重新登录后，所有应用和桌面组件将使用更新后的设置。')


if __name__ == '__main__':
    main()
