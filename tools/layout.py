"""Classify extracted rows by consumer. Shared by marker export and translation tooling."""
import re


FMT = re.compile(r'%(?:%|[-+ #0]*(?:\*|\d+)?(?:\.(?:\*|\d+))?(?:hh|h|ll|l)?[diouxXeEfFgGcspn])')
ORDINAL = re.compile(f'(?:{FMT.pattern})(?:st|nd|rd|th)(?![a-z])')
RESIDUAL = {'DATA/SYS/MAPINFO.DAT', 'DATA/SYS/BGMLIST.DAT', 'DATA/EDIT/ANTHEM.LST'}

# Tested marker lengths. For variable-width text these describe the probe
# alphabet only. Translation lint must measure the actual text.
COLUMNS = dict(dialogue=38, narration=38, history=38, speaker=12, choice=30,
               chapter=22, place=18, pilot=18, short_name=8, battle_quote=26,
               objectives=38, scenario=38, army=14, unit=9, weapon=8, production=12,
               map_marker=10, part=18, compatible=30, part_help=36, skill=13,
               skill_help=52, terrain=6, gallery_title=20, map_title=20,
               system=36, gallery_track=30, controls=46, confirm=21,
               config_header=30, config_label=12, config_value=12, tutorial=15,
               title_menu=14, matrix_cell=1, matrix_label=9, hud_field=10,
               detail_hint=12, stat=8, ability=8, unit_type=9, army_setting=6,
               reaction=14, detail_format=6, menu_help=28)
ROWS = dict(dialogue=3, narration=3, history=3, scenario=3, objectives=3,  # 5 on the single maps, 3 in a story briefing
            part_help=3, confirm=2, reaction=2, detail_format=2, system=7)


def columns(group, ident):
    if group == 'controls':
        return {0x281a08: 25, 0x281a38: 14, 0x281a50: 14, 0x28a47c: 22}.get(
            int(ident.split(':')[1], 16), COLUMNS[group])
    if group == 'hud_field':
        p = int(ident.split(':')[1], 16)
        if 0x281f08 <= p <= 0x281f38:
            return 4
        if 0x281f40 <= p <= 0x282014:
            return 12 if p in (0x281f40, 0x281f58, 0x281fbc) else 6
    return COLUMNS[group]


def check(banks, boxes):
    limits = {}
    for line in boxes.read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):
            continue
        name, wrap, width, shot, note = line.split('\t')
        if name in limits or wrap != 'px' or int(width) <= 0:
            raise ValueError(line)
        limits[name] = int(width)
    seen = set()
    for rows in banks.values():
        for row, en in rows:
            ident = row['id']
            if row['box'] in ('system', 'interface') and not same_codes(row['jp'], en):
                raise ValueError(f'{ident}: format string changed')
            if row['box'] == 'disc_title':
                if len(en.encode('utf8')) > row['max']:
                    raise ValueError('oversize SFO title')
                continue
            for group in groups(row):
                seen.add(group)
                lines = en.splitlines()
                if len(lines) > min(ROWS.get(group, 1), len(row['jp'].splitlines())):
                    raise ValueError(f'{ident}: too many rows in {group}')
                for line in lines:
                    n = len(FMT.sub('0', line)) if row['box'] in ('interface', 'system') else len(line)
                    if n > columns(group, ident):
                        raise ValueError(f'{ident}: {n} characters in {group}: {line!r}')
                    if group in limits and n * ADVANCE[group] > limits[group]:
                        raise ValueError(f'{ident}: marker exceeds {group} pixel budget')
    if seen != set(COLUMNS) or seen != set(limits):
        raise ValueError(f'layout mismatch: {seen ^ set(COLUMNS)}, {seen ^ set(limits)}')
    print(f'checked marker lengths, rows and format codes in {len(seen)} layouts')


def same_codes(jp, en):
    """The same printf codes in the same order. A drawn percent sign may be ％ in the Japanese and %% in the English.

    A row the program formats (the Japanese has a code) may hold no other '%' and no "%uth". On other rows '%' is just
    a character, so "50% off" (which reads as "% o") is fine there."""
    a, b = FMT.findall(jp), FMT.findall(en)
    codes = [c for c in a if c != '%%']
    if not codes:
        return [c for c in a if ' ' not in c] == [c for c in b if ' ' not in c]
    if '%' in FMT.sub('', en) or ORDINAL.search(en):
        return False
    return codes == [c for c in b if c != '%%'] \
        and a.count('%%') <= b.count('%%') <= a.count('%%') + jp.count('％')


# Per-character pixel envelopes for the test pattern in each renderer.
ADVANCE = {**dict.fromkeys(COLUMNS, 10),
           **dict.fromkeys(('pilot', 'part', 'part_help', 'skill_help',
                            'ability', 'stat', 'chapter', 'map_marker'), 7),
           **dict.fromkeys(('place', 'compatible', 'hud_field', 'terrain', 'system'), 8),
           **dict.fromkeys(('speaker', 'skill', 'detail_hint', 'army_setting'), 9),
           **dict.fromkeys(('choice', 'short_name', 'config_label', 'title_menu'), 11),
           'army': 9, 'confirm': 13, 'matrix_cell': 14, 'battle_quote': 252 / 26,
           'reaction': 164 / 14, 'tutorial': 9, 'matrix_label': 8, 'unit_type': 8}


