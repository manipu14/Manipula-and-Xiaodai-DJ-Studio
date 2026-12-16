"""Verify the actual audition file and copy without rendering or uploading audio."""
import json
import subprocess
from pathlib import Path

from gates import digest, require
from music import finite


def closed_release(folder):
    """Read a v1.4 delivery and verify the files used as listening references."""
    stamp = folder/'close.pass'
    require(stamp.is_file(),'尚未 close，请先完成整曲验收')
    manifest = json.loads(stamp.read_text())
    require(manifest.get('workflow')=='1.4','旧记录缺少实交定位，请对照音频手列')
    files = {Path(p).resolve():h for p,h in manifest['files'].items()}

    def checked(path):
        path = Path(path).resolve()
        require(path in files and digest(path)==files[path],'交付记录与文件不一致 '+path.name)
        return path

    def read(path):
        return json.loads(checked(path).read_text())

    scope = read(folder/'scope.json')
    card = read(read(folder/'design.json')['card'])
    qa = read(folder/'qa.json')
    checked(qa['cue'])
    out = qa['delivery']
    require(files[checked(out['release'])]==out['sha256'],'交付副本与试听记录不一致')
    require(files[checked(out['heard'])]==out['sha256'],'试听件与交付记录不一致')
    return scope,card,qa


def tracklist(folder):
    """Draft the chat cue sheet using only a closed release and its checked metadata."""
    scope,card,qa = closed_release(folder)
    sections = qa['music']['sections']
    names, rows = {}, []
    for i,clip in enumerate(card['clips']):
        key = clip['id']
        section = sections.get(key,{})
        name = section.get('title') or clip.get('title') or clip.get('hook')
        require(isinstance(name,str) and name.strip(),'请核对曲名 '+key)
        names[key] = name.strip()
        start = qa['seams'][str(i)]['at'] if i else 0
        if clip['role']=='lead':
            start = section['body'][0]
        else:
            name = '过渡曲 '+name
        if not i and start>0:
            rows.append((0,'引子 · '+name))
        rows.append((start,name))
    import returns
    for key, method in returns.selected(card).items():
        entry = qa['music']['returns'][key]
        if 'omitted' not in entry:
            label = '同底换唱' if method == 'recast' else '开场呼应'
            rows.append((entry['again'],entry['title']+' · '+label))
    anchors = [(a['at'],a.get('title') or names[a['id']],a['phrase'])
               for a in qa['anchors'].values()]
    import answers
    for key, label in answers.selected(card).items():
        reply = qa['music']['answers'][key]
        if 'omitted' not in reply:
            anchors.append((reply['at'], reply['title'], label))
    print(scope['version'],'· 随文歌单草稿，请对照实交音频核对曲名、弱起和两侧歌曲')
    for label,items in [('分段',rows),('本版回听',anchors)]:
        print(label)
        for t,*info in sorted(items,key=lambda item:item[0]):
            minutes,seconds = divmod(int(t),60)
            print(f'{minutes:02d}:{seconds:02d}',*info)


def decode(path, expected):
    """Count decoded PCM frames to EOF. Container duration can include encoder padding."""
    name = str(path.resolve())
    info = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','a:0','-show_entries',
        'stream=codec_name,sample_rate,channels:format=format_name','-of','json',name]))
    stream = info['streams'][0]
    formats = info['format']['format_name'].split(',')
    require(expected in formats and (expected!='mp3' or stream['codec_name']=='mp3'),
            '实际格式与约定不符 '+expected+' '+name)
    rate,channels = int(stream['sample_rate']),int(stream['channels'])
    cmd = ['ffmpeg','-nostdin','-v','error','-xerror','-i',name,
           '-map','0:a:0','-c:a','pcm_s16le','-f','s16le','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        size = sum(len(block) for block in iter(lambda:proc.stdout.read(1048576),b''))
        require(proc.wait()==0,'解码未完成 '+name)
    frames,remainder = divmod(size,2*channels)
    require(frames>0 and not remainder,'音频帧不完整 '+name)
    return rate,channels,frames


def check(master, heard, frames, fmt):
    require(type(frames) is int and frames>0,'须先从最终编排时间线取得含尾音的帧数')
    rate,channels,count = decode(master,'wav')
    require(count==frames,f'母带 {count} 帧与时间线 {frames} 帧不符，核对裁切与尾音')
    actual = decode(heard,fmt)
    require((rate,channels,count)==actual,
            f'核对采样率、声道、解码帧数和编码补白，母带 {(rate,channels,count)} 试听件 {actual}')
    return count/rate


def coverage(windows,seconds):
    """Support continuous or overlapping listens with millisecond cue rounding."""
    require(isinstance(windows,list) and windows,'缺实际试听起止秒')
    end = 0
    for start,stop in windows:
        require(finite(start) and finite(stop) and 0<=start<stop<=seconds+.001,
                '核试听起止秒，第二列填终点')
        require(start<=end+.001,f'试听记录在 {end:.3f} 秒后漏听')
        end = max(end,stop)
    require(end+.001>=seconds,f'试听记录只到 {end:.3f} 秒，须听到尾音 {seconds:.3f} 秒')


def audition_level(heard, meter):
    # Lossy encoding can change the peak even when the WAV is in range.
    level, peak = meter(heard)
    print(f'实际试听件 {level:.2f} LUFS，真峰值 {peak:+.2f} dBTP。')
    if peak > 0:
        print('复核播放过载风险。调低母带输出，重新编码，测量并复听新文件。')
    elif peak > -1:
        print('峰值余量较小。听强拍、齿音与多声部重合处，按需留出更多余量。')


def verify(args, meter):
    seconds = check(args.master,args.heard,args.frames,args.format)
    sha = digest(args.heard)
    if args.copy:
        require(digest(args.copy)==sha,'交付副本与试听件不同')
    audition_level(args.heard, meter)
    print(f'解码到尾 {seconds:.6f} 秒。请按实际复听填写 windows，单位为起止秒。')
    print(json.dumps(dict(heard=str(args.heard),release=str(args.copy or args.heard),
                          frames=args.frames,sha256=sha,windows=[]),ensure_ascii=False))
