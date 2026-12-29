"""Phase 5 checks which do not depend on locally captured proof images."""
import json
from pathlib import Path
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import extract
import fields
import layout
import marker
import sd


def test_markers():
    linked = {}
    ids = set()
    for bank, r, en in marker.markers():
        assert r['id'] not in ids
        ids.add(r['id'])
        assert r['status'] != 'data'
        assert en and en.isascii() and '\0' not in en
        expected = 3 if r['id'] == 'SLG/CHAPTER1_00_SLG:68a63' else r['jp'].count('\n')
        assert en.count('\n') == expected
        assert not r['max'] or len(en) <= r['max']
        if bank == extract.EBOOT:
            assert layout.FMT.findall(r['jp']) == layout.FMT.findall(en)
            assert len(en) <= len(r['jp'].encode(r.get('codec','cp932')))
        if r['box'] in ('unit', 'weapon', 'production'):
            assert linked.setdefault((r['box'], r['jp']), en) == en
            assert ',' not in en
    assert 'SYSDIR/EBOOT.BIN:28bdfc' not in ids
    # Residual banks, preset names and 60 non-display executable strings.
    assert len(ids) == 91839 - 2141 - 3702 - 32 - 60


def test_marker_insertion():
    want = {'MAIN/MAIN', 'PARAM.SFO', 'DATA/SLG/WEAPON.DAT', 'CHARA/CHARADAT.BIN'}
    edits = {k: [] for k in want}
    for bank, r, en in marker.markers():
        if bank in edits:
            edits[bank].append((r, en))
    for path, raw in extract.sources():
        bank = path[len(extract.SD_PREFIX):-3] if path.endswith('.SD') else path
        if bank not in want:
            continue
        want.remove(bank)
        rows = edits[bank]
        new = marker.insert(bank, raw, rows)
        if bank == 'MAIN/MAIN':
            _, code, slots, _ = sd.inspect(new)
            actual = list(extract.script_rows(bank, code, slots, 'en'))
        else:
            slots = fields.data_fields(bank, new)
            actual = [r for r in extract.field_rows(bank, new, slots, 'en') if r['status'] != 'data']
            if bank == 'PARAM.SFO':
                assert struct.unpack_from('<I', new, rows[0][0]['length_at'])[0] == len(rows[0][1])+1
        assert [r['jp'] for r in actual] == [en for _, en in rows]
    assert not want


def test_signed_program_and_adv_grid():
    # Exercise the signing and verification path on the real dump, including
    # the parser token. Check the letter spacing's call and the end-of-line branch.
    original = next(raw for name, raw in extract.sources() if name == extract.EBOOT)
    rows = [(r, en) for bank, r, en in marker.markers() if bank == extract.EBOOT]
    signed = marker.insert(extract.EBOOT, original, rows)
    elf, segment = fields.executable(signed)
    assert elf.cstr(0x28bdfc) == '○'
    assert elf.ref_at[0x10e4f0] == 0x29d318
    assert elf.ref_at[0x1176a0] == 0x29e7c8
    assert elf.cstr(elf.u32(0x29e7cc)) == '戦闘機'
    assert elf.u32(0xeb8e0) == 0x0c000000 | 0x38d4 >> 2      # the stub that places a letter after the ones before it
    assert elf.u32(0x14658) == 0x10000092
    assert elf.ref_at[0x14650] == 0x13770
    assert elf.ref_at[0x1462c] == 0x294e20
    for r, en in rows:
        pos = int(r['id'].rsplit(':', 1)[1], 16)
        assert segment[pos:segment.index(0, pos)] == en.encode('ascii')


def test_message_reflow():
    bank = 'SLG/CHAPTER1_00_SLG'
    raw = next(data for name, data in extract.sources() if name == extract.SD_PREFIX + bank + '.SD')
    parsed = sd.inspect(raw)
    start = 0x68a63
    slots = [s for s in parsed[2] if s.kind == 'line' and s.pos >= start][:4]
    assert slots[0].pos == start and slots[0].command == slots[-1].command
    lines = [b'First\n', b'Next\n', b'Last\n']
    changed = sd.rewrite(raw, parsed, {}, messages={start: lines})
    _, code, strings, _ = sd.inspect(changed)
    assert struct.unpack_from('<I', code, start-4) == (3,)
    assert [code[s.pos:s.end] for s in strings if s.kind == 'line'
            and s.command == slots[0].command] == lines
    for invalid in ([], [b'missing LF'], [b'bad\0string\n'], lines * 2):
        with pytest.raises(ValueError):
            sd.rewrite(raw, parsed, {}, messages={start: invalid})
    with pytest.raises(ValueError, match='overlapping'):
        sd.rewrite(raw, parsed, {slots[1].pos: b'overlap'}, messages={start: lines})


def test_residual_banks_have_no_disc_reader_name():
    # Check both literal paths and basename stems used with a dynamic extension.
    stems = [Path(path).stem.lower() for path in layout.RESIDUAL]
    seen = set()
    for name, data in extract.sources():
        if name == extract.EBOOT:
            data = fields.executable(data)[0].d
        if name in layout.RESIDUAL:
            seen.add(name)
            continue
        lower = data.lower()
        for stem in stems:
            for codec in ('ascii', 'utf-16le'):
                assert stem.encode(codec) not in lower, (name, stem)
    assert seen == layout.RESIDUAL


def test_marker_keys_and_limits():
    keys = {}
    linked = 0
    for bank, row, en in marker.markers():
        assert en.isascii()
        assert bank not in layout.RESIDUAL
        if row['box'] in ('production', 'weapon', 'unit', 'part'):
            key = row['box'], row['jp']
            if row['box'] != 'part':
                assert keys.setdefault(key, en) == en
            else:
                keys[key] = en
        if bank == extract.EBOOT:
            kind = layout.link(int(row['id'].split(':')[1], 16))
            if kind:
                assert keys[kind, row['jp']] == en
                linked += 1
    assert linked == 38
    assert keys['production', 'SAGE'] == 'SAGE'
    assert marker.line('FF', 5) == '[0FF]'
    with pytest.raises(ValueError, match='unknown interface'):
        layout.interface(0x123456)
    row = dict(id='demo:0', box='dialogue', jp='one\n', status='new', speaker='X')
    for bad, reason in [('X'*39+'\n', 'characters'), ('a\nb\n', 'rows')]:
        with pytest.raises(ValueError, match=reason):
            layout.check({'demo': [(row, bad)]}, marker.BOXES)
    row = next(r for r in json.loads((extract.SCRIPT / (extract.EBOOT + '.json')).read_text(
        encoding='utf8')) if r['id'].endswith(':281f40'))
    with pytest.raises(ValueError, match='format'):
        layout.check({'demo': [(row, 'bad %s')]}, marker.BOXES)
