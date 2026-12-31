"""Generate native Plasma FrameSvg backgrounds and their KWin blur masks."""
from pathlib import Path


def frame(radius, tint, opacity, margin, light, *, north_radius=None, name_prefix='', top_gap=0):
    panel = north_radius is not None
    r=radius
    n=32
    a=r+n
    size=2*r+n
    canvas=max(size, 2*north_radius+n) if panel else size
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas}" height="{canvas+top_gap}" viewBox="0 {-top_gap} {canvas} {canvas+top_gap}">']
    for mask in (False, True):
        prefix=('mask-' if mask else '')+name_prefix
        body='#ffffff' if mask else tint
        alpha=1 if mask else opacity
        def piece(name, shape, line='', strength=.18):
            parts.append(f'<g id="{prefix}{name}"><{shape} fill="{body}" fill-opacity="{alpha}"/>')
            # Extend the top slices of the frame and blur mask equally. Keep
            # the window at the screen edge for KRunner's fullscreen hit area.
            if top_gap and name.startswith('top'):
                x={'topleft':0, 'top':r, 'topright':a}[name]
                parts.append(f'<rect x="{x}" y="{-top_gap}" width="1" height="{top_gap}" fill="none"/>')
            if line and not mask:
                edge='#ffffff' if light else '#eef5ff'
                parts.append(f'<path d="{line}" fill="{edge}" fill-opacity="{strength * 2 if light else strength}"/>')
            parts.append('</g>')
        piece('center', f'rect x="{r}" y="{r}" width="{n}" height="{n}"')
        piece('top', f'rect x="{r}" width="{n}" height="{r}"',f'M{r} 0h{n}v1h-{n}Z',.24)
        piece('bottom', f'rect x="{r}" y="{a}" width="{n}" height="{r}"',f'M{r} {size-1}h{n}v1h-{n}Z',.125)
        piece('left', f'rect y="{r}" width="{r}" height="{n}"',f'M0 {r}v{n}h1v-{n}Z')
        piece('right', f'rect x="{a}" y="{r}" width="{r}" height="{n}"',f'M{size-1} {r}v{n}h1v-{n}Z')
        for name,x,y,dx,dy in [('topleft',r,r,-1,-1),('topright',a,r,1,-1),('bottomleft',r,a,-1,1),('bottomright',a,a,1,1)]:
            def arc(t):
                return f'M{x+dx*t} {y} A{t} {t} 0 0 {int(dx*dy>0)} {x} {y+dy*t}'
            piece(name, f'path d="{arc(r)} L{x} {y}Z"',f'{arc(r)} L{x} {y+dy*(r-1)} A{r-1} {r-1} 0 0 {int(dx*dy<0)} {x+dx*(r-1)} {y}Z',.22 if dy<0 else .15)
    if name_prefix:
        return parts[1:]
    if panel:
        # The north panel and Dock use separate slices in the same SVG.
        parts.extend(frame(north_radius, tint, opacity, margin, light, name_prefix='north-'))
        for edge in ('top','bottom','left','right'):
            parts.append(f'<rect id="north-hint-{edge}-margin" x="12" y="18" width="{margin}" height="{margin}" fill="none"/>')
    if not panel:
        parts.append('<rect id="mist-hint-krunner" width="1" height="1" fill="none"/>')
    parts.append('<rect id="hint-stretch-borders" width="1" height="1" fill="none"/>')
    for pre,m in ([('',margin),('thick-',8)] if panel else [('',margin)]):
        for edge in ('top','bottom','left','right'):
            height=m+top_gap if edge=='top' else m
            parts.append(f'<rect id="{pre}hint-{edge}-margin" x="12" y="18" width="{m}" height="{height}" fill="none"/>')
    if panel:
        parts.append(f'<rect id="thick-center" x="{r}" y="{r}" width="{n}" height="{n}" fill="{tint}" fill-opacity="{opacity}"/>')
    return '\n'.join(parts+['</svg>',''])


def frames(theme, out: Path):
    files = {}
    for light, name in ((False, 'mist-glass'), (True, 'mist-glass-light')):
        base = theme.plasma.light if light else theme.plasma.dark
        notice = theme.notification.light if light else theme.notification.dark
        for variant in ('', 'opaque'):
            folder = out / name / variant
            opacity = theme.opaque_opacity if variant else base.opacity
            files[folder / 'widgets/panel-background.svg'] = frame(
                theme.dock_radius, base.background, opacity, 4, light, north_radius=theme.panel_radius)
            dialogs = folder / 'dialogs'
            files[dialogs / 'background.svg'] = frame(
                theme.dialog_radius, base.background, opacity, 11, light)
            files[dialogs / 'mist-notification.svg'] = frame(
                theme.dialog_radius, notice.background, theme.opaque_opacity if variant else notice.opacity,
                11, light)
            for suffix, gap in (('', 0), ('-top', 8)):
                files[dialogs / f'mist-runner{suffix}.svg'] = frame(
                    theme.krunner_radius, base.background, opacity, 11, light, top_gap=gap)

    tasks = (Path(__file__).parent / 'theme/tasks.svg.in').read_text()
    for name, accent in (('mist-glass', theme.selection.dark), ('mist-glass-light', theme.selection.light)):
        files[out / name / 'widgets/tasks.svg'] = tasks.replace('@ACCENT@', accent)
    return files


if __name__ == '__main__':
    import sys
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from mist.theme.generate import main
    sys.exit(main('frames'))
