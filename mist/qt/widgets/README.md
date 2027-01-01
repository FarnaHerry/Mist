# Mist Style · 原生 Qt 6 样式

Mist 是 Qt Widgets 样式插件。默认使用 Breeze 处理布局、字体、图标和未接管的绘制，缺少 Breeze 时回退到 Fusion。窗口模糊通过 KF6 WindowSystem 请求，由 KWin 执行。

## 构建和测试

需要 Python 3.11+、CMake、支持 C++20 的编译器、Qt 6 Widgets 和 QML、KDecoration3 6.8 与 KF6 CoreAddons、WindowSystem 开发包。构建前会检查桌面资源与生成头文件。修改 [主题材质](../../core/defaults.toml) 后，在本目录执行 `python3 ../../core/generate.py --target desktop`，再运行以下命令。

```sh
cmake -S ../.. -B /tmp/mist-style-build -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/mist-style-build
ctest --test-dir /tmp/mist-style-build --output-on-failure
# 安装 PySide6 和 KSvg QML 模块后可验证五档缩放的遮罩
python3 -B ../../tests/check_frame_mask.py --build /tmp/mist-style-build
QT_PLUGIN_PATH=/tmp/mist-style-build/plugins /tmp/mist-style-build/mist-style-preview
```

测试会在构建目录生成深浅外观、分栏、列表和菜单截图。启动预览程序时加上 `--workspace` 可直接打开「工具栏与分栏」，尝试展开目录、按列排序、拖动分隔条和转动旋钮。预览程序的文件、配色和透明度控件只影响本进程。

## 设置中心与个人覆盖

预览器加 `--settings` 打开设置中心。用 `--settings --test` 可离屏检查深浅草稿和重置。构建目录从相邻的 `mist-settings/` 读取后端，安装器按 [settings.files](../../settings/settings.files) 复制到用户数据目录的 `mist/settings/`。单独构建时可在临时 HOME 预览，缺少壁纸时使用渐变。实际应用 Plasma 与 Konsole 材质需要对应主题资源。

