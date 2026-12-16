"""Validate audible phrase boundaries marked by the editor on aligned source audio."""
from pathlib import Path

from gates import fields, require
from music import finite


def pair(row, name, label, nullable=False):
    xs = row.get(name)
    require(isinstance(xs, list) and len(xs) == 2 and
            all((nullable and x is None) or (finite(x) and x >= 0) for x in xs),
            f'{label} 核对 {name} 两个非负秒数')
    return xs


def check(data, shape, file=Path, sequence=None):
    """Check source -> take -> fully exposed interval. Never infer words from silence."""
    rows = data.get('voices') if isinstance(data, dict) else None
    require(isinstance(rows, dict) and rows, '缺人声剪口 voices，见 references/music.md')
    sections = data.get('sections', {})
    require(isinstance(sections, dict) and all(isinstance(s, dict) for s in sections.values()),
            '核对主段 sections 格式')
    if sequence is not None:
        require(set(rows) == set(sequence), 'voices 须覆盖主段和过门 '+str(sequence))
    elif 'sections' in data:
        require(set(sections) <= set(rows), 'voices 缺主段')
    lengths, sources = {}, {}
    for section, edits in rows.items():
        if isinstance(edits, dict) and set(edits) in ({'uncut'}, {'instrumental'}):
            fields(edits, next(iter(edits)))
            lead = sections.get(section, {})
            require('instrumental' not in edits or not lead.get('soloLines'),
                    '有独唱不能标纯器乐 '+section)
            continue
        require(isinstance(edits, list) and edits, '缺人声进出记录 '+section)
        for edit in edits:
            require(isinstance(edit, dict), '核人声剪口格式 '+section)
            fields(edit, 'id kind ref heard')
            key = edit['id']
            require(key not in lengths, '人声剪口 id 重复 '+key)
            if edit['ref'] not in sources:
                spec = shape(file(edit['ref']))
                num, den = map(int, spec['time_base'].split('/'))
                sources[edit['ref']] = spec['duration_ts'] * num / den
            duration = sources[edit['ref']]
            a, b = pair(edit, 'take', key)
            first, last = pair(edit, 'protect', key)
            up, down = pair(edit, 'fade', key)
            prev, following = pair(edit, 'neighbors', key, nullable=True)
            require(a < b <= duration + 1e-9 and first < last, key+' 核素材长度和整句范围')
            require(a+up <= first+1e-9, key+' 入点或渐入吞了气口、弱起或首字')
            require(b-down+1e-9 >= last, key+' 出点或渐出截了句尾、收音或拖音')
            require(prev is None or prev <= a, key+' 带入了上句残音')
            require(following is None or b <= following <= duration+1e-9,
                    key+' 已带出下句开头，请提前收口或把下句留全')
            lengths[key] = last-first
    return lengths


def final(notes, lengths, seconds):
    """The protected voice may legitimately continue over the backing change."""
    rows = notes.get('voices', {})
    require(isinstance(rows, dict) and set(rows) == set(lengths), '按剪口 id 逐处复听实交人声')
    for key, length in lengths.items():
        row = rows[key]
        require(isinstance(row, dict), '缺实交人声记录 '+key)
        fields(row, 'heard')
        start, end = pair(row, 'span', key)
        require(start < end <= seconds+1e-9 and end-start+1e-9 >= length,
                key+' 实交区间越界或短于整句，检查混音遮字、淡出和文件结尾')
