"""Musical checks within sections, independent of the transition list."""
import json
import math
from pathlib import Path

checks = ('split','weave','recast','bookend','bridge','mute','outside')


def finite(value):
    return type(value) in (int,float) and math.isfinite(value)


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
