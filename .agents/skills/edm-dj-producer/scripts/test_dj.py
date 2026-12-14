"""Smoke tests using isolated listening notes and generated tones."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

script = Path(__file__).resolve().with_name('dj.py')
example = script.parents[1] / 'references/example.json'


def run(*args, ok=True):
    r = subprocess.run([sys.executable, '-B', script, *args], cwd=folder,
                       capture_output=True, text=True)
    assert (r.returncode == 0) == ok, r.stderr
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    run('log', 'demo', 'morph', 'tested', 'check pickup')
    assert 'check pickup' in run('start')
    assert 'check pickup' in run('plan', example)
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
    for tag,choice in [('same_song','handoff'),('interlock','weave'),('foreign_layer','strip'),
                       ('static_solo','develop'),('weaker_demo','restore'),('detour','bridge')]:
        card['moments'][0]['tags']=[tag]
        (folder/'test.json').write_text(json.dumps(card))
        assert '首试 '+choice in run('plan','test.json')
    for i, freq in enumerate([110,330,660,880]):
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                        f'sine=f={freq}:d={1 if i == 3 else 2}',f'{i}.wav'],cwd=folder,check=True)
    run('make','mix','0.wav','1.wav','2.wav')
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

    def gate(stage,*args,ok=True):
        return run('gate','.',stage,*args,ok=ok)

    save('scope',dict(ids=['A','B'],limit=40,focus=['00:10'],version='check_v1',allSeams=True,musicChecks=['mute']))
    render=['--',sys.executable,'-c',"from pathlib import Path;Path('started').touch()"]
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    clip=dict(sources=['0.wav'],cut='1.wav',bpm=120,energy=3,beat='down',harmony='C',hook='bass',stems='keys',phrase='bar 2',out=2,**{'in':0})
    save('prep',dict(clips={'A':clip,'B':clip},alternates={'00:10':dict(path='2.wav',fit='kick')}))
    gate('prep')
    card=json.loads(example.read_text())
    card['seams'][0].update(at=1,main='pulse',reject='overlap')
    save('card',card)
    save('design',dict(card='card.json',orders=[dict(ids=list(o),rough=f'{i}.wav',heard=o) for i,o in enumerate(['AB','BA'])],fixes={'00:10':'kick'}))
    sweep=dict(problem='rush',test='count four',seams={})
    save('sweep',sweep)
    gate('design',ok=False)
    sweep['seams']['1']=dict(heard='rush',action='move kick',trial='00:10')
    save('sweep',sweep)
    gate('design')
    run('compare','--blind','blind','0.wav','1.wav')
    assert not (folder/'blind/key.json').exists()
    save('trials',{'00:10':dict(window='0-2',blind='blind',methods=dict(A='pulse',B='relay'))})
    gate('trials')
    save('listen',{'00:10':{'1':dict(time='1s',heard='kick')}})
    gate('listen',ok=False)
    save('listen',{'00:10':{i:dict(time='1s',heard='kick '+i) for i in '12'}})
    assert '00:10' in gate('listen')
    save('review',{'00:10':dict(pick='1',why='clear',reject='rush',context='stable',audio='2.wav',**{'pass':True})})
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    gate('review')
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    audit=dict(at='1s',diagnosis='late',change='nudge',before='0.wav',after='0.wav',recheck='steady',resolved=True)
    save('audit',{'00:10':audit})
    gate('audit',ok=False)
    audit['after']='1.wav'
    save('audit',{'00:10':audit})
    gate('audit',ok=False)
    save('refs',dict(A='0.wav'))
    run('music','.', '--refs','refs.json','--require','weave','bridge','outside')
    run('music','.',ok=False)
    data=json.loads((folder/'music.json').read_text())
    assert data['sections']['A']['reference']=='0.wav'
    data.update(opening='pickup',ending='release')
    for row in data['sections'].values():
        row.update(hook='reprise',soloLines=4,inside='aligned',layers='dry')
    data['tests']={k:dict(before=f'{i}.wav',after=f'{(i+1)%3}.wav',heard='release') for i,k in enumerate(['weave','bridge','mute'])}
    data['outside']=[dict(song='sample',source='studio',fit='beat',decision='skip')]
    save('music',data)
    gate('audit',ok=False)
    data['sections']['B'].update(noReference='new part',soloLines=8)
    save('music',data)
    gate('audit',ok=False)
    data['sections']['B']['turn']='last two phrases resolve'
    for invalid in [dict(tests={}),dict(outside=[]),dict(opening='待听'),dict(sections={}),
                    dict(tests=dict(data['tests'],mute=data['tests']['weave'])),
                    dict(tests=dict(data['tests'],mute=dict(before='0.wav',after='0.wav',heard='same')))]:
        save('music',dict(data,**invalid))
        gate('audit',ok=False)
    save('music',data)
    gate('audit')
    save('music',dict(data,ending='changed later'))
    gate('render',*render,ok=False)
    assert not (folder/'started').exists()
    save('music',data)
    gate('render',*render)
    assert (folder/'started').exists()
    qa=dict(master='2.wav',cue='card.json',fullListen='0-2',energy='3',coverage='A B',checks={'00:10':'done'},openIssues=['rush'],seams={})
    save('qa',qa)
    gate('qa',ok=False)
    qa['openIssues']=[]
    save('qa',qa)
    gate('qa',ok=False)
    qa['seams']['1']=dict(start=0,end=2,pulse='steady',bridge='two bars',neighbors='clear',**{'pass':True})
    save('qa',qa)
    gate('qa',ok=False)
    qa['music']=dict(opening='drums',ending='decay',sections=dict(A=dict(at=.25,heard='clear'),B=dict(at=.5,heard='answer')))
    save('qa',qa)
    gate('qa',ok=False)
    qa['music']['sections']['B']['at']=1.25
    save('qa',qa)
    gate('qa')
    gate('close',ok=False)
    run('log','check_v1 00:10 A','pulse','tested','stable')
    gate('close')
    save('listen',{})
    gate('render',*render,ok=False)
    print('PASS staged render, blind notes, music trials, master timestamps, evidence changes and close')
