"""Read aligned audio without moving, normalising or writing any samples."""
from hashlib import sha256
import json
from math import log10, isfinite
from struct import iter_unpack
import subprocess

from rebuild import finite


labels = {'retake':'同句另选唱法', 'trade':'人声与主奏问答'}


def selected(card):
    """Keep the original row numbers even if the final sequence moves."""
    return {f'{group}{i}': labels[row['main']]
            for group in ('seam','moment')
            for i,row in enumerate(card.get(group+'s', []), 1)
            if row.get('main') in labels}


def qa(notes, card, seconds):
    from gates import fields, require
    needed = selected(card)
    if not needed:
        return
    actual = notes.get('answers')
    require(isinstance(actual, dict) and set(actual) == set(needed),
            '实交须逐处复听所选唱句和回应 '+', '.join(needed))
    for key, label in needed.items():
        row = actual[key]
        require(isinstance(row, dict), '实交听点 '+key)
        if 'omitted' in row:
            fields(row,'omitted')
            require(set(row) == {'omitted'}, '撤回唱句后移除旧听点 '+key)
            continue
        at = row.get('at')
        require(finite(at) and 0 <= at < seconds, '实交唱句起点越界 '+key)
        fields(row, 'title heard')
        if label == labels['trade']:
            fields(row, 'pulse')


def describe(cue, duration):
    if (not isinstance(cue, dict) or set(cue) != {'role', 'span', 'notes', 'beats'}
            or not isinstance(cue['role'], str) or not cue['role'].strip()):
        raise ValueError('answer 需 role、span、notes、beats，写清本次回应的作用')
    span, notes, beats = (cue[k] for k in ('span', 'notes', 'beats'))

    def interval(pair):
        return (isinstance(pair, list) and len(pair) == 2 and all(map(finite, pair))
                and 0 <= pair[0] < pair[1] <= duration)

    if not finite(duration) or not interval(span):
        raise ValueError('answer.span 需本版整组起止秒，含起音与拖尾')
    if not isinstance(notes, list) or not notes:
        raise ValueError('answer.notes 需原声逐声听窗')
    end = span[0]
    for pair in notes:
        if not interval(pair) or pair[0] < end or pair[1] > span[1]:
            raise ValueError('answer.notes 须在整组内，按先后写不重叠的起止秒')
        end = pair[1]
    if (not isinstance(beats, list) or len(beats) < 3 or not all(map(finite, beats))
            or not all(0 <= a < b <= duration for a, b in zip(beats, beats[1:]))
            or beats[-1] <= span[0] or beats[0] >= span[1]):
        raise ValueError('answer.beats 需相邻拍的边界秒，至少两拍，与整组相交')
    return (f"{cue['role']} {span[0]:g}–{span[1]:g}s，{len(notes)} 声，{len(beats)-1} 拍。"
            '先核原唱、拖尾与下句吸气，再分听目标人声、伴奏和全混。')


def cues(card):
    rows = card.get('moments', []) + card.get('seams', [])
    found = []
    for row in rows:
        if row.get('main') == 'trade' or 'answer' in row:
            describe(row.get('answer'), card['duration'])
            found.append(row['answer'])
    if not found:
        raise ValueError('未标 answer。请在 moments 或 seams 逐处填写')
    return sorted(found, key=lambda c: c['span'][0])


def level(power, count):
    if not isfinite(power):
        raise ValueError('测量窗含非法音频样本')
    return 10 * log10(power / count) if power else None


def measure(path, channels, total, windows):
    """Accumulate energies only for requested windows. Decode through EOF for alignment."""
    digest = sha256()
    power = [[0., 0.] for _ in windows]
    pos, width = 0, 4 * channels
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', str(path.resolve()),
           '-map', '0:a:0', '-f', 'f32le', '-']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for raw in iter(lambda: proc.stdout.read(65536), b''):
            if len(raw) % width:
                raise ValueError('解码残帧 '+path.name)
            digest.update(raw)
            stop = pos + len(raw) // width
            for i, (a, b) in enumerate(windows):
                if b <= pos or a >= stop:
                    continue
                part = memoryview(raw)[(max(a,pos)-pos)*width:(min(b,stop)-pos)*width]
                if channels == 1:
                    power[i][0] += sum(x*x for x, in iter_unpack('<f', part))
                    power[i][1] = power[i][0]
                else:
                    both = mono = 0.
                    for l, r in iter_unpack('<ff', part):
                        both += (l*l + r*r) / 2
                        mono += ((l+r)/2)**2
                    power[i][0] += both
                    power[i][1] += mono
            pos = stop
        if proc.wait() or pos != total:
            raise ValueError(f'核对齐轨 {path.name}，应为 {total} 帧，解码得到 {pos} 帧')
    return digest.digest(), [(level(p, b-a), level(m, b-a)) for (a,b),(p,m) in zip(windows,power)]


