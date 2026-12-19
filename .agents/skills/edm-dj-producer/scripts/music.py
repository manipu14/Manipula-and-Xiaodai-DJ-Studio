"""Musical checks within sections, independent of the transition list."""
import json
from pathlib import Path

from rebuild import finite, tests as build_tests, arrangement_tests

checks = ('split','weave','recast','bookend','bridge','mute') + build_tests + ('outside',)


def timing(pairs):
    """Compare corresponding transients, never the nearest arbitrary beat."""
    if not isinstance(pairs,list) or len(pairs)<3:
        raise ValueError('至少给出开头、中间、后段三对同一拍的秒数')
    prev = [-1,-1]
    offsets = []
    for row in pairs:
        if not (isinstance(row,list) and len(row)==2
                and all(finite(v) and v>=0 and v>p for v,p in zip(row,prev))):
            raise ValueError('两列须为各自严格递增的非负秒数 [参照拍,实测拍]')
        offsets.append((row[1]-row[0])*1000)
        prev = row
    print('实测减参照，正数晚，负数早。先核对两列是否指向同一拍，保留有意切分。')
    for (ref,actual),ms in zip(pairs,offsets):
        print(f'{ref:.4f} → {actual:.4f} s   {ms:+.1f} ms')
    print(f'首尾偏差变化 {offsets[-1]-offsets[0]:+.1f} ms，最大绝对偏差 {max(map(abs,offsets)):.1f} ms')
    print('近似恒定查整层偏移，逐渐走远查速度，突然跳变查缺拍或重复拍。须听原鼓、撤层版和无节拍器版。')


def balance(args, shape, meter):
    """Compare equally long excerpts from three aligned, gain-preserving prints."""
    paths = args.audio
    if any(p.suffix.lower() != '.wav' for p in paths) or len({p.resolve() for p in paths}) != 3:
        raise ValueError('依次提供三个不同的 WAV 文件（全混、主唱、伴奏）')
    mix_shape, voice_shape, bed_shape = map(shape, paths)
    rate = int(mix_shape['sample_rate'])
    if not (mix_shape == voice_shape == bed_shape and rate > 0
            and mix_shape['time_base'] == f'1/{rate}'):
        raise ValueError('三轨须同采样率、声道数和长度，按同一零点导出 PCM WAV')
    frames = int(mix_shape['duration_ts'])
    if not (finite(args.length) and 0 < args.length <= frames / rate):
        raise ValueError('比较窗长度超出范围')
    size = round(args.length * rate)
    if not size or len(args.starts) < 2:
        raise ValueError('至少给出两个起点和非空的比较窗')
    starts = []
    for t in args.starts:
        if not (finite(t) and 0 <= t <= frames / rate):
            raise ValueError('比较窗起点超出范围')
        first = round(t * rate)
        if first + size > frames or (starts and first <= starts[-1]):
            raise ValueError('比较窗须按起点递增且不能超过音频结尾')
        starts.append(first)
    rows = []
    for first in starts:
        mix, voice, bed = (meter(path, (first, first + size))[0] for path in paths)
        rows.append((first / rate, mix, voice, bed, voice - bed))
    print('各窗按首窗比较。先核同起点、保留混音推子、没有各自归一化，选择唱词密度相近的乐句。')
    for t, mix, voice, bed, gap in rows:
        print(f'{t:g}s  全混 {mix:.2f}  主唱 {voice:.2f}  伴奏 {bed:.2f} LUFS'
              f'  主唱减伴奏 {gap:+.2f} LU  全混变化 {mix-rows[0][1]:+.2f} LU'
              f'  人声相对伴奏变化 {gap-rows[0][4]:+.2f} LU')
    print('只提示复听位置。回到原速听换人和回唱，保留有意的强弱，不按差值自动调推子。')


def requested(scope, extra):
    keys = list(dict.fromkeys(scope.get('musicChecks',[]) + extra))
    if not set(keys) <= set(checks):
        raise ValueError('试听类型应为 '+str(checks))
    return keys


