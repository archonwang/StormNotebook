from reader import *
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading,webbrowser,urllib.request,subprocess
import updater
from situation import service as situation
monitor=None
SITUATION_ASSETS={f'/situation/{name}':(name+'.html','text/html') for name in ('overlay','analysis','widget')}
SITUATION_ASSETS['/situation/preview']=SITUATION_ASSETS['/situation/overlay']
SITUATION_ASSETS.update({f'/situation/{name}.js':(name+'.js','text/javascript') for name in ('overlay','analysis','widget','poll')})
maps=dict(zip("Cursed Hollow|Dragon Shire|Battlefield of Eternity|Tomb of the Spider Queen|Garden of Terror|Infernal Shrines|Towers of Doom|Alterac Pass|Volskaya Foundry|Sky Temple|Braxis Holdout|Lost Cavern|Silver City|Industrial District|Braxis Outpost|Hanamura Temple|Warhead Junction|Blackheart's Bay|Haunted Mines|Sandbox (Volskaya Foundry)".split('|'),"诅咒谷 巨龙镇 永恒战场 蛛后墓 恐魔园 炼狱圣坛 末日塔 奥特兰克战道 沃斯卡娅铸造厂 天空殿 布莱克西斯禁区 失落洞窟 白银城 工业园区 布莱克西斯前哨 花村寺 弹头枢纽站 黑心湾 鬼灵矿 沙盒（沃斯卡娅铸造厂）".split()))
heroes=json.loads((BASE/'heroes.json').read_text(encoding='utf8'))
maps.update({'Sandbox (Cursed Hollow)':'沙盒（诅咒谷）','Checkpoint: Hanamura':'检查点：花村'})
modes={50001:'快速比赛',50021:'人机合作',50031:'乱斗活动',50041:'试玩',50051:'非排名征召',50061:'英雄联赛',50071:'团队联赛',50091:'风暴联赛',50101:'乱斗 ARAM'}
modes[-1]='非匹配对局'
def library():
    games={};errors=[];total=0
    with closing(db()) as c:
        c.execute('BEGIN')
        revision=version(c)
        folder=str(replay_folder(c))
        ready=configured(c)
        tags=dict(c.execute('SELECT * FROM tags'))
        for path,owner,uid,payload,err in c.execute('SELECT path,owner,uid,payload,error FROM files ORDER BY path'):
            total+=1
            if err:
                errors.append([path,err])
                continue
            date,title,mode,players,build=json.loads(payload)
            for x in players:x[2]=heroes.get(x[2],x[2])
            valid=settled(players)
            g=dict(date=date,map=maps.get(title,title),mode=modes.get(mode,'其他 / 未识别'),players=players,valid=valid,build=build,id=uid)
            prev=games.get(uid)
            sources=prev['sources'] if prev else []
            sources.append([owner,path])
            g['sources']=sources
            if not prev or (valid,date)>(prev['valid'],prev['date']): games[uid]=g
    return dict(games=sorted(games.values(),key=lambda x:x['date'],reverse=True),tags=tags,errors=errors,total=total,
                root=folder,revision=revision,configured=ready,detected=not ready and Path(folder).is_dir())

host='127.0.0.1:18764'
url='http://'+host
lock=threading.Lock()
watcher=None
post=None
scan_thread=None
scan_again=False
ready_for_watch=threading.Event()
software=None

def run_scans():
    global scan_thread, scan_again
    while True:
        scan()
        with lock:
            if not scan_again:
                scan_thread=None
                ready_for_watch.set()
                return
            scan_again=False

