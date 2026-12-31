# 雾璃 · Mist KV

独立的 Qt Widgets 样式，由 Kvantum 渲染。与原生版共用 Plasma 面板、壁纸、窗口装饰和 KWin 模糊。常规雾璃安装器不需要 Kvantum，也不会启用或移除这个版本。

## 构建和预览

从项目根目录运行。生成器仅使用 Python 3.10+ 标准库。请将输出指向独立的构建目录，现有同名文件会被覆盖。

```bash
python3 mist/kvantum/theme.py /tmp/mist-kv-build
python3 mist/kvantum/theme.py --preview dark
python3 mist/kvantum/theme.py --preview light --workspace
```

预览需要 Qt 6 版 Kvantum 和当前源码编译的 `mist-style-preview`。优先使用用户数据目录下的 `mist-kv/bin/mist-style-preview`，也可以将本次构建的可执行文件放在 PATH 中。预览器使用临时配置，关闭后删除，不切换当前桌面主题。

## 使用主题包

将需要的主题目录复制到 `~/.config/Kvantum/`，或通过 Kvantum Manager 安装各目录。每个目录包含浅色和深色两组同名的 SVG 与 kvconfig。管理器中选择 MistKV，KDE 应用程序样式中选择 kvantum 或 kvantum-dark。全局切换会影响其他 Qt Widgets 应用，建议先通过预览器体验。原生版的应用程序样式名为 Mist。

| 主题目录 | 建议应用 | 窗口不透明度，浅色 / 深色 |
| --- | --- | --- |
| MistKV | 默认 | 73% / 67% |
| MistKVFiles | dolphin、ark、kdialog、xdg-desktop-portal-kde | 67% / 56% |
| MistKVCalc | kcalc | 63% / 50% |
| MistKVSettings | systemsettings | 63% / 51% |

通过管理器的应用分配页选用其他三个目录。以下为 Kvantum 选择器的示例。请保留已有规则。深浅色切换通过 Qt 样式名选择同目录中的对应文件。

```ini
[General]
theme=MistKV

[Applications]
MistKVFiles=dolphin, ark, kdialog, xdg-desktop-portal-kde
MistKVCalc=kcalc
MistKVSettings=systemsettings
```

单独切换 Qt 样式无需更改顶栏、Dock、图标或 KWin 设置。切换后需要重新打开应用进程。重新应用雾璃全局主题时仍会选中原生 Mist 样式。卸载前先把受影响应用改回原来的主题，再删除本次添加的四个目录。

## 差异

Kvantum 的 SVG 按钮、滚动条和进度条使用固定的冰蓝色。雾璃原生样式中的 mistSwitch 和 mistPrimary 是专用控件属性，普通应用会使用标准复选框及默认按钮状态。预览器在 KV 模式下锁定配色和透明度。Kvantum 的动画、焦点边框和菜单间距也会有差别。应用的自绘内容、Qt Quick 以及沙盒应用不一定采用 Qt Widgets 样式。

测试时将每个版本放在独立进程中。标准原生版使用 Qt 自带的 Wayland 后端，实验版另外启用了 [窗口缓冲区复用](../experiments/wayland-resize/README.md)。Mist KV 使用标准后端。