def inspect(paths, shape, duration, groups, expected=None):
    if (paths[0].suffix.lower() not in ('.wav', '.mp3')
            or any(p.suffix.lower() != '.wav' for p in paths[1:])
            or len({p.resolve() for p in paths}) != 3):
        raise ValueError('给三条不同的对齐轨，全混 MP3/WAV、目标人声 WAV、伴奏 WAV')
    specs = [shape(p) for p in paths]
    rate = int(specs[0]['sample_rate'])
    channels = [s['channels'] for s in specs]
    if (any(int(s['sample_rate']) != rate for s in specs) or not set(channels) <= {1,2}
            or (expected and expected != (rate, channels))):
        raise ValueError('三轨需同采样率，修前修后对应声道数一致，限单声道或双声道')
    windows, lengths = [], []
    for c in groups:
        beats = c['beats']
        pairs = [c['span']] + c['notes'] + list(zip(beats, beats[1:]))
        lengths.append(len(pairs))
        windows.extend((round(a*rate), round(b*rate)) for a,b in pairs)
    if any(a >= b for a,b in windows):
        raise ValueError('answer 听窗不足一帧')
    data = [{} for _ in groups]
    hashes = {}
    for name, path, ch in zip(('mix', 'voice', 'bed'), paths, channels):
        hashes[name], levels = measure(path, ch, round(duration*rate), windows)
        start = 0
        for g, c, length in zip(data, groups, lengths):
            part = levels[start:start+length]
            end = 1 + len(c['notes'])
            g[name] = dict(group=part[0][0], mono=part[0][1],
                           notes=[x[0] for x in part[1:end]], beats=[x[0] for x in part[end:]])
            start += length
    return data, hashes, (rate, channels)


def values(now, old=0):
    """Round once, after subtraction. A silent reference has no finite difference."""
    if isinstance(now, dict):
        return {k:values(v, old[k] if isinstance(old, dict) else 0) for k,v in now.items()}
    if isinstance(now, list):
        return [values(v, old[i] if isinstance(old, list) else 0) for i,v in enumerate(now)]
    return None if now is None or old is None else round(now-old, 2)


def run(args, shape):
    card = json.loads(args.card.read_text())
    groups = cues(card)
    now, hashes, spec = inspect(args.audio, shape, card['duration'], groups)
    result = dict(rate=spec[0], groups=[], unit='RMS dBFS', change_unit='dB')
    if args.before:
        prev, old_hashes, _ = inspect(args.before, shape, card['duration'], groups, spec)
        result['same_pcm'] = {k:v == old_hashes[k] for k,v in hashes.items()}
    for i, cue in enumerate(groups):
        item = dict(cue=cue, now=values(now[i]))
        if args.before:
            item.update(before=values(prev[i]), change=values(now[i],prev[i]))
        result['groups'].append(item)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return
    print('RMS dBFS，变化为现版减前版 dB。— 表示静音或差值不可算。需同起点、同推子基准，数值只供定位。')
    if args.before:
        print('全段解码采样相同的轨道', ' '.join(k for k,v in result['same_pcm'].items() if v) or '无')
    def show(x):
        return '—' if x is None else f'{x:.2f}'
    for item in result['groups']:
        print(describe(item['cue'], card['duration']))
        for key, name in [('now','本版'), ('before','前版'), ('change','变化')]:
            for lane, d in item.get(key, {}).items():
                print(name, lane, '整组', show(d['group']), '合单', show(d['mono']),
                      '逐声', *map(show,d['notes']), '逐拍', *map(show,d['beats']))
    print('连听上一拍、每声回应、后一句和实交文件。不能用全混电平代替人声判断。')
