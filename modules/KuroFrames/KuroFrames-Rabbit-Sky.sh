#!/usr/bin/env bash
set -eu
exec /usr/bin/python3 - "$@" <<'PY'
from pathlib import Path
import os,sys,json,hashlib,ctypes,shutil,tempfile,fcntl
root=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
icons=root/'icons/KuroFrames-Blue'
base=root/'kuroframes-rabbit'
backup=base/'original'
manifest='.kuroframes-folders.json'
places=Path('scalable/places')
shapes={
'folder':'',
'user-home':'M-61 -5L0 -60 61 -5H46V50H12V12H-12V50H-46V-5Z',
'user-desktop':'M-60 -49H60V32H7V46H33V55H-33V46H-7V32H-60ZM-51 -40V21H51V-40Z',
'folder-documents':'M-42 -57H12V-22H43V56H-42ZM20 -56L43 -30H20ZM-27 -9H28V0H-27ZM-27 10H28V19H-27ZM-27 29H13V38H-27Z',
'folder-download':'M-12 -58H12V-13H41L0 28 -41 -13H-12ZM-54 21H-42V40H42V21H54V52H-54Z',
'folder-music':'M-29 -39L43 -56V25C43 48 2 50 2 29Q3 11 32 13V-29L-18 -17V38C-18 61 -60 62 -60 42Q-60 24 -29 25Z',
'folder-pictures':'M-60 -45H60V47H-60ZM-51 -36V24L-21 -6 -6 9 18 -18 51 20V-36ZM-36 -20A9 9 0 1 0 -18 -20A9 9 0 1 0 -36 -20Z',
'folder-videos':'M-36 -53L58 0 -36 53Z',
'folder-templates':'M0 -54L58 -31 0 -8 -58 -31ZM-58 -16L0 7 58 -16V3L0 26 -58 3ZM-58 17L0 40 58 17V35L0 58 -58 35Z',
'folder-publicshare':'M-52 0a52 52 0 1 0 104 0a52 52 0 1 0 -104 0M-52 0H52M-44 -26H44M-44 26H44M0 -52C-30 -48 -30 48 0 52C30 48 30 -48 0 -52Z'}
def svg(name):
    general=name=='folder'
    halo='''<path transform="translate(411 78) rotate(20)" fill="url(#ring)" fill-rule="evenodd" d="M-91 0A91 29 0 1 0 91 0A91 29 0 1 0 -91 0M-71 0A71 19 0 1 0 71 0A71 19 0 1 0 -71 0"/>''' if general else ''
    emblem='''<g transform="translate(363 299) scale(.91)" fill="#faffff">
<circle r="71" fill="none" stroke="#faffff" stroke-width="6"/>
<path d="M-33 62Q-39 49 -20 11C-36 -28 -15 -45 -10 -17L-8 3Q-2 1 5 5C19 -43 49 -21 16 11C28 25 18 42 39 56Q9 81 -33 62Z"/>
<circle cx="43" cy="44" r="7"/>
<path d="M-25 12Q-44 -6 -41 -37M-34 13L-52 -3M28 22Q57 12 58 -31M33 31L68 0" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round"/>
</g>''' if general else '<path transform="translate(246 282) scale(1.38)" fill-rule="evenodd" '+('fill="none" stroke="white" stroke-width="8"' if name=='folder-publicshare' else 'fill="white"')+' d="'+shapes[name]+'"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<defs>
<linearGradient id="back" x2="1" y2=".6"><stop stop-color="#396d9e"/><stop offset="1" stop-color="#1b508e"/></linearGradient>
<linearGradient id="blue" x1=".2" y1="0" x2=".89" y2=".84"><stop stop-color="#79d0ff"/><stop offset=".31" stop-color="#5db5fc"/><stop offset=".62" stop-color="#4398f7"/><stop offset="1" stop-color="#357cde"/></linearGradient>
<linearGradient id="ring" x2=".25" y2="1"><stop stop-color="#287ffa"/><stop offset=".63" stop-color="#4ca7ff"/><stop offset="1" stop-color="#97dfff"/></linearGradient>
<clipPath id="face"><rect x="26" y="138" width="440" height="254" rx="33"/></clipPath>
</defs>
<g transform="translate(0 26)">
<path fill="url(#back)" d="M36 232V117Q36 84 70 84H190C219 84 214 117 242 117H425Q457 117 457 149V232Z"/>
{halo}
<g clip-path="url(#face)">
<rect x="26" y="138" width="440" height="254" fill="url(#blue)"/>
<path d="M85 392L303 138H330L112 392ZM127 392L345 138H352L134 392Z" fill="#b9f4ff" opacity=".065"/>
<path fill="#fff55d" d="M26 138H133L88 192H26Z"/>
<path fill="white" d="M130 138H151L106 192H85Z"/>
<path fill="#65efff" d="M148 138H213L168 192H103Z"/>
{emblem}
</g></g></svg>'''
def export(path):
    path.mkdir(parents=True,exist_ok=True)
    for k in shapes:(path/(k+'.svg')).write_text(svg(k))
def hashes(d):
    result={}
    for p in d.rglob('*'):
        if p.is_symlink() or not(p.is_dir() or p.is_file()):raise ValueError('发现链接或特殊文件，保留原目录')
        if p!=d/manifest:result[str(p.relative_to(d))]='dir' if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest()
    return result
def validate(d):
    if d.is_symlink() or not (d/manifest).is_file():raise ValueError('未找到原版 KuroFrames-Blue 安装记录')
    h=hashes(d)
    m=json.loads((d/manifest).read_text())
    if h!=m['hashes'] or not all((d/places/(k+'.svg')).is_file() for k in shapes):raise ValueError('图标有本地改动或缺失，停止覆盖')
    return m
def exchange(a,b):
    fn=ctypes.CDLL(None,use_errno=True).renameat2
    if fn(-100,os.fsencode(a),-100,os.fsencode(b),2)!=0:raise OSError(os.strerror(ctypes.get_errno()))
def rabbit(m):
    return all(m['hashes'][str(places/(k+'.svg'))]==hashlib.sha256(svg(k).encode()).hexdigest() for k in shapes)
def previous(m):
    return all(m['hashes'].get(str(places/n))==v for n,v in {'folder-publicshare.svg': '3bdfd768e7be4d63762f07e145b5515610cd561929f9e6f27745df07b333cb94', 'folder-music.svg': 'f7ca359872e88717a5dc2e4c499f8548b71a627f2b847a075455a83d21f0d197', 'folder-videos.svg': 'd5423bb6c0eefa8faf633d35f4b9e7b485b806dd1412974a37a31e3b0b1e1c47', 'folder-download.svg': 'a8d9a7a862e53cf308e175a8ddc2f780549aed9ecf808ce80f196966a9571e8b', 'folder-templates.svg': 'f32872be8a830415fe76e9e7b52ec8d3ad9b9d2fd2935c4b0cdcfbf09c279812', 'folder-pictures.svg': '87ea12147ba5c71bcaa18d861c1eb468ac2d00542ecc32973c285250f8a24ca5', 'folder-documents.svg': 'a3264b118cd3d9bf5336a34ac57d29dc03867eac2e1ed3814a622dc335aee418', 'user-home.svg': '3b278165cb3db805697f961dd1a9c63169807e900c6cff950b22c8d4c2572d67', 'folder.svg': '3231395625ffa8a6b63a6d8e438a9408c72584115a307c6a296eb07d904529f4', 'user-desktop.svg': '00aad3af974185144f71f6c22919a531238a98a2d2f4fb4696a5af2848948c23'}.items())
def main(cmd):
    if cmd=='export':
        d=Path.cwd()/'KuroFrames-Rabbit-Sky-SVG'
        if d.exists():raise ValueError('导出目录已存在')
        export(d);print(d);return
    if cmd not in ('status','install','restore'):raise ValueError('使用 status / export / install / restore')
    if os.getuid()==0 or base.is_symlink() or backup.is_symlink():raise ValueError('请用普通账户运行，且备份目录不能是链接')
    base.mkdir(exist_ok=True,parents=True,mode=0o700)
    lock=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
    fcntl.flock(lock,fcntl.LOCK_EX)
    m=validate(icons)
    if cmd=='install' and not rabbit(m):
        upgrade=previous(m)
        if upgrade:
            if validate(backup)['parent']!=m['parent']:raise ValueError('原始备份不匹配')
        elif backup.exists():raise ValueError('原始备份已存在，未覆盖')
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            stage=Path(tmp)/'stage'
            shutil.copytree(icons,stage)
            export(stage/places)
            m['hashes']=hashes(stage)
            (stage/manifest).write_text(json.dumps(m))
            validate(stage)
            if upgrade:exchange(icons,stage)
            else:
                stage.rename(backup)
                try:exchange(icons,backup)
                except Exception:
                    backup.rename(stage);raise
        print('已更新 10 个图标。原版备份',backup)
    elif cmd=='restore' and (rabbit(m) or previous(m)):
        old=validate(backup)
        if old['parent']!=m['parent']:raise ValueError('备份与当前主题不匹配')
        exchange(icons,backup)
        shutil.rmtree(backup)
        print('已恢复原版文件夹')
    print('当前资源', 'RABBIT 02 晴空蓝' if rabbit(validate(icons)) else ('RABBIT 01' if previous(validate(icons)) else '原版 KuroFrames'))
    os.utime(icons.parent,None) if cmd!='status' else None
try:main(sys.argv[1] if len(sys.argv)>1 else 'status')
except Exception as e:sys.exit('操作未完成：'+str(e))
PY
