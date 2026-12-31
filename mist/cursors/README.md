# 冰璃 · Mist Ice

冰璃是雾璃深色与浅色主题的默认指针。它使用「霜白」的圆角轮廓和「冰帆」的冰蓝折面。默认箭头的热点位于尖端。

## 安装

在 `mist/` 目录运行 `python3 install.py` 即可离线安装。应用雾璃的外观时勾选鼠标指针即可启用冰璃，原有指针尺寸会保留。要单独切换指针，可运行 `plasma-apply-cursortheme --size 24 MistIce`，将 24 换成自己使用的逻辑像素尺寸。

## 重新生成发行文件

仅开发时需要 Python 3、PyGObject、PyCairo、librsvg、libXcursor、GNU tar 和 xz。构建器同时生成 Plasma 矢量指针和 Xcursor 位图。下面的命令在 `mist/` 目录执行。

```sh
out=$(mktemp -d)
python3 cursors/build.py "$out"
python3 cursors/check.py "$out/MistIce"
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
    --mode=u+rwX,go+rX,go-w -cJf vendor/MistIce.tar.xz -C "$out" MistIce
sha256sum vendor/MistIce.tar.xz
```

更新 `install.py` 中冰璃的 SHA-256 后，再使用 `python3 install.py` 和 `python3 install.py --check` 验证安装。发行包须包含 `vendor/MistIce.tar.xz`。

## 检查

`check.py` 通过 libXcursor 读回全部尺寸与动画帧，检查热点、延时、矢量元数据和别名。在 Dolphin 中依次测试文件名编辑、链接、拖动文件和窗口边缘缩放。浏览器中设置了自定义光标的页面会覆盖系统指针。
