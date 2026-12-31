# SPDX-License-Identifier: GPL-2.0-or-later
set -eu
[[ "$PWD" == "$BASE" && "$HOME" == "$BASE/home" ]] || exit 1
set -o pipefail
export MIST_CACHE_TRACE=1
args=(--no-global-shortcuts)
if [[ $TASK == multi ]]; then args=(--output-count 2); fi
kwin_wayland --virtual --no-lockscreen "${args[@]}" --width 3120 --height 2080 --socket bench >kwin.log 2>&1 &
p=$!
trap 'kill "$p" 2>/dev/null || true;wait "$p" || true' EXIT
export WAYLAND_DISPLAY=bench QT_QPA_PLATFORM=wayland
sleep 1
dbus-update-activation-environment WAYLAND_DISPLAY QT_QPA_PLATFORM
kscreen-doctor output.1.scale.2; sleep .4
if [[ $TASK == fast || $TASK == stress ]]; then
    kscreen-doctor output.1.addCustomMode.3120.2080.120000.reduced
    sleep .3
    kscreen-doctor output.1.mode.2
    sleep .4
elif [[ $TASK == multi ]]; then
    kscreen-doctor output.2.scale.1.5 output.2.position.1560,0
    sleep .4
fi
qdbus-qt6 org.kde.KWin /KWin supportInformation >kwin.info
grep -iE 'Geometry:|scale:|refresh|compositing type|OpenGL renderer|blur' kwin.info
if [[ $TASK == fast || $TASK == stress ]]; then grep -Eq 'Refresh Rate: (119|120)[0-9]{3}' kwin.info; fi
effects=$(qdbus-qt6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects | grep -Ex 'mistcache|blur')
if [[ $TASK == swap ]]; then test "$effects" = blur; else test "$effects" = mistcache; fi
export KPID=$p QT_QPA_PLATFORMTHEME=kde

/usr/libexec/kactivitymanagerd >activity.log 2>&1 &
sleep .35
plasmashell --no-respawn >plasma.log 2>&1 &
export SPID=$!
trap 'kill "$SPID" "$p" 2>/dev/null || true;wait "$p" || true' EXIT
sleep 4
qdbus-qt6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print(panels().length+"-"+desktops().length);for(const panel of panels())print(panel.location+panel.height+panel.widgets().map(x=>x.type))'
case "$TASK" in
    multi|media|swap)
        timeout 240 python3 -u "$TASK.py" "$TASK"
        python3 validate.py "$TASK"
        exit ;;
esac
timeout 240 taskset -c "${MIST_CPU:-8}" python3 "$BASE/workload.py" "$TASK"
