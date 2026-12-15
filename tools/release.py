"""Build the source and Windows archives from an explicit input list."""
from pathlib import Path
import hashlib
import os
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'release'
VERSION = (ROOT / 'version.txt').read_text(encoding='ascii').strip()
if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', VERSION):
    raise ValueError('Invalid release version')
ENGINE = ROOT / '.build/python'
BRIDGE = 'vendor/HeroesDecode/tools/net10.0/any'
PROGRAM = """
    app.py reader.py live.py chat.py postgame.py choose_folder.py tag_editor.py updater.py launcher.py version.txt
    index.html app.js style.css heroes.json obs.html obs.js obs-scenes.js obs-tracks.js obs.css
""".split()
NOTICES = ['licenses/' + name + '.txt' for name in (
    'heroprotocol', 'six', 'mpyq', 'HeroesDecode', 'Heroes.MpqTool', 'Heroes.StormReplayParser')]
COMMON = ['LICENSE', 'THIRD_PARTY.md', 'CHANGELOG.md', '启动风暴小本本.cmd', 'docs/使用指南.md', *NOTICES]
# Only reviewed captures made with fictional data can enter the source archive.
PREVIEWS = {
    'docs/pregame.jpg': 'db026533d95d55cc902dd4b8af44176cf550d14125d50ef33e04cc376ac8cf62',
    'docs/broadcast.jpg': 'e0c98051ed7c5df7d379ac39fb2768768ca51c2423ff465ed8937ba0ff88e18e',
}
SOURCE = COMMON + PROGRAM + list(PREVIEWS) + """
    .gitignore requirements.txt README.md CONTRIBUTING.md
    Chat.cs Lobby.cs Overlay.cs build_obs_tracks.py tools/build.ps1 tools/Bridge.csproj
    tools/smoke.py tools/test_updates.py tools/release.py tools/python.ps1 tools/extract_msi.py
""".split()
START = f"""风暴小本本  v{VERSION}  |  Windows x64

第一次用
整个解压，双击「启动风暴小本本.cmd」，确认录像文件夹，点「开始导入」。
找不到录像？试试 文档 → Heroes of the Storm → Accounts。
浏览器没打开就自己访问 http://127.0.0.1:18764/ 。

从旧版手动升级
保存标签，关掉标签编辑器和旧版黑色窗口。把新版解压到新文件夹。
把旧版 data 整个复制到新启动脚本旁边，再双击新脚本。旧目录先留作备份。

平时用
黑色窗口最小化就行。只关网页，后台还会继续跑。要退出就关掉黑色窗口。
「录像管理 → 版本更新」能看版本号。自动更新默认关闭，开启后新版下次启动生效。
OBS 和直播姬请添加浏览器源。详细步骤看「使用指南.txt」，这次的改动看 CHANGELOG.md。
分享给朋友请发原压缩包，自己用过的文件夹里有个人记录。

Copyright (c) 2026 Storm Notebook contributors
程序使用 MIT 许可。随包运行组件按各自的许可使用，详见 THIRD_PARTY.md。
使用或再分发随附的微软组件前，请阅读并同意 program/dotnet/LICENSE.txt 中的条款。
"""


def files(names):
    return {name: ROOT / name for name in names}


