"""Local evidence checks. Run from project root. No media is uploaded."""
import hashlib, json, subprocess, datetime
from pathlib import Path
import music

stages = ['prep','design','trials','listen','review','audit','render','qa','close']

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def duration_bounds(cfg, seconds=None):
    minimum, limit = cfg.get('minimum',0), cfg.get('limit')
    require(music.finite(minimum) and music.finite(limit) and 0<=minimum<=limit and limit>0,
            '核时长范围 minimum 和 limit，须为有效秒数且下限不能超过上限')
    if seconds is not None:
        require(music.finite(seconds) and seconds>0 and minimum<=seconds<=limit,
                f'全曲时长 {seconds} 秒须在 {minimum} 至 {limit} 秒内，含尾音')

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
    first = base/'prep.pass'
    initial = json.loads(first.read_text()) if first.exists() else dict(workflow='1.4', phraseCheck=1, intervalCheck=1)
    workflow = initial.get('workflow','1.2')
    intervals = initial.get('intervalCheck',0)
    phrases = initial.get('phraseCheck',0)
    require(workflow in ('1.2','1.3','1.4'),'无法识别流程版本，请先核对 prep.pass')
    modern = workflow=='1.4'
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
                json.dump(dict(workflow=workflow,phraseCheck=phrases,intervalCheck=intervals,
                               time=datetime.datetime.now().astimezone().isoformat(),files=hashes),f,indent=2)
        if stage==target:
            print('PASS',stage, dest,'仅核证据，待本人听评')
            return True

    cfg = read('scope')
    duration_bounds(cfg)
    ids, focus = cfg['ids'], cfg['focus']
    inside = cfg.get('inside',[]) if modern else []
    labels = focus+inside
    require(len(set(ids))==len(ids)>=2 and labels and len(set(labels))==len(labels)
            and all(isinstance(k,str) and k.strip() for k in labels),
            '核范围，接缝 focus 和段内 inside 的标签须唯一')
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
    musical = (modern or workflow=='1.3'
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
    duration_bounds(cfg,card['duration'])
    dj.plan(card)
    seq = [c['id'] for c in card['clips']]
    require([c['id'] for c in card['clips'] if c['role']=='lead'] in [o['ids'] for o in orders],'核主段次序')
    require([(s['from'],s['to']) for s in card['seams']]==list(zip(seq,seq[1:])),'逐处列出接缝')
    for s in card['seams']:
        fields(s,'why main reject')
        require(s['main'] in dj.rules,'策略 ID 未识别')
    for k in labels:
        fields(d['fixes'],k)
    sweep = read('sweep')
    fields(sweep,'problem test')
    ids_by_seam = [str(i+1) for i in range(len(card['seams']))]
    require(set(sweep['seams'])==set(ids_by_seam),'同类问题须逐缝排查，按计划顺序从 1 编号')
    import exchanges, rebuild
    listening_tests = {exchanges.trial(s) for s in card['seams'] + card.get('moments',[])} - {None}
    assigned = set()
    for i,row in sweep['seams'].items():
        fields(row,'heard action')
        test = exchanges.trial(card['seams'][int(i)-1])
        if test:
            label = '同底换唱或首尾呼应' if test in ('recast','bookend') else '分声部交接或编织'
            if test in rebuild.tests:
                label = '合成或编曲 '+test
            require(row['trial'],label+'须关联试接 '+i)
        if row['trial']:
            assigned.add(row['trial'])
        else:
            require(cfg.get('allSeams') is not True,'全曲返工不能跳过接缝 '+i)
            fields(row,'keepReason')
    require(set(focus)<=assigned,'重点未关联实际接缝')
    if cfg.get('allSeams'):
        require(len(assigned)==len(ids_by_seam),'全曲返工须逐缝独立对照')
    require(not assigned.intersection(inside),'段内听点须独立于换歌接缝')
    assigned.update(inside)
    if stamp('design'): return

    trials = read('trials')
    require(assigned==set(trials),'接缝与段内听点均须独立对照 '+str(sorted(assigned ^ set(trials))))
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
        score = read('music')
        missing = listening_tests - set(score['tests'])
        build_missing = missing.intersection(rebuild.tests)
        require(not build_missing, '缺合成或编曲的独立对听 '+', '.join(sorted(build_missing)))
        returns_missing = missing.intersection({'recast','bookend'})
        require(not returns_missing, '缺同底换唱或首尾呼应的听音对照 '+', '.join(sorted(returns_missing)))
        require(not missing, '缺分声部或编织的听音对照 '+', '.join(sorted(missing)))
        music.audit(score,cfg,file,dj,pair,modern)
        if phrases or 'voices' in score:
            import voices
            voice_lengths = voices.check(score,dj.shape,file,seq)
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
    for k in labels:
        fields(qa['checks'],k)
    p = file(qa['master'])
    spec = dj.shape(p)
    a,b = map(int,spec['time_base'].split('/'))
    seconds = spec['duration_ts']*a/b
    duration_bounds(cfg,seconds)
    level,peak = dj.meter(p)
    require(peak<=0,'全曲峰值超限')
    require(qa['openIssues']==[],'仍有未修问题，不能交付')
    require(set(qa['seams'])==set(ids_by_seam),'须从最终母带逐缝复听')
    if modern:
        # The bounced arrangement can move every downstream transition.
        card = dict(card,seams=[dict(s,at=qa['seams'][i]['at'])
                    for i,s in zip(ids_by_seam,card['seams'])])
        require(all(music.finite(s['at']) for s in card['seams']),'接缝须填母带实际秒数')
    if musical:
        music.qa(qa['music'],card,seconds,modern,bool(cfg.get('source')))
        import returns
        returns.qa(qa['music'],card,seconds)
        import answers
        answers.qa(qa['music'],card,seconds)
        if phrases or 'voices' in score:
            voices.final(qa['music'],voice_lengths,seconds)
            if intervals or 'intervals' in qa['music']:
                voices.intervals(qa['music'],score['voices'],card,seconds)
    for i in ids_by_seam:
        r = qa['seams'][i]
        fields(r,'pulse bridge neighbors')
        require(r['pass'] is True and 0<=r['start']<card['seams'][int(i)-1]['at']<r['end']<=seconds,
                '未覆盖实际接缝或未通过 '+i)
    if modern:
        import delivery
        music.anchors(qa,card,labels,inside,seconds)
        out = qa['delivery']
        heard = file(out['heard'])
        require(hashes[str(heard)]==out['sha256'],'试听件与记录不同，须重听实际交付音频')
        duration = delivery.check(p,heard,out['frames'],cfg.get('delivery','mp3'))
        duration_bounds(cfg,duration)
        delivery.coverage(out['windows'],duration)
        require(isinstance(out['release'],str) and out['release'].strip(),'缺交付文件路径')
        if target=='qa':
            delivery.audition_level(heard, dj.meter)
    print(round(seconds,3),'s',level,'LUFS',peak,'dBTP')
    if stamp('qa'): return
    if modern:
        release = file(out['release'])
        require(hashes[str(release)]==out['sha256'],'交付副本与试听件不同，停止交付')
    for k in trials:
        require(any(cfg['version'] in h['cue'] and k in h['cue'] and h['status'] in ('tested','revise','accepted') for h in dj.records()),'缺历史听评 '+k)
    stamp('close')
    if modern:
        print('交付前运行 DJ tracklist',base,'，核实本版时间、歌名和修改听点，随音频发在同一条消息里。')
