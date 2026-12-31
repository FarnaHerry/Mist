#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Per-session trial. Never disable the stock effect in [Plugins].
set -euo pipefail
action=${1:-status}
startup=${XDG_CONFIG_HOME:-$HOME/.config}/autostart/mistcache-trial.desktop
exec 9>"${XDG_RUNTIME_DIR:?}/mistcache-switch.lock"
flock -n 9 || exit 1
fx() { timeout 5 qdbus-qt6 org.kde.KWin /Effects "org.kde.kwin.Effects.$1" "${@:2}"; }
loaded() { [[ $(fx isEffectLoaded "$1") == true ]]; }
cache() { kwriteconfig6 --file kwinrc --group MistExperiment --key Cache "$@"; }
stock() {
    if loaded mistcache; then fx unloadEffect mistcache; fi
    if ! loaded blur; then fx loadEffect blur; fi
    loaded blur && ! loaded mistcache || return 1
    cache --delete
}
case "$action" in
    status) fx loadedEffects | grep -Ex 'blur|mistcache'; exit ;;
    off) rm -f "$startup"; stock; echo 'KWin blur'; exit ;;
    login)
        rm -f "$startup"
        for i in {1..15}; do
            if loaded blur; then break; fi
            sleep 1
        done ;;
    on) ;;
    *) echo 'trial.sh on|off|status' >&2; exit 2 ;;
esac
# Check the running compositor, including plugin discovery and factory support.
info=$(timeout 5 qdbus-qt6 org.kde.KWin /KWin supportInformation)
grep -Fxq 'KWin version: 6.8.4' <<<"$info" || exit 3
[[ $(fx isEffectSupported mistcache) == true ]] || { echo 'KWin cannot load mistcache' >&2; exit 4; }
if loaded mistcache; then
    ! loaded blur || exit 5
    cache 1
    fx reconfigureEffect mistcache
else
    loaded blur || exit 6
    trap 'stock || echo "Check KWin blur" >&2' EXIT
    cache 1
    fx unloadEffect blur
    [[ $(fx loadEffect mistcache) == true ]]
    sleep .3
    loaded mistcache && ! loaded blur || exit 7
    trap - EXIT
fi
echo 'Mist cache'
