"""Plan a delayed kick return. Render only the original eight-bar teaching example."""
from array import array
from math import exp, sin, tau
from random import Random
import json
import sys
import wave

from rebuild import finite


def cue(row, duration):
    """Count from an audible anchor to the first kick of the repeating pattern."""
    spec, at = row.get('kickreturn'), row.get('at')
    if not (isinstance(spec, dict) and isinstance(spec.get('carry'), str) and spec['carry'].strip()):
        raise ValueError('kickreturn.carry 需写等鼓时由哪个声部怎样维持拍感')
    if not (finite(at) and finite(duration) and 0 <= at < duration):
        raise ValueError('kickreturn.at 需在本版内')
    if set(spec) == {'bpm', 'wait_beats', 'carry'}:
        rate, beats = spec['bpm'], spec['wait_beats']
        if not (finite(rate) and 1 <= rate < 400 and type(beats) is int and 2 <= beats <= 32):
            raise ValueError('kickreturn 核 BPM 与首击到回鼓间的完整拍数 2–32')
        grid = [at + i*60/rate for i in range(beats+1)]
    elif set(spec) == {'grid', 'carry'}:
        grid = spec['grid']
        if not (isinstance(grid, list) and 3 <= len(grid) <= 33 and all(map(finite, grid))
                and grid[0] == at and all(a < b for a, b in zip(grid, grid[1:]))):
            raise ValueError('kickreturn.grid 逐拍填秒数，首项等于 at，末项是恢复连续底鼓的拍位')
    else:
        raise ValueError('kickreturn 用 bpm 和 wait_beats 或逐拍 grid，另填 carry')
    if grid[-1] >= duration:
        raise ValueError('回鼓点必须在本版内，留出复听后句的位置')
    return dict(grid=grid, carry=spec['carry'].strip())


def window(row, duration):
    """Compare a proposed return with the next audible handover, in arrangement seconds."""
    w = row['drop_window']
    if 'flat_drop' not in row['tags'] or not isinstance(row.get('kickreturn'), dict):
        raise ValueError('drop_window 需要 flat_drop 和待比较的 kickreturn 拍位')
    if not (isinstance(w, dict) and set(w) == {'handoff', 'phrase_end'}
            and all(finite(t) and row['at'] < t <= duration for t in w.values())):
        raise ValueError('drop_window 填下一次接手 handoff 和原计划乐句结束 phrase_end，均为首击后的本版秒数')
    back = cue(row, duration)['grid'][-1]
    end, change = w['phrase_end'], w['handoff']
    if end <= back:
        raise ValueError('drop_window.phrase_end 须在拟回鼓之后，标出需要展开的乐句')
    # A handover exactly at the release leaves the full phrase intact.
    short = change < end
    if change <= back:
        detail = '连续回鼓前或同拍已换主角。'
    elif short:
        detail = f'比乐句收尾早 {end-change:.4f}s。'
    else:
        detail = '有空间听完这句，仍与原版比较。'
    return short, (f'拟回鼓 {back:.4f}s，下一次接手 {change:.4f}s，'
                   f'回鼓后可用 {max(0, change-back):.4f}s，原句至 {end:.4f}s。'+detail)


def describe(row, duration):
    c = cue(row, duration)
    g = c['grid']
    return (f"首击 {g[0]:.4f}s，略过中间 {len(g)-2} 个底鼓，{g[-1]:.4f}s 起连续回鼓。"
            f"{c['carry']} 只换底鼓。A 直接进，B 延后进，听过下一句。")


def _exercise_timing(card):
    if not isinstance(card, dict) or not isinstance(card.get('moments'), list):
        raise ValueError('练习卡见 references/drop.json')
    rows = [r for r in card['moments'] if isinstance(r, dict) and r.get('main') == 'kickreturn']
    if len(rows) != 1 or 'flat_drop' not in rows[0].get('tags', []):
        raise ValueError('练习只用一处 flat_drop，主法 kickreturn')
    row = rows[0]
    c = cue(row, card.get('duration'))
    bpm = row['kickreturn'].get('bpm')
    if not (bpm and 80 <= bpm <= 180 and len(c['grid']) <= 9
            and abs(row['at']-16*60/bpm) < .00001
            and abs(card['duration']-32*60/bpm) < .00001):
        raise ValueError('练习限八小节 4/4、80–180 BPM、第五小节首击、等 2–8 拍。实曲及变速用 plan')
    return bpm, len(c['grid'])-1


