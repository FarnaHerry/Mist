#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
upstream=$(realpath "${1:?Supply the source root of KWin 6.8.4}")
mode=${2:-both}
case $mode in bench|visual|both|smoke|fast|stress|multi|media|swap) ;; *) exit 2;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/mist-cache.XXXXXXXX")
echo "Test directory $work"
cp -r "$upstream/src/plugins/blur" "$work/src"
cp "$here"/{session.sh,counts.py,place.js,workload.py,validate.py,multi.py,media.py,swap.py,trial.sh} "$work/"
cd "$work"
(
    cd src
    sha256sum -c <<'HASH'
9251ae13c68924a79f623dbf50421dc48efba44b0def822b05fb7f3985499069  blur.cpp
c7baa5bd6bf12d042960435eed3435873b31ab001c388d2716658806d139597c  blur.h
HASH
    git apply "$here/cache.patch"
)
bash "$here/build.sh"
export BASE=$work MODE=Mist REAL=$HOME
export QT_PLUGIN_PATH="$work/plugins:$HOME/.local/lib/mist/qt6/plugins"
unset WAYLAND_DISPLAY DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS SESSION_MANAGER QT_STYLE_OVERRIDE QT_SCALE_FACTOR QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM QML_IMPORT_PATH QT_WAYLAND_RECONNECT KDE_APPLICATIONS_AS_SCOPE
export HOME="$work/home" XDG_CONFIG_HOME="$work/home/.config" XDG_RUNTIME_DIR="$work/run" XDG_DATA_HOME="$work/home/.local/share" XDG_STATE_HOME="$work/home/.local/state" XDG_CACHE_HOME="$work/cache" XDG_CONFIG_DIRS=/etc/xdg GSETTINGS_BACKEND=memory XDG_DATA_DIRS=/usr/local/share:/usr/share
export XDG_CURRENT_DESKTOP=KDE XDG_SESSION_TYPE=wayland
mkdir -p "$XDG_CONFIG_HOME" "$XDG_RUNTIME_DIR" "$XDG_DATA_HOME" "$HOME/Desktop"
chmod 700 "$XDG_RUNTIME_DIR"
for x in plasma/{desktoptheme/mist-glass,look-and-feel/local.mist.glass,layout-templates/local.mist.{top,dock},plasmoids/local.mist.{floating,hover,indicators}} icons/{Tela,Tela-dark,MistIce,hicolor/scalable/apps/mist-launcher-symbolic.svg} kwin/decorations/local.mist.window wallpapers/MistTide; do
    mkdir -p "$XDG_DATA_HOME/$(dirname "$x")"
    ln -s "$REAL/.local/share/$x" "$XDG_DATA_HOME/$x"
done
cp /usr/share/color-schemes/BreezeDark.colors "$XDG_CONFIG_HOME/kdeglobals"
printf '\n[KDE]\nwidgetStyle=Mist\nLookAndFeelPackage=local.mist.glass\n[Icons]\nTheme=Tela-dark\n' >>"$XDG_CONFIG_HOME/kdeglobals"
printf '[Theme]\nname=mist-glass\n' >"$XDG_CONFIG_HOME/plasmarc"
printf '[Mouse]\ncursorTheme=MistIce\n' >"$XDG_CONFIG_HOME/kcminputrc"
printf '[General]\nLastSeenVersion=6.8.4\n' >"$XDG_CONFIG_HOME/plasma-welcomerc"
cat >"$XDG_CONFIG_HOME/kwinrc" <<'INI'
[Plugins]
blurEnabled=false
mistcacheEnabled=true
[Effect-blur]
BlurStrength=6
NoiseStrength=0
[org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=local.mist.window
INI
tasks=("$mode")
if [[ $mode == both ]]; then tasks=(bench visual); fi
if [[ $mode == swap ]]; then
    sed -i 's/blurEnabled=false/blurEnabled=true/; /mistcacheEnabled=true/d' "$XDG_CONFIG_HOME/kwinrc"
fi
for task in "${tasks[@]}"; do
    if [[ $mode == both || $mode == "$task" ]]; then
        TASK=$task OUT="$work/$task.jsonl" dbus-run-session -- bash session.sh >"$task.log" 2>&1 || { tail -20 "$task.log"; exit 1; }
        cp kwin.log "$task.trace"
        if [[ $task == visual ]]; then python3 validate.py; fi
    fi
done
