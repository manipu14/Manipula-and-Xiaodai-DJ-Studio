"""Two original bars for controlled auditions. No samples, source audio or full-song output."""
from array import array
from math import exp, sin, tau
import sys
import wave

from rebuild import finite

RATE = 24000


def validate(s):
    def check(good, field):
        if not good:
            raise ValueError('sketch.' + field)

    def number(x, a, b):
        return finite(x) and a <= x <= b

    def midi(x, low, high):
        return type(x) is int and low <= x <= high

    check(isinstance(s, dict), 'card')
    for field, a, b in [('bpm',80,180), ('body_ms',60,900), ('edge_ms',5,150),
                        ('edge',0,1.5), ('release_ms',5,120)]:
        check(number(s.get(field), a, b), field)
    for field in ('roots','chords','keys','answer'):
        check(isinstance(s.get(field),list), field)
    check(len(s['roots']) == 4 and all(midi(x,28,55) for x in s['roots']), 'roots')
    check(len(s['chords']) == 4 and all(isinstance(c,list) and 2 <= len(c) <= 4 and
          all(midi(x,43,84) for x in c) for c in s['chords']), 'chords')
    for field in ('keys','answer'):
        rows = s[field]
        check(1 <= len(rows) <= 32, field)
        for r in rows:
            check(isinstance(r,list) and len(r) == (3 if field == 'keys' else 4), field)
            check(number(r[0],0,8) and number(r[-2],0.025,8) and
                  r[0] + r[-2] <= 8 and number(r[-1],0.05,1.25), field)
            if field == 'answer':
                check(midi(r[1],43,84), field)


def note(track, offset, length, pitch, strength, s, kind):
    hz = 440 * 2 ** ((pitch - 69) / 12)
    release = s['release_ms'] / 1000
    for i in range(round((length + release) * RATE)):
        t = i / RATE
        amp = strength * min(t / .003, 1, (length + release - t) / release)
        p = tau * hz * t
        if kind == 'bass':
            # The kick has first claim on the front of each beat.
            phase = t % (60 / s['bpm'])
            y = (sin(p) + .14*sin(2*p)) * (1 - .88*exp(-phase/.06))
        else:
            y = sin(p) + .24*sin(2*p) + .12*sin(3*p)
            y *= exp(-1000*t / s['body_ms'])
            if kind == 'patch':
                bite = .58*sin(4*p) + .32*sin(6*p)
                y += s['edge'] * exp(-1000*t / s['edge_ms']) * bite
        track[offset+i] += amp*y


def reflections(dry, early, late):
    wet = [0.] * len(dry)
    state = 0.
    for i, x in enumerate(dry):
        state += .32 * (x - state)
        if i + early < len(wet):
            wet[i+early] += .23*state
    for i in range(late, len(wet)):
        wet[i] += .35*wet[i-late]
        wet[i] = .64*wet[i] + .36*wet[i-1]
    return wet


def render(s, out):
    validate(s)
    out.mkdir(parents=True,exist_ok=False)
    beat = 60 / s['bpm']
    n = round(9*beat*RATE)  # Keep one extra beat for releases and echoes.
    def frame(pos):
        return round(pos*beat*RATE)

    plain, patch, touch, kick, bass, reply = ([0.]*n for _ in range(6))
    for pos, gate, vel in s['keys']:
        chord = s['chords'][int(pos//2)]
        for pitch in chord:
            for track, v, kind in ((plain,.74,'plain'),(patch,.74,'patch'),(touch,vel,'patch')):
                note(track, frame(pos), gate*beat, pitch, .28*v/len(chord), s, kind)
    for pos, pitch, gate, vel in s['answer']:
        note(reply, frame(pos), gate*beat, pitch, .16*vel, s, 'plain')
    for i, root in enumerate(s['roots']):
        note(bass, frame(2*i), 2*beat - s['release_ms']/1000, root, .15, s, 'bass')
    for pos in range(8):
        for i in range(frame(.80)):
            t = i/RATE
            phase = tau*(51*t + 2.45*(1-exp(-t/.014)))
            env = min(1,t/.001,(.8*beat-t)/.020)
            kick[frame(pos)+i] = .38*env*exp(-t/.081)*sin(phase)
    room = [reflections(touch,round(t*RATE),frame(d)) for t,d in ((.0128,.247),(.0217,.29))]
    depth = [[a+b for a,b in zip(touch,w)] for w in room]
    bed = [[a+b+c for a,b,c in zip(side,kick,bass)] for side in depth]
    full = [[a+b for a,b in zip(side,reply)] for side in bed]
    tracks = {name:(x,x) for name,x in [('plain',plain),('patch',patch),('touch',touch),
                                        ('kick',kick),('bass',bass),('reply',reply)]}
    tracks.update(room=room,depth=depth,bed=bed,full=full)
    # Common linear gain preserves levels for null tests. Fold only a listening copy.
    peak = max(max(map(abs,side)) for pair in tracks.values() for side in pair)
    gain = .90*32767/max(peak,.90)
    for name, (left,right) in tracks.items():
        pcm = array('h')
        for i,(l,r) in enumerate(zip(left,right)):
            fade = min(1, (n-i-1)/(.025*RATE))
            pcm.extend((round(l*gain*fade),round(r*gain*fade)))
        if sys.byteorder != 'little':
            pcm.byteswap()
        with wave.open(str(out/(name+'.wav')), 'wb') as f:
            f.setparams((2,2,RATE,n,'NONE','not compressed'))
            f.writeframes(pcm.tobytes())
    print('仅供两小节练习，末尾另留一拍。依次比较 plain/patch、patch/touch、touch/depth、bed/full。')
    print('独听 room、kick、bass、reply。回实际素材重做对照，不得用练习代验收。')
