"""Generate the paired KSplash views, Plasma meters and session-only icons."""
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
SHARE = ROOT / 'share'


def write(path, content):
    if path.suffix == '.svg':
        ET.fromstring(content)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def meter(dark):
    # KSvg stretches the middle slices. The end caps stay circular.
    pieces = {
        'center': 'M3 3h18v2H3Z', 'top': 'M3 0h18v3H3Z', 'bottom': 'M3 5h18v3H3Z',
        'left': 'M0 3h3v2H0Z', 'right': 'M21 3h3v2h-3Z',
        'topleft': 'M0 3A3 3 0 0 1 3 0V3Z', 'topright': 'M21 0A3 3 0 0 1 24 3H21Z',
        'bottomleft': 'M0 5A3 3 0 0 0 3 8V5Z', 'bottomright': 'M21 8A3 3 0 0 0 24 5H21Z'
    }
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="24" height="20">',
           '<rect id="hint-bar-size" width="6" height="6" fill="none"/>',
           '<rect id="hint-stretch-borders" width="1" height="1" fill="none"/>']
    for name, color, alpha in [('active', '#86daff' if dark else '#1267ad', 1),
                               ('inactive', '#dcefff' if dark else '#0e355b', .22)]:
        for part, path in pieces.items():
            y = (10 if name == 'inactive' else 0)
            svg.append(f'<path id="bar-{name}-{part}" transform="translate(0 {y})" d="{path}" fill="{color}" fill-opacity="{alpha}"/>')
    return '\n'.join(svg + ['</svg>', ''])


def session_icons():
    dest = SHARE / 'icons/MistSession'
    write(dest / 'index.theme', '''[Icon Theme]
Name=Mist Session
Comment=Session actions for the Plasma logout dialog
Hidden=true
Inherits=Tela-dark,breeze-dark,hicolor
Directories=scalable/actions

[scalable/actions]
Size=48
MinSize=16
MaxSize=256
Type=Scalable
Context=Actions
''')
    paths = {
        'system-shutdown': 'M32 16v15 M23 21a14 14 0 1 0 18 0',
        'system-reboot': 'M43 23a14 14 0 1 0 2 15 M43 15v9h-9',
        'system-log-out': 'M29 18h-7q-4 0-4 4v20q0 4 4 4h7 M28 32h19 M39 24l8 8-8 8',
        'system-suspend': 'M31 17a15 15 0 1 0 16 17A13 13 0 0 1 31 17Z',
        'system-suspend-hibernate': 'M32 16v32 M18 24l28 16 M18 40l28-16 M27 19l5 5 5-5 M27 45l5-5 5 5',
        'dialog-cancel': 'M22 22l20 20 M42 22L22 42',
    }
    for base in ('system-shutdown', 'system-reboot'):
        paths[base + '-update'] = paths[base] + ' M47 40v12 M43 48l4 4 4-4'
    for name, path in paths.items():
        ink = '#ffc2bd' if name.startswith('system-shutdown') else '#e5f6ff'
        write(dest / 'scalable/actions' / f'{name}.svg', f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <defs><linearGradient id="tint" x2="0" y2="1">
    <stop stop-color="#b9e6ff" stop-opacity=".24"/>
    <stop offset="1" stop-color="#5f93ba" stop-opacity=".09"/>
  </linearGradient></defs>
  <circle cx="32" cy="32" r="30" fill="url(#tint)" stroke="#dcf2ff" stroke-opacity=".42" stroke-width="1.4"/>
  <path d="{path}" fill="none" stroke="{ink}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
</svg>
''')


if __name__ == '__main__':
    template = (ROOT / 'system/Splash.qml.in').read_text()
    for mode, theme in [('glass', 'mist-glass'), ('light', 'mist-glass-light')]:
        dark = mode == 'glass'
        splash = template.replace('@DARK@', str(dark).lower()).replace(
            '@SOURCE@', 'images_dark' if dark else 'images')
        write(SHARE / f'plasma/look-and-feel/local.mist.{mode}/contents/splash/Splash.qml', splash)
        write(SHARE / f'plasma/desktoptheme/{theme}/widgets/bar_meter_horizontal.svg', meter(dark))
    session_icons()