def start_scan(wait=False,repeat=False):
    global scan_thread, scan_again
    with lock:
        if scan_thread is not None:
            scan_again |= repeat
            return
        status.update(busy=True,total=0,done=0)
        scan_thread=t=threading.Thread(target=run_scans,daemon=True)
        t.start()
    if wait:t.join(timeout=2)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,x,kind='application/json'):
        data=x if isinstance(x,bytes) else dump(x).encode()
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        ancestors="'self'" if self.path in ('/situation/widget','/situation/preview') else "'none'"
        self.send_header('Content-Security-Policy',f"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors {ancestors}; base-uri 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=host:return self.send_error(403)
        path=self.path.partition('?')[0]
        if path in SITUATION_ASSETS:
            name,kind=SITUATION_ASSETS[path]
            return self.send((BASE/'situation'/name).read_bytes(),kind)
        if monitor and path=='/situation/recap':return self.send(monitor.recap_settings())
        if monitor and path=='/situation/state':return self.send(monitor.state())
        if monitor and path=='/situation/data':return self.send(monitor.snapshot[1])
        review=re.fullmatch(r'/game/([0-9a-f]{24})/(analysis|scores)',path)
        if review:
            if review[2]=='analysis':return self.send((BASE/'situation/analysis.html').read_bytes(),'text/html')
            return self.send(situation.review(review[1]))
        if self.path=='/library':return self.send(library())
        chat_request=re.fullmatch(r'/game/([0-9a-f]{24})/chat',self.path)
        if chat_request:
            from chat import game_chat
            return self.send(game_chat(chat_request[1]))
        if self.path=='/status':return self.send(status.copy())
        if self.path=='/software' and software:return self.send(software.status())
        if self.path=='/live' and watcher:return self.send(watcher.state())
        if self.path=='/obs/state':
            from live import obs_state
            return self.send(obs_state(watcher.panel if watcher else None))
        if self.path=='/updates' and post:
            with closing(db()) as c:rev=version(c)
            return self.send(dict(revision=rev,enabled=post.enabled,message=post.message,busy=status.get('busy',False)))
        if self.path=='/health':return self.send('storm-notebook')
        static={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        static.update({'/obs':('obs.html','text/html'),'/obs/':('obs.html','text/html'),
                       '/obs/tracks.js':('obs-tracks.js','text/javascript'),
                       '/obs/scenes.js':('obs-scenes.js','text/javascript'),
                       '/obs/overlay.css':('obs.css','text/css'),'/obs/overlay.js':('obs.js','text/javascript')})
        if self.path not in static:return self.send_error(404)
        name,mime=static[self.path]
        self.send((BASE/name).read_bytes(),mime)
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('Origin')!=url:return self.send_error(403)
        if monitor and self.path in ('/situation','/situation/recap','/situation/preview'):
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=(16 if self.path=='/situation' else 512):raise ValueError()
                configure={'/situation':monitor.configure, '/situation/recap':monitor.configure_recap,
                           '/situation/preview':monitor.preview_command}[self.path]
                return self.send(configure(json.loads(self.rfile.read(size))))
            except (ValueError,TypeError):return self.send_error(400)
        if self.path=='/software' and software:
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=64:raise ValueError()
                return self.send(software.command(json.loads(self.rfile.read(size))))
            except (ValueError,TypeError):return self.send_error(400)
        if self.path=='/scan':
            with closing(db()) as c:
                if not configured(c):return self.send_error(409)
            start_scan()
            return self.send(True)
        if self.path=='/folder/pick':
            try:
                result=subprocess.run([sys.executable,'-E',str(BASE/'choose_folder.py'),str(replay_folder())],
                                      capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
                return self.send(result.stdout.decode('utf-8'))
            except (OSError,subprocess.SubprocessError):
                return self.send({'error':'无法打开选择窗口，可直接输入路径'})
        if self.path=='/folder':
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=32768:raise ValueError('路径长度无效')
                folder=set_replay_folder(json.loads(self.rfile.read(size)))
                start_scan(repeat=True)
                return self.send({'folder':str(folder)})
            except (OSError,TypeError,ValueError) as e:
                return self.send({'error':str(e)})
        if self.path=='/postgame' and post:
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=128:raise ValueError()
                cmd=json.loads(self.rfile.read(size))
                if isinstance(cmd,bool):post.configure(cmd)
                elif cmd=='recent' or re.fullmatch('[0-9a-f]{24}',cmd):post.commands.put(cmd)
                else:raise ValueError()
                return self.send(True)
            except (ValueError,TypeError):return self.send_error(400)
        if self.path=='/live' and watcher:
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=1024:raise ValueError()
                command=json.loads(self.rfile.read(size))
                if isinstance(command,dict):watcher.configure(command)
                elif command in ('demo','show','end'):watcher.commands.put(command)
                elif isinstance(command,str) and command.startswith('demo:') and 5<len(command)<=100:
                    watcher.commands.put(command)
                else:raise ValueError()
                return self.send(True)
            except (ValueError,TypeError):return self.send_error(400)
        if self.path=='/tag':
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=16384:raise ValueError()
                uid,value,before=json.loads(self.rfile.read(size))
                with closing(db()) as c:
                    conflicts=save_tags(c,[(uid,before,value)])
                return self.send(conflicts)
            except (ValueError,TypeError):return self.send_error(400)
        return self.send_error(404)
class LegacySource(BaseHTTPRequestHandler):
    """Keep existing OBS URLs working without a second launcher or model."""
    def log_message(self,*args):pass
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:18647','localhost:18647'):
            return self.send_error(403)
        path=self.path.partition('?')[0]
        if path=='/':path='/analysis'
        if path not in ('/overlay','/analysis'):return self.send_error(404)
        self.send_response(302)
        self.send_header('Location',url+'/situation'+path)
        self.send_header('Cache-Control','no-store')
        self.end_headers()

if __name__=='__main__':
    try:
        server=ThreadingHTTPServer(('127.0.0.1',18764),Handler)
    except OSError:
        if urllib.request.urlopen(url+'/health',timeout=3).read()==b'"storm-notebook"':
            if '--test' not in sys.argv:webbrowser.open(url)
            sys.exit()
        raise
    from live import Watcher
    from postgame import Postgame
    monitor=situation.Monitor()
    threading.Thread(target=monitor.run,daemon=True,name='situation-monitor').start()
    try:
        compat=ThreadingHTTPServer(('127.0.0.1',18647),LegacySource)
    except OSError:
        print('旧直播地址被占用，请使用「局势直播」中的新地址。',flush=True)
    else:
        threading.Thread(target=compat.serve_forever,daemon=True,name='legacy-source').start()
    watcher=Watcher(library,maps,lambda:start_scan(True))
    post=Postgame(library,lambda uid:watcher.commands.put(('finished',uid)))
    with closing(db()) as c:
        if configured(c):ready_for_watch.set()
    def start_services():
        ready_for_watch.wait()
        threading.Thread(target=post.run,daemon=True).start()
        watcher.run()
    if '--boot' in sys.argv:
        token=sys.argv[sys.argv.index('--boot')+1]
        if not re.fullmatch('[0-9a-f]{24}',token):raise ValueError('无效的启动标识')
        root=updater.home(BASE)
        updater.confirm_start(root,BASE.parent.name)
        (updater.storage(root)/('ready-'+token)).touch(exist_ok=False)
    software=updater.Updater()
    if '--test' not in sys.argv:software.start()
    threading.Thread(target=start_services,daemon=True).start()
    print('风暴小本本  '+url+'\n保持此窗口运行即可自动识别加载阵容并导入赛后录像。',flush=True)
    if '--test' not in sys.argv:webbrowser.open(url)
    server.serve_forever()
