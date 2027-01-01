"""Build the per-process QML overlay for KRunner."""
import os
from pathlib import Path
import shutil
import subprocess

RUNNER = Path('mist/krunner')
DROP_IN = Path('systemd/user/plasma-krunner.service.d/60-mist-style.conf')


def prepare(stage, data):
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
    target = (data/qml).resolve()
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
    shutil.copy2(Path(__file__).with_name('MistField.qml'), local)
    drop = stage/DROP_IN
    drop.parent.mkdir(parents=True)
    path = str(target).replace('%', '%%')
    drop.write_text(f'[Service]\nEnvironment="QML_IMPORT_PATH={path}"\n')