def link(addr):
    """A second copy of an equipment key in a comparison, not an independent label."""
    if 0x28bc14 <= addr <= 0x28bcb0 or 0x28e1d0 <= addr <= 0x28e3c4:
        return 'part'
    if addr == 0x28e3d4:
        return 'production'


def interface(p):
    if p in (0x28e28c, 0x28e318, 0x28e350):
        return None  # strcmp literals without matching part rows
    if link(p):
        return link(p)
    if p in (0x288514, 0x28d648, 0x28cae4, 0x27fdf8, 0x287e48, 0x287e58,
             0x28a28c, 0x28e760, 0x28e780) or 0x28d660 <= p <= 0x28d690:
        return None  # font, comparisons, desktop/debug output
    if 0x280ecc <= p <= 0x280f38:
        return 'title_menu'
    if 0x28187c <= p < 0x281a08 or 0x28816c <= p <= 0x28829c:
        return 'gallery_track'
    if p == 0x28178c:
        return 'gallery_title'
    if 0x281c04 <= p <= 0x281e60 and p != 0x281e2c or 0x283af8 <= p <= 0x283b6c:
        return None  # event condition and action diagnostics
    if p == 0x281e2c or 0x281f08 <= p <= 0x282014:  # 281e2c: also the status line's phase name (4c1b4)
        return 'hud_field'
    if 0x2825cc <= p <= 0x2826dc:
        return 'tutorial'
    if 0x282818 <= p <= 0x282868 or 0x28714c <= p <= 0x2871e8 or 0x289048 <= p <= 0x28909c:
        return 'hud_field'
    if p == 0x2829b8:
        return 'map_marker'
    if 0x284244 <= p <= 0x2843b4 or p in (0x28bba0, 0x28e488):
        return 'short_name'
    if 0x2846d4 <= p <= 0x284928:
        if 0x284704 <= p <= 0x28473c:
            return 'matrix_cell'
        return 'matrix_label'
    if 0x284ac4 <= p <= 0x284edc:
        if p <= 0x284b28:
            return 'config_header'
        return 'config_value' if p >= 0x284e44 else 'config_label'
    if 0x286468 <= p <= 0x2864d4 or 0x288794 <= p <= 0x28880c:
        return 'menu_help'
    if 0x2865b4 <= p <= 0x2865d8 or 0x286b2c <= p <= 0x286b50:
        return 'stat'
    if (0x287224 <= p <= 0x287248 or 0x288a24 <= p <= 0x288a4c
            or 0x288c30 <= p <= 0x288c40 or p in (0x2885b0, 0x2885b4, 0x289d68, 0x289d6c)):
        return 'matrix_cell'
    if 0x287a9c <= p <= 0x287b1c:
        return 'reaction'
    if 0x288104 <= p <= 0x288144 or 0x2882b8 <= p <= 0x28833c or p == 0x284610:
        return 'army_setting'
    if 0x289274 <= p <= 0x2892ac:
        return 'hud_field'
    if 0x2894ac <= p <= 0x289768:
        return 'ability'
    if 0x2899ac <= p < 0x289bfc:
        return 'unit_type'
    if 0x289bfc <= p <= 0x289d58 or 0x28a4ac <= p <= 0x28a4cc or p == 0x29d7a0:
        return 'stat'
    if p in (0x289d74, 0x289d80):
        return 'detail_format'
    if p in (0x281354, 0x2814b0, 0x2814b8, 0x2814cc, 0x2814d8, 0x281668,
             0x2817a0, 0x281a08, 0x281a38, 0x281a50, 0x281e94, 0x281edc,
             0x282774, 0x284418, 0x284678, 0x285354, 0x286c98, 0x2876ec, 0x2876fc,
             0x28809c, 0x2880e0, 0x288af0, 0x288ba0, 0x288bc4, 0x288c58, 0x289e00,
             0x28a47c) or 0x286708 <= p <= 0x286944 or 0x287cc0 <= p <= 0x287d8c:
        return 'controls'
    if 0x2897ec <= p <= 0x289824:
        return 'detail_hint'
    if (0x28035c <= p <= 0x280d98
            or 0x286668 <= p <= 0x2866a8 or 0x289f54 <= p <= 0x28a3b4
            or 0x28ce08 <= p <= 0x28d178 or 0x28ea9b <= p <= 0x28eb3e
            or p in (0x27fd74, 0x281264, 0x281e6c, 0x281e80, 0x2873a0, 0x288ae0,
                     0x288c4c, 0x28a7d4, 0x28a7e4, 0x28ae84, 0x28ae8c, 0x28bba8,
                     0x28be28, 0x28cb58, 0x28df04, 0x28df34, 0x28dfc8)):
        return 'confirm'
    raise ValueError(f'unknown interface string at {p:x}')


def groups(row):
    bank, offset = row['id'].rsplit(':', 1)
    box = row['box']
    if row['status'] == 'data' or bank in RESIDUAL or box in ('preset', 'disc_title'):
        return ()
    if box == 'interface':
        group = interface(int(offset, 16))
        return (group,) if group else ()
    if box == 'dialogue':
        return ('dialogue' if row['speaker'] else 'narration', 'history')
    return (box,)
