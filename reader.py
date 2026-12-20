import sys, os, json, re, hashlib, sqlite3, time, importlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE/'vendor'),str(BASE/'vendor/heroprotocol/versions')]
import mpyq,protocol91756 as protocol
from contextlib import closing
from updater import home
def default_folder():
    docs=Path.home()/'Documents'
    if os.name=='nt':
        import ctypes
        buf=ctypes.create_unicode_buffer(32768)
        if ctypes.windll.shell32.SHGetFolderPathW(None,5,None,0,buf)==0 and buf.value:
            docs=Path(buf.value)
    return docs/'Heroes of the Storm/Accounts'

ROOT=default_folder()
DOTNET=str(BASE/'dotnet/dotnet.exe') if (BASE/'dotnet/dotnet.exe').is_file() else 'dotnet'
status={}
def database_in(base):
    path=base/'notebook.sqlite'
    return path if path.is_file() else base/'data'/'notebook.sqlite'

def database_paths():
    # The launcher directory stays the same even when running an update slot.
    base=home(BASE)
    return base,database_in(base)

def db():
    _,path=database_paths()
    path.parent.mkdir(exist_ok=True)
    c=sqlite3.connect(path,timeout=30)
    c.executescript("""PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, stamp TEXT, owner TEXT, uid TEXT, payload TEXT, error TEXT);
    CREATE TABLE IF NOT EXISTS tags(id TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE IF NOT EXISTS settings(id TEXT PRIMARY KEY,value TEXT);""")
    return c

def txt(x):return x.decode('utf8','replace').strip() if isinstance(x,bytes) else str(x or '')
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def version(c):
    row=c.execute("SELECT value FROM settings WHERE id='revision'").fetchone()
    return row[0] if row else ''
def updated(c):
    c.execute("INSERT OR REPLACE INTO settings VALUES ('revision',?)",(str(time.time_ns()),))

def replay_folder(connection=None):
    if connection is None:
        with closing(db()) as connection:
            return replay_folder(connection)
    row=connection.execute("SELECT value FROM settings WHERE id='replay_folder'").fetchone()
    return Path(row[0]) if row else ROOT

def configured(c):
    return bool(c.execute("SELECT 1 FROM settings WHERE id='replay_folder'").fetchone()
                or c.execute('SELECT 1 FROM files LIMIT 1').fetchone())

