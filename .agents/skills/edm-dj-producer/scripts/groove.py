"""Plan a repeated synth idea and an independent, reversible vocal timing trial."""
from rebuild import finite


def fields(cue, keys, name):
    if not isinstance(cue, dict) or set(cue) != set(keys.split()):
        raise ValueError(f'{name} 需 {keys}')


def ordered(points):
    return (all(finite(t) for t in points) and
            all(x < y for x, y in zip(points, points[1:])))


def positive_tempo(bpm):
    return finite(bpm) and 1 <= bpm < 400


def pattern(cue, duration):
    """All times in arrangement seconds. Offset and key length in quarter-note beats."""
    fields(cue, 'bpm preview under drop offset length release_ms hits', 'groove')
    if not all(finite(n) for n in cue.values()) or not positive_tempo(cue['bpm']):
        raise ValueError('groove 核每分钟四分音符数与有限数值')
    a, b, c = (cue[k] for k in ('preview', 'under', 'drop'))
    if not finite(duration) or not ordered([a, b, c, duration]) or a < 0:
        raise ValueError('groove 核首露、歌下再现、落点和总时长')
    beat = 60 / cue['bpm']
    offset, length = cue['offset'], cue['length']
    release = cue['release_ms'] / 1000
    count = cue['hits']
    if not (type(count) is int and 1 <= count <= 64 and 0 < offset < 1 and
            0 < length < 1 and 0 <= release < beat):
        raise ValueError('groove 核亮声的拍内起点、按键拍长、释放毫秒与试排击数')
    gap = beat * (1 - offset - length) - release
    if gap <= 1e-9:
        raise ValueError('groove 释放后没有留空。缩短按键或释放，再核混响回声')
    if c + count * beat > duration + 1e-9:
        raise ValueError('groove 试排末拍超出本版')
    return dict(beat=beat, preview_beats=(b-a)/beat, under_beats=(c-b)/beat, gap=gap,
                hits=[(c+i*beat, c+(i+offset)*beat, c+(i+offset+length)*beat+release)
                      for i in range(count)])


def retime(cue, duration):
    """Map five intact landmarks from source seconds to arrangement seconds.
    Positive push brings one inner accent forward. First and return accents stay put.
    """
    fields(cue, 'source_bpm target_bpm source accent push_ms', 'retime')
    old, new = cue['source_bpm'], cue['target_bpm']
    if not (positive_tempo(old) and positive_tempo(new)):
        raise ValueError('retime 核源与目标的四分音符 BPM')
    src, anchor, shift = cue['source'], cue['accent'], cue['push_ms']
    if not (isinstance(src, list) and len(src) == 5 and ordered(src) and src[0] >= 0):
        raise ValueError('retime 按原声秒数依次标入气、重音、句中、回位、余音结束')
    if not (finite(duration) and finite(anchor) and 0 <= anchor <= duration and
            finite(shift) and abs(shift) <= duration*1000):
        raise ValueError('retime 核编排重音秒数与推拉毫秒数')
    fixed = [anchor + (p-src[1]) * old/new for p in src]
    moved = fixed.copy()
    moved[2] -= shift / 1000
    if not ordered(moved) or moved[0] < -1e-9 or moved[-1] > duration + 1e-9:
        raise ValueError('retime 推拉后顺序反转或超时。保留入气和拖尾，换锚点或给足时间')
    speeds = [(b-a)/(d-c) for a,b,c,d in zip(src,src[1:],moved,moved[1:])]
    return dict(fixed=fixed, moved=moved, base=new/old, speeds=speeds)


def plan(row, duration):
    notes = []
    if 'groove' in row:
        g = pattern(row['groove'], duration)
        hit, start, end = g['hits'][0]
        notes.extend([
            f"首露到歌下 {g['preview_beats']:.2f} 拍，再到落点 {g['under_beats']:.2f} 拍。"
            "比较全程隐藏和提前出现，落点的鼓与主奏保持相同。",
            f"一拍 {g['beat']*1000:.1f} ms。鼓 {hit:.4f}s，亮声 {start:.4f}s 入，"
            f"{end:.4f}s 放完，距下拍 {g['gap']*1000:.1f} ms。只算干声，另听湿尾。"
        ])
    if 'retime' in row:
        t = retime(row['retime'], duration)
        notes.append(f"整句速度 ×{t['base']:.5f}，时长 ×{1/t['base']:.5f}。入气、重音、句中、回位、尾音结束，单位秒。")
        for title, key in [('匀速', 'fixed'), ('试推拉', 'moved')]:
            notes.append(title+'  '+'  '.join(f'{v:.4f}' for v in t[key]))
        notes.append('各段平均速度倍率  '+'  '.join(f'{v:.4f}' for v in t['speeds'])+
                     '。锁底并保调，平滑过渡，听齿音、气口和回位。标记只供定位。')
    return notes


