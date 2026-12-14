"""Local evidence checks. Run from project root. No media is uploaded."""
import hashlib, json, subprocess, datetime
from pathlib import Path
import music

stages = ['prep','design','trials','listen','review','audit','render','qa','close']

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def fields(row, names):
    for name in names.split():
        v = row.get(name)
        require(isinstance(v,str) and v.strip().lower() not in ('','todo','tbd','unknown','待填','待听'), '缺少实证 '+name)

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):
            h.update(b)
    return h.hexdigest()

def check(args, dj):
    base, target = args.folder, args.stage
    hashes = {}
    def file(name):
        p = Path(name)
        require(p.is_file() and p.stat().st_size, '缺文件 '+str(p))
        hashes[str(p)] = digest(p)
        return p
    def read(name):
        return json.loads(file(base/(name+'.json')).read_text())
    def stamp(stage):
        dest = base/(stage+'.pass')
        if dest.exists():
            require(json.loads(dest.read_text())['files']==hashes, stage+' 证据已变，另开修订目录重新核验')
        else:
            require(stage==target, '请先完成 '+stage)
            with dest.open('x') as f:
                json.dump(dict(workflow='1.3',time=datetime.datetime.now().astimezone().isoformat(),files=hashes),f,indent=2)
        if stage==target:
            print('PASS',stage, dest,'仅核证据，待本人听评')
            return True

    cfg = read('scope')
    ids, focus = cfg['ids'], cfg['focus']
    require(len(set(ids))==len(ids)>=2 and focus and len(set(focus))==len(focus) and cfg['limit']>0,'核范围')
    prep = read('prep')
    require(set(prep['clips'])==set(ids),'逐段备齐 '+str(ids))
    for k,c in prep['clips'].items():
        fields(c,'beat harmony hook stems phrase')
        require(0<c['bpm']<400 and 1<=c['energy']<=5 and 0<=c['in']<c['out'],'核速度能量和乐句 '+k)
        for source in c['sources']:
            file(source)
        require(c['sources'],'缺原曲 '+k)
        dj.shape(file(c['cut']))
    for k in focus:
        alt = prep['alternates'][k]
        fields(alt,'fit')
        file(alt['path'])
    if stamp('prep'): return
    # Let projects that already passed prep under v1.2 opt in without invalidating that stamp.
    musical = (json.loads((base/'prep.pass').read_text()).get('workflow')=='1.3'
               or (base/'music.json').exists() or 'musicChecks' in cfg)

    d = read('design')
    orders = d['orders']
    require(len(orders)>=2 and len({tuple(o['ids']) for o in orders})>=2,'须比较两种编排')
    for o in orders:
        fields(o,'heard')
        require(sorted(o['ids'])==sorted(ids),'编排缺段')
        dj.shape(file(o['rough']))
    require(len({hashes[str(Path(o['rough']))] for o in orders})>=2,'粗排音频重复')
    card = json.loads(file(d['card']).read_text())
    dj.plan(card)
    seq = [c['id'] for c in card['clips']]
    require([c['id'] for c in card['clips'] if c['role']=='lead'] in [o['ids'] for o in orders] and card['duration']<=cfg['limit'],'核主段次序与总长')
    require([(s['from'],s['to']) for s in card['seams']]==list(zip(seq,seq[1:])),'逐处列出接缝')
    for s in card['seams']:
        fields(s,'why main reject')
        require(s['main'] in dj.rules,'策略 ID 未识别')
    for k in focus:
        fields(d['fixes'],k)
    sweep = read('sweep')
    fields(sweep,'problem test')
    ids_by_seam = [str(i+1) for i in range(len(card['seams']))]
    require(set(sweep['seams'])==set(ids_by_seam),'同类问题须逐缝排查，按计划顺序从 1 编号')
    assigned = set()
    for i,row in sweep['seams'].items():
        fields(row,'heard action')
        if row['trial']:
            assigned.add(row['trial'])
        else:
            require(cfg.get('allSeams') is not True,'全曲返工不能跳过接缝 '+i)
            fields(row,'keepReason')
    require(set(focus)<=assigned,'重点未关联实际接缝')
    if cfg.get('allSeams'):
        require(len(assigned)==len(ids_by_seam),'全曲返工须逐缝独立对照')
    if stamp('design'): return

    trials = read('trials')
    require(assigned==set(trials),'每个待改接缝须对应实际对照')
    keys = {}
    used = set()
    for k,r in trials.items():
        fields(r,'window')
        folder = Path(r['blind'])
        key = json.loads(file(folder/'.blind.json').read_text())
        keys[k] = key
        require(len(key) in (2,3) and set(key)==set(map(str,range(1,len(key)+1))),'核编号')
        require(set(r['methods'])=={v['variant'] for v in key.values()} and len(set(r['methods'].values()))==len(key),'逐版写不同做法')
        fields(r['methods'],' '.join(r['methods']))
        shapes,levels = [],[]
        for n in key:
            p = file(folder/(n+'.wav'))
            require(hashes[str(p)] not in used,'重复候选 '+str(p))
            used.add(hashes[str(p)])
            shapes.append(dj.shape(p))
            level,peak = dj.meter(p)
            require(peak<=-1,'峰值过高')
            levels.append(level)
        require(all(x==shapes[0] for x in shapes) and max(levels)-min(levels)<=.61,'未对齐或未等响')
    if stamp('trials'): return
    notes = read('listen')
    for k,key in keys.items():
        for n in key:
            fields(notes[k][n],'time heard')
    if stamp('listen'):
        print({k:{n:v['variant'] for n,v in key.items()} for k,key in keys.items()})
        return
    decisions = read('review')
    for k,key in keys.items():
        r = decisions[k]
        fields(r,'why reject context')
        require(r['pick'] in key and r['pass'] is True,'重新试接 '+k)
        dj.shape(file(r['audio']))
    if stamp('review'): return
    def pair(before,after,k):
        require(dj.shape(before)==dj.shape(after),'前后同窗须对齐 '+k)
        def pcm(path):
            return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path.resolve()),
                '-map','0:a:0','-c:a','pcm_s24le','-f','hash','-hash','sha256','-'])
        fingerprints = frozenset([pcm(before),pcm(after)])
        require(len(fingerprints)==2,'前后音频未改 '+k)
        return fingerprints
    audit = read('audit')
    for k in trials:
        a = audit[k]
        fields(a,'at diagnosis change recheck')
        require(a['resolved'] is True,'仍有问题，回到试接 '+k)
        before,after = file(a['before']),file(a['after'])
        pair(before,after,k)
    if musical:
        music.audit(read('music'),cfg,file,dj,pair)
    if stamp('audit'): return
    if target=='render':
        require(args.command,'render 后需 -- 命令')
        subprocess.run(args.command,check=True)
        stamp('render')
        return
    stamp('render')
    qa = read('qa')
    fields(qa,'fullListen energy coverage')
    file(qa['cue'])
    for k in focus:
        fields(qa['checks'],k)
    p = file(qa['master'])
    spec = dj.shape(p)
    a,b = map(int,spec['time_base'].split('/'))
    seconds = spec['duration_ts']*a/b
    level,peak = dj.meter(p)
    require(0<seconds<=cfg['limit'] and peak<=0,'全曲时长或峰值超限')
    require(qa['openIssues']==[],'仍有未修问题，不能交付')
    if musical:
        music.qa(qa['music'],card,seconds)
    require(set(qa['seams'])==set(ids_by_seam),'须从最终母带逐缝复听')
    for i in ids_by_seam:
        r = qa['seams'][i]
        fields(r,'pulse bridge neighbors')
        require(r['pass'] is True and 0<=r['start']<card['seams'][int(i)-1]['at']<r['end']<=seconds,
                '未覆盖实际接缝或未通过 '+i)
    print(round(seconds,3),'s',level,'LUFS',peak,'dBTP')
    if stamp('qa'): return
    for k in trials:
        require(any(cfg['version'] in h['cue'] and k in h['cue'] and h['status'] in ('tested','revise','accepted') for h in dj.records()),'缺历史听评 '+k)
    stamp('close')
