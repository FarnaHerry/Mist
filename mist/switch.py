#!/usr/bin/env python3
"""Apply an appearance, with optional legacy Mist/Yanmo panel migration."""
import argparse
from pathlib import Path
from datetime import datetime
import json, os, shutil, subprocess, time

from check_appearance import apply_appearance, apply_blur

PACKAGES = {
    'light': 'local.mist.light',
    'dark': 'local.mist.glass',
    'mist': 'local.mist.glass',
    'breeze': 'org.kde.breeze.desktop',
    'yanmo': 'local.yanmo.night',
}


def run(*args):
    return subprocess.check_output(args, text=True).strip()

def script(source):
    return run("qdbus-qt6","org.kde.plasmashell","/PlasmaShell",
               "org.kde.PlasmaShell.evaluateScript",source)

def panels():
    return json.loads(script("""print(JSON.stringify(panels().map(p=>({
        id:p.id,screen:p.screen,location:p.location,alignment:p.alignment,height:p.height,
        lengthMode:p.lengthMode,floating:p.floating,hiding:p.hiding,
        widgets:p.widgets().map(w=>({id:w.id,type:w.type,index:w.index})).sort((a,b)=>a.index-b.index)
    }))))"""))

def visible(panel):
    # Only Yanmo adds a separate control next to the native tray.
    return [w for w in panel['widgets'] if w['type'] not in ('local.mist.floating', 'local.yanmo.control') and w['type'] not in {
        'local.'+theme+'.'+key for theme in ('yanmo','mist')
        for key in ('indicators','dockbrush','hover')}]

def verify(state, after):
    for p in state:
        other=next(n for n in after if n['id']==p['id'])
        def layout(panel):
            return {k:v for k,v in panel.items() if k!='widgets'}
        def order(panel):
            return [(w['type'].replace('local.yanmo.', 'local.mist.'),
                     0 if w['type'].startswith(('local.yanmo.', 'local.mist.')) else w['id'])
                    for w in visible(panel)]
        if layout(p)!=layout(other) or order(p)!=order(other):
            raise RuntimeError(f"面板 {p['id']} 设置或部件顺序有差异")
    print('已核对原有面板位置、尺寸模式、可见部件顺序和原生组件 ID')

def configure_top(state, mode):
    """Keep 30px capsules plus 8px of reserved space on each side vertically."""
    helper='local.mist.floating'
    enable=mode=='mist'
    expected=[]
    for p in state:
        expected.append(dict(p))
        if p['location']!='top':
            continue
        names={w['type'] for w in p['widgets']}
        if enable:
            if helper in names or p['height']!=30 or not names.intersection({
                'local.mist.spaces','local.yanmo.spaces','local.yanmo.control',
                'org.kde.plasma.kickoff' if p['alignment']=='left' else '',
                'org.kde.plasma.systemtray' if p['alignment']=='right' else '',
                'org.kde.plasma.digitalclock' if p['alignment']=='center' else ''
            }):
                continue
            change='p.floating=true; p.height=46; p.hiding="dodgewindows"; p.addWidget("local.mist.floating")'
            expected[-1].update(height=46,floating=True,hiding="dodgewindows")
        elif helper in names:
            change='p.widgets().filter(w=>w.type==="local.mist.floating").forEach(w=>w.remove()); p.floating=false'
            expected[-1].update(floating=False)
            if p['hiding']=='dodgewindows':
                change+='; p.hiding="none"'
                expected[-1].update(hiding="none")
            if p['height']==46:
                change+='; p.height=30'
                expected[-1].update(height=30)
        else:
            continue
        script(f'var p=panelById({p["id"]}); if(p.location==="top"){{{change}}}')
    time.sleep(.8)
    return expected

