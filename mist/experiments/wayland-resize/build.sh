#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Standalone Fedora experiment. No files go on Qt's default search path.
set -euo pipefail
cd -- "$(dirname -- "$0")"
version=6.12.1
[[ "$(qtpaths6 --qt-version)" == "$version" ]] || { echo "Requires Qt $version" >&2; exit 1; }
out="${MIST_RESIZE_ROOT:-${XDG_DATA_HOME:-$HOME/.local/share}/mist-resize}/$version"
q=${QT_HEADERS:-$(qtpaths6 --query QT_INSTALL_HEADERS)}
p=${QT_PRIVATE_HEADERS:-$q}
moc=${QT_MOC:-$(qtpaths6 --query QT_INSTALL_LIBEXECS)/moc}
mkdir -p "$out"/{platforms,styles}
tmp=$(mktemp -d "$out/.build.XXXXXXXX")
trap 'rm -r -- "$tmp"' EXIT
includes=(-I"$q" -I"$p" -I"$p/.." -I"$tmp")
for module in QtCore QtGui QtWidgets QtWaylandClient QtWaylandGlobal; do
    includes+=(-I"$q/$module" -I"$p/$module/$version" -I"$p/$module/$version/$module")
done
# Use the same C++17 target, automoc and offscreen preview as the desktop package.
cmake -S ../../style -B "$tmp/style" -DMIST_STYLE_ONLY=ON \
    -DMIST_REQUIRED_QT_VERSION="$version" -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON
cmake --build "$tmp/style" --parallel 2
ctest --test-dir "$tmp/style" --output-on-failure
mv "$tmp/style/plugins/styles/libmiststyle.so" "$tmp/"

# Only the Wayland store needs Qt private headers and C++20.
"$moc" "${includes[@]}" pool.cpp -o "$tmp/pool.moc"
"${CXX:-g++}" -shared -fPIC -O2 -std=c++20 -Wl,-z,defs "${includes[@]}" pool.cpp \
    -l:libQt6Widgets.so.6 -l:libQt6Gui.so.6 -l:libQt6Core.so.6 \
    -l:libQt6WaylandClient.so.6 -l:libwayland-client.so.0 -o "$tmp/libmistwayland.so"
# Keep the final renames on one filesystem, including when /tmp is tmpfs.
# Validate that all relocations resolve before enabling the new binaries.
for lib in "$tmp"/*.so; do
    result=$(/usr/bin/ldd -r "$lib" 2>&1)
    if [[ $result == *"undefined symbol"* || $result == *"not found"* ]]; then
        echo "$result" >&2
        exit 1
    fi
done
if [[ -f "$out/ready" ]]; then mv "$out/ready" "$tmp/previous"; fi
mv -f "$tmp/libmistwayland.so" "$out/platforms/"
mv -f "$tmp/libmiststyle.so" "$out/styles/"
printf '%s\n' "$version" >"$out/ready"
printf 'Built private plugins in %s\n' "$out"