def new(args):
    cfg = json.loads((args.folder/'scope.json').read_text())
    refs = json.loads(args.refs.read_text()) if args.refs else {}
    keys = requested(cfg, args.require)
    sections = {k:dict(reference=refs.get(k,''),noReference='',hook='',soloLines=None,
                       turn='',inside='',layers='',pulse='',arc='') for k in cfg['ids']}
    data = dict(opening='',ending='',required=keys,sections=sections,
                tests={k:dict(before='',after='',heard='') for k in keys if k!='outside'},
                outside=[dict(song='',source='',fit='',decision='')] if 'outside' in keys else [])
    first = args.folder/'prep.pass'
    if not first.exists() or json.loads(first.read_text()).get('phraseCheck'):
        data['voices'] = {k:[] for k in sections}
    path = args.folder/'music.json'
    with path.open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    print(path,'逐段填实际听感。说唱、讲话、唱歌留整句，DJ phrase 检查剪口，见 references/music.md')
    print('力量和留白 · hook 记动机，arc 记蓄力、留白和爆点在哪一拍，layers 记高低声部如何交接，pulse 记伴奏 BPM、换律动和配唱重音。先单听伴奏，再等响比较同窗全混，听过下一句。')
    if not first.exists() or json.loads(first.read_text()).get('intervalCheck'):
        print('交付前逐段复听人声与伴奏音程。qa.json 的 music.intervals 按 voices 段号记录，含过门、未剪人声与纯器乐。')
    if set(keys).intersection(arrangement_tests + ('kickreturn',)):
        print('编排取舍 · 见 references/arrangement.md。原版与新案等响听到下一句。arc 写谁接手、何时收句，layers 写哪一轨进退，heard 写保留或撤回的理由。')
    if 'kickreturn' in keys:
        print('kickreturn · arc 写首击和连续回鼓的实际拍位，pulse 写谁在中间带拍。tests 留同一句直接进鼓与延后进鼓的实曲，只动底鼓，听末字、低音和下一句。')


def audit(data, cfg, file, dj, pair, modern=False):
    from gates import require, fields
    fields(data,'opening ending')
    require(set(data['sections'])==set(cfg['ids']),'须逐段回听样板、段内剪口、独放和附加层')
    for k,row in data['sections'].items():
        fields(row,'hook inside layers')
        if modern:
            fields(row,'pulse arc')
        if row.get('reference'):
            dj.shape(file(row['reference']))
        else:
            fields(row,'noReference')
        n = row['soloLines']
        require(type(n) is int and n>=0,'逐段记录最长未变化的独唱句数 '+k)
        if n>6:
            fields(row,'turn')
    required = set(requested(cfg,data['required']))
    require(required-{'outside'} <= set(data['tests']),'缺少本轮指定的试听对照')
    used = set()
    for k,row in data['tests'].items():
        require(k in checks[:-1],'未知试听类型 '+k)
        fields(row,'heard')
        left,right = file(row['before']),file(row['after'])
        pair_id = pair(left,right,k)
        require(pair_id not in used,'请分别试听不同处理 '+k)
        used.add(pair_id)
    require(isinstance(data['outside'],list) and ('outside' not in required or data['outside']),
            '缺少原曲库之外的选曲与试听取舍')
    for song in data['outside']:
        fields(song,'song source fit decision')


def qa(notes,card,seconds,modern=False,revision=False):
    from gates import require, fields
    fields(notes,'opening ending')
    leads = {c['id'] for c in card['clips'] if c['role']=='lead'}
    require(set(notes['sections'])==leads,'母带须逐段回听并标新时间')
    boundaries = [0] + [s['at'] for s in card['seams']] + [seconds]
    require(all(a < b for a,b in zip(boundaries,boundaries[1:])),'核对母带接点顺序和时长')
    for c,start,end in zip(card['clips'],boundaries,boundaries[1:]):
        if c['role']!='lead':
            continue
        row = notes['sections'][c['id']]
        fields(row,'heard')
        t = row['at']
        require(finite(t) and start<=t<end,
                '母带听点须落在对应主段 '+c['id'])
        if modern:
            fields(row,'pulse')
            a,b = row['body']
            require(finite(a) and finite(b) and 0<=a<b<=seconds and a<end and b>start,
                    '核对不含独立过门的主体起止秒 '+c['id'])
            if revision:
                previous = row['priorSeconds']
                require(finite(previous) and previous>=0,'缺上版主体秒数 '+c['id'])
                print(f"{c['id']} 主体 {previous:.2f} → {b-a:.2f} s，变化 {b-a-previous:+.2f} s")


def anchors(qa,card,labels,inside,seconds):
    from gates import require, fields
    clips = {c['id'] for c in card['clips']}
    require(set(qa.get('anchors',{}))==set(labels),'须逐一找回接缝与段内反馈对应的乐句')
    for k in labels:
        row = qa['anchors'][k]
        fields(row,'id phrase')
        t = row['at']
        require(row['id'] in clips and finite(t) and 0<=t<seconds,'复听定位越界 '+k)
        if k in inside:
            require(row['id'] in qa['music']['sections'],'段内反馈须对应主段 '+k)
            a,b = qa['music']['sections'][row['id']]['body']
            require(a<=t<b,'段内反馈未落在对应主体 '+k)