[个人覆盖](materials/preferences.cpp) 在进程首次创建 Mist 样式时读取 `mistrc` 中的整数快照，缺失或超出范围时沿用编译默认值。绘制期间不读盘。控件显式指定的不透明度优先。重新启动进程可加载新值，常规插件与 Wayland 实验副本需分别更新。详见[生效范围和备份](../../README.md#雾璃设置中心)。

## 源码和应用适配

[miststyle.cpp](miststyle.cpp) 保留插件入口、基础样式选择和 Qt 绘制分派。[materials](materials/) 解析调色板和材质，[controls](controls/) 处理控件绘制、命中区域和悬停动画，[surfaces](surfaces/) 管理窗口表面、背景恢复和模糊。新增样式源码或头文件时同步更新 [miststyle.sources](miststyle.sources)，每行一个相对路径。CMake 与安装器共用这个清单。只编译 C++17 样式和预览时可在独立构建目录加 `-DMIST_STYLE_ONLY=ON`。窗口装饰仍按完整构建使用 C++20。

[应用适配层](adapters/applications.cpp) 在创建样式时读取应用名和诊断开关。用 `MIST_DISABLE_APP_ADAPTERS=1 konsole --separate` 可在独立进程中停用应用适配。通用控件与弹出菜单继续使用 Mist，未接管的绘制交给 Breeze 或 Fusion。正常启动新进程即可恢复。不要将开关写入全局会话。

| 场景 | 接管条件 | 保留原行为的情况 |
| --- | --- | --- |
| Dolphin | 文件区、表头、滚动条容器和有父控件的状态角标按内部类型识别 | 普通树视图、其他应用中的同名控件 |
| 标准 Qt 对话框 | 对尚无窗口适配的应用，识别带原生边框的顶层 `QDialog` 及其子类，复用窗口材质和 KWin 模糊 | 普通主窗口、工具窗、无框窗口、已创建的不透明表面，以及主动设置透明、自动填充、样式表或自绘属性的对话框 |
| 对话框内的表格式结果 | `QTreeView` 显示多列表头，支持排序和整行选择，无根装饰，使用 `QAbstractTableModel` 或其一层代理。结果区和表头一起检查 | 普通树、列表、编辑器、隐藏表头、独立调色板、样式表、原生视口及自管背景 |
| Konsole 主窗口 | 应用自建透明主窗口中的工具栏和上、下文档页签 | 普通不透明窗口、侧边页签。正文、配色和模糊始终由终端管理 |
| Konsole 终端内查找 | 透明主窗口的 `Konsole::TerminalDisplay` 直属 `Konsole::IncrementalSearchBar`，开启自动填充背景时复用标签搜索的圆角底板，保留匹配和未匹配的提示色 | 不透明窗口、其他父控件、原本未自动填充的查找栏。类型或层级失配时沿用原生背景 |
| Konsole 标签搜索 | 透明主窗口直属的 StyledPanel 内有无框输入框和隐藏表头、无根装饰的树。显示时重新识别 | 普通有框输入框、其他应用中的同形面板 |
| Konsole 设置和配置方案 | KPageDialog 内的页标题、搜索容器和列表视口 | 普通对话框、其他应用的 KPageDialog |
| 系统设置和 KCalc | SettingsBase 与 KCalculator 分别选取底色。KCalcButton 只处理按钮底板 | 应用自建透明表面、已创建的不透明表面、普通按钮 |
| Ark 和文件选择器 | Ark 的 ArchiveView、支持玻璃的窗口内的 KDirOperator 文件视图及显式指定 mistFileView 的视图 | 其他列表、文本编辑器和自行绘制背景的视口 |

Qt 有时在样式初始化前就创建原生窗口。通用规则在收到 `WindowTitleChange` 时尝试提前准备透明表面，不读取标题文字。样式初始化时再次检查。若此时已创建不透明窗口，则保留原生背景。只有原有窗口适配使用更早的 `ChildAdded` 事件。

Dolphin 通过 Ctrl+Shift+F 启动的 KFind 使用上述通用规则。回归时核对空列表、排序表头、整行选择、滚动和重复搜索。用 `MIST_DISABLE_APP_ADAPTERS=1 kfind` 可在单个进程中关闭适配进行对比。

切换样式会清理事件过滤器、动画和视口标记，恢复悬停与背景属性。Qt 已创建的自有透明表面保留 `_mistAlphaSurface`，切回 Mist 时据此识别所有权。

## 用户安装

从本目录运行 `python3 ../../install.py` 可一并安装或更新深浅主题和原生插件。`python3 ../../install.py --check` 校验插件、主题资源和服务，`python3 ../../install.py --remove` 统一卸载。开发调试可独立构建上面的测试目录。

插件目录为 `~/.local/lib/mist/qt6/plugins`。Plasma 登录脚本会把路径加入 `QT_PLUGIN_PATH`。首次安装后重新登录，通过应用菜单中的「雾璃控件预览」检查效果。

## 适用范围

- Mist 绘制按钮、开关、单选和复选标记、输入框、下拉框弹层、滑块、旋钮和确定进度的进度条。多行编辑器保留应用设置的文本背景。
- 工具栏按钮、分体菜单按钮、菜单栏、标签页关闭按钮、工具箱标签、分组框、分隔条和框选区域使用统一的描边和强调色。分体按钮沿用 Qt 的点击区域和键盘操作。
- 表头使用淡色底和排序箭头。树形列表整行选中时，相邻列共享圆角底色，文字保留原来的前景色。玻璃文件视图的表头跟随列表背景。
- 预览、Dolphin、Ark、KCalc、KDialog、系统设置和 KDE 文件门户沿用已有窗口规则。其他应用的标准对话框按上表判断。窗口已创建或应用自己控制表面格式时，不强制修改。
- Konsole 顶部或底部的标签栏、翻页按钮和右侧快捷区与工具栏共用雾璃底色，终端正文继续使用 Konsole 自己的配色方案与透明度。设置和配置方案编辑窗口的标题、搜索区、侧栏和配置列表跟随深浅配色。
- Konsole 闪电按钮打开的标签搜索面板使用菜单的圆角和透明度。搜索框、结果列表和滚动条共用底色，面板内不会叠印终端文字。
- 普通 Qt 复选框保留方形标记。应用可设置 `mistSwitch=true` 使用滑动开关，或给按钮设置 `mistPrimary=true`。默认对话框按钮自动使用强调色。
- 横向和纵向滚动条的滑块默认宽 4 个逻辑像素，悬停时用 160 毫秒展开到 8 个，拖动期间保持展开。点击范围和布局尺寸不变。
- Qt Quick、GTK、Electron、自绘内容和沙盒内的控件可能沿用各自的样式。未强制覆盖应用自己的设置。
- [Wayland 窗口缩放实验](../../experiments/wayland-resize/README.md)可为 Dolphin、Ark 和 KCalc 的桌面启动项启用共享内存缓冲复用，并让符合条件的文件树保留未变化的区域。实验依赖 Qt 6.12.1 私有接口，常规安装保持系统后端。
- 浅色和深色主题都使用 `widgetStyle=Mist`。切换到其他主题后由目标主题选择样式。

## 玻璃背景

下表为背景透明度，数值越高越透。系统设置以快速设置首页为准，个别模块会绘制自己的背景。Konsole 的终端区由雾璃配色方案管理，工具栏沿用雾璃深浅两套配色，用户自选的终端配置文件保持原样。

| 区域 | 深色 | 浅色 |
| --- | --- | --- |
| Dolphin、标准对话框（含 KFind）、Ark 文件列表、KDialog、KDE 门户文件选择器 | 44% | 33% |
| KCalc 按键区底色 | 50% | 37% |
| 系统设置主内容区 | 约 40% | 约 30% |
| Konsole 终端区和顶部工具栏 | 45% | 33% |
| Plasma 桌面和上述应用的 Qt 右键菜单 | 43% | 31% |

Mist 会移除文件视口的不透明底色，保留淡色隔行区分、选中态和文字。普通视图和文本编辑器保留自己的背景。Qt 菜单按圆角轮廓请求模糊。升级样式插件后需要重开应用，重新登录可让桌面和门户一起加载新版。

KFind、Ark、KDE 文件选择器和预览中的透明树形视图与列表会复用已绘制的像素。滚动时，Qt 可以只重绘新露出的区域。雾璃先在该区域写入与窗口一致的半透明底色，再由应用绘制文件内容。表头和 Dolphin 的图形视图沿用各自的绘制方式。

## 控件和玻璃背景回归测试

安装 PySide6 后，在本目录运行以下命令。离屏测试覆盖深浅底色、选中行对比度、表头和分栏、菜单圆角、工具按钮左右布局、键盘操作、滚动条动画和拖动、Konsole 的两段工具栏及切换样式后的背景恢复。`test_file_scroll.py` 检查滚动重绘面积，并将增量绘制的像素与完整重绘逐一对比。实际模糊还需要在启用背景模糊的 KWin 会话里验证。

```sh
for test in ../../tests/widgets/test_*.py; do
    QT_PLUGIN_PATH=/tmp/mist-style-build/plugins QT_SCALE_FACTOR=2 python3 -B "$test" || break
done
```

## 窗口缩放与模糊遮罩

深浅两套主题使用原生 KDecoration3 插件 `local.mist.frame`。窗口改变宽度时，插件直接绘制标题栏，按新宽度放置按钮和居中标题。高度变化不需要重新绘制整窗装饰。圆角、轮廓和九宫格阴影由 KWin 合成。原生装饰和旧 QML 装饰的标题栏圆角默认均为 11 个逻辑像素，最大化时为 0。旧 QML 缺少原生辅助插件时额外绘制 1 像素外框。首次安装后请重新登录，让 KWin 读取用户级插件目录。

旧版 Aurorae 装饰 `local.mist.window` 仍可手动选择。它从 32 × 32 的 SVG 遮罩提取水平区间，窗口改变尺寸时只延长中间部分。常见的分数缩放会按宽高余数调整模板，最大为 35 × 35，保留右边和下边的像素取整。九宫格阴影按每个窗口的圆角半径和焦点状态复用。缺少原生模块时仍使用完整 SVG 遮罩。

已安装主题后，在本目录使用 PySide6 和 KSvg 验证不同缩放下的新旧遮罩一致性。

```sh
for ratio in 1 1.25 1.5 1.75 2; do
    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR="$ratio" python3 ../../tests/check_frame_mask.py \
        "${XDG_DATA_HOME:-$HOME/.local/share}/kwin/decorations/local.mist.window/contents/ui" || exit 1
done
```
