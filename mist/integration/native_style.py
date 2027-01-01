"""Build the user-local Qt plugin before committing any desktop changes."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STYLE = ROOT / 'qt/widgets'
SETTINGS = ROOT / 'settings'
NATIVE = ROOT / 'kwin/decorations/native'
PLUGINS = Path('lib/mist/qt6/plugins')
PLUGIN = PLUGINS / 'styles/libmiststyle.so'
DECORATION = PLUGINS / 'org.kde.kdecoration3/local.mist.frame.so'
PREVIEW = Path('bin/mist-style-preview')
ENV = Path('plasma-workspace/env/60-mist-qt6.sh')
RECEIPT = Path('mist/native-style.json')
FRAME = Path('kwin/decorations/local.mist.window')
CORNERS = FRAME / 'contents/ui/frame/libmistcorners.so'
OPTIONS = ('-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_SKIP_RPATH=ON', '-DMIST_STYLE_ONLY=OFF')


def build_inputs():
    # --check must also work after the development SDK has been removed.
    qtpaths = shutil.which('qtpaths6') or shutil.which('qtpaths-qt6')
    if not qtpaths:
        raise SystemExit('检查 Qt 运行库需要 qtpaths6')
    qt = subprocess.check_output([qtpaths, '--qt-version'], text=True).strip()
    lib = Path(subprocess.check_output([qtpaths, '--query', 'QT_INSTALL_LIBS'], text=True).strip())
    # Fedora's runtime SONAME links point at the fully versioned objects.
    libraries = ('Qt6Core', 'Qt6Gui', 'Qt6Widgets', 'Qt6Qml',
                 'KF6WindowSystem', 'KF6CoreAddons', 'kdecorations3')
    abi = {'Qt': qt}
    for module in libraries:
        path = lib / f'lib{module}.so.6'
        if not path.is_file():
            raise SystemExit(f'缺少运行库 {path}')
        abi[module] = path.resolve().name
    manifest = STYLE / 'miststyle.sources'
    inputs = [ROOT / 'CMakeLists.txt', manifest, SETTINGS / 'settings.files']
    inputs.extend(STYLE / name for name in manifest.read_text().splitlines())
    inputs.extend(NATIVE / name for name in ('mistcorners.cpp', 'mistframe.cpp', 'mistframe.json',
                                             'mistshadow.h', 'generated/mist_decoration.h'))
    inputs.extend(SETTINGS / name for name in ('preview.cpp', 'settings.cpp', 'settings.h', 'settingsscene.h'))
    hashes = {str(file.relative_to(ROOT)): digest(file) for file in inputs}
    options = [*OPTIONS, '-DMIST_REQUIRED_QT_VERSION=' + qt]
    hashes.update(arch=platform.machine(), abi=abi, options=options,
                  flags={key: os.environ.get(key, '') for key in
                         ('CXX', 'CXXFLAGS', 'LDFLAGS', 'CMAKE_TOOLCHAIN_FILE', 'CMAKE_GENERATOR')})
    toolchain = hashes['flags']['CMAKE_TOOLCHAIN_FILE']
    if toolchain:
        file = Path(toolchain)
        if not file.is_absolute():
            file = ROOT / file
        if file.is_file():
            hashes['toolchain'] = digest(file)
    return hashes


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(plugin, preview, stage):
    env = dict(os.environ, QT_PLUGIN_PATH=str(plugin.parents[1]), QT_QPA_PLATFORM='offscreen',
               QT_QPA_PLATFORMTHEME='', HOME=str(stage), XDG_CONFIG_HOME=str(stage / 'test-config'))
    for key in ('QT_STYLE_OVERRIDE', 'DBUS_SESSION_BUS_ADDRESS', 'SESSION_MANAGER'):
        env.pop(key, None)
    subprocess.run([preview, '--test'], cwd=stage, env=env, check=True, timeout=30)


def prepare(stage, data, config, args):
    prefix = Path.home() / '.local'
    paths = {prefix / PLUGIN: PLUGIN, prefix / PREVIEW: PREVIEW, prefix / DECORATION: DECORATION}
    receipt = data / RECEIPT
    sources = {config / ENV: STYLE / ENV.name,
               data / 'kstyle/themes/mist.themerc': STYLE / 'mist.themerc',
               data / 'applications/mist-style-preview.desktop': SETTINGS / 'mist-style-preview.desktop'}
    if args.remove:
        return dict.fromkeys([*sources, *paths, receipt, data / FRAME])

    # A cache hit skips CMake, but must still reject stale packaged resources.
    if subprocess.run([sys.executable, '-B', ROOT / 'core/generate.py',
                       '--target', 'desktop', '--check']).returncode:
        raise SystemExit('请检查主题源文件并运行 python3 mist/core/generate.py --target desktop 重新生成资源。')

    # Install the QML and its native helper as one atomic decoration package.
    sources[data / FRAME] = stage / FRAME
    shutil.copytree(ROOT / FRAME, stage / FRAME)
    paths[data / CORNERS] = Path('share') / CORNERS

    hashes = build_inputs()
    binaries = {str(rel): digest(file) for file, rel in paths.items()
                if file.is_file() and not file.is_symlink() and os.access(file, os.X_OK)}
    def manifest():
        return json.dumps(dict(inputs=hashes, binaries=binaries), sort_keys=True, indent=2) + '\n'

    if (len(binaries) == len(paths) and receipt.is_file() and not receipt.is_symlink()
            and receipt.read_text() == manifest() and not args.rebuild):
        try:
            verify(prefix / PLUGIN, prefix / PREVIEW, stage)
        except (OSError, subprocess.SubprocessError) as exc:
            if args.check:
                raise SystemExit(f'Mist 加载失败，请运行 python3 install.py --rebuild。{exc}') from exc
        else:
            shutil.copy2(data / CORNERS, stage / CORNERS)
            return sources
    if args.check:
        raise SystemExit('Mist Qt 插件未安装或与源码不符，请运行 python3 install.py')

    build = stage / 'build'
    out = stage / 'prefix'
    try:
        subprocess.run(['cmake', '-S', ROOT, '-B', build, *hashes['options']], check=True)
        subprocess.run(['cmake', '--build', build, '--parallel', '2'], check=True)
        subprocess.run(['cmake', '--install', build, '--prefix', out], check=True)
        verify(out / PLUGIN, out / PREVIEW, stage)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'Mist 编译或加载失败。请检查 CMake、C++20、Qt 6 Widgets/QML、KDecoration3 6.8 和 KF6 CoreAddons、WindowSystem 开发包。\n{exc}') from exc
    if build_inputs() != hashes:
        raise SystemExit('编译期间源码或运行库发生变化，请重新运行安装。')
    for file, rel in paths.items():
        if file == data / CORNERS:
            shutil.copy2(out / rel, stage / CORNERS)
        else:
            sources[file] = out / rel
        binaries[str(rel)] = digest(out / rel)
    state = stage / 'native-style.json'
    state.write_text(manifest())
    sources[receipt] = state
    return sources
