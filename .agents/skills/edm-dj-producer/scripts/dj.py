"""Local transition planner and blind listening bench."""
import argparse
import datetime
import json
import math
import random
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rules = json.loads((root / 'references/strategies.json').read_text())
history = Path('.dj-private/history.jsonl')


def records():
    return [json.loads(x) for x in history.read_text().splitlines() if x.strip()] if history.exists() else []


def current_feedback(rows):
    """Set aside withdrawn edit requests in prompts, retaining the original log."""
    closed, visible = set(), []
    for row in reversed(rows):
        key = (row['cue'], row['strategy'])
        if row['status'] == 'revise' and key in closed:
            continue
        if row['status'] == 'withdrawn':
            closed.add(key)
        visible.append(row)
    return visible[::-1]


def baseline(row):
    """Show what the listener approved, without silently following a replaced file."""
    from gates import digest
    ref = row['release']
    try:
        intact = digest(ref['file']) == ref['sha256']
    except OSError:
        intact = False
    label = '已验收对照' if intact else '原验收文件缺失或已变，先找回原件'
    print(label,ref['version'],ref['file'],ref['sha256'][:12])


def plan(card):
    clips = {x['id']: x for x in card['clips']}
    assert len(clips) == len(card['clips']), 'duplicate clip'
    for x in clips.values():
        assert all(k in x for k in 'role range bpm key hook energy assets'.split())
        assert 0 <= x['range'][0] < x['range'][1]
    end = rest = 0
    for a, b in sorted(card['rests']):
        assert 0 <= a < b <= card['duration']
        rest += max(0, b - max(end, a))
        end = max(end, b)
    ratio = rest / card['duration']
    print(f'休息 {rest:g}s / {ratio:.1%}', '超过25%，复核新长混剪' if ratio > .25 else '')
    import returns, rebuild, answers
    for key, method in returns.selected(card).items():
        print('实交复听', key, method, '核对首现与再现的时间、曲名和听感。撤掉则写明原因。')
    for key, label in answers.selected(card).items():
        print('实交复听', key, label, '逐处核歌曲、时间和人声，问答另听节拍。撤掉则写明原因。')
    previous = None
    history_rows = current_feedback(records())
    moments = [dict(m, **{'from':m['id'], 'to':m['id']}) for m in card.get('moments',[])]
    for s in sorted(card['seams'] + moments, key=lambda x: x['at']):
        assert 0 <= s['at'] <= card['duration'] and s['from'] in clips and s['to'] in clips
        tags = set(s['tags'])
        notes = []
        if 'exchange' in s:
            import exchanges
            inferred, notes = exchanges.plan(s['exchange'], card['duration'])
            tags.update(inferred)
        if 'returns' in s:
            tag, more = returns.plan(s['returns'], card['duration'])
            tags.add(tag)
            notes.extend(more)
            if {'repeat_bed','opening_return'} <= tags:
                raise ValueError('returns 标记与回归类型不符，分开标注两个决定')
            if s.get('main') in ('recast','bookend') and rules[s['main']][0] != tag:
                raise ValueError('returns.kind 与主策略不符')
        if 'drop_window' in s:
            import drop
            short, detail = drop.window(s, card['duration'])
            notes.append(detail)
            if short:
                tags.add('close_handoff')
        notes.extend(rebuild.plan(dict(s, tags=tags), card['duration'], rules))
        if {'bed_first','voice_first'} <= tags:
            raise ValueError('exchange 先换底和先换人声只能选一个')
        unknown = tags - {v[0] for v in rules.values()}
        if unknown:
            raise ValueError(unknown)
        if clips[s['to']]['role'] == 'bridge':
            tags.discard('hidden_hook')
        options = [k for k, v in rules.items() if v[0] in tags and k != 'plain']
        options.append('plain')
        priority = ('sentence','unstack','bar','drift','pulse','chords','space','hook','reprise')
        returning = tags.intersection({'repeat_bed','opening_return','repeat_voice','staged_drop'})
        building = [k for k in rebuild.tests if k in options]
        if building:
            chosen = s.get('main')
            # Suggest a contextual control first. Never rewrite the selected trial or its audit.
            contextual = tuple(k for k in rebuild.arrangement_tests if k in building)
            order = priority + contextual + ((chosen,) if chosen in building else ()) + rebuild.tests
            options.sort(key=lambda k: order.index(k) if k in order else len(order))
        elif 'exchange' in s or returning:
            # Resolve conflicts first, keeping the order of earlier exchange-only plans.
            order = priority + ('breath','entrance','room')
            if returning:
                order += ('strip','restore','opening','early','ending','recast','bookend','reanswer','stagger')
            order += ('handoff','weave','callback','underlay','lead_in')
            options.sort(key=lambda k: order.index(k) if k in order else len(order))
        elif len(options) > 2 and previous == options[0] and previous not in priority:
            options[0], options[1] = options[1], options[0]
        if s['from'] == s['to']:
            print(s['at'], '段内', s['from'], s['why'])
        else:
            previous = options[0]
            print(s['at'], s['from'], '→', s['to'], s['why'])
        for note in notes:
            print('回听',note)
        for label, k in zip(['首试','备选'], options):
            print(label, k, *rules[k][1:])
            for h in [r for r in history_rows if r['strategy'] == k][-3:]:
                print('复查', h['cue'], h['status'], h['note'])


