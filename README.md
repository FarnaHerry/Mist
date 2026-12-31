# 雾璃 · Mist

简体中文 · [English](README.en.md)　|　[实机预览](https://farnaherry.github.io/Mist/) · [下载 v0.1.1](https://github.com/FarnaHerry/Mist/releases/tag/v0.1.1) · [组件与调校](https://github.com/FarnaHerry/Mist/blob/main/mist/README.md)

雾璃是为 KDE Plasma 6 设计的玻璃桌面主题。浅色的晨光与深色的月夜共用一套布局，切换明暗时可以保留面板和固定应用。

![松屿壁纸下的浅色与深色桌面](mist/previews/modes.jpg)

- **分段顶栏**　左侧启动应用，中间显示时间，右侧保留原生系统托盘。按 Alt + 空格呼出 KRunner。
- **居中 Dock**　图标悬停时轻轻抬起。单点表示后台窗口，双点表示多个窗口，短线标出当前应用。
- **系统界面**　从窗口装饰、Alt + Tab 到音量提示、锁屏壁纸和注销界面，使用配套的颜色与图标。
- **可选应用样式**　为 Dolphin、系统设置、文件选择器和 Konsole 等提供玻璃效果，保留全局 Breeze 样式。

## 冰璃指针 · v0.1.1

![冰璃指针在浅色和深色背景下的效果](mist/previews/mist-ice.png)

深浅两套主题都默认使用冰璃。共 35 种造型，包含忙碌和后台加载动画，提供 Plasma 矢量指针和 16 档 Xcursor 位图尺寸。[在线试用六种指针](https://farnaherry.github.io/Mist/#ice) · [查看指针源码](https://github.com/FarnaHerry/Mist/tree/v0.1.1/mist/cursors)

**从 0.1.0 升级**时，在新版安装包中执行下方的安装与校验命令，然后在全局主题里重新应用雾璃，勾选「外观」中的「鼠标指针」。保留「桌面布局」未勾选，面板和固定应用就会保留。指针尺寸沿用当前设置。

## 安装

已在 Fedora KDE 45、Plasma 6.8.4 和 Wayland 下测试。其他版本的 Plasma 组件可能有差异，尤其是 KRunner。建议使用 Python 3.12 以上版本，准备好 Bash、unzip、Qt 6 的 `qtpaths6` 或 `qtpaths-qt6` 以及 KDE 6 命令行工具。背景模糊需要启用 KWin 的「模糊」特效。

下载 [Mist-0.1.1.zip](https://github.com/FarnaHerry/Mist/releases/download/v0.1.1/Mist-0.1.1.zip)，在下载目录以普通用户运行。若同时下载了同一版本的 `SHA256SUMS`，可先运行 `sha256sum -c SHA256SUMS`。

```sh
unzip Mist-0.1.1.zip
cd Mist-0.1.1/mist
python3 install.py
python3 install.py --check
```

安装程序为当前用户离线安装雾璃、Tela 图标和冰璃指针，必要时会创建 `~/.icons/MistIce` 兼容链接。若从源码安装，直接进入仓库中的 `mist/` 目录执行两条 Python 命令。以下命令也在该目录运行。

在使用 systemd 的桌面上，启用会话样式同步，然后注销并重新登录，让 Plasma 和 KRunner 加载新文件。

```sh
systemctl --user daemon-reload
systemctl --user enable --now mist-session.path
systemctl --user start mist-session.service
```

打开「系统设置 → 全局主题」，选择「雾璃（浅色）」或「雾璃（深色）」。

- 只勾选「外观」会保留已有布局。
- 要使用图中的三段顶栏和 Dock，同时勾选「桌面布局」。**这会重建面板和桌面部件，请先备份原布局和固定应用。** 布局会将 KWin 全局模糊强度设为 6/15。

### 可选的应用玻璃效果

先安装 Qt 6 版 Kvantum（Fedora 软件包为 `kvantum`），再启用应用同步并重开相关应用。

```sh
systemctl --user enable --now mist-dolphin.path
systemctl --user start mist-dolphin.service
```

## 卸载

先切换到其他全局主题和布局。如果启用了应用同步，先执行前两行，否则从第三行开始。

```sh
systemctl --user disable --now mist-dolphin.path
python3 share/mist/dolphin.py --remove --notify
systemctl --user disable --now mist-session.path
python3 share/mist/session.py --remove --notify
python3 install.py --remove
systemctl --user daemon-reload
```

安装程序会把雾璃组件移到备份目录，保留共享的 Tela 图标。卸载不会自动还原之前的面板布局。

## 介绍站

[中英文站点](https://farnaherry.github.io/Mist/) 使用 Astro 构建，由 GitHub Actions 部署到 GitHub Pages。在源码的 `site/` 目录使用 Node.js 24 和 pnpm 11 运行 `pnpm install --frozen-lockfile` 与 `pnpm dev`，访问 `/Mist/`。

## 许可

雾璃原创部分采用 [MIT](LICENSE)。窗口装饰和随附的 Tela 图标保留各自的 GPL 许可，详见[许可与署名](NOTICE.md)。
