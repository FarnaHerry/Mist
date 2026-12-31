#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
base=$PWD
inc=${KWIN_INCLUDES:-/usr/include}
q=${QT_PREFIX:-/usr}
qt=$q/include/qt6
tools=$q/lib64/qt6/libexec
mkdir -p plugins/kwin/effects/plugins
flags=()
for d in "$inc" "$inc/kwin" "$inc/KDecoration3" "$inc/KF6" "$inc"/KF6/* "$inc/qt6" "$inc"/qt6/* "$qt" "$qt"/Qt{Core,Gui,Widgets,DBus,Quick,Qml,OpenGL,Network} "$q/include/KF6/KWindowSystem";do [[ -d "$d" ]] || continue;flags+=(-I"$d"); done
cd src
echo '{"KPlugin":{"Id":"mistcache","Name":"Mist cache experiment","EnabledByDefault":false,"License":"GPL-2.0-or-later"}}' >metadata.json.stripped
/usr/libexec/kf6/kconfig_compiler_kf6 blur.kcfg blurconfig.kcfgc
"$tools"/moc "${flags[@]}" main.cpp -o main.moc
"$tools"/moc "${flags[@]}" blur.h -o moc_blur.cpp
"$tools"/rcc -name blur blur.qrc -o qrc_blur.cpp
printf '#include "blur.cpp"\n#include "main.cpp"\n#include "blurconfig.cpp"\n#include "qrc_blur.cpp"\n' >all.cpp
g++ -std=c++23 -fPIC -fvisibility=hidden -O2 -shared "${flags[@]}" all.cpp -Wl,-z,defs -l:libkwin.so.6 -l:libkdecorations3.so.6 -l:libKF6ConfigCore.so.6 -l:libKF6ConfigGui.so.6 -l:libKF6CoreAddons.so.6 -l:libQt6Core.so.6 -l:libQt6Gui.so.6 -l:libQt6Widgets.so.6 -l:libQt6DBus.so.6 -lepoxy -lxcb -o "$base/plugins/kwin/effects/plugins/mistcache.so"