def exercise(card, out):
    """A and B share a gain and identical PCM except for seven (default) drum hits."""
    from sketch import RATE, note, reflections
    bpm, wait = _exercise_timing(card)
    out.mkdir(parents=True, exist_ok=False)
    beat = 60/bpm
    def frame(b):
        return round(b * beat * RATE)
    n = frame(32)
    rng = Random(186)
    tracks = {k: [0.] * n for k in ('lead','chord','bass','kit','fx','kick','extra')}
    s = dict(bpm=bpm, body_ms=430, edge_ms=42, edge=.31, release_ms=32)

    def pitched(k, b, length, pitch, amp, kind):
        note(tracks[k], frame(b), length * beat, pitch, amp, s, kind)
        # Pairs of slightly detuned harmonics add body. Decay the upper partials first.
        if kind == 'patch' or k == 'chord':
            hz = 440*2**((pitch-69)/12)
            body = length*beat
            pos = frame(b)
            for i in range(round((body+.03)*RATE)):
                t = i/RATE
                phase = tau*hz*t
                env = min(1, t/.009, (body+.03-t)/.03)
                a, z = phase*.994, phase*1.006
                core = .4*(sin(a)+sin(z))+.2*(sin(2*a)+sin(2*z))
                edge = .21*sin(3*a)+.175*sin(4*z)+.135*sin(5*a)+.12*sin(7*z)+.065*sin(9*a)
                tracks[k][pos+i] += amp*env*(.76*core + 1.55*exp(-t/.24)*edge)
        if k == 'bass' and pitch < 48:
            pos = frame(b)
            for i in range(round(length*beat*RATE)):
                t = i/RATE
                phase = tau*440*2**((pitch-69)/12)*t
                env = min(1,t/.016,(length*beat-t)/.022)*exp(-t/.29)
                tracks[k][pos+i] += amp*env*(.27*sin(3*phase)+.17*sin(5*phase)+.10*sin(7*phase))


    def kick(k, b):
        pos = frame(b)
        for i in range(round(.267 * RATE)):
            t = i / RATE
            phase = tau*(51*t + 3.5*(1-exp(-t/.022)))
            env = min(1, t/.0015, (.267-t)/.04)
            tracks[k][pos+i] += .78*env*exp(-t/.11)*(sin(phase)+.19*sin(2*phase)+.12*sin(3*phase)+.07*sin(8*phase)*exp(-t/.024))

    def noise(k, b, size, amp, lift=False):
        prev = 0
        count = frame(size)
        for i in range(count):
            a = i/count
            x = rng.uniform(-1, 1)
            env = a*a*min(1, (1-a)*24) if lift else exp(-a*6)*min(1,i/17,(count-i)/32)
            tracks[k][frame(b)+i] += amp * env * (x - .77*prev)
            prev = x

    # Original E minor phrase. Its rhythm and pitches return after four bars.
    hook = [(.5,76,.38), (1.25,79,.19), (1.5,83,.63), (2.5,81,.29), (3.25,79,.59),
            (4.5,76,.39), (5.25,74,.18), (5.5,76,.61), (6.5,79,.38), (7.25,71,.51)]
    for offset in (0,16,24):
        for b,p,l in hook:
            if offset == 24 and b >= 6:
                p = 83 if b == 6.5 else 76
            pitched('lead', offset+b, l, p, .145, 'patch')
            pitched('lead', offset+b, l, p-12, .088, 'plain')
    # A quiet answer instead of a vocal, no imported audio.
    for b,p,l in [(8,71,1.35),(9.5,69,.72),(10.5,67,1.2),(12,66,.8),(13,67,.75),(14,71,1.42)]:
        pitched('lead',b,l,p,.125,'patch')
    roots = (40,36,43,38,40,36,43,40)
    voices = {40:(59,64,67),36:(60,64,67),43:(59,62,67),38:(57,62,66)}
    for b in range(32):
        root = roots[b//4]
        if 3 <= b < 8 or b >= 16:
            for p in voices[root]:
                pitched('chord',b+.5,.255,p,.045,'plain')
        if 6 <= b < 8 or b >= 16:
            pitched('bass',b+.28,.62,root,.405,'bass')
            pitched('bass',b+.28,.48,root+12,.10,'bass')
        if 4 <= b < 8 or b >= 16:
            noise('kit',b+.5,.33 if b < 24 else .44,.065)
            if b%2:
                noise('kit',b,.32,.12)
                noise('kit',b+.042,.24,.08)
        if b >= 16:
            kick('extra' if 16 < b < 16+wait else 'kick',b)
    for i in range(12):
        noise('kit',12+i*.5 if i<4 else 14+(i-4)*.25,.20,.027+.009*i)
    noise('fx',12,3.93,.078,True)
    noise('fx',16,1,.077)
    noise('fx',23,1,.055,True)
    noise('fx',24,1.6,.115)
    wet = reflections(tracks['lead'],frame(.25),frame(.75))
    for i,v in enumerate(wet):
        tracks['lead'][i] += .60*v
    # One shared gain. Quantize stems before summing so every delta can be null-tested.
    vals = {k: array('h', (round(19000*v*min(1,(n-1-i)/(RATE*.04)))
                          for i,v in enumerate(t))) for k,t in tracks.items()}
    totals = [sum(x) for x in zip(*vals.values())]
    base = [a-e for a,e in zip(totals,vals['extra'])]
    peak = max(max(map(abs, mix)) for mix in (totals,base))
    if peak >= 32767:
        raise ValueError('练习叠加超出余量，停止写入')
    vals.update(A=array('h',totals), B=array('h',base))
    for k, pcm in vals.items():
        if sys.byteorder == 'big':
            pcm.byteswap()
        with wave.open(str(out/(k+'.wav')), 'wb') as f:
            f.setparams((1,2,RATE,n,'NONE','NONE'))
            f.writeframes(pcm.tobytes())
    meta = dict(origin='Original eight-bar study, E minor', bpm=bpm, sr=RATE, frames=n,
                anchor=16*beat, return_at=(16+wait)*beat,
                missed=[frame(b) for b in range(17,16+wait)], peak=peak,
                A='B + extra', B='lead + chord + bass + kit + fx + kick')
    (out/'map.json').write_text(json.dumps(meta, indent=2)+'\n')
    print(out, '八小节原创练习。A 直接铺底鼓，B 保留首击后暂撤连续底鼓。实曲另做同窗对照。')
