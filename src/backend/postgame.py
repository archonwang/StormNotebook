"""Watch for stable replay files. An editor is opened only after the transaction commits."""
import os, re, sys, time, json, queue, subprocess
from contextlib import closing
from pathlib import Path
import reader

def walk(directory):
    with os.scandir(directory) as entries:
        for e in entries:
            if e.is_dir(follow_symlinks=False):
                if not e.is_junction():yield from walk(e.path)
            elif e.name.lower().endswith('.stormreplay'):
                yield e.path,e.stat()

def personal(g):
    owners={o for o,_ in g['sources'] if o}
    matches=[p for p in g['players'] if p[0] in owners]
    return matches[0] if len(matches)==1 else None

class Postgame:
    def __init__(self,library,finish):
        self.library=library
        self.finish=finish
        self.commands=queue.Queue()
        self.checked={}
        self.pending={}
        self.completed=set()
        self.editors={}
        self.message='等待新录像'
        self.started=time.time()
        with closing(reader.db()) as c:
            row=c.execute("SELECT value FROM settings WHERE id='post_popup'").fetchone()
            self.enabled=not row or row[0]=='1'

    def load_index(self):
        with closing(reader.db()) as c:
            for path,stamp,uid,payload in c.execute("SELECT path,stamp,uid,payload FROM files WHERE error=''"):
                self.checked[path]=stamp
                if reader.settled(json.loads(payload)[3]):self.completed.add(uid)

    def configure(self,enabled):
        with closing(reader.db()) as c, c:
            c.execute("INSERT OR REPLACE INTO settings VALUES ('post_popup',?)",(str(int(enabled)),))
        self.enabled=enabled

    def edit(self,g):
        me=personal(g)
        if not me:raise ValueError('无法确认本人账号，仍可在玩家名册中编辑')
        if g['id'] in self.editors and self.editors[g['id']].poll() is None:
            self.message='该局编辑窗口已打开，可用 Alt + Tab 切换'
            return
        editor=Path(__file__).with_name("tag_editor.py")
        p=subprocess.Popen([sys.executable,'-E',str(editor)],stdin=subprocess.PIPE,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        self.editors[g['id']]=p
        with p.stdin as pipe:
            pipe.write(reader.dump([str(reader.BASE),g,me]).encode('utf8'))
        self.message='已入库 · '+g['map']+' · '+me[1]+' · '+g['date']

    def poll(self):
        for uid,p in list(self.editors.items()):
            if p.poll() is not None:
                if p.returncode:self.message='赛后编辑窗口异常退出，可重新打开最近一局'
                del self.editors[uid]
        now=time.monotonic()
        fresh=set()
        folder=reader.replay_folder()
        for path,st in walk(folder):
            stamp=reader.stamp_of(st)
            if self.checked.get(path)==stamp:continue
            prev=self.pending.get(path)
            if not prev or prev[0]!=stamp:
                self.pending[path]=(stamp,now+2,0)
                continue
            if now<prev[1]:continue
            owner=next((v for v in Path(path).parts if re.fullmatch(r'\d+-Hero-\d+-\d+',v)),'')
            row=reader.parse((path,stamp,owner))
            try:
                if reader.stamp_of(os.stat(path))!=stamp:continue
            except OSError:continue
            uid,payload,error=row[3:]
            if error:
                self.pending[path]=(stamp,now+min(180,3*2**min(prev[2],6)),prev[2]+1)
                self.message='等待录像可读取，将重试 · '+Path(path).name
                continue
            with closing(reader.db()) as c, c:
                c.execute('INSERT OR REPLACE INTO files VALUES(?,?,?,?,?,?)',row)
                reader.updated(c)
            self.checked[path]=stamp
            self.pending.pop(path,None)
            self.message='已自动导入 · '+Path(path).stem
            players=json.loads(payload)[3]
            if reader.settled(players) and uid not in self.completed:
                self.completed.add(uid)
                if st.st_mtime>=self.started-2:
                    self.finish(uid)
                    fresh.add(uid)
        if fresh and self.enabled:
            # Bulk import must not open a window for every file.
            for g in self.library()['games']:
                if g['id'] in fresh and personal(g):
                    self.edit(g)
                    break

    def run(self):
        self.load_index()
        next_check=0
        while True:
            try:
                try:cmd=self.commands.get(timeout=max(0,next_check-time.monotonic()))
                except queue.Empty:cmd=None
                if cmd:
                    game=next((g for g in self.library()['games'] if
                        g['valid'] and personal(g) and (cmd=='recent' or g['id']==cmd)),None)
                    if game:self.edit(game)
                    else:self.message='没有找到可编辑的对局'
                if time.monotonic()>=next_check:
                    if not reader.status.get('busy'):self.poll()
                    next_check=time.monotonic()+3
            except Exception as e:
                self.message='赛后更新异常 · '+str(e)[:180]
                next_check=time.monotonic()+5
