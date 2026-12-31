"""Mixroom 1.4 — localhost only. All times are project seconds relative to origin."""
import argparse
import contextlib
import fcntl
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parent/'.dj-private'/'MixRoom'
EXT = {'wav', 'mp3', 'flac', 'aif', 'aiff', 'm4a', 'ogg', 'aac', 'opus', 'webm'}
MAX_FILE = 512*1024**2

class Conflict(Exception):
    pass

def check(ok, message='工程内容有误'):
    if not ok:
        raise ValueError(message)

def key(value):
    check(isinstance(value,str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',value),'标识不合法')
    return value

def number(x, a, b):
    check(type(x) in (float,int) and a <= x <= b and math.isfinite(x),f'数值应在 {a:g} 到 {b:g} 之间')
    return x

def title(x, n=100):
    check(isinstance(x,str) and 0 < len(x.strip()) <= n, '请填写有效名称或备注')
    return x.strip()

def media(root, name):
    check(isinstance(name,str) and re.fullmatch(r'[0-9a-f]{32}\.[a-z0-9]+',name)
          and name.split('.')[-1] in EXT,'素材编号无效')
    f = root/'media'/name
    check(f.is_file() and not f.is_symlink(),'找不到音频，请重新导入')
    return f

def validate(root,p):
    key(p['id'])
    title(p['title'])
    number(p['origin'],0,86400)
    number(p['bpm'],30,300)
    number(p['beat'],0,86400)
    number(p['monitorDb'],-60,0)
    if 'barMap' in p:
        bars=p['barMap']
        check(isinstance(bars,list) and 2<=len(bars)<=50000,'小节位置表无效')
        check(all(number(b,0,100800)>=0 for b in bars) and all(.5<=b-a<=12 for a,b in zip(bars,bars[1:])),'请检查小节长度')
    ids = set()
    check(isinstance(p['tracks'],list) and len(p['tracks'])<=128,'最多 128 轨')
    for t in p['tracks']+([p['reference']] if p['reference'] is not None else []):
        check(key(t['id']) not in ids,'轨道 ID 重复')
        ids.add(t['id'])
        title(t['name'])
        media(root,t['asset'])
        d=number(t['duration'],0.00001,14400)
        offset=number(t.get('offset',0),0,14400)
        length=number(t.get('sourceDuration',14400),0.00001,14400)
        check(offset+d<=length+1e-6,'片段超出素材范围')
        for field in ('edgeIn','edgeOut','crest'):
            if field in t:number(t[field],0,1)
        number(t['start'],0,86400)
        number(t['db'],-60,12)
        number(t['pan'],-1,1)
        number(t['fadeIn'],0,d)
        number(t['fadeOut'],0,d)
        check(t['fadeIn']+t['fadeOut']<=d+1e-8,'淡入和淡出之和超过片长')
        check(type(t['mute']) is bool and type(t['solo']) is bool)
    check(isinstance(p['notes'],list) and len(p['notes'])<=2000)
    markers=set()
    for m in p['notes']:
        check(key(m['id']) not in markers)
        markers.add(m['id'])
        number(m['at'],0,100800)
        if m.get('kind')=='transition':
            check(type(m.get('resolved')) is bool,'标记状态无效')
            if 'end' in m:
                check(number(m['end'],0,100800)>m['at'],'标记终点必须晚于起点')
            if 'sourceName' in m:
                title(m['sourceName'])
        title(m['text'],500)
        check(not m['track'] or m['track'] in ids,'备注轨道不存在')

def path(root,pid):
    return root/'projects'/(key(pid)+'.json')

def load(root,pid):
    return json.loads(path(root,pid).read_text())

def save(root,project,create=False):
    validate(root,project)
    f=path(root,project['id'])
    with (root/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        old=load(root,project['id']) if f.exists() else None
        rev=old['revision'] if old else 0
        if (not old)!=create or project['revision']!=rev:
            raise Conflict('另一端已保存新版。你的编辑仍留在本页。')
        if old:
            check(old['reference']==project['reference'] and old['origin']==project['origin'],'原始参考不可修改')
            archive=root/'history'/project['id']
            archive.mkdir(exist_ok=True)
            with contextlib.suppress(FileExistsError):
                with (archive/f'{rev:06d}.json').open('xb') as copy:
                    copy.write(f.read_bytes())
        project=dict(project,revision=rev+1,updated=datetime.now().astimezone().isoformat(timespec='microseconds'))
        with tempfile.NamedTemporaryFile(dir=f.parent,mode='w',delete=False) as tmp:
            json.dump(project,tmp,ensure_ascii=False,allow_nan=False,indent=2)
            tmp.write('\n')
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name,f)
    return project

def create_project(root,data):
    base=data.get('copy')
    if base:
        p=dict(base)
    else:
        p=dict(origin=0,bpm=data.get('bpm',128),beat=0,tracks=[],notes=[],monitorDb=-5,reference=None)
    p.update(id='mix_'+uuid.uuid4().hex[:12],title=title(data['title']),revision=0)
    return save(root,p,True)

def library_id(root):
    stat=root.stat()
    return f'{stat.st_dev}-{stat.st_ino}'

def catalog(root):
    items=[]
    unavailable=[]
    for f in (root/'projects').glob('*.json'):
        try:
            p=load(root,f.stem)
            check(key(p['id'])==f.stem)
            item={k:p[k] for k in ('id','title','revision','updated')}
            datetime.fromisoformat(item['updated'])
            title(item['title'])
            duration=max((t['start']+t['duration'] for t in p['tracks']),default=0)
            items.append(dict(item,tracks=len(p['tracks']),duration=duration,bpm=p['bpm'],variable=bool(p.get('barMap'))))
        except (ValueError,TypeError,KeyError,OSError):
            unavailable.append(f.stem)
    items.sort(key=lambda item:datetime.fromisoformat(item['updated']).astimezone(),reverse=True)
    return dict(app='Mixroom',projects=items,unavailable=unavailable)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,status,body,kind='application/json; charset=utf-8'):
        if not isinstance(body,Path):
            body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.send_header('Content-Length',str(body.stat().st_size if isinstance(body,Path) else len(body)))
        self.end_headers()
        if isinstance(body,Path):
            with body.open('rb') as f:
                shutil.copyfileobj(f,self.wfile)
        else:
            self.wfile.write(body)

    def dispatch(self,writing=False):
        host=f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host:
            return self.send(403,{'error':'仅限本机'})
        root=self.server.root
        route=urlsplit(self.path).path
        if not writing:
            if route in ('/','/index.html','/style.css','/app.js','/icon.svg'):
                f=HERE/(route[1:] or 'index.html')
                return self.send(200,f,mimetypes.guess_type(f)[0]+'; charset=utf-8')
            if route=='/api/ping':
                return self.send(200,dict(app='Mixroom',library=library_id(root)))
            if route=='/api/projects':
                return self.send(200,catalog(root))
            if route.startswith('/api/project/'):
                return self.send(200,load(root,route[13:]))
            if route.startswith('/media/'):
                f=media(root,route[7:])
                return self.send(200,f,mimetypes.guess_type(f)[0] or 'application/octet-stream')
        else:
            check(self.headers.get('X-Mixroom')=='1','仅限工作台请求')
            length=int(self.headers.get('Content-Length','0'))
            if route.startswith('/api/media/'):
                ext=route[11:].lower()
                check(ext in EXT and 0<length<=MAX_FILE,'不支持此文件类型或大于 512 MB')
                name=uuid.uuid4().hex+'.'+ext
                with tempfile.NamedTemporaryFile(dir=root/'media',delete=False) as f:
                    while length:
                        b=self.rfile.read(min(1024**2,length))
                        check(b,'音频未传完')
                        f.write(b)
                        length-=len(b)
                os.replace(f.name,root/'media'/name)
                return self.send(201,dict(asset=name))
            check(0<length<=2097152,'工程数据过大')
            body=json.loads(self.rfile.read(length))
            if route=='/api/save':
                return self.send(200,save(root,body))
            if route=='/api/create':
                return self.send(201,create_project(root,body))
        self.send(404,{'error':'没有这个地址'})

    def handle_request(self,write):
        try:
            self.dispatch(write)
        except Conflict as e:
            self.send(409,{'error':str(e)})
        except (ConnectionError,BrokenPipeError):
            pass
        except (ValueError,KeyError,TypeError,OSError,OverflowError) as e:
            self.send(400,{'error':str(e)[:160]})

    def do_GET(self):
        self.handle_request(False)

    def do_POST(self):
        self.handle_request(True)

def marker_stamp(p,t):
    minutes,ms=divmod(round((p['origin']+t)*1000),60000)
    return f'{minutes:02}:{ms//1000:02}.{ms%1000:03}'

def marker_info(p,m):
    out=dict(m,time=marker_stamp(p,m['at']))
    if 'end' in m:
        out['endTime']=marker_stamp(p,m['end'])
    if m['track']:
        out['trackName']=next((t['name'] for t in p['tracks'] if t['id']==m['track']),'')
    return out

def changes_since(root,p,rev):
    check(1<=rev<=p['revision'],'起始版本超出范围')
    old=p if rev==p['revision'] else json.loads((root/'history'/key(p['id'])/f'{rev:06d}.json').read_text())
    def stamp(t):
        return marker_stamp(p,t)
    def fields(a,b,names):
        return {k:[a[k],b[k]] for k in names if a[k]!=b[k]}
    out=dict(project=p['title'],id=p['id'],base=rev,current=p['revision'],
             settings=fields(old,p,['title','bpm','beat','monitorDb']),tracks=[],notes=[])
    for kind,clock in [('tracks','start'),('notes','at')]:
        before={item['id']:item for item in old[kind]}
        now={item['id']:item for item in p[kind]}
        if kind=='tracks' and list(before)!=list(now):
            out['order']=list(now)
        for uid in dict.fromkeys([*now,*before]):
            a,b=before.get(uid),now.get(uid)
            if a==b:
                continue
            item=b or a
            result={'id':uid,'time':stamp(item[clock])}
            if kind=='tracks':
                result['name']=item['name']
            else:
                result.update(marker_info(p if b else old,item))
            if a and b:
                defaults=dict(offset=0,edgeIn=0,edgeOut=0,crest=1) if kind=='tracks' else dict(kind=None,end=None,resolved=False,sourceName=None)
                result['changes']=fields({**defaults,**a},{**defaults,**b},sorted(((set(a)&set(b))|set(defaults))-{'asset'}))
                if a[clock]!=b[clock]:
                    result['previousTime']=stamp(a[clock])
            else:
                result['state']='added' if b else 'removed'
                if kind=='tracks':
                    result['values']={k:v for k,v in item.items() if k not in ('id','name','asset')}
            out[kind].append(result)
    return out

def launch(root,port,should_open):
    url=f'http://127.0.0.1:{port}/'
    opener=build_opener(ProxyHandler({}))
    def running():
        try:
            with opener.open(url+'api/ping',timeout=.6) as res:
                result=json.load(res)
        except (ValueError,OSError):
            return False
        return result==dict(app='Mixroom',library=library_id(root))
    if not running():
        proc=subprocess.Popen([sys.executable,'-B',str(HERE/'server.py'),'serve',
                               '--data',str(root),'--port',str(port)],
                              start_new_session=True,stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
        for _ in range(60):
            time.sleep(.1)
            if running():
                break
            if proc.poll() is not None:
                raise SystemExit(f'未能启动本机工作台。请检查端口 {port} 是否已被其他服务占用。')
        else:
            raise SystemExit(f'本机工作台尚未就绪，请稍后重新双击启动器。{url}')
    print(f'Mixroom 已就绪，可关闭终端窗口。{url}',flush=True)
    if should_open:
        subprocess.run(['open',url],check=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['launch','serve','show','diff','edit','markers'],nargs='?',default='serve')
    parser.add_argument('--data',type=Path,default=DEFAULT)
    parser.add_argument('--port',type=int,default=17891)
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--project',default='skybound')
    parser.add_argument('--revision',type=int)
    parser.add_argument('--track')
    parser.add_argument('--set',dest='changes',type=json.loads,help='JSON object of editable track fields')
    parser.add_argument('--note',help='Project time (seconds from its origin), then text',nargs=2)
    args=parser.parse_args()
    root=args.data.resolve()
    for d in ('projects','media','history'):
        (root/d).mkdir(parents=True,exist_ok=True)
    if args.action=='launch':
        return launch(root,args.port,args.open)
    if args.action!='serve':
        p=load(root,args.project)
        if args.action=='diff':
            p=changes_since(root,p,1 if args.revision is None else args.revision)
        elif args.action=='markers':
            p=dict(project=p['title'],id=p['id'],revision=p['revision'],
                   notes=[marker_info(p,m) for m in sorted(p['notes'],key=lambda x:x['at'])])
        elif args.action=='edit':
            if p['revision']!=args.revision:
                parser.error(f"当前为 r{p['revision']}，请先重读，再传入 --revision")
            check(args.changes or args.note,'未提供改动')
            if args.changes:
                t=next(t for t in p['tracks'] if t['id']==args.track)
                check(set(args.changes)<={'name','db','start','fadeIn','fadeOut','pan','mute','solo','offset','duration'})
                t.update(args.changes)
                for m in p['notes']:
                    if m.get('kind')=='transition' and m['track']==t['id'] and 'end' in m:
                        m.update(at=t['start'],end=t['start']+t['duration'])
            if args.note:
                p['notes'].append(dict(id=uuid.uuid4().hex,at=float(args.note[0]),text=args.note[1],track=args.track or ''))
            p=save(root,p)
        print(json.dumps(p,ensure_ascii=False,indent=2))
        return
    url=f'http://127.0.0.1:{args.port}/'
    try:
        srv=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    except OSError:
        if args.open:
            return launch(root,args.port,True)
        raise
    srv.root=root
    print(url,flush=True)
    if args.open:
        subprocess.Popen(['open',url])
    srv.serve_forever()

if __name__=='__main__':
    main()
