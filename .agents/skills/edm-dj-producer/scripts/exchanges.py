"""Suggest listening tests from hand-marked phrases. No beat or stem detection."""
from rebuild import finite, tests


def trial(row):
    """Bind deliberate techniques on annotated cards to evidence, keeping legacy cards valid."""
    if row.get('main') in ('recast','bookend') + tests:
        return row['main']
    if 'exchange' in row:
        if row.get('main') in ('underlay','lead_in'):
            return 'split'
        if row.get('main') in ('weave','handoff','callback'):
            return 'weave'
    return None


def plan(cue, duration):
    """Use arrangement seconds. A and B name local roles, including within one song."""
    def check(condition, name):
        if not condition:
            raise ValueError('exchange.' + name)

    def moment(t):
        return finite(t) and 0 <= t <= duration

    check(isinstance(cue, dict) and set(cue) <= {'bed','low','land','lines'}, 'fields')
    bed, low, land, lines = (cue.get(k) for k in ('bed','low','land','lines'))
    for name, value in [('bed',bed), ('land',land)]:
        check(value is None or moment(value), name)
    notes, tags = [], set()
    if low is not None:
        check(isinstance(low, list) and len(low)==2 and all(map(moment,low)), 'low')
        stop, start = low
        if start < stop:
            notes.append(f'低频重叠 {start:g}–{stop:g}s，分听两套底鼓和贝斯')
        elif start > stop:
            notes.append(f'低频留空 {start-stop:.2f}s，关节拍器听脉搏')
        else:
            notes.append(f'低频同点交接 {start:g}s，查双击')

    check(isinstance(lines, list) and len(lines)>=2, 'lines')
    starts, active, tail = {}, [], None
    for i, row in enumerate(lines):
        key = f'lines[{i}]'
        check(isinstance(row,list) and len(row)==3, key)
        who, start, end = row
        check(who in ('A','B') and moment(start) and moment(end) and start < end, key)
        check(i==0 or start >= lines[i-1][1], key+'.order')
        active = [(j,r,t) for j,r,t in active if t > start]
        for j, r, t in active:
            notes.append(f'{r}{j} 与 {who}{i+1} 共唱 {start:g}–{min(t,end):g}s，核主次、气口与收字')
        if tail is not None and start >= tail:
            notes.append(f'{tail:g}–{start:g}s 句间空位 {start-tail:.2f}s')
        active.append((i+1, who, end))
        tail = end if tail is None else max(end,tail)
        starts.setdefault(start,set()).add(who)
    check({row[0] for row in lines}=={'A','B'}, 'lines.A+B')
    first_b = next(start for who,start,end in lines if who=='B')
    if bed is not None:
        notes.insert(0,f'B 人声相对 B 伴奏 {first_b-bed:+.2f}s')
        if bed < first_b and any(who=='A' and start < first_b and end > bed for who,start,end in lines):
            tags.add('bed_first')
        if first_b < bed:
            tags.add('voice_first')
    if land is not None:
        notes.insert(0,f'B 首句起至落点 {land-first_b:+.2f}s')
        if bed is None and first_b < land:
            notes.append('只知人声早于落点，换底顺序待核')
    # Simultaneous onsets supply no evidence of taking turns.
    turns = []
    for group in starts.values():
        if len(group)==1 and (not turns or group!=turns[-1]):
            turns.append(group)
    if len(turns) >= 4:
        tags.add('interlock')
    return tags, notes
