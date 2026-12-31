#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -eu
version=6.12.1
dir="${MIST_RESIZE_ROOT:-${XDG_DATA_HOME:-$HOME/.local/share}/mist-resize}/$version"
if [[ ${1:-} == --auto ]]; then
    shift
    # Limit automatic activation to the three tested system executables.
    # Never put a replacement Wayland QPA plugin on the session search path.
    case "${1:-}" in
        /usr/bin/dolphin|/usr/bin/ark|/usr/bin/kcalc) ;;
        *) exec "$@" ;;
    esac
    dir="${XDG_DATA_HOME:-$HOME/.local/share}/mist-resize/$version"
    if [[ ${MIST_RESIZE_DISABLE:-0} == 1 || -n ${QT_QPA_PLATFORM_PLUGIN_PATH:-} ||
          -n ${QT_SCALE_FACTOR:-} || -n ${QT_SCREEN_SCALE_FACTORS:-} ||
          ${XDG_SESSION_TYPE:-wayland} != wayland || ${QT_QPA_PLATFORM:-wayland} != wayland ||
          ${QT_STYLE_OVERRIDE:-Mist} != Mist || ! -f "$dir/ready" ||
          ! -f "$HOME/.local/lib/mist/qt6/plugins/styles/libmiststyle.so" ]]; then
        exec "$@"
    fi
    # A different theme or a per-app style choice takes precedence.
    read_mist_kde_setting() { /usr/bin/kreadconfig6 --file "$1" --group KDE --key "$2"; }
    case "$(read_mist_kde_setting kdeglobals LookAndFeelPackage)" in
        local.mist.light|local.mist.glass) ;;
        *) exec "$@" ;;
    esac
    [[ "$(read_mist_kde_setting kdeglobals widgetStyle)" == Mist ]] || exec "$@"
    override=$(read_mist_kde_setting "${1##*/}rc" widgetStyle) || exec "$@"
    [[ -z $override || $override == Mist ]] || exec "$@"
fi
if [[ $# -eq 0 ]]; then
    echo "Usage: $0 mist-style-preview | dolphin --new-window | ark | kcalc" >&2
    exit 2
fi
if [[ -z ${WAYLAND_DISPLAY:-} || "$(qtpaths6 --qt-version 2>/dev/null)" != "$version" ||
      ! -f $dir/platforms/libmistwayland.so || ! -f $dir/styles/libmiststyle.so ]]; then
    echo "Mist resize unavailable, using normal launcher" >&2
    exec "$@"
fi
export MIST_RESIZE_ORIGINAL_PATH="${QT_PLUGIN_PATH:-}"
export QT_PLUGIN_PATH="$dir${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
exec "$@"
