#!/usr/bin/env python3
"""Build the standalone Mist Ice cursor set for Plasma and Xcursor."""
import argparse
import json
from pathlib import Path
import struct
import sys

import cairo
import gi

gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg

THEME = "MistIce"
SIZES = (16, 20, 24, 28, 32, 36, 40, 44, 48, 56, 64, 72, 80, 96, 120, 128)
EDGE = "#f6feff"
DARK = "#1554aa"
GLASS = "url(#glass)"
ICE = "url(#ice)"
DEFS = """<defs>
<linearGradient id="glass" gradientUnits="userSpaceOnUse" x1="12" y1="3" x2="26" y2="37">
<stop offset="0" stop-color="#99f8ff"/><stop offset="0.53" stop-color="#339eff"/><stop offset="1" stop-color="#2342d5"/>
</linearGradient>
<linearGradient id="ice" gradientUnits="userSpaceOnUse" x1="7" y1="5" x2="17" y2="33">
<stop offset="0" stop-color="#58e5ff"/><stop offset="0.55" stop-color="#218cff"/><stop offset="1" stop-color="#1442cb"/>
</linearGradient>
</defs>"""
CONTOUR = ("M6 4.7Q5.9 2.1 8.2 3.6L32.1 20.8Q34.6 22.8 31.3 23.3L22.8 24.1"
           "L27.4 33.5Q28 35 26.6 35.7L22.8 37.4Q21.3 38.1 20.6 36.5L16 27.1"
           "L9.1 33.3Q6.9 35.4 6.8 32.2Z")
HAND = ("M11.2 20.5V6.4a3 3 0 0 1 6 0v9.3c.7-3.8 5.3-3.6 5.7.6.8-3.1 5.2-2.3 "
        "5.6 1.8 1.6-2.7 5.8-1.1 5.7 2.5v4.1q0 5.1-3.4 9.7l-.7 2H14.5l-1.4-3.2"
        "L4.4 22.3c-2.2-3 1.6-6.4 4.2-4Z")


def svg(art):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" '
            'viewBox="0 0 40 40" stroke-linecap="round" stroke-linejoin="round">\n'
            + DEFS + '\n' + art + '\n</svg>\n').encode()


def path(d, color, opacity=1):
    return f'<path d="{d}" fill="{color}" fill-opacity="{opacity}"/>'


