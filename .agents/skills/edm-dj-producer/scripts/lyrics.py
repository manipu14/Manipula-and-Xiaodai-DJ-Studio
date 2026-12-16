"""Add timed bilingual lyrics to a copy of a closed DJ Studio MP3."""
import hashlib
import json
import re
from pathlib import Path

from delivery import closed_release, decode
from gates import require


def cues(rows, duration):
    require(isinstance(rows, list) and rows, '缺逐句时间表')
    events, body = [], []
    previous = 0
    for i, row in enumerate(rows, 1):
        t, stop = row['ms'], row['end']
        require(type(t) is int and type(stop) is int and previous <= t < stop <= duration,
                f'第 {i} 句时间必须是毫秒，核对倒序、重叠和结尾')
        a, b = row['orig'], row['zh']
        for s in (a, b):
            require(isinstance(s, str) and s.strip() and s == s.strip()
                    and s.splitlines() == [s] and not re.search(r'[\x00-\x1f｜]', s),
                    f'第 {i} 句须有原文和译文，各一行')
        if events and t - previous >= 420:
            events.append((previous, ''))
        body.append(f'{a}  ｜  {b}')
        events.append((t, body[-1]))
        previous = stop
    if duration - previous >= 420:
        events.append((previous, ''))
    return events, body


def syncsafe(raw):
    require(len(raw) == 4 and max(raw) < 128, 'ID3 长度有误')
    return sum(n << i for i, n in zip((21, 14, 7, 0), raw))


def number(n):
    return n.to_bytes(4, 'big')


def u(s):
    return b'\xff\xfe' + s.encode('utf-16-le') + b'\0\0'


def frame(key, value):
    return key + number(len(value)) + b'\0\0' + value


def split(raw):
    """Keep the MPEG bitstream (including Xing/Info) intact."""
    if not raw.startswith(b'ID3'):
        end = 0
    else:
        require(raw[3:6] in (b'\3\0\0', b'\4\0\0'), '需要另核 ID3 版本或扩展标志')
        end = 10 + syncsafe(raw[6:10])
    require(len(raw) > end + 1 and raw[end] == 255 and raw[end+1] & 224 == 224, '缺 MP3 帧')
    return raw[10:end], raw[end:]


def original_tags(raw, version):
    """Convert plain FFmpeg text tags only. Never silently discard other metadata."""
    tags = []
    while raw and raw[0]:
        key = raw[:4]
        require(len(raw) >= 10 and re.fullmatch(b'[A-Z0-9]{4}', key)
                and raw[8:10] == b'\0\0', '原文件含特殊标签，请保留并单独处理')
        size = syncsafe(raw[4:8]) if version == 4 else int.from_bytes(raw[4:8], 'big')
        require(0 < size <= len(raw)-10, '元数据长度有误')
        require(key not in (b'USLT', b'SYLT'), '源文件已有歌词，请从原始验收件另作副本')
        value, raw = raw[10:10+size], raw[10+size:]
        if version == 4:
            if key == b'APIC' and value[0] in (0, 1):
                tags.append(frame(key, value))
                continue
            require(key in b'TIT2 TPE1 TPE2 TALB TRCK TCON TPOS TCOP TCOM TSSE TBPM'.split()
                    and value[0] < 4, f'需单独保留并转换 {key!r}')
            encoding = ('latin-1', 'utf-16', 'utf-16-be', 'utf-8')[value[0]]
            text = value[1:].decode(encoding).rstrip('\0')
            require('\0' not in text, '多值标签需要单独转换')
            value = b'\1' + u(text)
        tags.append(frame(key, value))
    require(not any(raw), '原文件 ID3 尾部无法辨认')
    return b''.join(tags)


def run(args):
    out = args.mp3
    lrc = out.with_suffix('.lrc')
    delivery = closed_release(args.folder)[2]['delivery']
    src = Path(delivery['release'])
    require(out.suffix.lower() == '.mp3' and out.resolve() != src.resolve(), '须另存 MP3 副本')
    if not args.check:
        require(not any(p.exists() or p.is_symlink() for p in (out, lrc)), '已有文件，请换新版本名')
    rate, channels, count = decode(src, 'mp3')
    rows = json.loads(args.lines.read_text(encoding='utf-8'))
    events, body = cues(rows, count * 1000 // rate)
    data = src.read_bytes()
    require(hashlib.sha256(data).hexdigest() == delivery['sha256'], '原件变更')
    head, stream = split(data)
    tags = original_tags(head, data[3])
    timed = b''.join(u(s) + number(t) for t, s in events)
    tags += frame(b'SYLT', b'\1mul\2\1' + u('') + timed)
    tags += frame(b'USLT', b'\1mul' + u('') + u('\r\n'.join(body))) + bytes(256)
    require(len(tags) < 1 << 28, '标签过大')
    header = b'ID3\3\0\0' + bytes((len(tags) >> i) & 127 for i in (21, 14, 7, 0))
    side = ''.join(f'[{t//60000:02}:{t//1000%60:02}.{t%1000:03}]{s}\n' for t, s in events).encode()
    if not args.check:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('xb') as mp, lrc.open('xb') as sub:
            mp.write(header + tags + stream)
            sub.write(side)
    written = out.read_bytes()
    new_tags, new_stream = split(written)
    require(new_stream == stream, '音频流不一致')
    require(written.startswith(header) and new_tags == tags, '标签或同步歌词不一致')
    require(lrc.read_bytes() == side, '同名 LRC 与时间表不一致')
    require(decode(out, 'mp3') == (rate, channels, count), '解码时长或声道不一致')
    print(f'音频流相同，{len(body)} 句双语，{len(events)-len(body)} 次清屏。SYLT、USLT、LRC 与表一致。')
    print('还需在目标播放器实测切句和拖动定位。', out)