def ff(*args):
    return subprocess.run(['ffmpeg','-nostdin','-n','-hide_banner','-loglevel','error',*args],
                          stdout=subprocess.PIPE, check=True, text=True).stdout


def meter(path, frames=None):
    # loudnorm's input statistics are measured before processing.
    crop = (f'atrim=start_sample={frames[0]}:end_sample={frames[1]},asetpts=PTS-STARTPTS,'
            if frames else '')
    result = subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(path.resolve()),
                             '-af',crop+'loudnorm=print_format=json','-f','null','-'],
                            stderr=subprocess.PIPE, check=True, text=True).stderr
    data, _ = json.JSONDecoder().raw_decode(result[result.rindex('{'):])
    level, peak = float(data['input_i']), float(data['input_tp'])
    if not all(map(math.isfinite, (level, peak))):
        raise ValueError('Silent or too short')
    return level, peak


def shape(path):
    data = subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
        '-show_entries','stream=sample_rate,channels,duration_ts,time_base','-of','json',str(path.resolve())])
    stream = json.loads(data)['streams'][0]
    if 'duration_ts' not in stream:
        raise ValueError('Use aligned WAV files')
    return stream


def audition(args):
    paths, out = args.audio, args.out
    if len(paths) not in ([3] if args.cmd == 'make' else [2,3]):
        raise ValueError('Expected aligned WAV files')
    spec = shape(paths[0])
    if any(shape(p) != spec for p in paths[1:]):
        raise ValueError('Align lengths, channels and sample rates first')
    out.mkdir(parents=True, exist_ok=False)
    if args.cmd == 'make':
        bed, old, new = paths
        paths = [bed, out/'fixed.wav', out/'morph.wav']
        for i in [1,2]:
            inputs = ['-i',str(bed.resolve()),'-i',str(old.resolve())]
            graph = '[0:a][1:a]'
            if i == 2:
                inputs.extend(['-i',str(new.resolve())])
                graph = f'[1:a][2:a]acrossfade=ns={spec["duration_ts"]}[voice];[0:a][voice]'
            ff(*inputs,'-filter_complex',graph+'amix=inputs=2:normalize=0','-c:a','pcm_f32le',str(paths[i]))
    stats = [meter(p) for p in paths]
    target = min([-16] + [level - peak - 1.5 for level, peak in stats])
    order = list(range(len(paths)))
    random.SystemRandom().shuffle(order)
    key = {}
    html = """<!doctype html><meta charset=utf-8><title>DJ Studio</title>
<style>body{margin:10vh auto;max-width:640px;background:#111826;color:#fafafa;font:18px system-ui}
button{font:inherit;padding:12px;margin:5px;border:0;border-radius:8px;background:#9bf5d1}
audio{width:100%}</style><h1>Manipula &amp; XIAODAI</h1>
<p>说唱、讲话、唱歌都听整句。气口、弱起、收字和拖音是否完整？有没有混入前后句的残字？再听鼓和新主角。记下秒数。</p>
<audio id="player" controls loop src="1.wav"></audio><p id="label">1</p>
<script>function pick(n){const p=document.querySelector('audio'),t=p.currentTime;
p.src=n+'.wav'; p.currentTime=t; p.play();document.querySelector('#label').textContent=n}</script>"""
    for n, i in enumerate(order, 1):
        dest = out / f'{n}.wav'
        ff('-i',str(paths[i].resolve()),'-map_metadata','-1','-af',f'volume={target-stats[i][0]}dB',
           '-c:a','pcm_s24le',str(dest))
        level, peak = meter(dest)
        if abs(level-target) > .3 or peak > -1 or shape(dest) != spec:
            raise ValueError('Check output level, peak or duration')
        key[n] = dict(source=paths[i].name, variant='ABC'[i], LUFS=level, dBTP=peak)
        html += f'<button onclick="pick({n})">试听 {n}</button>'
    html += '<p>已记下听感？ <a style="color:#9bf5d1" href="key.json">查看对应版本</a></p>'
    if args.blind:
        html = html.split('<p>已记下')[0] + '<p>先提交编号听感，再用 gate listen 揭晓。</p>'
    (out/('.blind.json' if args.blind else 'key.json')).write_text(json.dumps(key, ensure_ascii=False, indent=2))
    (out/'index.html').write_text(html)
    print(out/'index.html', round(target,2), 'LUFS · pending review')


