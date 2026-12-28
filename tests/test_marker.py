"""Check the stress build's editing rules independently of a PPSSPP slot."""
from pathlib import Path
import sys
import struct

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import marker  # noqa: E402
import extract  # noqa: E402
import fields  # noqa: E402
import sd  # noqa: E402


def test_markers():
    linked = {}
    ids = set()
    for bank, r, en in marker.markers():
        assert r['id'] not in ids
        ids.add(r['id'])
        assert r['status'] != 'data'
        assert en and en.isascii() and '\0' not in en
        assert en.count('\n') == r['jp'].count('\n')
        assert not r['max'] or len(en) <= r['max']
        if bank == extract.EBOOT:
            assert marker.FMT.findall(r['jp']) == marker.FMT.findall(en)
            assert len(en) <= len(r['jp'].encode(r.get('codec','cp932')))
        if r['box'] in ('unit', 'weapon', 'production'):
            assert linked.setdefault((r['box'], r['jp']), en) == en
            assert ',' not in en
    assert 'SYSDIR/EBOOT.BIN:28bdfc' not in ids
    assert len(ids) == 91839 - 2141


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
    # the parser token. Check both x advances and the end-of-line branch.
    original = next(raw for name, raw in extract.sources() if name == extract.EBOOT)
    rows = [(r, en) for bank, r, en in marker.markers() if bank == extract.EBOOT]
    signed = marker.insert(extract.EBOOT, original, rows)
    elf, segment = fields.executable(signed)
    assert elf.cstr(0x28bdfc) == '○'
    assert elf.u32(0xebc78) == 0x3408000a
    assert elf.u32(0xeb8cc) == 0x3409000a
    assert elf.u32(0x14658) == 0x10000092
    assert elf.ref_at[0x14650] == 0x13770
    assert elf.ref_at[0x1462c] == 0x294e20
    for r, en in rows:
        pos = int(r['id'].rsplit(':', 1)[1], 16)
        assert segment[pos:segment.index(0, pos)] == en.encode('ascii')
