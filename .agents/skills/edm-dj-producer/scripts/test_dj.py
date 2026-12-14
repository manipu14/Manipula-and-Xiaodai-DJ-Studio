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
    for i, freq in enumerate([110,330,660,880]):
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                        f'sine=f={freq}:d={1 if i == 3 else 2}',f'{i}.wav'],cwd=folder,check=True)
    run('make','mix','0.wav','1.wav','2.wav')
    run('compare','pair','0.wav','1.wav')
    run('compare','pair','0.wav','1.wav',ok=False)
    run('compare','bad','0.wav','3.wav',ok=False)
    key = json.loads((folder/'mix/key.json').read_text())
    assert sorted(v['variant'] for v in key.values()) == list('ABC')
    assert all((folder/f'mix/{n}.wav').is_file() for n in key)
    print('PASS planning, history, render, levels, protection and alignment')