def windows():
    result = files(COMMON)
    result['先看这里.txt'] = START.encode('utf-8-sig')
    doc = result['docs/使用指南.md'].read_text(encoding='utf8')
    doc = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'\1（\2）', doc)
    result['使用指南.txt'] = re.sub(r'(?m)^#{1,2} ', '', doc.replace('**', '')).encode('utf-8-sig')
    app = files(PROGRAM + ['Overlay.exe', 'vendor/mpyq.py', 'vendor/six.py'])
    app['portable.flag'] = b'StormNotebook'
    for name in ('Chat.dll','Lobby.dll','Heroes.StormReplayParser.dll','Heroes.MpqTool.dll'):
        app[f'{BRIDGE}/{name}'] = ROOT / BRIDGE / name
    for helper in ('Chat','Lobby'):
        app[f'{BRIDGE}/{helper}.runtimeconfig.json'] = (
            b'{"runtimeOptions":{"tfm":"net10.0","framework":{"name":"Microsoft.NETCore.App","version":"10.0.0"}}}')
    protocol = ROOT / 'vendor/heroprotocol'
    for file in [protocol/'__init__.py', protocol/'decoders.py', *protocol.glob('versions/protocol*.py')]:
        if file.parent == protocol or re.fullmatch(r'protocol\d+\.py',file.name):
            app[file.relative_to(ROOT).as_posix()] = file
    for name in 'LICENSE.txt python.exe pythonw.exe python3.dll python313.dll vcruntime140.dll vcruntime140_1.dll'.split():
        app['runtime/'+name] = ENGINE / name
    for file in ENGINE.rglob('*'):
        if not file.is_file():
            continue
        rel = file.relative_to(ENGINE)
        if any(p in {'site-packages','__pycache__','idlelib','turtledemo','demos','ensurepip','test','tests'} for p in rel.parts):
            continue
        if ((rel.parts[0]=='Lib' and file.suffix=='.py') or
            (rel.parts[0]=='DLLs' and file.suffix in {'.dll','.pyd'}) or
            (rel.parts[0]=='tcl' and rel.parts[1] in {'tcl8.6','tk8.6','tcl8','reg1.3','dde1.4'}
             and file.suffix in {'','.tcl','.tm','.dll','.msg','.enc','.terms','.gif','.xbm'})):
            app['runtime/'+rel.as_posix()] = file
    net = Path(os.environ['ProgramFiles']) / 'dotnet'
    fx = 'shared/Microsoft.NETCore.App'
    version = max((p for p in (net / fx).glob('10.0.*') if re.fullmatch(r'10\.0\.\d+',p.name)),
                  key=lambda p: int(p.name.rsplit('.',1)[-1]))
    for name in ('LICENSE.txt','ThirdPartyNotices.txt','dotnet.exe',f'host/fxr/{version.name}/hostfxr.dll'):
        app['dotnet/'+name] = net / name
    for file in version.iterdir():
        if file.suffix=='.dll' or file.name in ('Microsoft.NETCore.App.deps.json','Microsoft.NETCore.App.runtimeconfig.json'):
            app['dotnet/'+file.relative_to(net).as_posix()] = file
    result.update({'program/'+name: file for name,file in app.items()})
    return result


def audit(name, data):
    if name in PREVIEWS and hashlib.sha256(data).hexdigest() != PREVIEWS[name]:
        raise ValueError('Check preview for personal data before updating its hash: '+name)
    if re.search(r'(?i)(?:^|/)(?:data|accounts|__pycache__)/|\.(?:sqlite.*|db|stormreplay|pdb|pem|key|pyc|log|bak|mp4|zip)$',name):
        raise ValueError('Private or unnecessary file: '+name)
    for needle in (str(Path.home()),str(ROOT)):
        for enc in ('utf8','utf-16-le'):
            if needle.encode(enc) in data:
                raise ValueError('Local path in '+name)
    if b'SQLite format 3\x00' == data[:16]:
        raise ValueError('Database in '+name)
    if name.startswith(('program/runtime/','program/dotnet/','program/vendor/','licenses/')):
        return
    if re.search(rb'(?i)\d+-Hero-\d+-\d+|[A-Z]:[\\/]Users[\\/]|gh[pousr]_[a-z0-9]{30,}|-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----', data):
        raise ValueError('Personal identifier or secret in '+name)


def archive(kind, entries):
    path=OUT / f'StormNotebook-v{VERSION}-{kind}.zip'
    tmp=path.with_suffix('.part')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name, source in sorted(entries.items()):
            if isinstance(source,bytes):
                data=source
            else:
                if source.is_symlink():
                    raise ValueError('Refusing linked source: '+name)
                data=source.read_bytes()
            if name.endswith('.cmd'):
                data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            audit(name,data)
            info=zipfile.ZipInfo('StormNotebook/'+name,(2026,1,1,0,0,0))
            info.create_system=0
            info.external_attr=0x20
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() or len(z.namelist())!=len(entries):
            raise RuntimeError('Archive check failed')
    tmp.replace(path)
    print(path.name,len(entries),path.stat().st_size)
    return path


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    archives=[archive('source',files(SOURCE)),archive('windows-x64',windows())]
    (OUT/'SHA256SUMS.txt').write_text(''.join(
        hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in archives),encoding='ascii')
    (OUT/'使用指南.md').write_bytes((ROOT/'docs/使用指南.md').read_bytes())
