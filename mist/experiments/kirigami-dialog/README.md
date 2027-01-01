# Kirigami 全局主题确认框实验

针对系统设置全局主题页的同一个确认框比较两种实现。常规安装不启用实验。保留原版背景色、不透明度、遮罩、按钮和关闭策略。

- **KWin 原生模糊（默认实验）** 将确认框切换到 Qt Quick 的 `Popup.Window`，通过 `KWindowEffects::enableBlurBehind` 为独立的 Wayland 弹窗请求圆角模糊。窗口定位和动画由 Qt 与 KWin 共同处理，边框和阴影可能有约一个逻辑像素的偏差。
- **局部缓存（`--cached`）** 保留 `Popup.Item`。仅在确认框可见时加载 [MistBackdrop.qml](../../qt/quick/kirigami/MistBackdrop.qml)，放在原背景后方。采样源必须是页面的 GridView，且不能包含弹窗。按弹窗静止时的居中位置向外多取 32 个逻辑像素，宽高各按逻辑尺寸的一半采样。Qt Quick MultiEffect 模糊后裁掉余量，缓存输出纹理，用 Kirigami 的 ShadowedTexture 处理圆角。输入与输出两层都关闭实时更新，关闭弹窗时卸载组件。
- 缓存在尺寸、配色、网格滚动或条目数变化时重建。保留原有的入场位移，动画中不逐帧移动采样区。仅适合静态页面。异步换图、视频等仅改变像素的内容可能保持旧画面。网格空白处使用主题底色近似，并复现原版 30% 遮罩。局部模糊强度固定，不跟随 KWin。

## 试用与退出

先关闭已有的系统设置，避免复用旧进程。在仓库根目录任选一种方式启动，比较时先关闭上一个窗口。

```sh
# 方案一
python3 -B mist/experiments/kirigami-dialog/run.py
# 方案二
python3 -B mist/experiments/kirigami-dialog/run.py --cached
```

启动器只在临时目录构建插件和 Kirigami 模块副本，给新启动的系统设置进程设置 QML 导入路径。每次启动会有编译耗时。**临时目录只隔离代码，系统设置仍能写入当前账户。** 查看效果后按 Esc 或取消，勿应用桌面布局。关闭该进程再正常打开系统设置即可退出实验。

- 已验证 Fedora 45、Qt 6.12.1、Kirigami 6.33.0、KWin Wayland 6.8.4、Mist 全局主题与 Qt 样式。需要 Python 3、g++、qtpaths6、kreadconfig6、moc，以及 Qt Base、Qt Declarative 和 KWindowSystem 开发头文件。临时 SDK 可指定 `QT_HEADERS`、`KF_HEADERS` 和 `QT_MOC`。
- 方案一还需 qdbus-qt6 和 KWin 内置模糊。针对 QQuickWidget 使用实际宿主定位，依赖 Qt 私有 Wayland 定位属性。方案二需要 Qt Quick Effects，仅对 OpenGL 或 Vulkan 场景图启用，不调用私有定位接口。
- `overlay.py` 校验本机 Dialog.qml 和 qmldir 的 SHA-256，保留原文件及其许可。临时目录通过符号链接保留 Kirigami 同级模块与样式的查找路径，其他对话框类型指向上游资源。`bridge.cpp` 按进程、样式、QML 上下文和窗口识别目标。升级 Qt 或 Kirigami 后须复核。
- 会话、版本、文件校验或构建检查失败时使用普通启动方式。设置 `MIST_DISABLE_APP_ADAPTERS=1` 可跳过实验。没有修改系统文件或注册全局 QML 路径。尚未覆盖其他 Kirigami 弹窗。

## 验证记录

运行 `python3 -B mist/experiments/kirigami-dialog/test_dialog.py` 检查模块生成、回退和环境隔离。另在有 PySide6 和图形加速的测试会话运行 `python3 -B mist/experiments/kirigami-dialog/check_cache.py` 检查真实渲染。测试窗口用红蓝色块验证缓存冻结、调尺寸、关闭重开、圆角和边缘混色。

用临时 HOME、独立 D-Bus 和嵌套 KWin 对照三种启动方式，核对进程映射中的 Mist 样式与实验插件。单独开启 `WAYLAND_DEBUG=client`，方案一核对 xdg_popup 所属的 wl_surface 收到 set_blur_region，方案二核对弹窗没有创建独立窗口。截图对比背景文字、圆角和遮罩，检查 Tab、Esc、关闭、取消、勾选与重复打开。仅在隔离会话测试应用外观，保持布局选项关闭。

在隔离会话中检查了深色 100% 与 200%、浅色 150%。按 Tab、Esc、取消、右上角关闭、展开警告与详细选项均保留原有操作。点击侧栏时原版与局部缓存均会触发系统设置的未保存更改提示。在未运行 plasmashell 的隔离环境，仅应用外观可以写入临时账户的浅色配置，但旧窗口出现明暗混用，原版同样复现。完整日常会话的切换效果仍待验证。

### 两种方案对照

Intel Arc B390，3200×2080，200%，60 Hz，KWin 内置模糊强度 6。关闭协议日志、KWin 模糊缓存和缓冲复用实验。每组新开系统设置，在相同位置点击打开并按 Esc 关闭，未计编译和进程启动。各批在独立的嵌套 KWin 会话完成。CPU 为系统设置和内层 KWin 的累计 CPU 秒数，渲染计数为这两个进程去重后的 Intel xe DRM 客户端 `drm-cycles-rcs` 增量之和，取自 /proc。仅对照同一批次、同一负载。

