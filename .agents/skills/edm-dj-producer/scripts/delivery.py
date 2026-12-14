"""Verify the actual audition file and copy without rendering or uploading audio."""
import json
import subprocess

from gates import digest, require
from music import finite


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


def verify(args):
    seconds = check(args.master,args.heard,args.frames,args.format)
    sha = digest(args.heard)
    if args.copy:
        require(digest(args.copy)==sha,'交付副本与试听件不同')
    print(f'解码到尾 {seconds:.6f} 秒。请按实际复听填写 windows，单位为起止秒。')
    print(json.dumps(dict(heard=str(args.heard),release=str(args.copy or args.heard),
                          frames=args.frames,sha256=sha,windows=[]),ensure_ascii=False))
