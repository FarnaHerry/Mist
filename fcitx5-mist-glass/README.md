# 薄雾玻璃 · Fcitx 5 候选框

重装前，把整个 `fcitx5-mist-glass` 文件夹或 ZIP 压缩包复制到不会被格式化的位置。重装后解压，进入包含 `install.sh` 的目录，在终端里运行以下命令。

```bash
bash install.sh
```

脚本以当前桌面用户的身份运行，无需 sudo。默认恢复横排候选、圆角、深浅色自动切换和毛玻璃背景。候选框与雾璃顶栏的透明度一致，深色为 **67%**，浅色为 **41%**，文字和选中块保持不透明。

## 重装系统后先准备什么

1. 安装 Python 3、Fcitx 5 和经典用户界面组件。当前电脑使用 Fedora KDE，以下命令列出了本机对应的软件包，包括 Rime 和中文字体。已安装的可以跳过。

   ```bash
   sudo dnf install python3 fcitx5 fcitx5-configtool fcitx5-rime google-noto-sans-cjk-vf-fonts
   ```

2. 在 KDE Wayland 的系统设置里搜索“虚拟键盘”，选择 Fcitx 5。打开 Fcitx 5 配置工具，添加中州韵（Rime）或其他中文输入法。在 KDE 系统设置里搜索“模糊”，确认桌面特效已开启。
3. 运行上面的安装命令，切换到中文输入，试打 `meihuayixia`。若当时 Fcitx 5 尚未启动，启动后生效。若外观没有更新，重新登录桌面。

**这个包只负责外观。** 它不包含雾凇拼音方案、个人词库、输入记录或快捷键。若希望保留原来的用词习惯，重装前请退出 Fcitx 5，另行私密备份 `~/.local/share/fcitx5/rime/` 和 `~/.config/fcitx5/`。如果要恢复这些旧配置，先恢复到新系统再安装主题。请勿把个人词库提交到公开仓库。

## 调整透明度

在同一个目录运行安装脚本。数字表示背景透出的百分比，范围为 0 到 100。数字越大，背景越透明。未指定的参数使用包内默认值。

| 效果 | 命令 |
| --- | --- |
| 当前效果，深色 67%、浅色 41% | `bash install.sh` |
| 原版效果，深色 40%、浅色 38% | `bash install.sh --dark 40 --light 38` |
| 字更易读，深色 25%、浅色 20% | `bash install.sh --dark 25 --light 20` |

参数只改已安装的主题。要把新透明度带到下一台电脑，可记下命令，或在独立副本中调整下文的 `fill-opacity` 后重新打包。

在完整的雾璃源码仓库中，默认底色和不透明度由 `mist/theme/defaults.toml` 的 `fcitx.dark` 和 `fcitx.light` 管理。从仓库根目录运行 `python3 mist/theme/generate.py --target fcitx` 更新两份 `glass.svg`，加 `--check` 只读校验。复制本目录后，安装和恢复无需桌面包或 TOML 文件。

## 撤销最近一次更改

```bash
bash restore.sh
```

每次实际改动都会备份受影响的文件。重复安装相同设置不会新增备份。恢复脚本每次撤销一步，如果发现文件后来又被修改，会停止并显示备份目录，避免覆盖新设置。备份默认在 `~/.local/state/fcitx5-mist-glass/`，只记录通过本包脚本做出的更改。

## 手动设置和文件位置

以下为默认路径。脚本也支持自定义的 `XDG_CONFIG_HOME`、`XDG_DATA_HOME` 和 `XDG_STATE_HOME`。

- 将包内 `themes/` 下的两个主题目录复制到 `~/.local/share/fcitx5/themes/`。
- 打开 `~/.config/fcitx5/conf/classicui.conf`，按包内的 `classicui.conf` 修改下面六项。保留其他设置，同名选项只留一个生效值。

```ini
Vertical Candidate List=False
Font="Noto Sans CJK SC 10"
Theme=mist-glass-light
DarkTheme=mist-glass-dark
UseDarkTheme=True
UseAccentColor=False
```

每个主题目录内的 `theme.conf` 控制配色和间距。`[InputPanel]` 下的 `EnableBlur=True` 请求背景模糊，`BlurMask=mask.svg` 限制模糊区域的圆角形状。实际模糊效果取决于桌面合成器和应用的候选框实现。在纯色背景上通常不明显，可在带图案的窗口上试打。

`glass.svg` 里的 `fill-opacity` 表示**不透明度**。深色主题 `mist-glass-dark` 的值为 `0.33`，对应 67% 透明度。浅色主题 `mist-glass-light` 的值为 `0.59`，对应 41% 透明度。选中块使用独立的 `focus.svg`。

手动修改后运行 `fcitx5-remote -r` 重新加载。使用安装脚本时会自动尝试重新加载，无需再执行这一步。
