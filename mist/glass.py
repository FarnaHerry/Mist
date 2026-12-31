"""Build application-specific Kvantum surfaces and native Konsole palettes."""
from pathlib import Path

SHARE = Path(__file__).resolve().parent / 'share'


def build(dark, family, opacity):
    name = family + ('Dark' if dark else '')
    out = SHARE / 'themes' / family / 'Kvantum'
    background, base, text, muted, button, accent, link = (
        ('#111c2b', '#182434', '#f4f8ff', '#95a4b5', '#2b3949', '#3476a1', '#91d9ff')
        if dark else
        ('#edf7ff', '#ffffff', '#132940', '#647588', '#dfeaf4', '#81c0ed', '#005a96'))
    base_alpha = {'MistFiles': '00', 'MistCalc': '40'}.get(family, '')
    config = f"""[%General]
author=Mist
comment=雾璃 · {family}
composite=true
translucent_windows={'false' if family == 'MistMenus' else 'true'}
blurring=true
popup_blurring=true
reduce_window_opacity=0
group_toolbar_buttons=false
remove_extra_frames=true
toolbar_interior_spacing=4
toolbar_icon_size=20
scroll_width=8
transient_scrollbar=true
splitter_width=6
scroll_arrows=false
slim_toolbars=false
menu_shadow_depth=0
menu_blur_radius=6
spread_menuitems=true
respect_DE=true

[Hacks]
transparent_dolphin_view=true
transparent_ktitle_label=true
blur_translucent=true

[GeneralColors]
window.color={background}
base.color={base}{base_alpha}
alt.base.color={text + '10' if family == 'MistFiles' else button}
button.color={button}
highlight.color={accent}
inactive.highlight.color={accent}
text.color={text}
window.text.color={text}
button.text.color={text}
disabled.text.color={muted}
tooltip.text.color={text}
highlight.text.color={text}
link.color={link}
link.visited.color={link}
progress.indicator.text.color={text}

[WindowTranslucent]
interior=true
interior.element=glass
frame=false

[Toolbar]
interior=false
frame=false
text.normal.color={text}
text.focus.color={text}
text.press.color={text}
text.toggle.color={text}

[ScrollbarGroove]
frame=false
interior=false

[ScrollbarSlider]
frame=false
interior=true
interior.element=rail
indicator.element=none
indicator.size=0

[ScrollbarTransientSlider]
inherits=ScrollbarSlider

[Splitter]
frame=false
interior=false
indicator.element=none
indicator.size=0

[DockTitle]
text.normal.color={text}
text.bold=false

"""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="256" height="512">']
    svg.append(f'<rect id="glass-normal" width="32" height="32" fill="{background}" fill-opacity="{opacity}"/>')
    for i, status in enumerate(('normal', 'focused', 'pressed')):
        svg.append(f'<rect id="rail-{status}" x="{44+i*10}" width="8" height="30" rx="4" fill="{text}" fill-opacity="{0.32+i*0.12}"/>')
    # Kvantum stretches edges separately. Keep each corner at its native radius.
    pieces = {'': 'M6 6h12v12H6Z', '-top': 'M6 0h12v6H6Z',
              '-bottom': 'M6 18h12v6H6Z', '-left': 'M0 6h6v12H0Z',
              '-right': 'M18 6h6v12h-6Z', '-topleft': 'M0 6A6 6 0 0 1 6 0V6Z',
              '-topright': 'M18 0A6 6 0 0 1 24 6H18Z',
              '-bottomleft': 'M0 18A6 6 0 0 0 6 24V18Z',
              '-bottomright': 'M18 24A6 6 0 0 0 24 18H18Z'}
    for row, (element, normal, opacity) in enumerate([
            ('tool', text, 0), ('field', base, 0.62), ('key', text, 0.11),
            ('popup', background, 0.62 if dark else 0.74),
            ('tooltip', background, 0.92), ('item', text, 0)]):
        for col, (state, color, alpha) in enumerate([
                ('normal', normal, opacity), ('focused', link, 0.19),
                ('pressed', accent, 0.88), ('toggled', accent, 0.85)]):
            svg.append(f'<g transform="translate({32*col} {32+32*row})" fill="{color}" fill-opacity="{alpha}">')
            for suffix, path in pieces.items():
                svg.append(f'  <path id="{element}-{state}{suffix}" d="{path}"/>')
            svg.append('</g>')
    for group, element in [('PanelButtonCommand', 'key'), ('PanelButtonTool', 'tool'),
                           ('LineEdit', 'field'), ('HeaderSection', 'tool'), ('Tab', 'key'),
                           ('ItemView', 'item'), ('ToolTip', 'tooltip'), ('Menu', 'popup'), ('MenuItem', 'item')]:
        config += f"""[{group}]
frame=true
frame.element={element}
frame.top=6
frame.bottom=6
frame.left=6
frame.right=6
frame.expansion=0
interior=true
interior.element={element}
text.normal.color={text}
text.focus.color={text}
text.press.color={text}
text.toggle.color={text}
text.bold=false

"""
    out.mkdir(parents=True, exist_ok=True)
    (out / (name + '.kvconfig')).write_text(config)
    (out / (name + '.svg')).write_text('\n'.join(svg + ['</svg>', '']))


def terminal(dark):
    out = SHARE / 'konsole'
    out.mkdir(exist_ok=True)
    name = 'MistGlass' + ('Dark' if dark else 'Light')
    palette = ('111c2b f1f7ff 263c52 ff8794 86dfa8 ffd382 78c4ff d3a8fa 69dedf e1edfc'
               if dark else
               'edf7ff 132940 142637 ab253d 096b45 885211 0058a2 803393 006875 536478')
    scheme = f'[General]\nDescription={name}\nBlur=true\nOpacity={0.60 if dark else 0.72}\n'
    keys = ['Background', 'Foreground'] + [f'Color{i}' for i in range(8)]
    for key, rgb in zip(keys, palette.split(), strict=True):
        for variant in ('', 'Intense', 'Faint'):
            color = ','.join(map(str, bytes.fromhex(rgb)))
            scheme += f'\n[{key}{variant}]\nColor={color}\n'
    (out / f'{name}.colorscheme').write_text(scheme)
    (out / f'{name}.profile').write_text(
        f'[General]\nName={name}\nParent=FALLBACK/\n\n[Appearance]\nColorScheme={name}\n')


if __name__ == '__main__':
    for dark in (True, False):
        for family, opacity in [('MistGlass', 0.61 if dark else 0.72),
                                ('MistFiles', 0.61 if dark else 0.72),
                                ('MistCalc', 0.55 if dark else 0.68),
                                ('MistMenus', 1)]:
            build(dark, family, opacity)
        terminal(dark)
