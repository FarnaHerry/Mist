# 雾璃 · Qt Wayland 窗口缩放实验

在 Fedora、Qt 6.12.1、KWin Wayland 上为单个 Qt Widgets 进程启用。实验插件使用 Qt 私有接口，需要单独编译。可为当前用户指定应用的桌面启动项启用，常规主题安装不会在其他机器上自动启用。升级 Qt 或更换发行版后需要重新核验私有 ABI。

## 使用

从此目录运行。已构建时可跳过第一行。

```bash
./build.sh
./run.sh mist-style-preview
./run.sh dolphin --new-window
```

测试通过后，在此目录为当前用户启用菜单和 Dock 中的 Dolphin、Ark 和 KCalc。启用后跨登录保留。每次启动会检查 Wayland、Qt 版本、雾璃深浅色主题和 Mist 样式，其他主题、应用单独指定的其他样式或缺少插件时使用普通启动方式。

```bash
python3 ../../resize_defaults.py enable
python3 ../../resize_defaults.py status
python3 ../../resize_defaults.py disable
```

三条命令分别用于启用、查看启动项和关闭。启用时根据系统桌面文件生成用户副本，保留图标、参数和应用 ID。已有自定义入口时停止安装。卸载主题时一并撤销未被用户修改的启动项。应用升级后可再次执行启用命令以刷新副本。用 `MIST_RESIZE_DISABLE=1` 可暂时绕过自动启动器。

只对新进程生效。直接执行应用命令、通过 D-Bus 打开文件夹或复用已有 Dolphin 进程可能绕过启动器。不要把实验目录写入全局 `QT_PLUGIN_PATH`。插件保留标准 wayland 名称，启动后会恢复子进程的插件搜索路径。

构建前会用 `python3 -B ../../theme/generate.py --target qt --check` 核对 Qt 材质和终端配色，与常规插件共用生成头文件。样式与常规安装共用 CMake 的 C++17 目标和离屏预览检查，只有缓冲插件直接使用 C++20 和 Qt 私有头文件。构建需要 Python 3.11+、CMake 3.20+、Bash、g++、qtpaths6、moc、Qt Base 与 Qt Wayland 的 6.12.1 公共和私有开发头文件、Wayland Client、xkbcommon、KF6 WindowSystem 开发文件。独立 SDK 用 `CMAKE_PREFIX_PATH` 指向 Qt 与 KF6 的安装前缀。缓冲插件的头文件和工具仍可用 `QT_HEADERS`、`QT_PRIVATE_HEADERS`、`QT_MOC` 指定。产物为用户数据目录下 `mist-resize/6.12.1` 里的 `platforms/libmistwayland.so` 和 `styles/libmiststyle.so`。彻底卸载时先关闭自动启动项，再删除这两个文件和同目录的 `ready` 标记。手动测试可以用 MIST_RESIZE_ROOT 指定独立目录。

## 工作范围

- 雾璃普通透明窗口在整数 1× 或 2×、服务端装饰、无原生子窗口时尝试复用 SHM。弹窗、分数缩放和超出容量的绘制走 Qt 的标准缓冲分配。使用 OpenGL、Qt Quick 或应用自行绘制的内容没有增量绘制保证。
- 非换行、从左向右的雾璃文件树视口使用 Qt 静态内容机制。绘制脏区交给 Qt 计算。只从上一帧补齐当前缓冲区缺少的有效像素，裁剪掉缩小后不可见的区域。Dolphin 自绘图标区仍由它自己重绘，可以受益于顶层缓冲复用。
- 每个窗口最多四块映射，单块最多 24 MiB。每个进程的复用池最多预留 96 MiB，达到上限时回退到 Qt。此限制不包含 Qt 自有缓冲区和合成器内存。只使用合成器已释放的缓冲区。短时没有可用槽位时回退到 Qt 并作废缓存的有效区域。停止改变尺寸约 180 ms 后，将最新画面交还 Qt 并释放映射。窗口已隐藏或暂停更新时也会回收。
- 保持原分辨率、透明度、模糊和圆角。首次显示、换屏、原生子窗口、热插拔、长时间休眠及混合渲染仍需更多实测。版本检查不能排除所有私有 ABI 差异。

## 验证

在 100% 或 200% 的 Wayland 桌面安装 PySide6 后运行 `python3 check.py`。脚本先后打开两个测试窗口，比对深浅背景下 20 份完整的 RGBA 缓冲，覆盖缩小再放大、滚动、改名、调列宽、选中和透明度变化，同时检查空闲后映射是否清理。测试期间保持窗口可见，避免鼠标悬停改变控件状态。


在隔离的 KWin Wayland 会话中运行 `./run.sh python3 stress.py` 可测试暂停更新、最小化、隐藏、销毁表面、关窗、连续缩放、容量限制、切换样式和原生子窗口。最后会同时调整十个窗口的尺寸，核对进程预算和空闲时的映射数量。
