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
import layout

ROOT = build.ROOT
IMAGE = ROOT / 'build/marker.iso'
TEXT = ROOT / 'work/marker.tsv'
BOXES = ROOT / 'docs/boxes.tsv'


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
    keys = {}
    linked = {}
    for row in json.loads((extract.SCRIPT / (extract.EBOOT + '.json')).read_text(encoding='utf8')):
        kind = layout.link(int(row['id'].split(':')[1], 16))
        if kind:
            linked[kind, row['jp']] = len(row['jp'].encode('cp932'))
    for path in sorted(extract.SCRIPT.rglob('*.json')):
        bank = path.relative_to(extract.SCRIPT).as_posix()[:-5]
        for r in json.loads(path.read_text(encoding='utf8')):
            if r['status'] == 'data':
                continue
            box, jp = r['box'], r['jp']
            # The same CSV equipment names must match across WARM, WEAPON, RF and deployments.
            key = (box, jp) if box in ('unit', 'weapon', 'production') else r['id']
            tag = base36(ids.setdefault(key, len(ids) + 1))
            groups = layout.groups(r)
            if not groups and box != 'disc_title':
                continue
            n = None if bank == extract.EBOOT else 22 if box == 'disc_title' else layout.COLUMNS[box]
            if (box, jp) in linked:
                n = min(n, linked[box, jp])
            if r['max']:
                n = min(n, r['max'])
            lines = []
            for s in jp.splitlines(keepends=True):
                t = s.rstrip('\n\r')
                suffix = ''
                width = n
                if n is None:
                    width = len(t.encode(r.get('codec', 'cp932')))
                    suffix = ''.join(layout.FMT.findall(t))
                    limit = layout.columns(groups[0], r['id'])
                    width = min(width, max(len(suffix)+1, limit))
                    if not t or suffix == t:
                        lines.append(s)
                        continue
                if not t or width == len(suffix):
                    lines.append(s)
                else:
                    lines.append(line(tag, width, suffix) + s[len(t):])
            en = ''.join(lines[:3] if box == 'dialogue' else lines)
            if (box, jp) in linked:
                en = keys.setdefault((box, jp), en)
            if box == 'interface' and (kind := layout.link(int(r['id'].split(':')[1],16))):
                en = keys[kind, jp]
            # Literal comparisons in battle setup select the save-army import path.
            if box in ('production', 'army') and jp == 'SAGE':
                en = jp
            if r['max'] and len(en) > r['max']:
                raise ValueError((r['id'], len(en), r['max']))
            yield bank, r, en


def edited_elf(raw, edits):
    elf, _ = fields.executable(raw)
    data = bytearray(elf.d)
    advfont.patch(elf, data)
    # The database accessor shares the parser's type names. Redirect its LO16
    # to the detail view's display-only array. The first 57 types match.
    if elf.ref_at[0x10e4f0] != 0x29e7c8 or any(
            elf.u32(0x29e7c8+i) == 0 or elf.cstr(elf.u32(0x29e7c8+i)) != elf.cstr(elf.u32(0x29d318+i))
            for i in range(0, 57*4, 4)):
        raise ValueError('unit type arrays differ')
    struct.pack_into('<H', data, elf.off(0x10e4f0), 0xd318)
    for pos, edit in edits.items():
        p = elf.off(pos)
        if len(edit) > data.index(0, p) - p:
            raise ValueError(f'overrun at {pos:x}')
        data[p:p+len(edit)+1] = edit + b'\0'
    return data


def program(raw, edits):
    import pyeboot
    data = edited_elf(raw, edits)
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
    messages = {}
    for row, en in rows:
        start = int(row['id'].rsplit(':', 1)[1], 16)
        if row['box'] == 'dialogue':
            messages[start] = [s.encode('cp932') for s in en.splitlines(True)]
        else:
            edits[start] = en.encode(row.get('codec', 'cp932'))
    if bank == extract.EBOOT:
        return program(raw, edits)
    if script:
        result = sd.rewrite(raw, sd.inspect(raw), edits, messages=messages)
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
            groups = layout.groups(row)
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


def verify(files, image):
    """Reject stale, partial and unsigned builds, including a bisection with missing banks."""
    pending = set(files)
    with image.open('rb') as f:
        entries = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
        for path, raw in extract.sources():
            bank = path[len(extract.SD_PREFIX):-3] if path.endswith('.SD') else path
            if bank not in pending:
                continue
            pending.remove(bank)
            name = path if path in (extract.EBOOT, 'PARAM.SFO') else 'USRDIR/' + path
            lba, size = entries['/PSP_GAME/' + name]
            f.seek(lba*2048)
            got = f.read(size)
            if bank == extract.EBOOT:
                if not got.startswith(b'~PSP'):
                    raise ValueError('unsigned marker program')
                got = fields.executable(got)[0].d
                edits = {int(r['id'].split(':')[1], 16): en.encode(r.get('codec', 'cp932'))
                         for r, en in files[bank]}
                expected = edited_elf(raw, edits)
            else:
                expected = insert(bank, raw, files[bank])
            if got != expected:
                raise ValueError(f'stale marker image: {bank}')
    if pending:
        raise ValueError(f'missing sources: {sorted(pending)}')
    for name in ('finaladv/ascii0', 'finaladv/ascii60', 'smoke/final'):
        path = ROOT / 'work/qa/marker' / (name + '.png')
        if not path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError(f'invalid proof: {path}')
    print(f'{len(files)} marker banks verified, including signed ELF and SFO metadata')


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
        layout.check(banks, BOXES)
        verify(banks, args.output)
        sys.exit(subprocess.call([sys.executable, '-X', 'utf8', 'tools/skill.py', 'boxes.py',
                                  TEXT, BOXES], cwd=ROOT))
