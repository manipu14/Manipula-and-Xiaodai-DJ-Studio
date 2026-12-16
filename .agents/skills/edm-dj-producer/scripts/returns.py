"""Check hand-marked musical landmarks in two passes. Positions are arrangement seconds."""
from music import finite

modes = {'bed': ('repeat_bed', 'recast'), 'opening': ('opening_return', 'bookend')}


def plan(cue, duration):
    def check(ok, name):
        if not ok:
            raise ValueError('returns.' + name)

    def time(t):
        return finite(t) and 0 <= t < duration

    def points(key, sizes):
        seq = cue.get(key)
        check(isinstance(seq, list) and len(seq) in sizes and all(time(t) for t in seq)
              and all(a < b for a, b in zip(seq, seq[1:])), key)
        return seq

    check(isinstance(cue, dict) and set(cue) <= {'kind','first','again','line','reply','land'}, 'fields')
    kind = cue.get('kind')
    check(isinstance(kind, str) and kind in modes, 'kind')
    bed = kind == 'bed'
    first = points('first', (2,) if bed else (1, 2))
    again = points('again', (2,) if bed else (1, 2))
    check(first[-1] < again[0] and len(again) <= len(first), '先标首现，再标同一动机的回归')
    notes = [f'首现 {first[0]:g}s → 再现 {again[0]:g}s，相隔 {again[0]-first[0]:.3f}s。']
    if bed:
        notes.append(f'从起句到回应，第一遍 {first[1]-first[0]:.3f}s，第二遍 {again[1]-again[0]:.3f}s。'
                     '从回应往前排新句。两遍长度不同先核速度、留白与中间的拍点。')
        delta = again[1] - first[1]
        notes.append(f'第二个对应点相隔 {delta:.3f}s，两处间距之差 {delta-(again[0]-first[0]):+.3f}s。'
                     '核对两轮和弦、鼓和留白，中段另听。相符也不能证明用了相同分轨。')
    elif len(again) == 2:
        notes.append(f'动机到原唱，开场 {first[1]-first[0]:.3f}s，收尾 {again[1]-again[0]:.3f}s。'
                     '先听只回旋律版。让末曲主唱答完，再试加开场原唱，听两人能否各自收句。')
    else:
        notes.append('只回动机。遮住曲名，听能否认出开场，再比不回归的收尾。')

    if 'line' in cue:
        line = cue['line']
        check(isinstance(line, list) and len(line) == 3 and all(finite(t) for t in line)
              and first[-1] < line[0] <= line[1] < line[2] <= duration
              and again[0] < line[2], 'line')
        start, accent, end = line
        notes.append(f'主唱重音 {accent:g}s，往前留 {accent-start:.3f}s 至吸气或弱起，保护到 {end:g}s。')
    if 'reply' in cue:
        reply = cue['reply']
        check('line' in cue and isinstance(reply, list) and len(reply) == 2
              and all(finite(t) for t in reply) and first[-1] < reply[0] < reply[1] <= duration
              and again[0] < reply[1], 'reply')
        a, b = reply
        overlap = min(b, end) - max(a, start)
        if overlap > 0:
            notes.append(f'答句与整句保护区重叠 {overlap:.3f}s。先撤掉这次回答，听字头和拖音，再试把回答放进空位。能否和唱须回听。')
        else:
            notes.append('答句与标记的人声错开，仍要听混响、换气和下一句。')
    if 'land' in cue:
        land = cue['land']
        check(time(land) and land >= again[0], 'land')
        notes.append(f'再现后 {land-again[0]:.3f}s 落重拍，查主唱与低频有没有抢同一拍。')
    return modes[kind][0], notes


def selected(card):
    """Use card order even when a later edit moves or drops a return."""
    return {f'{group}{i}': row['main']
            for group in ('seam','moment')
            for i,row in enumerate(card.get(group+'s', []), 1)
            if row.get('main') in ('recast','bookend')}


def qa(notes, card, seconds):
    from gates import fields, require
    needed = selected(card)
    if not needed:
        return
    rows = notes.get('returns')
    require(isinstance(rows,dict) and set(rows)==set(needed),
            '实交须逐处复听回归或记撤回原因 '+', '.join(needed))
    for key, row in rows.items():
        require(isinstance(row,dict), '回归记录 '+key)
        if 'omitted' in row:
            fields(row,'omitted')
            require(set(row)=={'omitted'}, '撤回后不应保留回归时间 '+key)
            continue
        fields(row,'title heard')
        first, again = row.get('first'), row.get('again')
        require(finite(first) and finite(again) and 0 <= first < again < seconds,
                '实交首现与回归时间 '+key)
