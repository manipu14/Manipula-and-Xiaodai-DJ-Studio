"""Plan isolated synth/arrangement comparisons and a fixed-tempo vocal handover."""
from fractions import Fraction
from math import isfinite


def finite(x):
    return type(x) is int or (type(x) is float and isfinite(x))


# Kept independent of the global rules so older plan cards need no new fields.
sound_tests = ('repatch', 'touch', 'depth', 'score', 'restrike')
groove_tests = ('motif', 'offbeat', 'ride')
answer_tests = ('retake', 'trade')
arrangement_tests = ('remap', 'omit', 'through', 'carrykeys', 'trace')
tests = sound_tests + groove_tests + answer_tests + ('kickreturn',) + arrangement_tests


def landing(cue, duration):
    """All points in arrangement seconds. An optional alternative, never a cut list."""
    keys = {'bpm', 'beats', 'tail', 'gap', 'pickup', 'accent'}
    if not isinstance(cue, dict) or set(cue) != keys or not all(finite(x) for x in cue.values()):
        raise ValueError('landing 需 bpm, beats, tail, gap, pickup, accent 六个有限数')
    bpm, beats = cue['bpm'], cue['beats']
    if not (1 <= bpm < 400 and type(beats) is int and 1 <= beats <= 32):
        raise ValueError('landing 核每分钟四分音符数和每小节拍数')
    if not (finite(duration) and 0 <= cue['tail'] <= duration and
            0 <= cue['pickup'] <= cue['accent'] <= duration and 0 <= cue['gap'] <= duration):
        raise ValueError('landing 核本版尾音、间隔、弱起长度和原定重音，单位秒')
    # Decimal inputs at an exact boundary must not cost an extra bar.
    tail, gap, pickup, accent, speed = (Fraction(str(cue[k]))
                                        for k in ('tail', 'gap', 'pickup', 'accent', 'bpm'))
    bar = 60 * beats / speed
    start = accent - pickup
    short = tail + gap - start
    bars = max(0, -(-short // bar))
    shift = bars * bar
    return dict(bars=bars, shift=float(shift), original=float(start), short=float(short),
                start=float(start + shift), accent=float(accent + shift),
                outside=accent + shift > Fraction(str(duration)))


def plan(row, duration, rules):
    main = row.get('main')
    if main in tests and rules[main][0] not in row['tags']:
        raise ValueError('主策略 '+main+' 需标 '+rules[main][0])
    notes = []
    if main in tests:
        notes.append('独立对听 '+main+'，在 music.tests 保留实作两版与听感。')
    if main == 'trade' or 'answer' in row:
        import answers
        notes.append(answers.describe(row.get('answer'), duration))
    if 'landing' in row:
        r = landing(row['landing'], duration)
        notes.append(f"原弱起 {r['original']:.4f}s。若不叠唱，试加 {r['bars']} 小节"
                     f"（{r['shift']:.4f}s），弱起 {r['start']:.4f}s，重音 {r['accent']:.4f}s。")
        if r['outside']:
            notes.append('重音超出本版。重排留时或换完整乐句，再核时限。')
        notes.append('保留原位版。听尾音、弱起和下一句，再按实际小节重标全曲。')
    if main == 'kickreturn' or 'kickreturn' in row:
        import drop
        notes.append(drop.describe(row, duration))
    if 'groove' in row or 'retime' in row:
        import groove
        notes.extend(groove.plan(row, duration))
    return notes
