#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate the optional Mist KV families. No third-party theme assets."""
import argparse
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

# Window alpha, not transparency. Keep in sync with qt/widgets/miststyle.cpp.
FAMILIES = {
    "MistKV": (.73, .67),
    "MistKVFiles": (.67, .56),
    "MistKVCalc": (.63, .50),
    "MistKVSettings": (.63, .51),
}
STATES = ("normal", "focused", "pressed", "toggled")


def tile(name, r, color, opacity, border=None, stroke=0):
    """Nine slices. Each corner has a real inside arc and a 1 px outside edge."""
    yield f'<rect id="{name}" width="12" height="12" fill="{color}" fill-opacity="{opacity}"/>'
    for side, rotation in zip(("top", "right", "bottom", "left"), (0, 90, 180, 270)):
        edge = f'<rect width="12" height="1" fill="{border}" fill-opacity="{stroke}"/>' if border else ""
        yield (f'<g id="{name}-{side}" transform="rotate({rotation})">'
               f'<rect width="12" height="{r}" fill="{color}" fill-opacity="{opacity}"/>{edge}</g>')
    for side, rotation in zip(("topleft", "topright", "bottomright", "bottomleft"), (0, 90, 180, 270)):
        arc = f'M0 {r}A{r} {r} 0 0 1 {r} 0'
        edge = (f'<path d="{arc}v1A{r-1} {r-1} 0 0 0 1 {r}Z" '
                f'fill="{border}" fill-opacity="{stroke}"/>') if border else ""
        yield (f'<g id="{name}-{side}" transform="rotate({rotation})">'
               f'<path d="{arc}V{r}Z" fill="{color}" fill-opacity="{opacity}"/>{edge}</g>')


