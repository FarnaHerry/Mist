# 雾璃 Mist · 更新日志

[English](#english) · [下载 v0.2.0](https://github.com/FarnaHerry/Mist/releases/tag/v0.2.0) · [完整变更](https://github.com/FarnaHerry/Mist/compare/v0.1.1...v0.2.0)

## 0.2.0 · 原生 Qt 样式与雾璃设置中心

这次更新保留了三段顶栏、居中 Dock 和 KDE 的原生操作方式。现在可以在一个窗口里试调深浅两套背景，满意后再一起应用。

![雾璃设置中心的深色预览](mist/previews/mist-settings-dark.png)

### 桌面与应用

- **雾璃设置中心**支持分别调整面板与弹窗、通知、应用窗口、Qt 菜单、Konsole、系统设置和 KCalc 的背景不透明度。两种配色共用五项圆角与悬停时长。取消或按 Esc 放弃草稿。
- **Mist Light 和 Mist Dark** 默认使用原生 Mist Qt 6 样式与窗口装饰，无需安装 Kvantum。Dolphin、Ark、文件对话框和 Konsole 共用材质规则，未接管的控件继续使用基础样式。
- **Plasma 与 KWin** 统一了 Dock、工作区和窗口切换器的选中标记。整理了任务跟踪、快速反向悬停和 KRunner 搜索时的面板避让逻辑。
- **全局模糊**沿用 KWin 的 15 档强度，预览为近似效果。修改后点击「应用」会影响所有主题。恢复雾璃默认值会保留已保存的全局强度。

### 升级与配置

- 从 0.1.x 升级前先按[安装指南](README.md#安装)准备 CMake、C++20、Qt 6、KF6 和 KDecoration3 开发包。运行安装和校验命令后重新登录。选择「外观」即可保留面板和固定应用，勾选「桌面布局」会重建面板。
- 安装器只迁移可识别的旧版配置。已有 Konsole 配置保留个人 shell、字体与启动目录。安装前检查生成资源并试加载插件，重复安装可复用校验通过的构建。
- 个人覆盖保存在 `~/.config/mistrc`，重开应用加载 Qt 和终端设置，重新登录刷新 Plasma 资源。替换前的文件备份在 `~/.local/share/mist-backups/`。卸载保留个人覆盖。

### 开发与验证

- 深浅色材质、尺寸和强调色集中在 [defaults.toml](mist/theme/defaults.toml)。生成器可校验桌面和独立 Fcitx 5 资源。Qt 控件、窗口背景和应用适配分别维护。
- Wayland 缓冲复用与 KWin 模糊缓存仍为可选实验，常规安装不会自动启用。设置中心可查看实际加载状态并单独关闭。
- 在 Fedora KDE 45、Plasma/KWin 6.8.4、Qt 6.12.1 和 Wayland 下验证。覆盖默认控件截图、深浅预览、配置写入失败回滚、安装升级与卸载。其他版本建议先在独立会话测试。

## English

### 0.2.0 · Native Qt styling and Mist Settings

Preview both color schemes in one window while your desktop keeps its current appearance. The three top panels, centered dock and familiar KDE controls carry over from 0.1.x.

- **Mist Settings** lets you adjust seven background opacities per scheme. The two schemes share five corner radii and Qt hover timing. Apply saves both drafts. Esc discards pending edits. The interface is in Simplified Chinese.
- **Mist Light and Mist Dark** use a native Qt 6 style and window decoration. Kvantum is no longer required. Dolphin, Ark, file dialogs and Konsole share materials, while other controls fall back to the base style.
- **Plasma and KWin** share selection indicators across the dock, workspaces and window switcher. This release also updates task tracking, hover reversals and panel spacing around KRunner.
- **KWin blur strength** affects every theme. The preview is approximate. Restoring Mist defaults leaves the saved global strength intact.
- **Upgrading from 0.1.x** requires the [build dependencies](README.en.md#install). Install, verify and log back in. Select only **Appearance** to keep panels and pins. **Desktop Layout** rebuilds the panels.
- **Personal settings** in `~/.config/mistrc` survive upgrades and removal. Existing Konsole profiles retain their shell, font and starting directory. Restart apps for Qt and terminal changes, and log back in for Plasma changes. Backups are in `~/.local/share/mist-backups/`.
- **Development** now uses shared material defaults, repeatable generation and separate Qt control, surface and application modules. The Fcitx 5 companion installs separately. Wayland buffer reuse and KWin blur caching remain opt-in experiments.

Tested on Fedora KDE 45, Plasma/KWin 6.8.4, Qt 6.12.1 and Wayland, including rendering, preview, failed-write recovery, upgrades and removal.

[0.1.1 · Mist Ice](https://github.com/FarnaHerry/Mist/releases/tag/v0.1.1) · [0.1.0](https://github.com/FarnaHerry/Mist/releases/tag/v0.1.0)