第一批预热约 10 秒后开关 29 次，约 30.4 秒。依次为局部、KWin、原版、KWin、局部、局部、KWin。两种实验各取三轮中位数。这批实验共用的临时模块目录缺少同级组件路径，启动有 QML 注册警告。补上指向系统组件的符号链接后，两个实验的警告均消失。第二批对最终实现各重复一轮相同操作，约 30.7 秒。第三批在同一会话交叉检查修正前后版本，预热约 8 秒后开关 12 次，约 12.7 秒。

| 批次与版本 | 开关次数 | 方案 | 系统设置 CPU 秒 | KWin CPU 秒 | 合计 CPU 秒 | 合计渲染周期（百万） |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| 1，原版 | 29 | 无局部模糊 | 1.19 | 0.76 | 1.95 | 17.76 |
| 1，修正前 | 29 | KWin | 1.30 | 1.09 | 2.39 | 23.58 |
| 1，修正前 | 29 | 局部缓存 | 1.28 | 0.74 | 2.02 | 19.13 |
| 2，修正后 | 29 | KWin | 2.16 | 1.73 | 3.89 | 51.87 |
| 2，修正后 | 29 | 局部缓存 | 2.48 | 1.47 | 3.95 | 38.14 |
| 3，修正后 | 12 | 局部缓存 | 0.94 | 0.55 | 1.49 | 15.92 |
| 3，修正后 | 12 | KWin | 0.96 | 0.74 | 1.70 | 21.56 |
| 3，原版 | 12 | 无局部模糊 | 0.90 | 0.64 | 1.54 | 15.37 |
| 3，修正前 | 12 | KWin | 1.00 | 0.75 | 1.75 | 21.55 |
| 3，修正前 | 12 | 局部缓存 | 0.95 | 0.58 | 1.53 | 15.85 |
| 3，修正后 | 12 | KWin | 0.95 | 0.74 | 1.69 | 21.42 |
| 3，修正后 | 12 | 局部缓存 | 1.03 | 0.56 | 1.59 | 15.74 |

- 局部缓存把部分渲染工作移入应用。最终版 29 次开关时两个方案合计 CPU 时间相近，局部缓存的合计渲染周期少约 26%。各批绝对开销有波动，无法认定有稳定的 CPU 优势。渲染周期不能直接换算成整机功耗、打开延迟或帧率。
- 第二批首次打开前后，系统设置 PSS 增量为 KWin 7.82 MiB、局部缓存 2.93 MiB。各进程起点不同，PSS 也不包含所有显存分配。两者静置 2 秒均未测到 CPU 时间或渲染周期增长。未验证长期占用、120 Hz、帧间隔、动态背景或多屏。
- 局部缓存与原版的对照截图差异只出现在弹窗内，底层缩略图仍有少量色块。KWin 模糊更均匀，弹窗上下边缘略宽。两种效果的模糊半径没有精确匹配，以上结果比较各自当前实现的整体成本。

### 早期 KWin 单项短测

短测使用 Intel Arc B390、60 Hz、内置模糊强度 6，未开启模糊缓存或缓冲复用实验。关闭协议日志，预热后每组用约 8.4 秒完成 8 次点击打开和 Esc 关闭。表内为系统设置与嵌套 KWin 的累计用户态和内核态 CPU 秒数，读取自 /proc，未计编译和启动。

| 分辨率与缩放 | 原版应用 + KWin | 实验应用 + KWin |
| --- | --- | --- |
| 1600×1040，100%，先实验 | 0.31 + 0.21 | 0.37 + 0.32 |
| 1600×1040，100%，先原版 | 0.32 + 0.20 | 0.37 + 0.31 |
| 3200×2080，200% | 0.32 + 0.18 | 0.36 + 0.31 |

200% 下实验进程首次打开前后 PSS 从 115.60 增至 125.84 MiB，重复开关后 125.87 MiB。不同进程起点有差异，无法据此推断固定内存开销。静置 2 至 3 秒未测到 CPU 计时增长。另在 150% 下检查浅色画面。未测 GPU 负载、帧间隔、120 Hz、多屏、动态背景或长期内存变化。

## English

Opt-in previews for the System Settings global theme confirmation dialog. Close any running System Settings instance before each run. From the repository root, use `python3 -B mist/experiments/kirigami-dialog/run.py` for KWin blur in a separate popup or append `--cached` for local blur in the original inline dialog. The latter caches a downsampled grid crop and the blurred output until geometry, color, scrolling or item count changes. It uses a fixed blur strength and may show stale images on dynamic pages.

Requires Mist on KWin Wayland, the tested Qt 6.12.1 and Kirigami 6.33.0 files, Python 3, g++, qtpaths6, kreadconfig6, moc and development headers for Qt Base, Qt Declarative and KWindowSystem. The KWin mode also needs qdbus-qt6 and built-in blur and uses private Qt positioning hints. Cached mode needs Qt Quick Effects and an OpenGL or Vulkan scene graph. The launcher builds a temporary plugin on each run and falls back to normal startup on preflight or build failure. Set `MIST_DISABLE_APP_ADAPTERS=1` to bypass it. The optional rendering check `check_cache.py` needs PySide6.

Only the code is temporary. Applying settings can still change your desktop. Cancel the dialog, close System Settings and launch it normally to exit the preview. No system files or global import paths are changed.
