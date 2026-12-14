"""Musical checks within sections, independent of the transition list."""
import json
import math
from pathlib import Path

checks = ('weave','bridge','mute','outside')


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
                       turn='',inside='',layers='') for k in cfg['ids']}
    data = dict(opening='',ending='',required=keys,sections=sections,
                tests={k:dict(before='',after='',heard='') for k in keys if k!='outside'},
                outside=[dict(song='',source='',fit='',decision='')] if 'outside' in keys else [])
    path = args.folder/'music.json'
    with path.open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    print(path,'逐段填实际听感，见 references/music.md')


def audit(data, cfg, file, dj, pair):
    from gates import require, fields
    fields(data,'opening ending')
    require(set(data['sections'])==set(cfg['ids']),'须逐段回听样板、段内剪口、独放和附加层')
    for k,row in data['sections'].items():
        fields(row,'hook inside layers')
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


def qa(notes,card,seconds):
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
        require(type(t) in (int,float) and math.isfinite(t) and start<=t<end,
                '母带听点须落在对应主段 '+c['id'])
