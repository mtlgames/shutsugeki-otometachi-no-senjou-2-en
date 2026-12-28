"""Phase 5. Build an instrumented ISO without writing translations into script/."""
import argparse
import json
import re
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import build
import extract
import fields
import iso9660
import sd
import advfont

ROOT = build.ROOT
IMAGE = ROOT / 'build/marker.iso'
TEXT = ROOT / 'work/marker.tsv'
BOXES = ROOT / 'docs/boxes.tsv'
# Probe sizes in ASCII bytes. The measured limits live in docs/boxes.tsv.
PROBE = dict(dialogue=38, speaker=12, choice=24, chapter=24, place=18,
             pilot=19, short_name=12, battle_quote=40, objectives=30, scenario=38,
             army=14, unit=9, weapon=8, production=12, map_marker=10, preset=6,
             part=18, compatible=30, part_help=36, skill=18, skill_help=44,
             terrain=6, track=22, gallery_title=20, map_title=20, condition=22,
             briefing=32, disc_title=22)
FMT = re.compile(r'%(?:[-+0 ]*\d*(?:\.\d+)?[sdifuXx]|%)')


def base36(i):
    digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    return (base36(i // 36) if i >= 36 else '') + digits[i % 36]


def line(tag, length, suffix=''):
    # Two hex digits inside brackets are raw byte escapes in tbl.py.
    if re.fullmatch('[0-9A-F]{2}', tag):
        tag = '0' + tag
    n = length - len(suffix)
    if n < 1:
        raise ValueError((tag, length, suffix))
    if n < len(tag) + 2:
        return tag[-n:] + suffix
    prefix = '[' + tag + ']'
    rest = ' The quick brown fox jumps over the lazy dog.' * 5
    return prefix + (rest[:n-len(prefix)-1] + 'Z' if n > len(prefix) else '') + suffix


def markers():
    ids = {}
    for path in sorted(extract.SCRIPT.rglob('*.json')):
        bank = path.relative_to(extract.SCRIPT).as_posix()[:-5]
        for r in json.loads(path.read_text(encoding='utf8')):
            if r['status'] == 'data':
                continue
            box, jp = r['box'], r['jp']
            # The same CSV equipment names must match across WARM, WEAPON, RF and deployments.
            key = (box, jp) if box in ('unit', 'weapon', 'production') else r['id']
            tag = base36(ids.setdefault(key, len(ids) + 1))
            n = PROBE.get(box)
            if r['max']:
                n = min(n, r['max'])
            lines = []
            for s in jp.splitlines(keepends=True):
                t = s.rstrip('\n\r')
                suffix = ''
                width = n
                if n is None:
                    width = len(t.encode(r.get('codec', 'cp932')))
                    suffix = ''.join(FMT.findall(t))
                if not t or width == len(suffix):
                    lines.append(s)
                else:
                    lines.append(line(tag, width, suffix) + s[len(t):])
            en = ''.join(lines)
            # Literal comparisons in battle setup select the save-army import path.
            if box in ('production', 'army') and jp == 'SAGE':
                en = jp
            if r['max'] and len(en) > r['max']:
                raise ValueError((r['id'], len(en), r['max']))
            yield bank, r, en


def program(raw, edits):
    import pyeboot
    elf, _ = fields.executable(raw)
    data = bytearray(elf.d)
    advfont.patch(elf, data)
    for pos, edit in edits.items():
        p = elf.off(pos)
        if len(edit) > data.index(0, p) - p:
            raise ValueError(f'overrun at {pos:x}')
        data[p:p+len(edit)+1] = edit + b'\0'
    with TemporaryDirectory() as tmp:
        src, signed, check = [Path(tmp) / filename for filename in ('input.elf','output.bin','check.elf')]
        src.write_bytes(data)
        pyeboot.sign(str(src), str(signed), '1')
        out = signed.read_bytes()
        if not out.startswith(b'~PSP') or not pyeboot.decrypt(str(signed), str(check)):
            raise ValueError('signing failed')
        if check.read_bytes() != data:
            raise ValueError('signed program failed round trip')
        return out


def insert(bank, raw, rows):
    script = rows[0][0]['box'] in ('dialogue', 'speaker', 'choice', 'chapter', 'place')
    edits = {}
    for row, en in rows:
        start = int(row['id'].rsplit(':', 1)[1], 16)
        if row['box'] == 'dialogue':
            edits.update(zip(row['slots'], (s.encode() for s in en.splitlines(True)), strict=True))
        else:
            edits[start] = en.encode('ascii')
    if bank == extract.EBOOT:
        return program(raw, edits)
    if script:
        result = sd.rewrite(raw, sd.inspect(raw), edits)
        sd.inspect(result)
        return result
    data = bytearray(raw)
    for field in reversed(list(fields.data_fields(bank, raw))):
        edit = edits.pop(field.pos, None)
        if edit is None:
            continue
        if field.limit is None:
            data[field.pos:field.end] = edit
        else:
            if len(edit) > field.limit:
                raise ValueError(f'{bank}:{field.pos:x} too long')
            data[field.pos:field.pos+len(edit)+1] = edit + b'\0'
            if bank == 'PARAM.SFO':
                struct.pack_into('<I', data, field.refs[0], len(edit)+1)
    if edits:
        raise ValueError(f'{bank}: unmatched edits')
    return bytes(data)


def export():
    files = {}
    TEXT.parent.mkdir(exist_ok=True)
    with TEXT.open('w', encoding='utf8', newline='\n') as f:
        print('#id\tgroup\tjp\ten', file=f)
        for bank, row, en in markers():
            files.setdefault(bank, []).append((row,en))
            def flat(s):
                return s.replace('\r','').replace('\n',r'\n').replace('\t',' ')
            box = row['box']
            groups = [box]
            if box == 'dialogue':
                groups = ['dialogue' if row['speaker'] else 'narration', 'history']
            elif bank == 'DATA/SYS/MAPINFO.DAT' and box == 'map_title':
                groups = ['briefing_title']
            elif box == 'interface':
                addr = int(row['id'].rsplit(':', 1)[1], 16)
                if 0x28187c <= addr < 0x281a08:
                    groups = ['gallery_track']
                elif 0x280514 <= addr < 0x280680:
                    groups = ['confirm']
                elif addr in (0x287cc0, 0x287d3c, 0x28809c, 0x2880e0):
                    groups = ['controls']
            for i, group in enumerate(groups):
                identifier = row['id'] + (f'#{i+1}' if i else '')
                print(identifier, group, flat(row['jp']), flat(en), sep='\t', file=f)
    return files


def make(files, image=IMAGE):
    updates = {}
    for path, raw in extract.sources():
        bank = path[len(extract.SD_PREFIX):-3] if path.endswith('.SD') else path
        if bank in files:
            name = path if path in (extract.EBOOT, 'PARAM.SFO') else 'USRDIR/' + path
            updates['PSP_GAME/' + name] = insert(bank, raw, files.pop(bank))
    if files:
        raise ValueError(list(files))
    image.parent.mkdir(exist_ok=True)
    iso9660.patch(build.ISO, image, updates)
    print(f'{len(updates)} banks -> {image}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['build','check','export'])
    parser.add_argument('--omit', help='bank regex to omit for a bisection')
    parser.add_argument('--output', type=Path, default=IMAGE)
    args = parser.parse_args()
    banks = export()
    if args.action == 'build':
        make({k:v for k,v in banks.items() if not args.omit or not re.search(args.omit, k)}, args.output)
    elif args.action == 'check':
        sys.exit(subprocess.call([sys.executable, '-X', 'utf8', 'tools/skill.py', 'boxes.py',
                                  TEXT, BOXES], cwd=ROOT))