def line(d, color, width):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def circle(x, y, r, fill, stroke="none", width=0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def group(transform, art):
    return f'<g transform="{transform}">{art}</g>'


def rotate(art, angle):
    return group(f'rotate({angle} 20 20)', art)


def stroke(d, width=2.65):
    return line(d, DARK, width+3.3) + line(d, EDGE, width+2.5) + line(d, ICE, width)


def facet(d, inner, edge=1.6):
    return line(d, DARK, edge+.85) + path(d, GLASS) + inner + line(d, EDGE, edge)


def arrow(small=False):
    # Inscribed facets keep the same silhouette with or without SVG clipping support.
    return facet(CONTOUR, (
        path("M6.3 4 17 21 7.4 33.8Z", "#1769ef")
        + path("M6.5 3.8 32.5 22.1 17 21Z", "#b7ffff", .55)
        + path("M6.4 4.1 10 26 17 21Z", "#88efff", .6)
        + path("M7.4 33.7 17 21 32.5 22.3 22.5 24 16 26.8Z", "#103eb9", .67)
        + path("M16 26.8 17 21 25.4 36 21.4 36.9Z", "#438bff")
        + path("M17 21 22.5 24 27.1 34.7 25.4 36Z", "#143ec2")
        + ("" if small else path("M17 21 24.4 36.2 20.7 30Z", "#d6ffff", .5))
        + line("M6.5 3.8 17 21 32.4 22.4M17 21 7.5 33.3", "#ecffff", 1.12 if small else .82)
        + line("M17 21 25.3 36", "#a0eaff", .85 if small else .62)
    ), 1.85 if small else 1.6)


def hand(shape, seams):
    return facet(shape, (
        path("M6 20 20 25 15 35Z", "#96e7ff", .6)
        + path("M20 25 33.6 20.5 30 35.7Z", "#1547d7", .64)
        + line("M6 20 20 25 33.6 20.5M20 25 15 35", "#dcffff", .85)
        + line(seams, EDGE, 1.6)
    ))


def spinner(frame):
    colors = ("#80faff", "#58eaff", "#39d4ff", "#19b7ff",
              "#1196ff", "#1374ff", "#1857f3", "#243ad1")
    diamond = "M20 3 23.7 8 20 13 16.3 8Z"
    return "".join(rotate(path(diamond, color)+line(diamond, EDGE, 1.1), j*45+frame*15)
                   for j, color in enumerate(colors))


def badge(mark):
    return (circle(29.5, 29.5, 9, "#115ace", DARK, 2.4)
            + circle(29.5, 29.5, 9, ICE, EDGE, 1.6)
            + line(mark, EDGE, 2.1))


def designs(small=False):
    """Map canonical names to (hotspot, SVG frames) on a 40-unit grid."""
    result = {}

    def add(name, art, hot=(20, 20)):
        result[name] = (hot, [art] if isinstance(art, str) else art)

    tip = (6, 3)
    base = arrow(small)
    add("default", base, tip)
    add("right_ptr", group("translate(40 0) scale(-1 1)", base), (34, 3))
    add("center_ptr", group("translate(20 3) rotate(26) translate(-6 -3)", base), (20, 3))
    add("pointer", hand(HAND, "M17.2 15v4m5.7-3v3.7m5.6-2v3"), (14, 4))
    add("grab", hand("M11 20 8 9Q8 4 13 7L16 16 15 5Q17 1 20 5L21 15 23 6Q26 3 28 7L27 17"
                     " 31 10Q35 8 35 13L33 26 30 36H15L5 23Q2 17 7 18Z",
                     "M16 15V18M21 14V17M27 16V19"))
    add("grabbing", hand("M10 20V14Q12 9 16 12Q19 7 23 11Q27 9 29 14Q35 12 34 20"
                         "L33 27 30 35H15L5 23Q3 17 8 18Z", "M16 12V18M23 11V17M29 14V19"))
    text = stroke("M13 5H27M20 5V35M13 35H27", 2.8)
    add("text", text)
    add("vertical-text", rotate(text, 90))
    horizontal = "M4 20H36M9 15 4 20 9 25M31 15 36 20 31 25"
    vertical = "M20 4V36M15 9 20 4 25 9M15 31 20 36 25 31"
    add("move", stroke(horizontal + vertical, 2.55))
    for name, angle in (("ew-resize", 0), ("ns-resize", 90), ("nwse-resize", 45), ("nesw-resize", -45)):
        add(name, rotate(stroke(horizontal), angle))
    split = stroke("M20 6V34M5 20H14M10 15 5 20 10 25M26 20H35M30 15 35 20 30 25")
    add("col-resize", split)
    add("row-resize", rotate(split, 90))
    for name, angle, point in (("up-arrow", 0, (20, 5)), ("right-arrow", 90, (35, 20)),
                               ("down-arrow", 180, (20, 35)), ("left-arrow", 270, (5, 20))):
        add(name, rotate(stroke("M20 35V5M10 15 20 5 30 15"), angle), point)
    add("cell", stroke("M5 20H35M20 5V35"))
    add("crosshair", stroke("M4 20H14M26 20H36M20 4V14M20 26V36", 1.75)
        + circle(20, 20, 1.45, DARK, EDGE, .75))
    add("not-allowed", circle(20, 20, 14, "none", EDGE, 7) + line("M10 10 30 30", EDGE, 7)
        + circle(20, 20, 14, "none", GLASS, 3.7) + line("M10 10 30 30", GLASS, 3.7))
    add("x-cursor", stroke("M9 9 31 31M9 31 31 9", 4))
    add("pirate", facet("M12 28C-1 17 10 4 20 4S41 17 28 28V35H12Z",
                        circle(14, 18, 3, EDGE)+circle(26, 18, 3, EDGE)
                        +line("M17 30V35M23 30V35", EDGE, 2)))
    pencil = facet("M4 36 7 25 28 4Q36 3 36 12L15 33Z",
                   path("M5 35 31 9 35 12 15 32Z", "#103eb9", .55)
                   + line("M7 25 15 33M24 8 32 16", EDGE, 1.6))
    add("pencil", pencil, (4, 36))
    add("color-picker", stroke("M5 35 25 15M17 11 29 23", 3)
        + line("M24 16 31 9", EDGE, 12) + line("M24 16 31 9", ICE, 9), (5, 35))
    for name, sign in (("zoom-in", "M16 11V21"), ("zoom-out", "")):
        add(name, stroke("M25 25 35 35", 4) + circle(16, 16, 12, "none", EDGE, 6)
            + circle(16, 16, 12, "none", ICE, 3.5) + stroke("M11 16H21"+sign, 1.9), (16, 16))
    mini = group("translate(6 3) scale(.78) translate(-6 -3)", base)
    for name, mark in {
        "copy": "M25 29.5H34M29.5 25V34",
        "alias": "M26 33 33 26M26 26H33V33",
        "help": "M26.5 27C26.5 23 33 23 33 27Q33 29 30 30V31M30 34v.1",
        "context-menu": "M25 26H34M25 29.5H34M25 33H34",
        "no-drop": "M25 25 34 34",
    }.items():
        add(name, mini + badge(mark), tip)
    add("wait", [spinner(i) for i in range(24)])
    add("progress", [mini + group("translate(18 18) scale(.55)", spinner(i)) for i in range(24)], tip)
    return result


# Symbolic names used by Qt, GTK, Wayland and older X11 clients.
ALIASES = {
    "default": "arrow left_ptr top_left_arrow wayland-cursor wayland_cursor default_arrow",
    "right_ptr": "right-arrow-pointer top_right_arrow",
    "pointer": "hand hand1 hand2 pointing_hand pointing-hand pointer_hand "
               "9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106",
    "grab": "openhand open_hand open-hand",
    "grabbing": "closedhand closed_hand closed-hand dnd-move dnd-none drag "
                "4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff",
    "text": "xterm ibeam i-beam IBeam",
    "vertical-text": "vertical_text",
    "progress": "left_ptr_watch half-busy half_busy working 00000000000000020006000e7e9ffc3f "
                "08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599",
    "wait": "watch busy clock",
    "move": "fleur size_all size-all all-scroll all_scroll",
    "ew-resize": "left_side right_side e-resize w-resize size_hor size-hor sb_h_double_arrow h_double_arrow",
    "ns-resize": "top_side bottom_side s-resize n-resize size_ver size-ver sb_v_double_arrow v_double_arrow "
                 "00008160000006810000408080010102",
    "nwse-resize": "top_left_corner bottom_right_corner nw-resize se-resize size_fdiag size-fdiag",
    "nesw-resize": "top_right_corner bottom_left_corner ne-resize sw-resize size_bdiag size-bdiag",
    "col-resize": "split_h split-h",
    "row-resize": "split_v split-v",
    "copy": "dnd-copy drag-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 "
            "b66166c04f8c3109214a4fbd64a50fc8",
    "alias": "dnd-link link drag-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f "
             "a2a266d0498c3104214a47bd64ab0fc8",
    "help": "left_ptr_help whats_this question_arrow 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b",
    "not-allowed": "circle crossed_circle forbidden 03b6e0fcb3499374a867c041f52298f0",
    "no-drop": "dnd-no-drop no_drop",
    "crosshair": "cross tcross cross_reverse diamond_cross",
    "cell": "plus",
    "x-cursor": "X_cursor X-cursor",
    "pencil": "draft",
    "color-picker": "color_picker eyedropper",
    "context-menu": "context_menu",
    "zoom-in": "zoom_in",
    "zoom-out": "zoom_out",
}


def render(handle, size):
    # Cairo and Xcursor both store premultiplied ARGB. Files are little endian.
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    viewport = Rsvg.Rectangle()
    viewport.width = viewport.height = size
    handle.render_document(cairo.Context(surface), viewport)
    surface.flush()
    data = bytes(surface.get_data())
    if sys.byteorder == 'big':
        import array
        pixels = array.array('I', data)
        pixels.byteswap()
        data = pixels.tobytes()
    return data


def xcursor(frames, small_frames, hot, delay):
    image_type = 0xfffd0002
    count = len(SIZES) * len(frames)
    table = bytearray(struct.pack("<4sIII", b"Xcur", 16, 0x10000, count))
    offset = len(table) + 12 * count
    chunks = bytearray()
    normal, small = [[Rsvg.Handle.new_from_data(f) for f in group] for group in (frames, small_frames)]
    for size in SIZES:
        x, y = ((v*size+20)//40 for v in hot)
        for handle in (small if size <= 28 else normal):
            table.extend(struct.pack("<III", image_type, size, offset + len(chunks)))
            chunks.extend(struct.pack("<9I", 36, image_type, size, 1, size, size, x, y, delay))
            chunks.extend(render(handle, size))
    return table + chunks


def build(parent):
    root = parent / THEME
    root.mkdir(parents=True, exist_ok=False)
    raster = root / "cursors"
    vector = root / "cursors_scalable"
    raster.mkdir()
    vector.mkdir()
    (root / "index.theme").write_text(
        "[Icon Theme]\nName=Mist Ice\nName[zh_CN]=冰璃 · Mist Ice\n"
        "Comment=Faceted blue glass cursors for Mist\nComment[zh_CN]=雾璃的冰蓝玻璃指针\n"
        "Inherits=breeze_cursors\n", encoding="utf-8")
    small = designs(True)
    for name, (hot, art) in designs().items():
        directory = vector / name
        directory.mkdir()
        entries = []
        frames = [svg(item) for item in art]
        delay = 48 if len(frames) > 1 else 0
        for i, data in enumerate(frames):
            filename = f"{name}-{i:02}.svg"
            (directory / filename).write_bytes(data)
            entry = dict(filename=filename, hotspot_x=hot[0], hotspot_y=hot[1], nominal_size=40)
            if delay:
                entry['delay'] = delay
            entries.append(entry)
        (directory / "metadata.json").write_text(json.dumps(entries, indent=2) + "\n")
        (raster / name).write_bytes(xcursor(frames, [svg(f) for f in small[name][1]], hot, delay))
    for name, aliases in ALIASES.items():
        for folder in (vector, raster):
            for alias in aliases.split():
                (folder / alias).symlink_to(name)
    print(f"{root}: {len(small)} shapes, {len(list(raster.iterdir()))} names, {len(SIZES)} sizes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Parent directory for a new MistIce folder")
    build(parser.parse_args().output)
