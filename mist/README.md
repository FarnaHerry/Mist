# 雾璃

适用于 KDE Plasma 6。已在 Fedora 的 Plasma 6.8.4、Wayland 和 KWin 上测试。

![雾璃浅色和深色](previews/modes.jpg)

[浅色桌面](plasma/look-and-feel/local.mist.light/contents/previews/fullscreenpreview.jpg) · [深色桌面](plasma/look-and-feel/local.mist.glass/contents/previews/fullscreenpreview.jpg) · [Dock 对比](previews/dock-both.png) · [系统托盘对比](previews/status.png)

预览来自独立测试会话。部分旧预览仍使用 Breeze 图标。系统托盘的图标取决于设备状态和个人设置。

## 冰璃指针

![冰璃指针](previews/mist-ice.png)

从 0.1.0 升级后，在「全局主题」中重新应用雾璃的外观并勾选「鼠标指针」，无需重建桌面布局。[在线试用](https://farnaherry.github.io/Mist/#ice) · [构建与校验](cursors/README.md)

## 雾璃设置中心

安装后在应用菜单打开「雾璃设置中心」，或执行 `~/.local/bin/mist-style-preview --settings`。在左侧预览，在右侧用滑块或数字框调整。切换月夜和晨光会分别保留两份草稿。按 Esc 取消，点「应用」一起保存。「恢复雾璃默认值」需要再次应用，保留 KWin 全局模糊强度和实验状态。

| 调整项 | 作用范围与生效时机 |
| --- | --- |
| 面板与弹窗、通知 | 顶栏、Dock、普通弹窗与 KRunner 共用背景，通知单独调整。更新对应 SVG 后重新登录 |
| 应用窗口、菜单、系统设置、KCalc | 只调整样式接管的背景。菜单包括 Konsole 标签搜索框。重开进程生效 |
| Konsole | 更新 Mist 配色的不透明度及工具栏、标签栏背景，保留个人 profile。重开终端进程生效 |
| 圆角与动效 | 两种模式共用。Plasma 圆角重新登录生效，Qt 菜单圆角与悬停时长重开应用生效。0% 关闭悬停过渡 |
| KWin 全局模糊 | 手动修改并应用后请求重载内置模糊，影响所有主题。保留特效开关和噪点设置。预览为近似效果 |

[设置后端](settings/preferences.py) 只在 `$XDG_CONFIG_HOME/mistrc` 的 `[Mist]` 组保存偏离默认值的整数。安装与校验在临时副本上叠加这些值，卸载保留个人覆盖。应用前检查配置是否过期和待替换的材质是否匹配，校验暂存内容，再逐文件替换。备份位于 `$XDG_DATA_HOME/mist-backups/settings-*/`，其中 `_config/` 与 `data/` 分别对应配置和数据目录。

「实验」页分开列出受管启动项和进程实际加载的插件。关闭操作单独确认并立即执行。关闭受管启动项后重开应用。已有的 Wayland 实验副本需单独重新构建才能读取新覆盖。恢复 KWin 内置模糊只影响当前会话，保留自动启动设置。

## 浅色和深色

打开系统设置中的「全局主题」，选择「Mist Light」或「Mist Dark」。夜灯单独控制屏幕色温。

- 日常切换明暗时，只应用「外观」，保留当前面板、固定应用和个人设置。
- 首次使用或从其他桌面恢复时，同时勾选「桌面布局」。KDE 会重建面板和桌面部件，加载 雾璃 的三段顶栏和居中 Dock。重建后的任务栏采用系统默认固定应用，手动添加的部件和固定应用可能需要重新添加。

默认使用标准蓝色 [Tela 图标](https://github.com/vinceliuice/Tela-icon-theme)。浅色版使用 `Tela-light`，深色版使用 `Tela-dark`。仅更新安装文件会保留当前图标选择。应用雾璃「外观」并勾选「图标」后即可使用默认图标。写死图标路径的应用可能保留自己的图标。

两套主题都用自制的「雾璃」KWin 窗口装饰。标题栏背景透明度为深色 36%、浅色 28%。标题居中，顶角半径 11 个逻辑像素，最大化时为 0，按钮沿用系统设定的顺序。若逐项选择外观组件，请勾选「窗口装饰」。应用自行绘制的标题栏由应用控制。

两套主题都默认使用「冰璃 · Mist Ice」指针，保留个人设置的指针尺寸。若逐项选择外观组件，请勾选「鼠标指针」。冰璃随雾璃离线安装，同时提供 Plasma 矢量指针和 Xcursor 位图。仅安装文件不会切换当前指针。

两套主题都指定雾璃启动画面和 Alt+Tab 的「雾璃 · 窗口」。更新主题时如果「系统设置」已经打开，建议关闭后重新打开，以便重新读取主题组件列表。

[Dolphin 浅色实测](previews/dolphin-light.png) · [Dolphin 深色实测](previews/dolphin-dark.png)

应用 雾璃 桌面布局时，两套全局主题都会加载同一组布局模板，并将 KDE 的浅色和深色首选项分别配对到 雾璃 浅色和深色。通知弹窗默认在右上角。选择其他主题并应用其桌面布局时，KDE 会采用那个主题的布局。

| 全局主题 | Plasma 样式 | 应用配色 | 面板不透明度 | 弹窗不透明度 |
| --- | --- | --- | --- | --- |
| Mist Light | mist-glass-light | Breeze Light | 59% | 59% |
| Mist Dark | mist-glass | Breeze Dark | 33% | 33% |

两套桌面布局都将 KWin 全局背景模糊设为 **6/15**，适用于所有请求背景模糊的窗口。顶栏加载后通知 KWin 重新读取强度。饱和度和模糊开关保持原值。仅切换「外观」时，Plasma 保留用户当前的全局模糊强度。手动调整过强度后，运行 `python3 check_appearance.py --refresh` 可连同其他雾璃外观默认值一起恢复，不重建面板。

雾璃深浅色主题默认关闭模糊后的噪点叠加。KWin 6.8.4 可以因此少做一次纹理混合，透明度和模糊范围保持不变。平滑渐变可能更容易出现色带。如需恢复颗粒感，可在 KWin 模糊效果设置中把噪点强度调回 5。该设置作用于整个桌面的模糊效果。

`mist-session` 只在 `kdedefaults/kwinrc` 中补充缺失的 `[Effect-blur]` 噪点默认值。个人 `kwinrc` 中的 `NoiseStrength` 优先。切换到其他主题或卸载时，雾璃只清理自己写入且未被更改的值。

浅色使用深蓝强调色和白色按钮文字，深色使用浅蓝强调色和深色按钮文字。默认壁纸 「雾璃 · 松屿」 以松岛海景为主题，浅色为晨光，深色为月夜。两张原图均为 1536 × 1024。旧版 「雾璃 · 雾岚」 同样保留。要让壁纸跟随明暗模式，请在桌面壁纸设置中选择整组壁纸，单独打开 PNG 文件会固定为该图片。

在本目录运行 `python3 switch.py light`、`python3 switch.py dark` 或 `python3 switch.py breeze` 可只切换外观。旧命令 `switch.py mist` 和 `switch.py yanmo` 也默认只切外观。只有明确要在 Mist 与 Yanmo 之间迁移原有面板部件、托盘偏好、启动器和壁纸时才加 `--migrate-panels`。要重建面板，请在系统设置中明确勾选「桌面和窗口布局」。

也可以直接使用 Plasma 命令。浅色使用 `plasma-apply-lookandfeel -k -a local.mist.light`，深色使用 `plasma-apply-lookandfeel -k -a local.mist.glass`。这些命令保留现有的自动切换设置。安装程序不会修改系统的日夜计划或默认明暗主题配对。

## 系统界面

- **Alt+Tab** 使用 KWin 的实时窗口缩略图，选中项有蓝色圆角边框和短线。可用方向键移动，也可以点击窗口或悬停后关闭。查看[深色](previews/session/switch-dark.webp)和[浅色](previews/session/switch-light.webp)。
- **虚拟桌面** 保留 KWin 的原有过渡特效，切换时在屏幕下方短暂显示桌面名称和位置。指示器不接收鼠标和键盘输入。可在「KWin 脚本」中关闭「雾璃 · 虚拟桌面提示」。若已启用 KDE 自带的桌面位置提示，按需保留其中一个。[与搜索同时显示](previews/session/desktops.webp)
- **音量和亮度** 沿用 Plasma 原生提示窗口。进度条在深浅模式下分别使用冰蓝和深蓝，保留系统静音、超量警示和百分比显示。[音量](previews/session/volume.png) · [静音](previews/session/mute.png) · [亮度](previews/session/brightness.png) · [键盘背光](previews/session/keyboard.png)
- **启动画面** 在登录后显示四瓣标志与加载进度，按 KDE 启动阶段更新。登录管理器保持原样。[晨光](previews/session/splash-light.webp) · [月夜](previews/session/splash-dark.webp)
- **锁屏** 使用原生 Plasma 锁屏及其验证流程。未设个人锁屏壁纸时随主题显示松屿壁纸，已有自定义壁纸优先。[浅色](previews/session/lock-light.webp) · [深色](previews/session/lock-dark.webp)
- **注销和电源菜单** 使用仅供会话选择界面使用的 MistSession 图标和配色，保留 KDE 的倒计时、确认和电源操作。具体可见的操作由系统决定。[注销和取消](previews/session/logout.png)

## 外观

顶栏分成左、中、右三段。左侧默认只显示四瓣应用启动器，图标在直径 30 像素的圆形背景内居中，中央显示日期和时间，右侧保留 KDE 原生系统托盘和显示桌面按钮。电池、网络和音量常驻，通知、蓝牙、亮度和其他图标按 KDE 的自动规则显示。点击托盘箭头可访问隐藏的项目。底部的浮动 Dock 居中显示，宽度随应用数量调整。默认只显示应用图标，不添加两侧的固定间隔和回收站。

![两种配色下的 雾璃 启动器](previews/launcher.png)

![Dock 中的后台双点、单点和前台短横线](previews/dock.png)

悬停时图标上浮 5 像素并放大到 109%，不绘制背后的高亮块。未打开的应用下方保持空白。[悬停预览](previews/dock-hover.png)

后台应用有一个窗口时显示单点，同一应用有多个窗口时显示双点。应用切到前台后，单点从中心拉伸，双点向内合拢，最后都显示一条 16 × 3 像素的蓝色圆角横线。悬停时横线扩展为 20 × 4 像素。切走后恢复原来的点数，全部最小化时圆点变淡。

![三段悬浮顶栏](previews/top.png)

顶栏用 14 × 2 个逻辑像素的短圆线标记当前打开的控件，距胶囊底部 2 个逻辑像素。打开“状态和通知”时，短线居中显示在展开箭头下方。切换蓝牙、网络、音量、电池等可见图标时，短线平滑滑到对应图标下方，关闭弹窗时原地淡出。动画速度跟随 Plasma 的系统设置。应用程序启动器、时钟和“显示桌面”也使用同样的短线。键盘焦点和弹窗内部标签页保留原生样式。

电池图标默认显示百分比，接通电源且系统判定为已充满时也保留数字。右上角的悬浮组件在原生电池部件首次就绪时开启此选项，并在充满时补充显示原生角标。之后可以在电池图标的右键菜单中关闭百分比，重启和切换明暗外观都会保留选择。重新应用「桌面布局」会恢复主题默认值。充满时的角标依赖 Plasma 的电池组件结构，若该结构改变，将退回原生显示规则。

时钟使用 9 磅常规字重，左右各留约 16 像素。两侧的固定间隔配合面板自带的内边距，使日期、星期和时间作为一组居中。虚拟桌面可用快捷键切换。需要图形切换器时，可在编辑模式下添加「雾璃 · 工作区」。

顶栏默认使用 Plasma 的“避让窗口”。桌面空闲时三段都显示，窗口碰到哪段就隐藏哪段。最大化或全屏时三段都隐藏。把指针推到屏幕顶部对应的位置即可单独唤出一段，移开后收起。

按 Alt + 空格或 Alt + F2 打开原生 KRunner。搜索胶囊沿用顶栏的背景透明度，深色 67%，浅色 41%。Wayland 顶部模式下，搜索胶囊与屏幕上沿之间留出 8 个逻辑像素，和顶栏对齐。背景和模糊遮罩一起下移，保留屏幕上沿的鼠标响应区域。外框圆角半径为 25 像素，内部输入框和清除按钮沿用 KDE 原生样式。点击时钟打开 KDE 日历。选择 KRunner 的自由浮动模式时，保留 KDE 的窗口位置。

顶部搜索框显示时，雾璃会暂时隐藏居中时钟。右侧托盘过宽时，靠近搜索框的几个图标会临时收起，其余图标保持原位。按 Ctrl + Meta + ← / → 切换虚拟桌面时，时钟和托盘的模糊背景也会避开搜索框。按 Esc 关闭搜索后，时钟和托盘恢复原状。自由浮动模式不触发避让。

![雾璃 深色与浅色下的原生 KRunner](previews/krunner.png)

搜索、历史记录、快捷键和列表渲染均由 KDE 管理。安装脚本用 qtpaths6 定位本机的 Plasma Extras 模块，为当前用户的 plasma-krunner.service 增加一份 QML 样式配置。原生搜索框加载 雾璃 样式时才应用圆角。切换到 Breeze 等其他 Plasma 样式时会恢复原有外观。系统目录中的文件保持原样。

三段顶栏各有一个隐藏的“顶栏保持悬浮”组件。左侧和中间面板高 30 像素，右侧设置为 46 像素，其中上下各留 8 像素，三段可见高度一致。该组件在 Wayland 下将避让模式的顶栏放在全屏应用上方，依赖 Plasma 面板的内部属性。升级 Plasma 后若遇到兼容问题，可在编辑模式里移除它，恢复原生浮动行为。

应用 雾璃 桌面布局时会开启全屏边缘响应，这个选项同时影响已配置的其他热角。如果只安装了独立面板，或需要让 KWin 重新读取设置，可以在当前用户会话中执行下面两条命令。将 true 改为 false 后再次执行可关闭全屏触发。

```sh
kwriteconfig6 --file kwinrc --group ScreenEdges --key RemainActiveOnFullscreen --type bool true
qdbus-qt6 org.kde.KWin /KWin org.kde.KWin.reconfigure
```

FrameSvg 定义圆角、细边和模糊区域，由 KWin 的模糊效果处理背景。没有运行额外的着色器或常驻进程。

## 安装与切换

首次安装需要 Python 3.12+、Bash、Qt 6 的 `qtpaths6` 或 `qtpaths-qt6`、KDE 6 命令行工具、CMake 3.20+、C++20 编译器以及 Qt 6 Widgets/QML、KDecoration3 6.8+ 和 KF6 CoreAddons、WindowSystem 开发包。Fedora 可安装 `cmake gcc-c++ make qt6-qtbase-devel qt6-qtdeclarative-devel kdecoration-devel kf6-kcoreaddons-devel kf6-kwindowsystem-devel`。在本目录以普通用户运行。

```sh
python3 install.py
python3 install.py --check
```

安装器在临时目录构建并验证 Mist 样式，再安装桌面主题、Qt 插件和预览程序。登录脚本在保留现有路径的前提下加入插件目录。首次安装后注销再登录，再在系统设置中选择浅色或深色雾璃。仅勾选「外观」可保留布局。若已使用雾璃，升级时会更新主题的默认样式，并撤销早期试用版单独写入的 Mist 选择。

可选的 [Wayland 缓冲复用插件](experiments/wayland-resize/README.md) 使用 Qt 6.12.1 私有接口。验证通过后可为当前用户的 Dolphin、Ark 和 KCalc 单独启用，卸载主题时会撤销受管理的启动项。

已有的 `MistGlassDark.profile` 与 `MistGlassLight.profile` 只管理 `[Appearance]` 下的 `ColorScheme`。新建配置时才提供默认名称和父配置。命令、字体、启动目录、其他自建配置方案和个人默认选择均保留。两份同名 `.colorscheme` 仅更新模板列出的配色、描述、模糊和不透明度等键。`--check` 只核对这些受管字段。遇到重复键等无法安全合并的内容时会停止安装。卸载时，若同一明暗模式的配置和配色有任一文件被修改，保留这组文件并备份。可以从 `mist-backups/<时间>/konsole/` 找回更新前的版本。

安装器核对源码、生成头文件、编译选项、Qt、KF6 与 KDecoration3 运行库版本以及已安装文件摘要。匹配时通过离屏预览再复用，重新编译或试加载失败时保留原有插件。更新开发环境后可用 `python3 install.py --rebuild` 重新编译。校验和卸载不需要编译器。以下命令会停用同步、移除主题、插件和登录脚本，并把旧文件移入用户数据目录下的 `mist-backups/`。

```sh
python3 install.py --remove
```

卸载时若仍在使用雾璃，默认外观会回到对应的 Breeze。安装和卸载都保留面板布局。使用雾璃专属部件时，建议卸载前备份布局并换用其他布局。重新登录后，正在运行的桌面组件才会全部更新。

安装程序从 `vendor/MistIce.tar.xz` 部署冰璃，在需要时创建 `~/.icons/MistIce` 兼容链接。卸载时，冰璃和其他雾璃组件会移到备份目录，兼容链接会移除。

安装包的 `vendor/Tela-icon-theme.tar.gz` 是上游源码包，包含作者信息和 GPLv3 许可证。缺少图标时，安装程序会在临时目录中使用 Bash 和 `gtk-update-icon-cache` 离线生成标准配色，向用户图标目录补齐 `Tela`、`Tela-light` 和 `Tela-dark`。已有目录会保留。卸载雾璃时，其他主题也可使用的 Tela 图标会留在原处。

在使用 systemd 用户会话的 Plasma 桌面上，安装或移除样式后可执行以下命令立即刷新 KRunner，或等下次登录生效。升级已在使用的顶栏组件时，也需要重载桌面外壳。重载期间面板会短暂消失。

```sh
systemctl --user daemon-reload
systemctl --user restart plasma-krunner.service
systemctl --user try-restart plasma-plasmashell.service
```

Plasma 升级后若搜索框显示异常，可重新运行安装命令生成与本机版本匹配的模块索引。要单独停用搜索样式，可将用户数据目录下的 `systemd/user/plasma-krunner.service.d/60-mist-style.conf` 移出该目录，再刷新 KRunner。

从旧版 雾璃 升级时，安装脚本会保留现有面板。若右上角还有旧的「Mist · 控制中心」，可在编辑模式下将它移除，原生托盘图标会恢复。

只想补充一组面板时，可以单独添加「雾璃 · 分段顶栏」或「雾璃 · 悬浮程序坞」。已经应用过完整布局时，无须再添加这些模板。

## 应用和通知的玻璃背景

深浅主题默认使用原生 Mist Qt 6 样式。玻璃效果需要开启 KWin 背景模糊。下表为背景透明度，数值越大越透。控件可叠加自己的底色。表中链接为之前的布局截图。

| 区域 | 深色 | 浅色 |
| --- | --- | --- |
| Konsole 终端区、工具栏和标签栏 | [45%](previews/apps/darkterminal.webp) | [33%](previews/apps/lightterminal.webp) |
| Konsole 设置和配置方案编辑窗口 | 44% | 33% |
| 桌面和已适配应用的 Qt 右键菜单 | [43%](previews/apps/darkmenus.webp) | [31%](previews/apps/lightmenus.webp) |
| 系统设置主内容区（约） | [40%](previews/apps/darksettings.webp) | [30%](previews/apps/lightsettings.webp) |
| KDE 门户文件选择器、KDialog | [44%](previews/apps/darkportal.webp) | [33%](previews/apps/lightportal.webp) |
| Ark 文件列表和侧栏 | [44%](previews/apps/darkark.webp) | [33%](previews/apps/lightark.webp) |
| KCalc 按键区底色 | [50%](previews/apps/darkcalc.webp) | [37%](previews/apps/lightcalc.webp) |
| Plasma 通知横幅 | [55%](previews/apps/darkmenus.webp) | [37%](previews/apps/lightmenus.webp) |

系统设置的导航栏会在浅色底层上绘制，因此加了较实的底色以保留文字对比度。部分设置模块有自己的背景。应用自行绘制的菜单、内嵌文件选择器和非 KDE 门户不在本次适配范围内。通知横幅由雾璃右侧面板组件单独更换背景，保留托盘原有样式，依赖 Plasma 6.8 的通知接口。桌面外壳重载后生效。

安装器会配置 `mist-dolphin.path` 和 `mist-session.path`。登录或切换主题时，前者同步 Konsole 配色与系统设置的背景，并在写入后通知已打开的系统设置重新读取配色。后者同步注销界面。两者均由 systemd 用户会话触发。其他应用继承全局 Qt 样式。升级时只迁移旧版生成的应用配置、对应的 Kvantum 分配和可识别的旧主题文件，保留个人规则及其他主题。

## 源码与安装目录

按[源码导航](../README.md#源码导航)选择负责绘制的组件。原生构建从本目录的 [CMakeLists.txt](CMakeLists.txt) 进入，具体命令见 [Qt Widgets 构建和测试](qt/widgets/README.md#构建和测试)。

- [安装器](integration/install.py) 的 `PARTS` 把资源映射到用户数据目录。Plasma 和 KWin 包保留各自的包内结构，壁纸从 `plasma/wallpapers/` 安装到 `wallpapers/`，会话脚本从 `integration/services/` 安装到 `mist/`。
- [设置中心清单](settings/settings.files) 每行依次列出源码路径和后端目录内的目标路径。CMake 预览与用户安装共用它。
- [Kirigami 弹窗实验](experiments/kirigami-dialog/) 仅在局部缓存模式下加载 [Qt Quick 背景组件](qt/quick/kirigami/MistBackdrop.qml)。常规安装不覆盖系统 QML。

## 调整与测试

在 雾璃 桌面下运行 `python3 check_appearance.py`，可以只读核对当前 KDE 外观、GTK 3/4 图标和指针配置。手动选择的个人外观也可能出现在差异列表中。此检查不比较个人壁纸、面板布局或应用内缓存。

如果从其他主题切回后仍看到旧图标，在本机的 Plasma systemd 用户会话下可运行 `python3 check_appearance.py --refresh`。它会重新应用当前 雾璃 的外观默认值，覆盖该主题管理的个人外观选项，然后重载 Plasma 桌面外壳。面板会短暂消失，布局、固定应用和日夜计划保留。个别应用自行缓存的图标可能需要重开应用后更新。

在 [core/defaults.toml](core/defaults.toml) 调整深浅两套材质。先用 `out=$(mktemp -d)` 创建临时目录，运行 `python3 core/generate.py --target desktop --out "$out"` 查看生成结果，再用 `python3 core/generate.py --target desktop` 更新仓库中的桌面资源。添加 `--check` 只读校验。个人配置合并发生在安装阶段，生成器只处理仓库模板。

| 参数 | 影响范围 |
| --- | --- |
| `terminal` | Konsole 配色、工具栏与标签栏 |
| `qt_menu` | Qt 菜单、Konsole 标签搜索及其滚动条。提示气泡沿用原不透明度 |
| `window`、`settings`、`calculator` | 通用应用背景、系统设置底层、KCalc。控件的 `mistOpacity` 覆盖默认值 |
| `decoration` | 原生和旧 QML 标题栏、圆角与遮罩。32 像素遮罩需留出中心，半径取 1 到 15 |
| `plasma`、`notification` | 顶栏、Dock、普通弹窗和 KRunner 共用材质。通知独立，opaque 变体共用 `opaque_opacity` |
| `selection` | 顶栏与 Dock 的选中标记、原生任务图形，浅色同时用于工作区按钮 |
| `fcitx` | 单独执行 `python3 core/generate.py --target fcitx` 更新配套包的两份 `glass.svg` |

Dock 任务跟踪与工作区、窗口切换器的选中标记在 [qt/quick/components/](qt/quick/components/) 维护。[components.py](core/components.py) 把组件和常量输出到各包的 `contents/ui`。修改共享源、[任务图形模板](plasma/tasks.svg.in) 或选中色后运行 `python3 core/generate.py --target desktop`。更新后重新登录即可加载新组件，不需要重建面板。

单独更新 Plasma 背景可运行 `python3 frames.py`，更新 Qt 样式头文件和 Konsole 配色可运行 `python3 glass.py`。修改启动画面模板、会话图标或进度条后执行 `python3 plasma/system_assets.py`。交互测试依赖 PySide6。

```sh
python3 tests/test_preferences.py
python3 tests/test_theme.py
python3 tests/test_components.py
python3 tests/test_hover.py
python3 tests/test_indicator.py
python3 tests/test_panel_indicator.py
python3 tests/test_dolphin.py
python3 tests/test_session.py
python3 tests/test_switch.py
python3 tests/test_install.py
```
