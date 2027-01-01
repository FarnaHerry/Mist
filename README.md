# 雾璃 · Mist

简体中文 · [English](README.en.md)　|　[实机预览](https://farnaherry.github.io/Mist/) · [下载 v0.2.1](https://github.com/FarnaHerry/Mist/releases/tag/v0.2.1) · [更新日志](CHANGELOG.md) · [组件与调校](https://github.com/FarnaHerry/Mist/blob/main/mist/README.md)

雾璃是为 KDE Plasma 6 设计的玻璃桌面主题。浅色的晨光与深色的月夜共用一套布局，切换明暗时可以保留面板和固定应用。

![松屿壁纸下的浅色与深色桌面](mist/previews/modes.jpg)

- **分段顶栏**　左侧启动应用，中间显示时间，右侧保留原生系统托盘。按 Alt + 空格呼出 KRunner。
- **居中 Dock**　图标悬停时轻轻抬起。单点表示后台窗口，双点表示多个窗口，短线标出当前应用。
- **系统界面**　从窗口装饰、Alt + Tab 到音量提示、锁屏壁纸和注销界面，使用配套的颜色与图标。
- **原生 Qt 6 样式**　深浅主题默认使用 Mist。Dolphin、系统设置、文件选择器、Konsole 和符合条件的标准 Qt 对话框（如 KFind）共享雾璃的玻璃背景。

**[0.2.1 更新](CHANGELOG.md)**　修复托盘右键菜单圆角和 Konsole 查找栏背景，标准 Qt 对话框可自动使用玻璃效果。

[雾璃设置中心](#雾璃设置中心)可分别预览深浅色背景，调整圆角、悬停时长和模糊强度。[查看设置窗口](mist/previews/mist-settings-light.png)

## 冰璃指针

![冰璃指针在浅色和深色背景下的效果](mist/previews/mist-ice.png)

深浅两套主题都默认使用冰璃。共 35 种造型，包含忙碌和后台加载动画，提供 Plasma 矢量指针和 16 档 Xcursor 位图尺寸。[在线试用六种指针](https://farnaherry.github.io/Mist/#ice) · [查看指针源码](https://github.com/FarnaHerry/Mist/tree/v0.2.1/mist/cursors)

**从 0.1.0 升级**时，在新版安装包中执行下方的安装与校验命令，然后在全局主题里重新应用雾璃，勾选「外观」中的「鼠标指针」。保留「桌面布局」未勾选，面板和固定应用就会保留。指针尺寸沿用当前设置。

## 安装

已在 Fedora KDE 45、Plasma 6.8.4 和 Wayland 下测试。其他版本的 Plasma 组件可能有差异，尤其是 KRunner。建议使用 Python 3.12 以上版本，准备好 Bash、unzip、Qt 6 的 `qtpaths6` 或 `qtpaths-qt6` 以及 KDE 6 命令行工具。背景模糊需要启用 KWin 的「模糊」特效。

安装或升级到 v0.2.1 时会在本机编译原生样式。首次编译需要 CMake 3.20+、C++20 编译器、Qt 6 Widgets/QML、KDecoration3 6.8+ 和 KF6 CoreAddons、WindowSystem 开发包。Fedora 对应的软件包包括 `cmake`、`gcc-c++`、`make`、`qt6-qtbase-devel`、`qt6-qtdeclarative-devel`、`kdecoration-devel`、`kf6-kcoreaddons-devel` 和 `kf6-kwindowsystem-devel`。

在仓库根目录以普通用户运行。安装和升级使用同一条命令，第二条命令用于校验。

```sh
python3 mist/install.py
python3 mist/install.py --check
```

安装器先编译并试运行插件，再安装主题、预览程序、Tela 图标与冰璃指针。它会配置 Plasma 登录环境，在 systemd 用户会话中自动启用配色和会话同步。更新时仅迁移可识别的雾璃旧配置。系统的 Kvantum 和其他主题会保留。首次安装后注销再登录，让启动器和后台应用加载插件。

打开「系统设置 → 全局主题」，选择「Mist Light」或「Mist Dark」。

- 只勾选「外观」会保留已有布局。
- 要使用图中的三段顶栏和 Dock，同时勾选「桌面布局」。**这会重建面板和桌面部件，请先备份原布局和固定应用。** 布局会将 KWin 全局模糊强度设为 6/15。
- 深浅色雾璃默认关闭 KWin 的模糊噪点，减少一次混合绘制。个人噪点设置优先，切换到其他主题后撤销雾璃提供的默认值。

## 雾璃设置中心

安装后，在应用菜单打开「雾璃设置中心」，也可在「雾璃控件预览」中点击「设置中心」，或运行 `~/.local/bin/mist-style-preview --settings`。界面使用简体中文。选择月夜或晨光可分别预览和编辑深浅背景，不会切换桌面。圆角和 Qt 悬停时长由两种模式共用。取消或按 Esc 放弃未应用的改动。

- 点击「应用」后，重开 Qt 应用和 Konsole 进程，重新登录以加载 Plasma 资源。设置中心保留面板布局、固定应用和终端启动命令。
- 「恢复雾璃默认值」会同时重置两种配色的草稿，点击「应用」后生效。KWin 模糊强度影响所有主题，仅在手动调整并应用时写入，恢复默认值会保留原强度。预览中的模糊为近似效果。
- 个人覆盖保存在 `~/.config/mistrc`，优先于主题默认值，升级和卸载时保留。替换前的文件备份在 `~/.local/share/mist-backups/settings-*/`。若资源已被手工改动，先核对提示中的文件。
- 「实验」页的关闭操作单独确认并立即执行。关闭受管启动项影响新进程，恢复 KWin 内置模糊仅影响本次会话。

## 源码导航

| 要改的地方 | 源码入口 |
| --- | --- |
| 共享颜色、尺寸、材质和资源生成 | [core](mist/core/) |
| 应用控件、菜单和窗口背景 | [Qt Widgets](mist/qt/widgets/) |
| 共享 QML 和 Kirigami 弹窗背景 | [Qt Quick](mist/qt/quick/) |
| 面板、桌面小组件、全局主题和壁纸 | [Plasma](mist/plasma/) |
| 标题栏、窗口装饰、窗口切换器和脚本 | [KWin](mist/kwin/) |
| 搜索框和终端配色 | [KRunner](mist/krunner/) · [Konsole](mist/konsole/) |
| 设置中心、预览和个人覆盖 | [settings](mist/settings/) |
| 安装、外观切换和会话服务 | [integration](mist/integration/) |
| 可选实验和回归测试 | [experiments](mist/experiments/) · [tests](mist/tests/) |

在仓库根目录用 `build=$(mktemp -d)` 创建空目录，再运行 `cmake -S mist -B "$build"` 配置原生构建。安装器负责把源码映射到原有的 KDE 用户目录。升级到新结构时会重新编译一次原生插件。Kirigami 弹窗实验仍需单独启动。

## 调整主题材质

在 [defaults.toml](mist/core/defaults.toml) 按用途调整深浅色的底色和不透明度（`opacity` 为 0 时全透明，为 1 时全不透明）。Qt 菜单与 Konsole 标签搜索共用 `qt_menu`。顶栏、Dock、Plasma 弹窗与 KRunner 共用 `plasma` 底色和不透明度，圆角可分别调整。通知与 Fcitx 候选框各有独立参数。

`selection` 控制顶栏和 Dock 的选中颜色，包括原生任务标记。浅色工作区按钮也沿用该颜色。修改[共享 QML](mist/qt/quick/components/) 后运行 `python3 mist/core/generate.py --target desktop`，各个 Plasma 和 KWin 包会带上自己需要的文件。更新外观时无需重建面板。

从仓库根目录运行 `python3 mist/core/generate.py --check` 只读检查。用 `--source 文件 --out 暂存目录` 预览生成结果，去掉 `--out` 后才会更新仓库。默认生成桌面和输入法两套资源，可用 `--target desktop` 或 `--target fcitx` 单独生成。`python3 mist/glass.py` 和 `python3 mist/frames.py` 仍可用。

生成不会改动当前桌面。构建与安装会拒绝过期的桌面资源。已有的 Mist Konsole 配置只更新配色绑定，保留 shell、字体和启动目录。卸载会保留有个人改动的配置及配套颜色文件，并在 `mist-backups/` 留存副本。更新 Qt 插件后需重开应用，更新窗口装饰后建议重新登录。[Fcitx 配套包](fcitx5-mist-glass/README.md) 仍可独立安装和恢复。

用 `python3 mist/switch.py light` 或 `python3 mist/switch.py dark` 切换外观，保留面板、托盘和日夜计划。切回 Breeze 可用 `python3 mist/switch.py breeze`。已有的 `mist` 和 `yanmo` 命令也默认只切换外观，只有显式加 `--migrate-panels` 才会迁移两者的面板部件和托盘设置。

切换全局主题时，Mist 会在应用配色更新后，通过 `busctl` 提醒 KDE 的 GTK 同步模块重新读取配色和图标。第三方应用何时刷新取决于应用本身。缺少该模块或工具时沿用桌面原有的同步行为。

排查单个应用的样式问题时，可用 `MIST_DISABLE_APP_ADAPTERS=1 konsole --separate` 启动独立进程。它保留通用 Qt 控件样式，停用雾璃对应用窗口和视口的特殊处理。正常启动即可恢复。详见[原生样式说明](mist/qt/widgets/README.md)。

## 卸载

```sh
python3 mist/install.py --remove
```

卸载会停用雾璃同步服务，移除用户级插件、预览、登录脚本和主题文件。备份位于用户数据目录的 `mist-backups/`。若仍在使用雾璃，卸载会将默认外观切回对应的 Breeze，并保留共享的 Tela 图标。卸载不会重建面板。还在使用雾璃专属面板部件时，建议先保存布局并换用其他布局，避免留下缺失的部件。完成后重新登录。

## 介绍站

[中英文站点](https://farnaherry.github.io/Mist/) 使用 Astro 构建，由 GitHub Actions 部署到 GitHub Pages。在源码的 `site/` 目录使用 Node.js 24 和 pnpm 11 运行 `pnpm install --frozen-lockfile` 与 `pnpm dev`，访问 `/Mist/`。

## 许可

雾璃原创部分采用 [MIT](LICENSE)。窗口装饰和随附的 Tela 图标保留各自的 GPL 许可，详见[许可与署名](NOTICE.md)。