def exercise(card, out):
    """Eight-bar timing study. Every sound is original. No vocal or mix is input."""
    import json
    import sys
    import wave
    from array import array
    from math import exp, sin, tau, isclose
    from sketch import RATE, note

    rows, duration = card['moments'], card['duration']
    g, = [r['groove'] for r in rows if 'groove' in r]
    v, = [r['retime'] for r in rows if 'retime' in r]
    timing, voice = pattern(g, duration), retime(v, duration)
    beat = timing['beat']
    if not (80 <= g['bpm'] <= 180 and g['bpm'] == v['target_bpm'] and
            isclose(duration,33*beat) and g['preview'] == 0 and
            isclose(g['under'],8*beat) and isclose(g['drop'],24*beat) and
            g['hits'] == 8 and 5 <= g['release_ms'] <= 120 and
            isclose(v['accent'],g['under']) and voice['fixed'][-1] <= g['drop']):
        raise ValueError('八小节练习按示例的 2+4+2 小节排，另留一拍。核速度、重音和释放')
    score = card['exercise']
    fields(score, 'roots motif', 'exercise')
    for key, n, lo, hi in [('roots',8,28,55),('motif',4,55,84)]:
        x = score[key]
        if not (isinstance(x,list) and len(x)==n and all(type(p) is int and lo<=p<=hi for p in x)):
            raise ValueError('exercise.'+key)
    if not v['push_ms'] or abs(v['push_ms']) < 1:
        raise ValueError('练习请标出可比较的推拉量')
    release = g['release_ms'] / 1000
    if g['length']*beat + release >= .94*beat:
        raise ValueError('练习短音应比对照的 0.94 拍短')
    for times in (voice['fixed'], voice['moved']):
        if any((b-a)/n*.29 < release for a,b,n in zip(times, times[1:], (1,4,4,2))):
            raise ValueError('练习琴声的释放超过节拍空位，请缩短释放或调整锚点')
    out.mkdir(parents=True, exist_ok=False)
    n = round(duration*RATE)

    def empty():
        return array('f', [0.])*n

    def frame(pos):
        return round(pos * RATE)

    soft = dict(bpm=g['bpm'], body_ms=360, edge_ms=47, edge=.26, release_ms=g['release_ms'])
    bright = dict(soft, body_ms=490, edge=.78)
    bed, teaser, long, short = (empty() for _ in range(4))
    for bar, root in enumerate(score['roots']):
        # Remove the final bass beat before the return. Keep the clock audible.
        note(bed,frame(4*bar*beat),(3 if bar==5 else 4)*beat-release,root,.16,soft,'bass')
    for i in range(32):
        start = frame(i*beat)
        for j in range(frame(.7*beat)):
            t = j/RATE
            bed[start+j] += .38*min(1,t/.001,(.7*beat-t)/.02)*exp(-t/.077)*sin(
                tau*(52*t+2.3*(1-exp(-t/.012))))
        if i%4 in (1,3):
            note(bed,start,.10*beat,50,.06,soft,'patch')
        if i < 7 or i in (10,11,14,15,18,19,22):
            note(teaser,frame((i+g['offset'])*beat),g['length']*beat,score['motif'][i%4],
                 .112 if i<7 else .049,soft,'patch')
    for i,(_,start,_) in enumerate(timing['hits']):
        for track, gate in [(short,g['length']), (long,.94-release/beat)]:
            note(track,frame(start),gate*beat,score['motif'][i%4],.165,bright,'patch')

    def proxy(times):
        # Position a short keyboard phrase by the annotated accents. It models
        # placement only, without attempting to simulate speech or stretch artifacts.
        lead = empty()
        for k, pitches in enumerate(((64,), (69,72,71,69), (67,64,67,69), (67,64))):
            step = (times[k+1]-times[k])/len(pitches)
            for j, pitch in enumerate(pitches):
                note(lead,frame(times[k]+j*step),.71*step,pitch,.126,soft,'plain')
        return lead

    a,b = proxy(voice['fixed']), proxy(voice['moved'])
    mixes = dict(hidden=(bed,a,long), hint=(bed,a,teaser,long),
                 gaps=(bed,a,teaser,short), push=(bed,b,teaser,short),
                 bed=(bed,), bright=(teaser,short))
    gain = .88*32767/max(max(abs(sum(s)) for s in zip(*tracks)) for tracks in mixes.values())
    for name, tracks in mixes.items():
        pcm = array('h',(round(sum(row)*gain) for row in zip(*tracks)))
        if sys.byteorder != 'little':
            pcm.byteswap()
        with wave.open(str(out/(name+'.wav')),'wb') as f:
            f.setparams((1,2,RATE,n,'NONE','not compressed'))
            f.writeframes(pcm.tobytes())
    report = dict(seconds=duration, pattern=timing, retime=voice,
                  labels=['downbeat','bright onset','dry release end'], proxy='keyboard only')
    (out/'map.json').write_text(json.dumps(report, indent=2)+'\n')
    print('八小节听辨练习。hidden / hint 听铺垫，hint / gaps 听落点留空，gaps / push 听琴声推拉。')
    print('独听 bed 和 bright。用琴声标人声位置，实际变速音质须回人声轨另验。')