def set_replay_folder(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError('请选择录像文件夹')
    folder=Path(value.strip()).expanduser()
    if not folder.is_absolute() or not folder.is_dir():
        raise ValueError('请输入存在的文件夹的完整路径')
    folder=folder.resolve(strict=True)
    with os.scandir(folder) as entries:
        next(entries,None)
    with closing(db()) as connection, connection:
        connection.execute("INSERT OR REPLACE INTO settings VALUES ('replay_folder',?)",(str(folder),))
        updated(connection)
    return folder

def save_tags(c, changes):
    # Compare against the values shown by the editor before committing the entire batch.
    with c:
        c.execute("BEGIN IMMEDIATE")
        conflicts={}
        for uid,before,after in changes:
            if not re.fullmatch(r'\d+-Hero-\d+-\d+',uid) or not isinstance(after,str) or len(after)>500:
                raise ValueError('账号 ID 无效或标签超过 500 字')
            r=c.execute('SELECT value FROM tags WHERE id=?',(uid,)).fetchone()
            now=r[0] if r else ''
            if now!=before and now!=after:conflicts[uid]=now
        if conflicts:return conflicts
        for uid,_,after in changes:
            if after:c.execute('INSERT OR REPLACE INTO tags VALUES (?,?)',(uid,after))
            else:c.execute('DELETE FROM tags WHERE id=?',(uid,))
        if changes:updated(c)
    return {}

def settled(players):
    return {(p[3],p[4]) for p in players} in ({(0,1),(1,2)},{(0,2),(1,1)})

def stamp_of(st):return f'{st.st_size}/{st.st_mtime_ns}'
def parse(job):
    path,stamp,owner=job
    try:
        with open(path,'rb') as f:
            a=mpyq.MPQArchive(f,listfile=False)
            if os.fstat(f.fileno()).st_size<a.header['offset']+a.header['archive_size']:
                raise ValueError('录像尚未写完')
            h=protocol.decode_replay_header(a.header['user_data_header']['content'])
            build=h['m_version']['m_baseBuild']
            d=protocol.decode_replay_details(a.read_file("replay.details"))
            b=a.read_file("replay.server.battlelobby") or b''
            data=a.read_file("replay.initData")
        mode,seed=None,None
        try: pr=importlib.import_module("protocol"+str(build))
        except ImportError:pr=protocol
        try:
            # Only decode user list and game description; collection sections vary by patch.
            dec=pr.BitPackedDecoder(data,pr.typeinfos)
            sync=pr.typeinfos[pr.replay_initdata_typeid][1][0][0][1]
            fields=pr.typeinfos[sync][1][0]
            users=dec.instance(fields[0][1])
            gd=dec.instance(fields[1][1])
            opts=gd['m_gameOptions']
            mode=opts.get('m_ammId') if opts.get('m_amm') or opts.get('m_ammId') else -1
            seed=gd['m_randomValue']
        except Exception: pass
        people=[];groups={}; raw=d['m_playerList'] or []
        names=Counter(x['m_name'] for x in raw)
        ordered={}
        if max(names.values(),default=0)>1:
            try:
                slots=dec.instance(fields[2][1])['m_slots']
                handles=sorted((z['m_userId'],txt(z['m_toonHandle'])) for z in slots if z['m_userId'] is not None and z['m_toonHandle'])
                hits=sorted((m.start(),nm) for nm in names for m in re.finditer(re.escape(nm)+rb'#[0-9]+',b)
                            if m.start()>15 and b[m.start()-1]==len(m.group()))
                if len(hits)==len(handles) and all(users[u]['m_name']==nm for (u,_),(_,nm) in zip(handles,hits)):
                    ordered={handle:pos for (_,handle),(pos,_) in zip(handles,hits)}
            except Exception:pass
        # Validate the byte-aligned length, lobby prefix and party flag before using the lobby suffix.
        for x in raw:
            if x['m_observe']:continue
            t=x['m_toon']
            uid=f"{t['m_region']}-Hero-{t['m_realm']}-{t['m_id']}" if t['m_id'] and x['m_control']==2 else ''
            name=txt(x['m_name'])
            group=None
            if uid and (names[x['m_name']]==1 or uid in ordered):
                matches=[m for m in re.finditer(re.escape(x['m_name'])+rb'#[0-9]+',b)
                         if m.start()>=15 and b[m.start()-1]==len(m.group()) and ordered.get(uid,m.start())==m.start()]
                if len(matches)==1:
                    m=matches[0];j=m.start();name=txt(m.group())
                    if b[j-2]&32 and b[j-10]&16 and b[j-15:j-13]==b'\x40\x00':
                        key=(x['m_teamId'],b[j-10]>>5,b[j-9:j-2],b[j-2]&31)
                        group=groups.setdefault(key,len(groups)+1)
                    elif b[j-2]&48==32 and b[j-7:j-5]==b'\x40\x00':
                        group=0
            people.append([uid,name,txt(x['m_hero']),x['m_teamId'],x['m_result'],group])
        ts=int(d['m_timeUTC'])//10000000-11644473600
        date=datetime.fromtimestamp(ts,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
        ids=sorted(x[0] for x in people if x[0])
        if not owner and b:
            # Copied replays can live outside the standard account directory tree.
            from live import decode
            import subprocess
            try:
                local=[p['id'] for p in decode(b)['players'] if p['owner'] and p['id'] in ids]
                if len(local)==1:owner=local[0]
            except (ValueError,OSError,subprocess.SubprocessError,KeyError):pass
        key=[build,seed or ts,ids] if ids else [build,ts,seed]
        ident=hashlib.sha256(dump(key).encode()).hexdigest()[:24]
        return (path,stamp,owner,ident,dump([date,txt(d['m_title']),mode,people,build]),'')
    except Exception as e:
        return (*job,'','',type(e).__name__+': '+str(e)[:250])

def scan():
    status.update(busy=True,done=0,total=0,error='',new=0)
    c=None
    try:
        c=db()
        folder=replay_folder(c)
        if not folder.is_dir():raise OSError('找不到录像目录 '+str(folder))
        old=dict(c.execute("SELECT path,stamp FROM files WHERE error=''"))
        todo=[]
        def fail(e):raise e
        for directory,_,names in os.walk(folder,onerror=fail):
            for n in names:
                if not n.lower().endswith('.stormreplay'):continue
                p=Path(directory)/n
                owner=next((v for v in p.parts if re.fullmatch(r'\d+-Hero-\d+-\d+',v)),'')
                st=p.stat()
                stamp=stamp_of(st)
                status['total']+=1
                if old.get(str(p))!=stamp:todo.append((str(p),stamp,owner))
        status['new']=len(todo)
        status['done']=status['total']-len(todo)
        if todo:
            with ProcessPoolExecutor(max_workers=min(6,len(todo),os.cpu_count() or 1)) as pool:
                for i,row in enumerate(pool.map(parse,todo,chunksize=12)):
                    if stamp_of(os.stat(row[0]))==row[1]:
                        c.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?,?,?)",row)
                        updated(c)
                    status['done']+=1
                    if i%100==0:c.commit()
            c.commit()
    except Exception as e:status['error']=str(e)
    finally:
        if c:c.close()
        status['busy']=False

if __name__=='__main__':
    scan()
    print(status)