def generate(dark, family):
    ink, panel, accent, on, edge, disabled = (
        ("#eff6ff", "#122033", "#84d5ff", "#062841", "#c7e4ff", "#8293a7")
        if dark else ("#102c43", "#f1f9ff", "#036eae", "#ffffff", "#274962", "#8296a3")
    )
    selection = ("#3daee9" if dark else "#2980b9") if family=="MistKVFiles" else accent
    line = .22 if dark else .23
    field = ("#020f20", .239) if dark else ("#ffffff", .608)
    button = ("#c6e2ff", .102) if dark else ("#ffffff", .51)
    glass = FAMILIES[family][dark]
    svg = [f'<rect id="glass-normal" width="32" height="32" fill="{panel}" fill-opacity="{glass}"/>']
    sections = {}

    def section(name, **options):
        sections[name] = {k.replace("__", "."): str(v).lower() if isinstance(v, bool) else v
                          for k, v in options.items()}

    section("%General", author="Mist", comment=f"雾璃 · {family}", composite=True,
            translucent_windows=True, blurring=True, popup_blurring=True, reduce_window_opacity=0,
            animate_states=True, respect_DE=True, group_toolbar_buttons=False,
            remove_extra_frames=True, toolbar_icon_size=20, toolbar_interior_spacing=4,
            button_icon_size=16, small_icon_size=16, menu_shadow_depth=0, tooltip_shadow_depth=0,
            spread_menuitems=True, menu_separator_height=6, menu_blur_radius=8,
            check_size=18, slider_width=6, slider_handle_width=18, slider_handle_length=18,
            scroll_width=8, scroll_min_extent=32, scroll_arrows=False, transient_scrollbar=True,
            splitter_width=6, left_tabs=True, attach_active_tab=False, joined_inactive_tabs=False,
            inline_spin_indicators=True, inline_spin_separator=False,
            spread_progressbar=True, progressbar_thickness=7, combo_as_lineedit=True, combo_menu=True, spin_button_width=22,
            layout_spacing=6, layout_margin=9, groupbox_top_label=True)
    section("Hacks", transparent_dolphin_view=True, transparent_ktitle_label=True, blur_translucent=True)
    section("GeneralColors", window__color=panel, base__color=panel+"00",
            alt__base__color=ink+"0e", button__color=panel,
            highlight__color=selection, inactive__highlight__color=selection,
            text__color=ink, window__text__color=ink, button__text__color=ink,
            disabled__text__color=disabled, tooltip__text__color=ink,
            highlight__text__color=on, link__color=accent, link__visited__color=accent,
            progress__indicator__text__color=ink)
    section("WindowTranslucent", interior=True, interior__element="glass", frame=False)
    text = {f"text__{state}__color": ink for state in ("normal", "focus", "press", "toggle")}
    for key in ("Toolbar", "MenuBar", "StatusBar", "TabBarFrame", "TabFrame", "Dock", "DockTitle",
                "ScrollbarGroove", "GenericFrame"):
        section(key, frame=False, interior=False, text__bold=False, **text)

    section("Splitter", frame=False, interior=False, indicator__size=0, indicator__element="none")
    section("Focus", frame=True, interior=False, frame__element="outline", frame__top=2,
            frame__bottom=2, frame__left=2, frame__right=2)
    svg.extend(tile("outline", 2, accent, 0, accent, .9))

    def control(key, element, radius, paint, margin=0, **extra):
        section(key, frame=True, frame__element=element, frame__top=radius, frame__bottom=radius,
                frame__left=radius, frame__right=radius, frame__expansion=0, interior=True,
                interior__element=element, text__bold=False, text__margin=margin, text__iconspacing=5,
                **text, **extra)
        for state, spec in zip(STATES, paint, strict=True):
            svg.extend(tile(f"{element}-{state}", radius, *spec))

    active = [(accent, .32, accent, .57), (accent, .20, accent, .57)]
    flat = (ink, 0)
    control("PanelButtonCommand", "key", 8, [(*button, edge, line), (accent, .16, accent, .54), *active],
            indicator__element="arrow", indicator__size=10)
    svg.extend(tile("key-default", 8, accent, .27, accent, .82))
    svg.append('<rect id="button-default-indicator" width="8" height="8" fill-opacity="0"/>')
    control("PanelButtonTool", "tool", 6, [flat, (accent, .15), *active],
            indicator__element="arrow", indicator__size=10)
    control("LineEdit", "field", 8, [(*field, edge, line), (*field, accent, 1),
                                   (*field, accent, 1), (*field, accent, .54)])
    section("ComboBox", inherits="LineEdit", indicator__element="arrow", indicator__size=10)
    section("IndicatorSpinBox", inherits="PanelButtonTool", indicator__element="spin", indicator__size=10)
    section("IndicatorArrow", indicator__element="arrow", indicator__size=10)
    section("DropDownButton", inherits="PanelButtonTool", indicator__element="arrow-down")
    section("HeaderSection", inherits="PanelButtonTool", text__bold=True)
    control("Tab", "tab", 7, [flat, (accent, .1), (accent, .26), (accent, .22)])
    section("ToolboxTab", inherits="Tab")
    control("ItemView", "item", 5, [flat, (accent, .11), (accent, .27), (accent, .23)])
    section("MenuItem", inherits="ItemView", text__margin__left=12, text__margin__right=6)
    section("MenuBarItem", inherits="ItemView")
    control("Menu", "popup", 10, [(panel, .57 if dark else .69, edge, line)]*4)
    control("ToolTip", "hint", 8, [(panel, .88, edge, line)]*4)
    control("GroupBox", "group", 9, [(ink, .035 if dark else .025, edge, line)]*4)
    control("Slider", "track", 3, [(edge, .24), (edge, .3), (accent, 1), (accent, 1)])
    section("SliderCursor", frame=False, interior=True, interior__element="thumb")
    control("Progressbar", "progress", 4, [(edge, .24)]*4)
    control("ProgressbarContents", "amount", 4, [(accent, 1)]*4)
    control("ScrollbarSlider", "rail", 4, [(ink, o) for o in (.29, .46, .58, .48)],
            indicator__size=0)
    section("ScrollbarTransientSlider", inherits="ScrollbarSlider")
    for key in ("RadioButton", "CheckBox"):
        section(key, frame=False, interior=True, interior__element="radio" if key=="RadioButton" else "checkbox", **text)

    for state in (*STATES, "disabled"):
        tint = disabled if state == "disabled" else ink
        outline = accent if state in ("focused", "pressed") else edge
        for key in ("checkbox", "radio"):
            for mark in ("", "checked-", "tristate-"):
                if mark == "tristate-" and key == "radio":
                    continue
                fill, alpha = (accent, 1) if mark else field
                rim = accent if mark else outline
                parts = [f'<rect x=".75" y=".75" width="16.5" height="16.5" rx="{9 if key=="radio" else 5}" '
                         f'fill="{fill}" fill-opacity="{alpha}" stroke="{rim}" '
                         f'stroke-opacity="{1 if mark or rim==accent else .48}" stroke-width="1.5"/>']
                if mark and key == "radio":
                    parts.append(f'<circle cx="9" cy="9" r="3.5" fill="{on}"/>')
                elif mark:
                    d = "M5 9h8" if mark == "tristate-" else "M4.5 9l3 3 6-6"
                    parts.append(f'<path d="{d}" stroke="{on}" stroke-width="2" stroke-linecap="round" '
                                 'stroke-linejoin="round" fill="none"/>')
                svg.append(f'<g id="{key}-{mark}{state}">{"".join(parts)}</g>')
        svg.append(f'<circle id="thumb-{state}" cx="9" cy="9" r="8" fill="{accent}" stroke="{ink}" stroke-width="1.3"/>')
        for name, path in {"arrow-down":"M1 3l4 4 4-4", "arrow-up":"M1 7l4-4 4 4",
                           "arrow-left":"M7 1L3 5l4 4", "arrow-right":"M3 1l4 4-4 4",
                           "spin-plus":"M1 5h8M5 1v8", "spin-minus":"M1 5h8"}.items():
            svg.append(f'<g id="{name}-{state}"><rect width="10" height="10" fill-opacity="0"/><path d="{path}" fill="none" stroke="{tint}" '
                       'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
    # Kvantum moves the handle, but the dial groove is a static SVG.
    svg.extend([
        f'<g id="dial"><rect width="24" height="24" fill-opacity="0"/>'
        f'<path d="M7.5 19.79A9 9 0 1 1 16.5 19.79" fill="none" stroke="{edge}" '
        'stroke-opacity=".36" stroke-linecap="round" stroke-width="2"/></g>',
        f'<circle id="dial-handle" cx="5" cy="5" r="4.5" fill="{accent}" stroke="{ink}"/>',
        f'<circle id="dial-focus" cx="12" cy="12" r="11.5" fill="none" stroke="{accent}" stroke-opacity=".4"/>',
        f'<circle id="dial-notches" cx="12" cy="12" r="11.5" fill="none" stroke="{ink}" '
        'stroke-opacity=".42" stroke-dasharray=".45 2.56"/>',
    ])
    cfg = "".join(f"[{k}]\n" + "".join(f"{a}={b}\n" for a,b in v.items()) + "\n"
                  for k,v in sections.items())
    cells = [f'<g transform="translate({(i%20)*40+12} {(i//20)*40+12})">{s}</g>' for i,s in enumerate(svg)]
    art = ('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="%d">\n' %
           (40*((len(cells)+19)//20)) + "\n".join(cells) + "\n</svg>\n")
    ids = [e.attrib['id'] for e in ET.fromstring(art).iter() if "id" in e.attrib]
    assert len(ids) == len(set(ids))
    return cfg, art


def build(root):
    for family in FAMILIES:
        folder = root / family
        folder.mkdir(parents=True, exist_ok=True)
        for dark in (False, True):
            stem = family + ("Dark" if dark else "")
            cfg, svg = generate(dark, family)
            for ext, data in (("kvconfig", cfg), ("svg", svg)):
                (folder / f"{stem}.{ext}").write_text(data, encoding="utf-8")


def preview(mode, workspace):
    """Do not switch the desktop or write the user's Kvantum chooser."""
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    local = data / "mist-kv/bin/mist-style-preview"
    binary = str(local) if local.is_file() else shutil.which("mist-style-preview")
    if not binary:
        raise SystemExit("请先构建并安装当前源码的 mist-style-preview")
    with TemporaryDirectory(prefix="mist-kv-") as tmp:
        cfg = Path(tmp)
        build(cfg / "Kvantum")
        (cfg / "Kvantum/kvantum.kvconfig").write_text("[General]\ntheme=MistKV\n")
        dark = mode == "dark"
        style = "kvantum-dark" if dark else "kvantum"
        scheme = "BreezeDark" if dark else "BreezeLight"
        colors = Path("/usr/share/color-schemes") / (scheme + ".colors")
        (cfg / "kdeglobals").write_text(
            (colors.read_text() if colors.is_file() else "") +
            f"\n[KDE]\nwidgetStyle={style}\n[Icons]\nTheme={'Tela-dark' if dark else 'Tela'}\n")
        cmd = [binary, "--system", "-style", style]
        if workspace:
            cmd.append("--workspace")
        subprocess.run(cmd, env=dict(os.environ, XDG_CONFIG_HOME=tmp), check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, nargs="?", help="output directory for the four families")
    parser.add_argument("--preview", choices=("light", "dark"))
    parser.add_argument("--workspace", action="store_true")
    args = parser.parse_args()
    if args.preview and not args.output:
        preview(args.preview, args.workspace)
    elif args.output and not args.preview and not args.workspace:
        build(args.output)
    else:
        parser.error("Specify an output directory or --preview light|dark")