def migrate_panels(mode):
    source,target=('yanmo','mist') if mode=='mist' else ('mist','yanmo')
    theme=PACKAGES[mode]
    if theme not in run('plasma-apply-lookandfeel','-l').splitlines():
        raise SystemExit(f'请先安装 {theme}')
    state=panels()
    config=Path(os.getenv('XDG_CONFIG_HOME') or Path.home()/'.config')
    data=Path(os.getenv('XDG_DATA_HOME') or Path.home()/'.local/share')
    wallpaper=data/'wallpapers'/('MistTide' if mode=='mist' else 'YanmoNight')
    if not wallpaper.is_dir():
        raise SystemExit('缺少壁纸 '+str(wallpaper))
    backup=data/'mist-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True,mode=0o700)
    print('备份',backup,flush=True)
    for name in ('plasmashellrc','plasma-org.kde.plasma.desktop-appletsrc','kdeglobals','plasmarc',
                 'plasmanotifyrc','kwinrc','kdedefaults'):
        file=config/name
        if file.exists():
            (shutil.copytree if file.is_dir() else shutil.copy2)(file,backup/name)
    (backup/'before.json').write_text(json.dumps(state,indent=2))
    installed=run('kpackagetool6','-t','Plasma/Applet','-l').splitlines()
    if mode=='mist' and 'local.mist.floating' not in installed:
        raise SystemExit('缺少组件 local.mist.floating')
    newwidgets=[]
    changed=[]
    for p in state:
        for w in p['widgets']:
            for key in ('spaces','hover','indicators'):
                if w['type']==f'local.{source}.{key}':
                    new=f'local.{target}.{key}'
                    if new not in installed: raise SystemExit('缺少组件 '+new)
                    newwidgets.append((p,w,new))
    if not newwidgets:
        raise SystemExit('未找到要切换的面板组件，布局未改动')
    yanmo_trays=[]
    if mode=='yanmo' and 'local.yanmo.control' in installed:
        for p in state:
            if p['location']!='top' or p['alignment']!='right': continue
            if any(w['type']=='local.yanmo.control' for w in p['widgets']): continue
            tray=next((w for w in p['widgets'] if w['type']=='org.kde.plasma.systemtray'),None)
            if tray: yanmo_trays.append((p,tray))
    # Keep the old instances until the shell has created all replacement widgets.
    try:
        for p,w,new in newwidgets:
            wid=int(script(f'var p=panelById({p["id"]}); var item=p.addWidget("{new}");print(item.id)'))
            changed.append((p,w,new,wid))
        time.sleep(.45)
        live={(p['id'],w['id'],w['type']) for p in panels() for w in p['widgets']}
        if not all((p['id'],wid,new) in live for p,w,new,wid in changed):
            raise RuntimeError('无法加载新组件')
        # Deliberately omit --resetLayout.
        apply_appearance(theme)
        if mode == 'mist':
            apply_blur(theme)
    except BaseException:
        for p,w,new,wid in changed:
            script(f'panelById({p["id"]}).widgetById({wid})?.remove()')
        raise
    for p,w,new,wid in changed:
        script(f'var w=panelById({p["id"]}).widgetById({w["id"]}); if(w.type==="{w["type"]}") w.remove()')
    for p in state:
        prefix=f'var p=panelById({p["id"]});'
        for w in p['widgets']:
            item=prefix+f'var w=p.widgetById({w["id"]});'
            if mode=='mist' and w['type'] in ('local.yanmo.dockbrush','local.yanmo.control'):
                script(item+f'if(w?.type==="{w["type"]}")w.remove()')
            if p['location']!='top': continue
            if mode=='mist' and w['type']=='org.kde.plasma.systemtray' and p['alignment']=='right':
                script(item+'''w.currentConfigGroup=["General"];
                    w.writeConfig("showAllItems",false);
                    w.writeConfig("hiddenItems",[]);
                    w.writeConfig("shownItems",["org.kde.plasma.battery","org.kde.plasma.networkmanagement","org.kde.plasma.volume"]);''')
            if w['type']=='org.kde.plasma.kickoff' and p['alignment']=='left':
                icon='mist-launcher-symbolic' if mode=='mist' else 'yanmo'
                script(item+'w.currentConfigGroup=["General"];w.writeConfig("icon","'+icon+'")')
            if w['type']=='org.kde.plasma.digitalclock' and p['alignment']=='center':
                family='Noto Sans CJK SC' if mode=='mist' else 'Noto Serif CJK SC'
                script(item+'w.currentConfigGroup=["Appearance"];w.writeConfig("fontFamily","'+family+'")')
        if mode=='yanmo' and p['location']=='bottom' and any(w['type']=='local.mist.hover' for w in p['widgets']):
            script(prefix+'p.addWidget("local.yanmo.dockbrush")')
    time.sleep(.55)
    # Moving an already correctly placed applet can move it one slot in Plasma.
    replacements={w['id']:wid for _,w,_,wid in changed}
    for p in state:
        if not any(w['id'] in replacements for w in visible(p)): continue
        for w in visible(p):
            wid=replacements.get(w['id'],w['id'])
            script(f'var w=panelById({p["id"]}).widgetById({wid}); if(w.index!=={w["index"]}) w.index={w["index"]}')
    for p,tray in yanmo_trays:
        script(f'var p=panelById({p["id"]}); var t=p.widgetById({tray["id"]}); '
               'var c=p.addWidget("local.yanmo.control"); if(c.index!==t.index+1)c.index=t.index+1')
    # An empty Image can keep displaying the previous package until a shell restart.
    script('''desktops().forEach(d=>{
        if(d.wallpaperPlugin!=="org.kde.image")return;
        d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
        const current=d.readConfig("Image","");
        if(!current || ["YanmoNight", "Coast", "MistVeil", "MistTide"].some(name=>current.endsWith("/wallpapers/"+name)))
            d.writeConfig("Image",'''+json.dumps(wallpaper.as_uri())+''');
    })''')
    time.sleep(1)
    expected=configure_top(state,mode)
    after=panels()
    (backup/'after.json').write_text(json.dumps(after,indent=2))
    verify(expected, after)

def main():
    parser = argparse.ArgumentParser(description="切换外观，保留面板、托盘和日夜计划")
    parser.add_argument('mode', choices=PACKAGES)
    parser.add_argument('--migrate-panels', action='store_true',
                        help='同时迁移已有的 Mist 和 Yanmo 面板部件及托盘设置')
    args = parser.parse_args()
    if args.migrate_panels:
        if args.mode not in ('mist', 'yanmo'):
            parser.error('--migrate-panels 仅用于 mist 和 yanmo 之间的迁移')
        migrate_panels(args.mode)
    else:
        apply_appearance(PACKAGES[args.mode])


if __name__ == '__main__':
    main()
