"""Render paired native Konsole profiles. Retain the original script entry point."""
from pathlib import Path


def terminal(materials, out: Path):
    files = {}
    for mode, material, palette in (
            ('Dark', materials.dark, 'f1f7ff 263c52 ff8794 86dfa8 ffd382 78c4ff d3a8fa 69dedf e1edfc'),
            ('Light', materials.light, '132940 142637 ab253d 096b45 885211 0058a2 803393 006875 536478')):
        name = f'MistGlass{mode}'
        scheme = f'[General]\nDescription={name}\nBlur=true\nOpacity={material.opacity}\n'
        keys = ['Background', 'Foreground'] + [f'Color{i}' for i in range(8)]
        colors = [material.rgb, *(bytes.fromhex(rgb) for rgb in palette.split())]
        for key, rgb in zip(keys, colors, strict=True):
            color = ','.join(map(str, rgb))
            for variant in ('', 'Intense', 'Faint'):
                scheme += f'\n[{key}{variant}]\nColor={color}\n'
        files[out / f'{name}.colorscheme'] = scheme
        files[out / f'{name}.profile'] = (
            f'[General]\nName={name}\nParent=FALLBACK/\n\n[Appearance]\nColorScheme={name}\n')
    return files


if __name__ == '__main__':
    import sys
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from mist.theme.generate import main
    sys.exit(main('qt'))