def match(args):
    """Cut the same listening window around manually identified musical anchors."""
    rate = 44100
    if not all(math.isfinite(v) and v >= 0 for v in (args.seconds,args.start_a,args.start_b)):
        raise ValueError('要用有限的非负秒数')
    samples = round(rate*args.seconds)
    if samples < rate//2:
        raise ValueError('等响试听至少半秒')
    if args.out.exists():
        raise FileExistsError(args.out)
    with tempfile.TemporaryDirectory() as tmp:
        args.audio = []
        for name,path,at in [('reference',args.reference,args.start_a),('current',args.current,args.start_b)]:
            p = Path(tmp)/(name+'.wav')
            ff('-ss',str(at),'-i',str(path.resolve()),'-map','0:a:0','-vn',
               '-af',f'aresample={rate},atrim=end_sample={samples},asetpts=PTS-STARTPTS',
               '-ac','2','-c:a','pcm_f32le',str(p))
            if shape(p)['duration_ts'] != samples:
                raise ValueError('试听窗越界，请重新找锚点或缩短两边同一窗口 '+name)
            args.audio.append(p)
        audition(args)
        sources = dict(reference=str(args.reference), startA=args.start_a, current=str(args.current),
                       startB=args.start_b, seconds=samples/rate)
        (args.out/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('start')
    dr = sub.add_parser('drop',help='同一段八小节原创伴奏，听连续底鼓直接进或延后回归')
    dr.add_argument('card',type=Path)
    dr.add_argument('out',type=Path)
    exercise = sub.add_parser('groove',help='用八小节练习分听动机、反拍短音与局部推拉')
    exercise.add_argument('card',type=Path)
    exercise.add_argument('out',type=Path)
    sketch = sub.add_parser('sketch',help='用本地音符卡生成两小节合成器练习分轨，不能代替实作对听')
    sketch.add_argument('card',type=Path)
    sketch.add_argument('out',type=Path)
    sub.add_parser('tracklist',help='按已核对的交付件列本版时间、歌名和修改听点').add_argument('folder',type=Path)
    lyric = sub.add_parser('lyrics',help='为已核对的 MP3 另存逐句双语歌词，或只读核对')
    for key in ('folder','lines','mp3'):
        lyric.add_argument(key,type=Path)
    lyric.add_argument('--check',action='store_true',help='只读比对歌词版、同名 LRC 和原片')
    ctx = sub.add_parser('context')
    for key in ('folder','cuts','out'):
        ctx.add_argument(key,type=Path)
    sub.add_parser('plan').add_argument('card',type=Path)
    sub.add_parser('phrase',help='检查人声整句、淡入淡出和相邻残字').add_argument('card',type=Path)
    import music
    t = sub.add_parser('timing', help='按配对的参照拍和实测拍计算早晚，不移动音频')
    t.add_argument('pairs',type=Path)
    b = sub.add_parser('balance', help='同窗分测全混、主唱和伴奏，复核换人时的远近变化')
    b.add_argument('audio', type=Path, nargs=3, metavar='WAV', help='按全混、主唱、伴奏的顺序给出三条对齐轨')
    b.add_argument('--starts', type=float, nargs='+', required=True, help='按顺序给出至少两个起秒')
    b.add_argument('--length', type=float, required=True, help='每个比较窗的秒数')
    a = sub.add_parser('answers', help='分开核短人声回应与节拍，逐声逐拍只读测量')
    a.add_argument('card', type=Path)
    a.add_argument('audio', nargs=3, type=Path, metavar='AUDIO', help='依次为全混 MP3/WAV、目标人声 WAV、伴奏 WAV')
    a.add_argument('--before', nargs=3, type=Path, metavar=('MIX','VOICE','BED'), help='同时间线的前版三轨')
    a.add_argument('--json', action='store_true')
    v = sub.add_parser('verify', help='完整解码母带和试听件，核时间线帧数和交付副本')
    v.add_argument('master',type=Path)
    v.add_argument('heard',type=Path)
    v.add_argument('--frames',required=True,type=int)
    v.add_argument('--copy',type=Path)
    v.add_argument('--format',default='mp3')
    m = sub.add_parser('music', help='从 scope 生成逐段自审卡，保留已有记录')
    m.add_argument('folder',type=Path)
    m.add_argument('--refs',type=Path)
    m.add_argument('--require',choices=music.checks,nargs='+',default=[])
    m = sub.add_parser('match', help='从样板和新版不同起点提取同长等响试听窗')
    m.add_argument('--blind',action='store_true')
    m.add_argument('out',type=Path)
    m.add_argument('seconds',type=float)
    m.add_argument('reference',type=Path)
    m.add_argument('start_a',type=float)
    m.add_argument('current',type=Path)
    m.add_argument('start_b',type=float)
    log = sub.add_parser('log')
    log.add_argument('cue')
    log.add_argument('strategy',choices=rules)
    log.add_argument('status',choices=['idea','tested','revise','withdrawn','accepted'])
    log.add_argument('note')
    log.add_argument('--release',type=Path,help='本人已明确验收的整曲版本目录，仅用于 accepted')
    for name in ['compare','make']:
        p = sub.add_parser(name)
        p.add_argument('--blind',action='store_true')
        p.add_argument('out',type=Path)
        p.add_argument('audio',nargs='+',type=Path)
    import gates
    gate = sub.add_parser('gate')
    gate.add_argument('folder',type=Path)
    gate.add_argument('stage',choices=gates.stages)
    gate.add_argument('command',nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.cmd in ('drop','groove','sketch','music','match','timing','balance','answers','verify','tracklist','lyrics','phrase'):
        try:
            if args.cmd=='drop':
                import drop
                return drop.exercise(json.loads(args.card.read_text()),args.out)
            if args.cmd=='groove':
                import groove
                return groove.exercise(json.loads(args.card.read_text()),args.out)
            if args.cmd=='sketch':
                import sketch
                return sketch.render(json.loads(args.card.read_text())['sketch'],args.out)
            if args.cmd=='phrase':
                import voices
                rows = voices.check(json.loads(args.card.read_text()),shape)
                print('PASS',len(rows),'处已标人声剪口。只核时间范围，仍须听原声、剪后人声和实际混音。')
                return
            if args.cmd=='lyrics':
                import lyrics
                return lyrics.run(args)
            if args.cmd=='tracklist':
                import delivery
                return delivery.tracklist(args.folder)
            if args.cmd=='timing':
                return music.timing(json.loads(args.pairs.read_text()))
            if args.cmd=='answers':
                import answers
                return answers.run(args, shape)
            if args.cmd=='balance':
                return music.balance(args, shape, meter)
            if args.cmd=='verify':
                import delivery
                return delivery.verify(args, meter)
            return music.new(args) if args.cmd=='music' else match(args)
        except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.CalledProcessError) as exc:
            parser.error('BLOCK '+args.cmd+' '+str(exc))
    if args.cmd == 'context':
        import context
        return context.build(args)
    if args.cmd == 'gate':
        import sys
        try:
            return gates.check(args,sys.modules[__name__])
        except (OSError, ValueError, KeyError, TypeError, AssertionError, IndexError, subprocess.CalledProcessError) as exc:
            parser.error('BLOCK '+args.stage+' '+str(exc))
    if args.cmd == 'start':
        rows = records()
        print('DJ Studio v1.13 |',len(rules),'strategies |',len(rows),'notes')
        print('默认风格 · 硬核的框架，温柔的内核。先听纯伴奏，定各段 BPM、律动转换、留白和爆点。再选合适的歌词，完整人声跟伴奏拍位保调变速。见 references/music.md「力量和留白」。')
        print('每版交付前检查人声与伴奏音程，含过门、短试听和返工。按实际听感判断张力与解决，见 references/music.md。')
        if Path('EDM混剪偏好.md').exists():
            print('先读 EDM混剪偏好.md')
        if rows:
            print('历史听评，按版本和本次要求取用')
        visible = current_feedback(rows)
        for h in [r for r in visible[:-6] if r['status']=='revise'][-6:] + visible[-6:]:
            print(h['cue'],h['strategy'],h['status'],h['note'],h.get('date',''))
        approved = {r['release']['sha256']:r for r in rows if r['status']=='accepted' and r.get('release')}
        for h in list(approved.values())[-3:]:
            baseline(h)
        print('读 references/music.md，DJ music 目录 [--refs 样板索引.json] [--require split weave recast bookend bridge mute outside]。')
        print('遇到换底、接唱、同曲和声或编织，先读 references/exchanges.md，DJ plan .agents/skills/edm-dj-producer/references/exchanges.json。分别标完整人声、换底、低频和落点。分开试 split 与 weave，先听干净版。')
        print('想多交织又怕抢词，按 exchange.articulation 标新词和持音，试双向接唱。换人忽远忽近，用 DJ balance 分测全混、主唱和伴奏，听原速再决定。')
        print('尾音想换表情，先找同句另一次原唱 retake。短回应被盖，试 trade，把主奏让出、鼓低音和人声分开核。见 references/answers.md、answers.json 和 DJ answers。')
        print('音色复刻、自编伴奏或撤层丢鼓，读 references/rebuild.md，DJ plan .agents/skills/edm-dj-producer/references/rebuild.json。按主法选 --require repatch touch depth score restrike，分开试。')
        print('换参考版本、高音零碎、换底突兀或主题抢唱，读 references/arrangement.md。DJ plan .agents/skills/edm-dj-producer/references/arrangement.json。试听带上实交原版，听到接手后的完整一句。')
        print('旋律回来却不够有冲击，读 references/drop.md。DJ plan .agents/skills/edm-dj-producer/references/drop.json，DJ drop 同卡 新目录。用 drop_window 核回鼓后能否展开。接手太近先试 through。选 kickreturn 时 DJ music 目录 --require kickreturn，留实曲对听。')
        print('铺垫到高潮、抽帧感或人声推拉，读 references/groove.md，DJ plan .agents/skills/edm-dj-producer/references/groove.json。按需选 motif、offbeat、ride。先保护整句，固定伴奏再试推拉。')
        print('第二遍换主唱、同句换回答或首尾呼应，读 references/returns.md，DJ plan .agents/skills/edm-dj-producer/references/returns.json。先比两轮的同一位置，recast 和 bookend 各留独立对听。')
        print('听评先对齐实交版和原声。没查到就直说，听不清就标待核。已撤回的点不据此返工。')
        print('说唱、讲话、唱歌都留整句。换鼓与换人声分别定时，保留气口、弱起、收字和拖音，淡出不能吞字。断句标 cut_sentence，DJ phrase 文件.json 核剪口。')
        print('先分单曲、双曲混搭或主题串烧，加读 references/remix.md。用 plan 看 references/duo.json 和 references/trio.json，标 backing_change 查换底、third_voice 试第三声部进出。指定时长下限时在 scope 写 minimum 秒，上限写 limit 秒，均含尾音。')
        print('人声接龙用完整句，分听伴奏、干湿人声，再连听到主歌。换气、残字、空间跳变标 rushed_exchange、stray_syllable、scene_jump。开场慢、重复无发展、尾段乱可标 slow_intro、static_repeat、busy_outro。')
        print('先听开场、原小样与上版。四至六句只提醒检查无变化的独放，保护段落发展。DJ match 新目录 秒数 样板 起秒 本版 起秒。')
        print('接缝列 focus，段内反馈另列 inside。查双鼓、末拍、前中后漂移。DJ timing 配对拍点.json。改长短后按同一句回找。')
        print('母带和实际试听件解码到尾。DJ verify 母带.wav 试听.mp3 --frames 时间线帧数 [--copy 交付.mp3]。默认只交 MP3。')
        print('先拆必留动机，听前曲后续和后曲前奏。DJ context 任务目录 cuts.json 新目录。再试不同编排，完整听桥两端。')
        print('整曲必走 gate 目录 prep → design → trials → listen → review → audit → render -- 命令 → qa → close，见 references/gates.md')
        print('每次发音频随文列本版时间、歌名和修改听点。整曲 close 后用 DJ tracklist 目录 起草，局部试听用片内时间。')
        print('需同步歌词时读 references/lyrics.md。DJ lyrics 目录 逐句.json 新副本.mp3 另存双语版，拖动进度复查。单文件播放器另测断网、切歌与清屏。')
    elif args.cmd == 'plan':
        try:
            plan(json.loads(args.card.read_text()))
        except (OSError, ValueError, KeyError, TypeError, AssertionError, IndexError) as exc:
            parser.error('BLOCK plan '+str(exc))
    elif args.cmd == 'log':
        row = dict(cue=args.cue,strategy=args.strategy,status=args.status,note=args.note,
                   date=datetime.datetime.now().astimezone().isoformat())
        if args.release is not None:
            if args.status != 'accepted':
                parser.error('BLOCK 仅本人明确验收的整曲可用 --release')
            import delivery
            try:
                scope,_,qa = delivery.closed_release(args.release)
                out = qa['delivery']
                row['release'] = dict(version=scope['version'],file=out['release'],sha256=out['sha256'])
            except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:
                parser.error('BLOCK 验收对照 '+str(exc))
        history.parent.mkdir(exist_ok=True,parents=True)
        with history.open('a') as f:
            print(json.dumps(row,ensure_ascii=False),file=f)
    else:
        audition(args)


if __name__ == '__main__':
    main()
