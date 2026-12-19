"""Smoke tests using isolated listening notes and generated tones."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import wave
from struct import iter_unpack
import rebuild
import exchanges
import groove
from gates import duration_bounds

script = Path(__file__).resolve().with_name('dj.py')
example = script.parents[1] / 'references/example.json'


def run(*args, ok=True, error=None):
    r = subprocess.run([sys.executable, '-B', script, *args], cwd=folder,
                       capture_output=True, text=True)
    assert (r.returncode == 0) == ok, (args,r.stderr)
    if error:
        assert error in r.stderr and 'BLOCK' in r.stderr, r.stderr
    return r.stdout


window = dict(minimum=360,limit=600)
for seconds in [360,482.4,600]:
    duration_bounds(window,seconds)
duration_bounds(dict(limit=1800),1.5)
for cfg,seconds in [(window,x) for x in (359.9999,600.0001,float('nan'),True)] + [
        (dict(limit=20),0), (dict(limit=float('inf')),5), (dict(minimum=-1,limit=20),3),
        (dict(minimum=True,limit=20),3)]:
    try:
        duration_bounds(cfg,seconds)
    except ValueError:
        continue
    raise AssertionError((cfg,seconds))
print('PASS inclusive duration bounds and legacy maximum')

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    run('log', 'demo', 'morph', 'tested', 'check pickup')
    intro = run('start')
    assert '没查到就直说' in intro and '说唱、讲话、唱歌都留整句' in intro
    assert '硬核的框架，温柔的内核' in intro and '力量和留白' in intro
    assert 'check pickup' in intro and 'references/remix.md' in intro
    assert (example.parent/'remix.md').is_file()
    assert 'check pickup' in run('plan', example)
    run('log','0:05 A','morph','revise','obsolete request')
    run('log','0:05 B','morph','revise','keep other cue')
    run('log','0:05 A','pulse','revise','keep other strategy')
    run('log','0:05 A','morph','withdrawn','user withdrew after checking')
    intro = run('start')
    assert 'obsolete request' not in intro and 'obsolete request' not in run('plan',example)
    assert 'keep other cue' in intro and 'keep other strategy' in intro
    assert 'obsolete request' in (folder/'.dj-private/history.jsonl').read_text()
    run('log','0:05 A','morph','revise','new feedback')
    assert 'new feedback' in run('start')
    assert 'duo.json' in intro and '双曲混搭' in intro
    demo = run('plan', example.parent/'duo.json')
    for first in ('pair','breath','entrance','room','bed'):
        assert '首试 ' + first + ' ' in demo
    assert '备选 relay ' in demo
    assert 'trio.json' in intro
    trio = run('plan', example.parent/'trio.json')
    assert trio.count('首试 third ') == 2 and '备选 breath ' in trio
    assert '首试 entrance ' in trio and '首试 bed ' in trio
    library = json.loads((example.parent/'strategies.json').read_text())
    assert len({v[0] for v in library.values()}) == len(library)
    card = json.loads(example.read_text())
    card['rests'] = [[0,6],[4,9]]
    for tag, choice in [('lost_pulse','pulse'),('hidden_hook','hook'),('new_pattern','preview')]:
        card['seams'][0]['tags'] = [tag,'gap']
        (folder/'test.json').write_text(json.dumps(card))
        result = run('plan','test.json')
        assert '首试 '+choice in result and '28.1%' in result
    card['clips'][1]['role'] = 'bridge'
    card['seams'][0]['tags'] = ['hidden_hook']
    (folder/'test.json').write_text(json.dumps(card))
    assert '首试 plain' in run('plan','test.json')
    assert '首试 opening' in run('plan',example)
    card['moments'] = card['moments'][:1]
    for tag,choice in [('cut_sentence','sentence'),('double_drums','unstack'),('tempo_drift','drift'),('cut_bar','bar'),
                       ('lost_arc','reprise'),('same_song','handoff'),('interlock','weave'),('foreign_layer','strip'),
                       ('static_solo','develop'),('weaker_demo','restore'),('detour','bridge'),
                       ('slow_intro','early'),('static_repeat','variation'),('busy_outro','ending')]:
        card['moments'][0]['tags']=[tag]
        (folder/'test.json').write_text(json.dumps(card))
        assert '首试 '+choice in run('plan','test.json')
    assert 'exchanges.json' in intro and 'split weave' in intro
    sheet = example.parent/'exchanges.json'
    demo = run('plan',sheet)
    assert [r.split()[1] for r in demo.splitlines() if r.startswith('首试 ')] == [
        'underlay','weave','lead_in','weave','handoff']
    assert all(v in demo for v in ('+7.85s','-8.00s','共唱 88–88.4s','低频留空','换底顺序待核'))
    base = json.loads(sheet.read_text())
    seam = base['seams'][0]
    cue = seam['exchange']
    def try_cue(exchange, tags=(), ok=True):
        isolated = dict(base,moments=[],seams=[dict(seam,exchange=exchange,tags=tags)])
        (folder/'cue.json').write_text(json.dumps(isolated))
        return run('plan','cue.json',ok=ok,error=None if ok else 'exchange')
    for bad in (None, {},dict(cue,land=True),dict(cue,bed=-1),dict(cue,land=97),
                dict(cue,bed=float('nan')),dict(cue,low=[None,8]),dict(cue,low=[8]),
                dict(cue,lines=[['B',7,8],['A',6,7]]),dict(cue,lines=[['A',3,4],['A',5,6]]),
                dict(cue,lines=[['A',4,4],['B',4,5]]),dict(cue,typo=1)):
        try_cue(bad, ok=False)
    try_cue(cue, ['voice_first'], ok=False)
    assert '首试 underlay ' in try_cue(dict(cue,bed=11.8))
    assert '首试 sentence ' in try_cue(cue,['cut_sentence'])
    assert '首试 breath ' in try_cue(cue,['rushed_exchange'])
    assert '首试 callback ' in try_cue(cue,['return_hook'])
    assert '首试 recall ' in try_cue(dict(cue,bed=None),['theme_return'])
    assert '首试 lead_in' not in try_cue(dict(cue,bed=None))
    doubled = [[r,i,i+1] for i in (2,4,6,8) for r in ('A','B')]
    assert '首试 weave' not in try_cue(dict(cue,lines=doubled))
    nested = [['A',3,10],['B',4,5],['B',6,8],['B',11,12]]
    result = try_cue(dict(cue,lines=nested,low=[9,7]))
    assert result.count('共唱')==2 and '低频重叠' in result and '10–11s 句间空位' in result
    print('PASS split handoffs, full phrases, turn-taking, overlap and timing guards')
    dual = base['moments'][0]['exchange']
    marks = dual['articulation']
    assert 'A1 持音 → B2 起词 28s' in demo and 'B2 持音 → A3 起词 32s' in demo
    assert '双向接唱候选' in demo and '首试 weave ' in try_cue(dual)
    assert '首试 sentence ' in try_cue(dual,['cut_sentence'])
    assert '尚未标出' in try_cue(dict(dual,articulation=marks[:3]))
    boundary = [marks[0],[1,'hold',27.4,28],marks[2]]
    assert '未见持音' in try_cue(dict(dual,articulation=boundary))
    conflict = [[1,'words',24.2,28.2],[1,'hold',28.2,29]] + marks[2:]
    result = try_cue(dict(dual,articulation=conflict))
    assert '同唱新词 28–28.2s' in result and '双向接唱候选' not in result
    split = dict(dual,lines=dual['lines']+[['B',34,38],['A',37,40]],
                 articulation=marks[:3]+[[4,'hold',36,38],[5,'words',37,39]])
    assert '尚未标出' in try_cue(split)
    same = dict(dual,lines=[['A',24,29.2],['A',27.8,33.2],['B',31.8,35.6]])
    assert 'A1 持音 → A2' not in try_cue(same)
    for invalid in ([],None,[[1,'words',26]],[[True,'words',26,27]],[[0,'hold',25,26]],
                    [[4,'hold',25,26]],[[1,'tail',25,26]],[[1,'hold',23,27]],
                    [[1,'hold',27,30]],[[1,'hold',25,float('nan')]],marks+[[1,'hold',27,28]]):
        try_cue(dict(dual,articulation=invalid),ok=False)
    print('PASS sustained vowel entries, linked replies and lyric collisions')
    assert 'returns.json' in intro and 'recast bookend' in intro
    sheet = example.parent/'returns.json'
    demo = run('plan',sheet)
    assert [r.split()[1] for r in demo.splitlines() if r.startswith('首试 ')] == [
        'recast','reanswer','stagger','bookend']
    assert '相隔 48.000s' in demo and '重叠 1.500s' in demo and '往前留 0.750s' in demo
    assert '开场 16.000s，收尾 24.000s' in demo and 'moment2 bookend' in demo
    arrangement = json.loads(sheet.read_text())
    bed = arrangement['seams'][0]['returns']
    opening = arrangement['moments'][-1]['returns']

    def repeat_plan(cue, tags=(), ok=True, **more):
        row = dict(arrangement['seams'][0],tags=tags,returns=cue,main='plain')
        row.update(more)
        (folder/'repeat.json').write_text(json.dumps(dict(arrangement,seams=[row],moments=[])))
        return run('plan','repeat.json',ok=ok,error=None if ok else 'returns')

    assert '只回动机' in repeat_plan(dict(opening,again=[128]))
    assert '主唱重音' in repeat_plan(dict(bed,line=[55,56,60]),exchange=seam['exchange'])
    assert '错开' in repeat_plan(dict(bed,reply=[75.7,77]))
    shifted = repeat_plan(dict(bed,again=[56,72.25]))
    assert '+0.250s' in shifted and '第一遍 16.000s，第二遍 16.250s' in shifted
    assert '首试 ending ' in repeat_plan(opening,['busy_outro'])
    assert '首试 early ' in repeat_plan(bed,['staged_drop','slow_intro'])
    for tag,method in [('cut_sentence','sentence'),('crowded','space'),('clash','chords'),
                       ('tempo_drift','drift'),('foreign_layer','strip'),('lost_arc','reprise')]:
        assert '首试 '+method+' ' in repeat_plan(bed,[tag])
    for invalid in [None,[],{},dict(bed,oops=1),dict(bed,kind='unknown'),dict(bed,first=[1]),
                    dict(bed,first=[1,1]),dict(bed,first=[True,12]),dict(bed,again=[14,140]),
                    dict(bed,again=[56,176]),dict(bed,again=[56,float('nan')]),
                    dict(bed,line=[71,80,78]),dict(bed,line=[1,2,3]),dict(bed,reply=[73,73]),
                    dict(bed,land=55),dict(bed,land=float('inf')),dict(opening,first=[1]),
                    dict(kind='opening',first=[0],again=[80],reply=[81,83])]:
        repeat_plan(invalid,ok=False)
    repeat_plan(bed,['opening_return'],ok=False)
    repeat_plan(opening,ok=False,main='recast')
    print('PASS repeated beds, alternate replies, motif-only endings and cue checks')
    assert 'rebuild.json' in intro
    practice = example.parent/'rebuild.json'
    demo = run('plan',practice)
    assert [r.split()[1] for r in demo.splitlines() if r.startswith('首试 ')] == list(rebuild.sound_tests)
    assert '2 小节' in demo and '17.2500s' in demo and '18.7500s' in demo
    study = example.parent/'groove.json'
    phrase = json.loads(study.read_text())
    detail = run('plan', study)
    assert '77.8 ms' in detail and '6.5275' in detail and '6.5625' in detail
    for row in phrase['moments']:
        assert exchanges.trial(row) == row['main'] and '首试 '+row['main']+' ' in detail
    d = phrase['duration']
    timing = phrase['moments'][2]['retime']
    synth = phrase['moments'][3]['groove']
    assert groove.pattern(synth,d)['hits'][0][1] == 11.484375
    back = groove.retime(dict(timing,push_ms=-35), d)
    assert [round(t,6) for t in back['moved']] == [3.28125,3.75,6.5975,9.375,10.6875]
    assert back['speeds'][1] < back['base'] < back['speeds'][2]
    for fn, params, cases in [
        (groove.pattern,synth,[dict(bpm=True),dict(preview=4),dict(length=.5),dict(release_ms=110),
                              dict(hits=10),dict(hits=1.5),dict(offset=float('nan')),dict(x=0)]),
        (groove.retime,timing,[dict(target_bpm=0),dict(source_bpm=True),dict(accent=0),dict(accent=11),
                              dict(push_ms=-3000),dict(push_ms=3000),dict(source=[1,2,3,3,4]),
                              dict(source=[1,2]),dict(source=None),dict(push_ms=float('inf'))])]:
        for case in cases:
            try:
                fn(dict(params,**case),d)
            except ValueError:
                continue
            raise AssertionError(case)
    bad = dict(phrase, moments=[dict(phrase['moments'][2],tags=['choppy_synth'])])
    (folder/'invalid.json').write_text(json.dumps(bad))
    run('plan','invalid.json',ok=False)
    run('groove',study,'beatstudy')
    run('groove',study,'beatstudy',ok=False)
    def part(name,x,y):
        with wave.open(str(folder/'beatstudy'/(name+'.wav')),'rb') as w:
            sr=w.getframerate()
            assert w.getnframes()==round(sr*d) and w.getnchannels()==1
            w.setpos(round(x*sr))
            return w.readframes(round(y*sr)-round(x*sr))
    for a,b,x,y in [('hidden','hint',0,11.25),('hint','gaps',11.25,d),('gaps','push',3.75,9.375)]:
        assert part(a,0,x)==part(b,0,x) and part(a,x,y)!=part(b,x,y) and part(a,y,d)==part(b,y,d)
    assert not any(part('bright',11.65,11.715)) and any(part('bed',11.65,11.715))
    print('PASS motif, offbeat and voice timing plans, controlled mixes and dry rests')
    import drop
    from array import array
    dropfile = example.parent/'drop.json'
    dk = json.loads(dropfile.read_text())
    point = dk['moments'][0]
    assert 'DJ drop' in intro and 'kickreturn' in intro
    text = run('plan',dropfile)
    assert all(s in text for s in ('首试 kickreturn','7.5000s','7 个底鼓','11.2500s'))
    assert exchanges.trial(point) == 'kickreturn'
    irregular = dict(grid=[7.5,7.97,8.43,8.88,9.32],carry='bass')
    assert drop.cue(dict(point,kickreturn=irregular),15)['grid'][-1] == 9.32
    spec = point['kickreturn']
    for bad in (None,{},dict(spec,bpm=True),dict(spec,wait_beats=1),dict(spec,wait_beats=2.1),
                dict(spec,bpm=0),dict(spec,bpm=64),dict(spec,carry=' '),dict(spec,grid=[]),
                dict(irregular,grid=[7.5,8,8]),dict(irregular,grid=[7.6,8,9]),
                dict(irregular,grid=[7.5,float('nan'),9]),dict(irregular,grid=[7.5,8,15])):
        try:
            drop.cue(dict(point,kickreturn=bad),15)
        except ValueError:
            continue
        raise AssertionError(bad)
    def kcard(m):
        (folder/'kick.json').write_text(json.dumps(dict(dk,moments=[m])))
    arrangement = example.parent/'arrangement.json'
    assert arrangement.name in intro and 'drop_window' in intro
    cases = json.loads(arrangement.read_text())['moments']
    methods = ['remap','trace','carrykeys','omit','through','kickreturn']
    result = run('plan',arrangement)
    assert [line.split()[1] for line in result.splitlines() if line.startswith('首试 ')] == methods
    assert [exchanges.trial(m) for m in cases] == methods
    assert '回鼓后可用 3.7500s' in result and '回鼓后可用 18.7500s' in result
    w = dict(handoff=11.25,phrase_end=14)
    kcard(dict(point,drop_window=w))
    close = run('plan','kick.json')
    assert all(s in close for s in ('首试 through ','备选 kickreturn ','独立对听 kickreturn','回鼓后可用 0.0000s'))
    kcard(dict(point,drop_window=w,tags=['flat_drop','cut_sentence']))
    assert '首试 sentence ' in run('plan','kick.json')
    kcard(dict(point,drop_window=dict(w,handoff=14)))
    assert '首试 kickreturn ' in run('plan','kick.json')
    kcard(dict(point,drop_window=dict(w,handoff=10),kickreturn=irregular))
    assert '回鼓后可用 0.6800s' in run('plan','kick.json')
    for invalid in (None,{},dict(handoff=12),dict(w,handoff=True),dict(w,handoff=15.1),
                    dict(w,phrase_end=11.25),dict(w,phrase_end=16),dict(w,handoff=7.5)):
        kcard(dict(point,drop_window=invalid))
        run('plan','kick.json',ok=False,error='drop_window')
    kcard(dict(point,drop_window=w,tags=['close_handoff']))
    run('plan','kick.json',ok=False,error='drop_window')
    kcard(dict(point,drop_window=w,kickreturn=None))
    run('plan','kick.json',ok=False,error='drop_window')
    kcard(dict(point,tags=['staged_drop']))
    run('plan','kick.json',ok=False,error='flat_drop')
    kcard(dict(point,kickreturn=irregular))
    assert '9.3200s' in run('plan','kick.json')
    run('drop','kick.json','nofolder',ok=False,error='八小节')
    assert not (folder/'nofolder').exists()
    kcard({k:v for k,v in point.items() if k!='kickreturn'})
    run('plan','kick.json',ok=False,error='carry')
    run('drop',dropfile,'kcheck')
    run('drop',dropfile,'kcheck',ok=False)
    def drum_pcm(name):
        with wave.open(str(folder/'kcheck'/(name+'.wav')),'rb') as f:
            assert f.getparams()[:4] == (1,2,24000,360000)
            result=array('h',f.readframes(f.getnframes()))
            if sys.byteorder=='big':
                result.byteswap()
            return result
    left,right,extra,kick = map(drum_pcm,('A','B','extra','kick'))
    assert all(a-b==e for a,b,e in zip(left,right,extra))
    assert all(b==sum(stems) for b,*stems in zip(right,kick,*map(drum_pcm,('lead','chord','bass','kit','fx'))))
    def active(a):
        return [i for i in range(32) if any(a[i*11250:(i+1)*11250])]
    assert active(extra)==list(range(17,24)) and active(kick)==[16]+list(range(24,32))
    print('PASS kickreturn beat grids, audio null, exact stem sums and isolated kick placement')
    base = json.loads(practice.read_text())
    seam = base['seams'][0]
    assert exchanges.trial(seam) == 'score' and exchanges.trial(dict(seam,main='plain')) is None
    cue = seam['landing']
    assert rebuild.landing(cue,48)['shift'] == 3.75
    assert rebuild.landing(cue,18)['outside']
    assert rebuild.landing(dict(cue,tail=14),48)['bars'] == 1
    assert rebuild.landing(dict(cue,tail=.1,gap=.2,accent=.4,pickup=.1),1)['bars'] == 0
    assert rebuild.landing(dict(cue,tail=13.25),48)['bars'] == 0
    for invalid in [dict(bpm=0),dict(bpm=1e-320),dict(tail=-1),dict(gap=True),dict(beats=4.1),
                    dict(accent=49),dict(pickup=15.1),dict(bpm=float('nan')),dict(typo=0)]:
        try:
            rebuild.landing(dict(cue,**invalid),48)
        except ValueError:
            continue
        raise AssertionError(invalid)
    (folder/'wrong.json').write_text(json.dumps(dict(base,seams=[dict(seam,tags=[])])))
    run('plan','wrong.json',ok=False)
    run('sketch',practice,'study')
    run('sketch',practice,'study',ok=False)
    run('sketch',practice,'again')
    def samples(name):
        src = folder/'study'/(name+'.wav')
        assert src.read_bytes() == (folder/'again'/src.name).read_bytes()
        with wave.open(str(src),'rb') as f:
            assert f.getparams()[:4] == (2,2,24000,101250)
            raw = f.readframes(f.getnframes())
            assert raw[-4:] == bytes(4)
            return [a[0] for a in iter_unpack('<h',raw)]
    tracks = {p.stem:samples(p.stem) for p in (folder/'study').glob('*.wav')}
    assert len(tracks) == 10 and all(0 < max(map(abs,v)) <= 29500 for v in tracks.values())
    assert tracks['patch'] != tracks['touch'] and tracks['plain'] != tracks['patch']
    for k in ['kick','bass','touch']:
        assert tracks[k][::2] == tracks[k][1::2]
    assert tracks['room'][::2] != tracks['room'][1::2]
    for mix,parts in [('depth',['touch','room']),('bed',['depth','kick','bass']),('full',['bed','reply'])]:
        assert max(abs(v-sum(p)) for v,*p in zip(tracks[mix],*[tracks[k] for k in parts])) <= 2
    assert not any(tracks['reply'][:2*67500])  # Leave the first six beats untouched.
    del tracks
    for invalid in [dict(keys=[[8,.1,.7]]),dict(roots=[]),dict(answer=[[0,64,1,True]]),
                    dict(edge_ms=-1),dict(chords=[[57],[59],[60],[62]])]:
        (folder/'bad.json').write_text(json.dumps(dict(sketch=dict(base['sketch'],**invalid))))
        run('sketch','bad.json','bad-study',ok=False)
        assert not (folder/'bad-study').exists()
    print('PASS fixed-tempo vocal handover, synth studies, isolated variables and stem sums')
    for i, freq in enumerate([110,330,660,880,220,440]):
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                        f'sine=f={freq}:d={1 if i == 3 else 2}',f'{i}.wav'],cwd=folder,check=True)
    run('make','mix','0.wav','1.wav','2.wav')
    subprocess.run(['ffmpeg','-v','error','-i','1.wav','-af',
                    "volume='if(lt(t,1),0.5,1)':eval=frame",'voice.wav'],cwd=folder,check=True)
    subprocess.run(['ffmpeg','-v','error','-i','1.wav','-af','volume=0','silent.wav'],
                   cwd=folder,check=True)
    windows = ['--starts','0','1.05','--length','0.9']
    check = run('balance','0.wav','voice.wav','2.wav',*windows)
    assert abs(float(check.split('人声相对伴奏变化 ')[-1].split()[0])-6.02)<.2, check
    assert check.count('全混变化 +0.00 LU') == 2
    for voice, error in [('3.wav','同采样率'),('0.wav','不同'),('silent.wav','Silent')]:
        run('balance','0.wav',voice,'2.wav',*windows,ok=False,error=error)
    for starts, length in [(['0'],'1'), (['0','1.1'],'1'), (['1','0'],'1'), (['0','nan'],'1'),
                           (['0','1'],'inf'), (['0','1'],'0'), (['0','0.000001'],'1')]:
        run('balance','0.wav','1.wav','2.wav','--starts',*starts,'--length',length,ok=False,error='比较窗')
    print('PASS relative vocal balance, identical mix control, window and silence checks')
    assert 'DJ answers' in intro and 'retake' in intro
    replies = example.parent/'answers.json'
    prompt = run('plan',replies)
    assert '首试 retake ' in prompt and prompt.count('首试 trade ') == 2
    assert '实交复听 moment3 人声与主奏问答' in prompt
    assert '3 声，4 拍' in prompt and '2 声，4 拍' in prompt
    for row in json.loads(replies.read_text())['moments']:
        assert exchanges.trial(row) == row['main']
    answer = dict(role='reply',span=[.1,1.9],notes=[[.15,.45],[1.2,1.6]],beats=[0,.5,1,1.5,2])
    case = dict(id='A',at=.1,tags=['buried_answer'],main='trade',why='voice',answer=answer)
    def reply_card(row):
        temp=json.loads(replies.read_text())
        temp.update(duration=2,moments=[row])
        temp['clips'][0]['range']=[0,2]
        (folder/'reply.json').write_text(json.dumps(temp))
    for invalid in [None,dict(answer,span=[.1,2.1]),dict(answer,notes=[[.4,.6],[.5,.9]]),
                    dict(answer,notes=[]),dict(answer,beats=[0,True,1]),dict(answer,beats=[0,.5,.5]),
                    dict(answer,role=''),dict(answer,notes=[[.1,float('nan')]])]:
        reply_card(dict(case,answer=invalid))
        run('plan','reply.json',ok=False,error='answer')
    reply_card(dict(case,tags=['flat_tail']))
    run('plan','reply.json',ok=False,error='buried_answer')
    reply_card(dict(case,main='retake'))
    run('plan','reply.json',ok=False,error='flat_tail')
    reply_card(case)
    def readings(lead, *extra):
        return json.loads(run('answers','reply.json','0.wav',lead,'2.wav','--json',*extra))
    result = readings('1.wav','--before','0.wav','voice.wav','2.wav')
    assert result['same_pcm'] == dict(mix=True,voice=False,bed=True)
    delta=result['groups'][0]['change']
    assert delta['voice']['notes'] == [6.02,0.] and delta['mix']['beats']==[0.]*4
    assert delta['bed']['group']==0. and delta['voice']['mono']==delta['voice']['group']
    muted=readings('silent.wav','--before','0.wav','1.wav','2.wav')['groups'][0]
    assert muted['now']['voice']['group'] is None and muted['change']['voice']['notes']==[None,None]
    subprocess.run(['ffmpeg','-v','error','-i','1.wav','-af','pan=stereo|c0=c0|c1=-1*c0',
                    'opposite.wav'],cwd=folder,check=True)
    opposite = readings('opposite.wav')['groups'][0]['now']['voice']
    assert opposite['group'] is not None and opposite['mono'] is None
    run('answers','reply.json','0.wav','1.wav','3.wav',ok=False,error='对齐轨')
    run('answers','reply.json','0.wav','1.wav','1.wav',ok=False,error='三条不同')
    run('answers','reply.json','0.wav','1.wav','2.wav','--before','0.wav','opposite.wav','2.wav',
        ok=False,error='声道数')
    run('answers',example,'0.wav','1.wav','2.wav',ok=False,error='未标 answer')
    print('PASS retake and trade planning, per-note vs beat levels, silence, mono cancellation and aligned stems')
    run('compare','pair','0.wav','1.wav')
    run('compare','pair','0.wav','1.wav',ok=False)
    run('compare','bad','0.wav','3.wav',ok=False)
    subprocess.run(['ffmpeg','-v','error','-i','1.wav','-ar','48000','-ac','2','alt.wav'],cwd=folder,check=True)
    run('match','--blind','anchor','1.2','0.wav','0.25','alt.wav','0.7')
    assert (folder/'anchor/.blind.json').exists() and not (folder/'anchor/key.json').exists()
    assert json.loads((folder/'anchor/sources.json').read_text())['startB']==0.7
    run('match','anchor','1','0.wav','0','alt.wav','0',ok=False)
    for begin in ('-1','nan','1.4'):
        run('match','overflow','1','0.wav',begin,'alt.wav','0',ok=False)
        assert not (folder/'overflow').exists()
    key = json.loads((folder/'mix/key.json').read_text())
    assert sorted(v['variant'] for v in key.values()) == list('ABC')
    assert all((folder/f'mix/{n}.wav').is_file() for n in key)
    print('PASS planning, history, render, levels, protection and alignment')

    def save(name, data):
        (folder/(name+'.json')).write_text(json.dumps(data))

    def gate(stage,*args,ok=True,error=None):
        return run('gate','.',stage,*args,ok=ok,error=error)

    save('beats',[[0,.08],[4,4.095],[8,8.11]])
    result = run('timing','beats.json')
    assert all(v in result for v in ['+80.0 ms','+110.0 ms','+30.0 ms'])
    for bad in [[],[[0,0],[1,1]],[[0,0],[1,1],[2,1]],[[0,0],[1,1],[2,None]]]:
        save('beats',bad)
        run('timing','beats.json',ok=False,error='timing')
    for i in (1,2,3):
        subprocess.run(['ffmpeg','-v','error','-i',f'{i}.wav',f'{i}.mp3'],cwd=folder,check=True)
    run('verify','2.wav','3.mp3','--frames','88200',ok=False,error='帧数')
    run('verify','3.wav','3.mp3','--frames','88200',ok=False,error='时间线')
    run('verify','2.wav','2.wav','--frames','88200',ok=False,error='格式')
    run('verify','2.wav','2.wav','--frames','88200','--format','wav')
    run('verify','2.wav','2.mp3','--frames','88200','--copy','1.mp3',ok=False,error='副本')
    measured = run('verify','2.wav','2.mp3','--frames','88200')
    assert '实际试听件' in measured and 'dBTP' in measured and '过载' not in measured
    out = json.loads(measured.splitlines()[-1])
    assert not out['windows'] and len(out['sha256'])==64
    subprocess.run(['ffmpeg','-v','error','-i','2.wav','-af','volume=12',
                    '-c:a','pcm_f32le','hot.wav'],cwd=folder,check=True)
    hot = run('verify','2.wav','hot.wav','--frames','88200','--format','wav')
    assert '过载' in hot and json.loads(hot.splitlines()[-1])['windows']==[]
    print('PASS paired beats, full decoding, wrong format, premature tail and changed copy')

    scope=dict(ids=['A','B'],limit=40,focus=['00:10'],inside=['00:11'],version='check_v1',
               allSeams=True,musicChecks=['mute'],source='previous')
    save('scope',dict(scope,minimum=41))
    gate('prep',ok=False,error='核时长范围')
    save('scope',dict(scope,inside=['00:10']))
    gate('prep',ok=False,error='唯一')
    save('scope',scope)
    render=['--',sys.executable,'-c',"from pathlib import Path;Path('started').touch()"]
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    clip=dict(sources=['0.wav'],cut='1.wav',bpm=120,energy=3,beat='down',harmony='C',hook='bass',stems='keys',phrase='bar 2',out=2,**{'in':0})
    save('prep',dict(clips={'A':clip,'B':clip},alternates={'00:10':dict(path='2.wav',fit='kick')}))
    gate('prep')
    stamp=json.loads((folder/'prep.pass').read_text())
    assert stamp['workflow']=='1.4' and stamp['phraseCheck']==1 and stamp['intervalCheck']==1
    # A legacy, already opened project can use the standalone check without replacing its cards.
    (folder/'old').mkdir()
    save('old/scope',scope)
    (folder/'old/prep.pass').write_text(json.dumps(dict(workflow='1.4')))
    run('music','old','--require',*rebuild.tests)
    assert set(rebuild.tests) <= set(json.loads((folder/'old/music.json').read_text())['tests'])
    assert 'voices' not in json.loads((folder/'old/music.json').read_text())
    card=json.loads(example.read_text())
    card['seams'][0].update(at=1,main='underlay',reject='overlap',
        exchange=dict(bed=.5,land=1,low=[1,1],lines=[['A',.2,.9],['B',1,1.8]]))
    card['moments']=[
        dict(id='B',at=1.3,tags=['repeat_bed'],why='same bed',main='recast'),
        dict(id='B',at=1.8,tags=['opening_return'],why='return',main='bookend',
             returns=dict(kind='opening',first=[.15],again=[1.8])),
        dict(id='A',at=.5,tags=['tone_mismatch'],why='hammer',main='repatch'),
        dict(id='A',at=.65,tags=['vocal_push'],why='one accent',main='ride'),
        dict(id='A',at=.7,tags=['flat_tail'],why='different ending',main='retake'),
        dict(point,at=.75,kickreturn=dict(irregular,grid=[.75,1.2,1.6])),
        case,
    ]
    card['clips'][0]['title']='Song A × Song B'
    card['clips'][1]['hook']='Song C'
    save('card',card)
    design=dict(card='card.json',orders=[dict(ids=list(o),rough=f'{i}.wav',heard=o) for i,o in enumerate(['AB','BA'])],fixes={'00:10':'kick'})
    save('design',design)
    save('card',dict(card,duration=40.1))
    gate('design',ok=False,error='全曲时长')
    save('card',card)
    gate('design',ok=False,error='00:11')
    design['fixes']['00:11']='restore pickup'
    save('design',design)
    sweep=dict(problem='rush',test='count four',seams={})
    save('sweep',sweep)
    gate('design',ok=False)
    sweep['seams']['1']=dict(heard='voice',action='move bed',trial='',keepReason='skip')
    save('sweep',sweep)
    gate('design',ok=False,error='须关联试接')
    save('card',dict(card,seams=[dict(card['seams'][0],main='score',tags=['vocal_only'])]))
    gate('design',ok=False,error='合成或编曲 score须关联试接')
    save('card',dict(card,seams=[dict(card['seams'][0],main='kickreturn',tags=['flat_drop'],
                                     kickreturn=dict(grid=[1,1.4,1.82],carry='short bass'))]))
    gate('design',ok=False,error='合成或编曲 kickreturn须关联试接')
    for method in rebuild.arrangement_tests:
        rules = json.loads((example.parent/'strategies.json').read_text())
        save('card',dict(card,seams=[dict(card['seams'][0],main=method,tags=[rules[method][0]])]))
        gate('design',ok=False,error='合成或编曲 '+method+'须关联试接')
    save('card',dict(card,seams=[dict(card['seams'][0],main='recast')]))
    gate('design',ok=False,error='同底换唱或首尾呼应须关联试接')
    save('card',card)
    sweep['seams']['1']['trial']='00:10'
    save('sweep',sweep)
    gate('design')
    run('compare','--blind','blind','0.wav','1.wav')
    assert not (folder/'blind/key.json').exists()
    trials={'00:10':dict(window='0-2',blind='blind',methods=dict(A='plain',B='underlay'))}
    save('trials',trials)
    gate('trials',ok=False,error='00:11')
    run('compare','--blind','inside','2.wav','4.wav')
    trials['00:11']=dict(window='same lyric',blind='inside',methods=dict(A='dry',B='response'))
    save('trials',trials)
    gate('trials')
    save('listen',{'00:10':{'1':dict(time='1s',heard='kick')}})
    gate('listen',ok=False)
    save('listen',{k:{i:dict(time='1s',heard=k+' kick '+i) for i in '12'} for k in trials})
    assert '00:10' in gate('listen')
    save('review',{k:dict(pick='1',why='clear',reject='rush',context='stable',audio='2.wav',**{'pass':True}) for k in trials})
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    gate('review')
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    audit=dict(at='1s',diagnosis='late',change='nudge',before='0.wav',after='0.wav',recheck='steady',resolved=True)
    save('audit',{'00:10':audit})
    gate('audit',ok=False,error='未改')
    audit['after']='1.wav'
    save('audit',{'00:10':audit})
    gate('audit',ok=False,error='00:11')
    save('audit',{'00:10':audit,'00:11':dict(audit,before='2.wav',after='4.wav')})
    gate('audit',ok=False)
    save('refs',dict(A='0.wav'))
    prompt = run('music','.', '--refs','refs.json','--require','split','weave','recast','bookend','bridge','outside')
    assert all(word in prompt for word in ('力量和留白', 'hook', 'arc', 'layers', 'pulse', '等响'))
    run('music','.',ok=False)
    data=json.loads((folder/'music.json').read_text())
    assert data['sections']['A']['reference']=='0.wav'
    assert {'split','weave','recast','bookend'} <= set(data['tests'])
    assert data['voices']==dict(A=[],B=[])
    voice=dict(id='v1',kind='唱歌',ref='0.wav',take=[.2,1.65],protect=[.3,1.5],
               neighbors=[.15,1.7],fade=[.1,.15],heard='pickup to release, no next word')
    for mode in ('说唱','讲话','唱歌'):
        save('piece',dict(voices=dict(A=[dict(voice,kind=mode)])))
        assert '只核时间' in run('phrase','piece.json')
    for changes,msg in [
        (dict(take=[.36,1.65],fade=[0,0]),'首字'),(dict(fade=[.11,0]),'气口'),
        (dict(take=[.2,1.49],fade=[0,0]),'收音'),(dict(fade=[0,.17]),'拖音'),
        (dict(take=[.1,1.65]),'残音'),(dict(take=[.2,1.8]),'下句开头'),
        (dict(protect=[1,.5]),'整句范围'),(dict(take=[.2,2.01]),'素材长度'),
        (dict(fade=[-1,0]),'fade'),(dict(neighbors=[]),'neighbors'),
        (dict(protect=[True,1]),'protect'),(dict(protect=[0,float('nan')]),'protect'),
        (dict(heard='待听'),'heard'),(dict(ref='absent.wav'),'BLOCK')]:
        save('piece',dict(voices=dict(A=[dict(voice,**changes)])))
        run('phrase','piece.json',ok=False,error=msg)
    save('piece',dict(voices=dict(A=[voice,voice])))
    run('phrase','piece.json',ok=False,error='重复')
    save('piece',dict(voices=dict(A=dict(uncut='original')),sections={'A':None}))
    run('phrase','piece.json',ok=False,error='主段 sections')
    save('piece',dict(voices=dict(A=[dict(voice,neighbors=[None,None])],C=dict(instrumental='bass only'))))
    run('phrase','piece.json')
    print('PASS phrase onset, breaths, complete tails, fades and neighboring syllables')
    data['voices']=dict(A=[voice],B=dict(uncut='continuous source with original decay'))
    data.update(opening='pickup',ending='release')
    for row in data['sections'].values():
        row.update(hook='reprise',soloLines=4,inside='aligned',layers='dry',pulse='final clap',arc='keep answer')
    data['tests']={k:dict(before=f'{i}.wav',after=f'{(i+1)%3}.wav',heard='release') for i,k in enumerate(['weave','bridge','mute'])}
    data['outside']=[dict(song='sample',source='studio',fit='beat',decision='skip')]
    save('music',data)
    gate('audit',ok=False)
    data['sections']['B'].update(noReference='new part',soloLines=8)
    save('music',data)
    gate('audit',ok=False)
    data['sections']['B']['turn']='last two phrases resolve'
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺合成或编曲的独立对听 kickreturn')
    data['tests']['kickreturn']=dict(before='0.wav',after='voice.wav',heard='bass supports the gap')
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺合成或编曲的独立对听 repatch')
    data['tests']['repatch']=dict(before='0.wav',after='5.wav',heard='shorter attack')
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺合成或编曲的独立对听 retake')
    data['tests']['retake']=dict(before='1.wav',after='5.wav',heard='full alternative take')
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺合成或编曲的独立对听 ride')
    data['tests']['ride']=dict(before='4.wav',after='5.wav',heard='accent returns over steady backing')
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺合成或编曲的独立对听 trade')
    data['tests']['trade']=dict(before='2.wav',after='5.wav',heard='backing continues under the reply')
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺同底换唱或首尾呼应的听音对照 bookend, recast')
    data['tests']['recast']=dict(before='1.wav',after='4.wav',heard='move first reply')
    save('music',dict(data,required=[]))
    gate('audit',ok=False,error='缺同底换唱或首尾呼应的听音对照 bookend')
    data['tests']['bookend']=dict(before='2.wav',after='4.wav',heard='motif then singer')
    save('music',dict(data,required=['weave']))
    gate('audit',ok=False,error='缺分声部或编织的听音对照 split')
    data['tests']['split']=dict(before='0.wav',after='4.wav',heard='same voice, earlier backing')
    save('music',dict(data,tests=dict(data['tests'],split=data['tests']['weave'])))
    gate('audit',ok=False,error='请分别试听不同处理')
    save('music',dict(data,tests=dict(data['tests'],bookend=dict(data['tests']['recast'],before='4.wav',after='1.wav'))))
    gate('audit',ok=False,error='请分别试听不同处理')
    for key in ['arc','pulse']:
        save('music',dict(data,sections=dict(data['sections'],A=dict(data['sections']['A'],**{key:''}))))
        gate('audit',ok=False,error=key)
    for invalid in [dict(tests={}),dict(outside=[]),dict(opening='待听'),dict(sections={}),
                    dict(tests=dict(data['tests'],mute=data['tests']['weave'])),
                    dict(tests=dict(data['tests'],mute=dict(before='0.wav',after='0.wav',heard='same')))]:
        save('music',dict(data,**invalid))
        gate('audit',ok=False)
    for rows,msg in [(None,'缺人声剪口'),(dict(A=[voice]),'覆盖主段'),(dict(A=[],B=data['voices']['B']),'缺人声进出'),
                     (dict(A=[voice],B=dict(instrumental='no words')),'独唱'),
                     (dict(A=[dict(voice,fade=[0,.25])],B=data['voices']['B']),'拖音')]:
        old=dict(data,voices=rows)
        if rows is None:
            del old['voices']
        save('music',old)
        gate('audit',ok=False,error=msg)
    save('music',data)
    gate('audit')
    save('music',dict(data,ending='changed later'))
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    save('music',data)
    gate('render',*render)
    assert (folder/'started').exists()
    out.update(windows=[[0,1.2],[1,2]],release='copy.mp3')
    qa=dict(master='2.wav',cue='card.json',fullListen='0-2',energy='3',coverage='A B',
            checks={'00:10':'done','00:11':'pickup'},openIssues=['rush'],seams={},delivery=out)
    save('qa',qa)
    gate('qa',ok=False)
    qa['openIssues']=[]
    save('qa',qa)
    gate('qa',ok=False)
    qa['seams']['1']=dict(start=1.1,at=1.2,end=1.3,pulse='steady',bridge='two bars',neighbors='clear',**{'pass':True})
    save('qa',qa)
    gate('qa',ok=False)
    qa['music']=dict(opening='drums',ending='decay',sections=dict(
        A=dict(at=.25,heard='clear',pulse='kick',body=[0,1.1],priorSeconds=1),
        B=dict(at=1.15,heard='answer',pulse='stable',body=[1.2,2],priorSeconds=.75)))
    save('qa',qa)
    gate('qa',ok=False,error='主段 B')
    qa['music']['sections']['B']['at']=1.25
    save('qa',qa)
    gate('qa',ok=False,error='实交须逐处复听回归')
    final = dict(first=.1,again=1.38,title='A × C',heard='clear attack')
    for bad,msg in [(dict(final,again=.1),'实交首现'),(dict(final,again=2),'实交首现'),
                    (dict(final,omitted='omit'),'撤回'),(dict(final,heard='待听'),'实证 heard')]:
        qa['music']['returns']=dict(moment1=bad,moment2=dict(omitted='kept original ending'))
        save('qa',qa)
        gate('qa',ok=False,error=msg)
    qa['music']['returns']=dict(moment1=final,moment2=dict(omitted='kept original ending'))
    save('qa',qa)
    gate('qa',ok=False,error='逐处复听所选唱句和回应')
    reply = dict(at=.16,title='Song A × Song B',heard='both notes intact',pulse='bass stays')
    for bad,msg in [(dict(reply,at=2),'唱句起点越界'),(dict(reply,pulse='待听'),'实证 pulse'),
                    (dict(reply,omitted='drop double'),'撤回唱句')]:
        qa['music']['answers']=dict(moment5=dict(omitted='keep original take'),moment7=bad)
        save('qa',qa)
        gate('qa',ok=False,error=msg)
    qa['music']['answers']=dict(moment5=dict(omitted='keep original take'),moment7=reply)
    save('qa',qa)
    gate('qa',ok=False,error='复听实交人声')
    for span in [[.3,1.2],[.3,2.01]]:
        qa['music']['voices']=dict(v1=dict(span=span,heard='short'))
        save('qa',qa)
        gate('qa',ok=False,error='实交区间')
    # A complete voice can land on the other side of the backing transition at 1.2s.
    qa['music']['voices']=dict(v1=dict(span=[.3,1.5],heard='tail clear over backing'))
    save('qa',qa)
    gate('qa',ok=False,error='人声与伴奏音程')
    report=dict(voice='held vowel',backing='upper chord',heard='resolves on beat',decision='keep')
    proof=dict(A=[dict(report,id='v1',at=.6)],B=[dict(report,id='uncut',at=1.6)])
    for bad in (dict(proof,B=[]),dict(proof,A=[dict(report,id='v1',at=.1)]),
                dict(proof,A=[dict(report,id='x',at=.6)]),dict(proof,B=[dict(report,id='uncut',at=.3)])):
        qa['music']['intervals']=bad
        save('qa',qa)
        gate('qa',ok=False,error='音程')
    qa['music']['intervals']=proof
    qa['anchors']={'00:10':dict(id='A',at=.3,phrase='same lyric')}
    save('qa',qa)
    gate('qa',ok=False,error='找回')
    qa['anchors']['00:11']=dict(id='B',at=.2,phrase='new answer')
    save('qa',qa)
    gate('qa',ok=False,error='对应主体')
    qa['anchors']['00:11']['at']=1.6
    for invalid,expected in [(dict(windows=[[0,.8],[1,2]]),'漏听'),(dict(windows=[[0,1.9]]),'尾音'),
                             (dict(windows=[[0,2.5]]),'起止秒'),(dict(sha256='bad'),'试听件与记录')]:
        save('qa',dict(qa,delivery=dict(out,**invalid)))
        gate('qa',ok=False,error=expected)
    save('qa',qa)
    assert '变化 +0.10 s' in gate('qa')
    shutil.copyfile(folder/'1.mp3',folder/'copy.mp3')
    gate('close',ok=False,error='副本')
    shutil.copyfile(folder/'2.mp3',folder/'copy.mp3')
    gate('close',ok=False)
    run('log','check_v1 00:10 A','pulse','tested','stable')
    gate('close',ok=False,error='00:11')
    run('log','check_v1 00:11 B','bar','tested','pickup')
    run('tracklist','.',ok=False,error='尚未 close')
    decision = ('log','check_v1 全曲','weave','accepted','fixture','--release','.')
    run(*decision,ok=False,error='尚未 close')
    assert 'tracklist' in gate('close')
    assert '已验收对照' not in run('start')
    run('log','demo','pair','tested','fixture','--release','.',ok=False,error='仅本人')
    run(*decision)
    assert '已验收对照 check_v1 copy.mp3' in run('start')
    assert json.loads((folder/'.dj-private/history.jsonl').read_text().splitlines()[-1])['release']['sha256']==out['sha256']
    sheet = run('tracklist',folder)
    assert '00:01 A × C · 同底换唱' in sheet and '开场呼应' not in sheet
    assert '00:00 Song A × Song B 人声与主奏问答' in sheet and '同句另选唱法' not in sheet
    assert '00:00 Song A × Song B' in sheet and '00:01 Song C' in sheet
    assert '00:01 Song C new answer' in sheet and '00:11' not in sheet
    assert run('tracklist','.')==sheet
    assert 'references/lyrics.md' in intro and (example.parent/'lyrics.md').is_file()
    lines = [dict(ms=70,end=450,orig='はじめ',zh='开场'),dict(ms=875,end=1950,orig='Again',zh='再来')]
    lyric = ('lyrics','.','lines.json','words/out.mp3')
    for change in [dict(ms=449),dict(ms=True),dict(end=2001),dict(zh=''),dict(orig='two\nlines')]:
        save('lines',[lines[0],dict(lines[1],**change)])
        run(*lyric,ok=False,error='第 2 句')
    assert not (folder/'words').exists()
    save('lines',lines)
    run(*lyric[:-1],'copy.mp3',ok=False,error='另存')
    assert '2 句双语，1 次清屏' in run(*lyric)
    run(*lyric,ok=False,error='已有文件')
    run(*lyric,'--check')
    side = folder/'words/out.lrc'
    assert side.read_text().splitlines()==['[00:00.070]はじめ  ｜  开场','[00:00.450]','[00:00.875]Again  ｜  再来']
    tagged = folder/'words/out.mp3'
    result = tagged.read_bytes()
    assert result.startswith(b'ID3\3') and b'SYLT' in result and b'USLT' in result
    assert b'\x01mul\x02\x01' in result
    assert 'Again  ｜  再来'.encode('utf-16-le')+b'\0\0\x00\x00\x03\x6b' in result
    tagged.write_bytes(result.replace(b'SYLT',b'XXXX',1))
    run(*lyric,'--check',ok=False,error='标签')
    tagged.write_bytes(result[:-1]+bytes([result[-1]^1]))
    run(*lyric,'--check',ok=False,error='音频流')
    tagged.write_bytes(result)
    side.write_text('[00:00.000]旧时间')
    run(*lyric,'--check',ok=False,error='LRC')
    print('PASS bilingual timestamps, silence, tag and audio protection, read-only check')
    save('qa',dict(qa,anchors={}))
    run('tracklist','.',ok=False,error='qa.json')
    save('qa',qa)
    shutil.copyfile(folder/'1.mp3',folder/'copy.mp3')
    run('tracklist','.',ok=False,error='copy.mp3')
    assert '原验收文件缺失或已变' in run('start')
    run(*decision,ok=False,error='copy.mp3')
    shutil.copyfile(folder/'2.mp3',folder/'copy.mp3')
    assert run('tracklist','.')==sheet
    save('listen',{})
    gate('render',*render,ok=False)
    print('PASS staged render, blind notes, music trials, master timestamps, evidence changes and close')
