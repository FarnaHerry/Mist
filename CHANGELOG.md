# 雾璃 Mist · 更新日志

[English](#english) · [下载 v0.2.1](https://github.com/FarnaHerry/Mist/releases/tag/v0.2.1) · [完整变更](https://github.com/FarnaHerry/Mist/compare/v0.2.0...v0.2.1)

## 0.2.1 · Qt 对话框、菜单圆角与查找栏

- **Qt 对话框**　从 Dolphin 按 Ctrl+Shift+F 打开的 KFind 现在与文件管理器共用玻璃背景。Mist 按标准 Qt 对话框和结果表格的结构识别窗口，保留普通列表、文本编辑区和应用自行管理的背景。未能在原生窗口创建前启用透明时，沿用原生外观。
- **右键菜单**　修复 Wayland 下部分 Qt 菜单圆角外露出方形底色的问题。系统托盘等位置的 Breeze 阴影现在贴合 Mist 圆角。
- **Konsole 查找栏**　查找面板使用圆角背景，保留匹配和未匹配的提示色。终端文字不会透到查找栏里。
- **浅色输入框**　Dolphin 地址栏等通用输入框的背景不透明度降至 35%。深色输入框、复选框和单选按钮保持原样。
- **主题同步**　切换全局主题时，Mist 提醒 KDE 的 GTK 同步模块重新读取配色和图标。第三方应用何时刷新仍取决于应用本身。
- **源码与实验**　按 Qt、Plasma、KWin 和桌面集成等职责整理目录，保留原有安装入口。Kirigami 全局主题确认框提供 KWin 原生模糊与局部缓存模糊两种实验，默认均不启用。

**从 0.2.0 升级**　安装器会重新编译原生插件，请保留开发依赖。安装并校验后，重新打开应用。重新登录可让 Plasma 托盘加载新版。无需重建桌面布局，个人设置继续保存在 `~/.config/mistrc`。 [安装指南](README.md#安装)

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

- 深浅色材质、尺寸和强调色集中在 [defaults.toml](mist/core/defaults.toml)。生成器可校验桌面和独立 Fcitx 5 资源。Qt 控件、窗口背景和应用适配分别维护。
- Wayland 缓冲复用与 KWin 模糊缓存仍为可选实验，常规安装不会自动启用。设置中心可查看实际加载状态并单独关闭。
- 在 Fedora KDE 45、Plasma/KWin 6.8.4、Qt 6.12.1 和 Wayland 下验证。覆盖默认控件截图、深浅预览、配置写入失败回滚、安装升级与卸载。其他版本建议先在独立会话测试。

## English

### 0.2.1 · Qt dialogs, menu corners and the Konsole find bar

- **Qt dialogs** now share the window backdrop in compatible apps, including KFind launched with Ctrl+Shift+F in Dolphin. Mist recognizes standard dialogs and flat result tables by their Qt structure. Ordinary lists, text editors and app-managed backgrounds keep their own rendering. Already-created opaque windows stay opaque.
- **Context menus** on Wayland now align Breeze shadows with rounded Qt menu corners, including in the system tray.
- **Konsole** uses a rounded find bar that covers the terminal text beneath it and keeps the match and no-match colors.
- **Light input fields**, including the Dolphin location bar, now use 35% background opacity. Dark fields, checkboxes and radio buttons keep their previous appearance.
- **Theme switching** asks KDE’s GTK integration to reload colors and icons. Third-party apps control when they refresh.
- **Source layout** now groups Qt, Plasma, KWin and desktop integration separately. Installation commands stay the same. Two optional experiments compare KWin blur with locally cached blur for the Kirigami global theme confirmation dialog. Both are off by default.

**Upgrading from 0.2.0** rebuilds the native plugins, so keep the build dependencies installed. Restart applications after verification and log back in to refresh the Plasma tray. Keep your existing desktop layout. Mist retains your preferences in `~/.config/mistrc`. [Installation guide](README.en.md#install)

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

[0.2.0 · Mist Settings](https://github.com/FarnaHerry/Mist/releases/tag/v0.2.0) · [0.1.1 · Mist Ice](https://github.com/FarnaHerry/Mist/releases/tag/v0.1.1) · [0.1.0](https://github.com/FarnaHerry/Mist/releases/tag/v0.1.0)
