"""Build local source phrase auditions from the studio cut index."""
import json, subprocess, wave
from html import escape
from pathlib import Path

def build(args):
    cuts = json.loads(args.cuts.read_text())
    prep = json.loads((args.folder/'prep.json').read_text())
    scope = json.loads((args.folder/'scope.json').read_text())
    order = scope['ids']
    if len(scope['focus']) != len(order)-1:
        raise ValueError('需要按原顺序提供所有接缝标签')
    out = args.out
    out.mkdir(parents=True,exist_ok=False)
    index = {}
    for n,(name,row) in enumerate(cuts.items()):
        start = max(0,row['start']-12)
        end = min(row['end']+12,row.get('limit',float('inf')))
        cue = row['cue']-start
        if not 0<=cue<end-start:
            raise ValueError(name)
        index[name] = dict(offset=start,cue=cue,tracks={})
        for kind in ('mix','a','v'):
            source = row['files'][kind][0]
            dest = out/f'{n}-{kind}.wav'
            subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-ss',str(start),'-i',source,
                            '-af',f'aresample=24000,atrim=end_sample={int((end-start)*24000)}','-ac','1','-ar','24000','-c:a','pcm_s16le',str(dest)],check=True)
            with wave.open(str(dest)) as w:
                duration = w.getnframes()/w.getframerate()
                if duration <= cue:
                    raise ValueError(('源不足',name,kind,duration,cue))
            index[name]['tracks'][kind] = dict(file=dest.name,duration=duration)
    def panel(title,names,note):
        html = '<article><h3>'+escape(title)+'</h3><p>'+escape(note)+'</p>'
        for name in names:
            row=index[name]
            html += f'<div><b>{escape(name)}</b> · 原曲 {row["offset"]+row["cue"]:.2f}s<br>'
            for k,label in zip(('mix','a','v'),('原声','伴奏','人声')):
                f = row['tracks'][k]['file']
                html += f"""<button onclick="pick(this,'{f}',{row['cue']})">{label}</button>"""
            html+='</div>'
        return html+'</article>'
    html = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Relay · 乐句工作台</title><style>body{max-width:1050px;margin:auto;background:#111820;color:#eef5ff;font:16px/1.6 system-ui;padding:15px}header{position:sticky;top:0;background:#111820;padding:10px 0}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(245px,1fr));gap:12px}article{background:#202c39;padding:16px;border-radius:12px}article:nth-child(2){background:#173936}div{margin:14px 0}button,a{color:#90efdc;background:#111820;padding:7px;display:inline-block;margin:3px;border:0;border-radius:6px;cursor:pointer}button:hover,.active{background:#adffe4;color:#112}h2{scroll-margin-top:210px}audio{width:100%}</style>
<h1>Relay · 乐句工作台</h1>先听前曲自然延伸和后曲原本的铺垫，再决定借哪一层。中间栏为备选设想。单声道供选段，制作回到原轨。
<header><nav>"""
    body=''
    for i,k in enumerate(scope['focus']):
        left,right = [prep['clips'][x] for x in order[i:i+2]]
        alt = prep['alternates'][k]
        name = alt.get('sourceId') or Path(alt['path']).name.split('.')[0]
        html+=f'<a href="#s{i}">{escape(k)}</a>'
        body+=f'<h2 id="s{i}">{escape(k)}　{escape(order[i])} → {escape(order[i+1])}</h2><section>'
        body+=panel('从哪里出来',left['detail'],left['hook'])+panel('试借一层',[name],alt['fit'])+panel('怎样进入',right['detail'],right['hook'])+'</section>'
    html+="""</nav><audio controls id="player"></audio><button onclick="if(p.src){p.currentTime=mark;p.play()}">跳到切片提示点</button><span id="info"></span></header>
<script>const p=document.querySelector('audio');let mark=0;
function pick(btn,file,cue){document.querySelectorAll('.active').forEach(b=>b.classList.remove('active'));btn.classList.add('active');mark=cue;
document.querySelector('#info').textContent=btn.parentNode.querySelector('b').textContent+' · '+btn.textContent+' · 提示点 '+cue.toFixed(2)+'s';p.src=file;p.play()}</script>"""
    (out/'index.json').write_text(json.dumps(index,indent=2))
    (out/'index.html').write_text(html+body)
    print(out/'index.html')
