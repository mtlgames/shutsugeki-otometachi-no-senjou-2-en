"""Measure the marker image. Run a scene followed by keys, @shot and optional breakpoints."""
import argparse
import shutil
import struct
from pathlib import Path
from warp import Game, ROOT, BASE, ISO, rows, STEP

SLOTS = 100
# program texts of the firmware's save screen, not of its message dialog
SAVE_TEXTS = ('Shutsugeki!! Otometachi no Senjou 2', 'System Data', 'Save Data', 'New Data', 'Map Data',
              'Map data created on a PlayStation 3',
              'Shared system data.\nIf you delete it, unlocked CGs can no longer be viewed.')


def overlay(g, kind, quote=''):
    """Run the game's reward window or, with a quote, its RF caption draw block on a paused map."""
    hook = BASE + 0x5a0
    g.stop_at(hook)

    def call(pc, *args, end=None):
        for r, v in zip(('a0', 'a1', 'a2', 'a3', 't0'), args):
            g.set_reg(r, v)
        g.set_reg('ra', hook)
        g.set_reg('pc', BASE + pc)
        g.stop_at(end or hook)
        return g.reg('v0')

    obj = getattr(g, 'caption', 0)              # its texture is loaded once: a fifth copy does not fit in memory
    if not obj:
        obj = call(0xd588, 0x600)
        if not obj:
            raise RuntimeError('no memory')
        g.write(obj, bytes(0x600))
    if kind == 'reward':
        # Construct GWinReward and let its loader create all textures. Skip
        # notifying a results parent (the map has none) and force visibility.
        call(0xc26e4, obj, 0, 0, 0, 0)
        call(0xc28d4, obj, 0, 0, 100, 200, end=BASE + 0xc2974)
        g.set_reg('pc', BASE + 0xc29b0)
        g.stop_at(hook)
        g.go(100)
        hook = BASE + 0xe6858
        g.stop_at(hook)
        if not g.ws.mem(obj + 0x9c, 1)[0]:
            raise RuntimeError('reward texture not loaded')
        call(0xc2c3c, obj, end=BASE + 0xc2c70)
        g.set_reg('v0', 1)
        g.stop_at(hook)
    else:
        if not hasattr(g, 'caption'):
            g.write(obj + 0x400, b'disc0:/PSP_GAME/USRDIR/RF/TEX.BIN\0')
            count = call(0xe09c, g.u32(BASE + 0x2fd290), obj + 0x400, obj + 0x240)
            if count <= 0:
                raise RuntimeError('missing RF texture')
            call(0xd7dc, g.u32(BASE + 0x2fd290), g.u32(obj + 0x240))
            g.caption = obj
        g.write(obj + 0x400, quote.encode('cp932') + b'\0')
        call(0x1e4d00, obj + 0x480, 0x80, obj + 0x400)
        tex = call(0x14d50, obj + 0x480)
        g.write(obj + 0x294, struct.pack('<I', tex))
        g.write(obj + 0x21c, struct.pack('<I', obj + 0x300))
        g.go(30)
        hook = BASE + 0xe6858
        g.stop_at(hook)
        call(0x1ddd18, 9)
        call(0x1de9f8, 0, 0)
        sp = g.reg('sp')
        saved = {r: g.reg(r) for r in 's0 s1 s2 s3 s4 s5 s6 s7 fp'.split()}
        g.set_reg('sp', sp - 0x80)
        g.write(sp - 0x80 + 0x18, struct.pack('<I', obj))
        # Set up the left-side cut-in with final opacity, outside the slide.
        call(0xb7570, end=BASE + 0xb7598)
        g.set_reg('s5', 0)
        g.set_reg('s7', 0xff000000)
        call(0xb7634, end=BASE + 0xb7644)
        call(0xb7714, end=BASE + 0xb7854)
        if g.reg('a0') != tex or g.reg('a3') != 331:
            raise RuntimeError('unexpected RF caption draw')
        g.stop_at(BASE + 0xb785c)
        call(0x13df4)
        for r, v in saved.items():
            g.set_reg(r, v)
        g.set_reg('sp', sp)
        g.set_reg('pc', hook)
    g.stop_at(BASE + 0x598)


def trace(g, offset):
    """Identify the draw path and the active callers at a libfont import."""
    import elfx
    e = elfx.Elf()
    g.run.press(set())
    g.stop_at(BASE + offset)
    regs = {r: g.reg(r) for r in 'a0 a1 a2 a3 t0 t1 t2 t3 s0 s1 s2 s3 s4 s5 s6 s7 ra sp'.split()}
    print(g.frame, ' '.join(f'{r}={v:x}' for r,v in regs.items()), flush=True)
    sp = regs['sp']
    for (ret,) in struct.iter_unpack('<I', g.ws.mem(sp, min(2048, 0xa000000-sp))):
        pc = ret - BASE - 8
        if pc in e.ref_at and e.u32(pc) >> 26 == 3:
            print(f'{pc:x}->{e.ref_at[pc]:x}', end=' ')
    print(flush=True)
    for r,v in regs.items():
        if 0x8800000 <= v < 0xa000000 and r != 'ra':
            print(r, g.ws.mem(v, 48).hex(), flush=True)


def choice_commands(iso):
    from warp import sd, script_file
    commands = {}
    for bank in ('INTER/COSTUME', 'INTER/MAP_SEL', 'INTER/SUBEV'):
        _, code, slots, _ = sd.inspect(script_file(bank, iso))
        for s in slots:
            if s.kind == 'choice':
                commands.setdefault((bank, s.command), []).append(s)
        for key, options in commands.items():
            if key[0] == bank:
                commands[key] = (code[key[1]:options[-1].end + 1], {code[s.pos:s.end] for s in options})
    out, left = [], set().union(*(options for _, options in commands.values()))
    while left:
        command, options = max(commands.values(), key=lambda c: len(c[1] & left))
        out.append(command)
        left -= options
    return out


def chapter_places():
    """Every (chapter title, place) the scripts set together, in file order."""
    import text
    pairs, english = {}, text.english()
    for _, rows in text.load()[0]:
        title = None
        for r in sorted((r for r in rows if r['box'] in ('chapter', 'place')), key=text.position):
            if r['box'] == 'chapter':
                title = english[r['id']]
            elif title:
                pairs[title, english[r['id']]] = None
    return list(pairs)


def group_texts(group):
    """The English of the texts laid out as `group` (tools/layout.py), printf codes filled in. GROUP:FROM:TO: a part."""
    import layout
    import text
    group, first, last = (group + ':0:9999').split(':')[:3]
    wide = {'s': 'Commonwealth', 'd': '99', 'u': '99'}
    return list(dict.fromkeys(layout.FMT.sub(lambda m: wide.get(m[0][-1], '%'), r['en']).replace('\\n', '\n')
                              for _, rows in text.load()[0] for r in sorted(rows, key=text.position)
                              if r['en'] and group in layout.groups(r)))[int(first):int(last)]


def probe(iso, name, scene, steps, out=None, trace=False):
    """trace: the texts drawn before each @shot, one a line, go to SHOT.txt beside it"""
    out = out or ROOT / "work" / "qa" / "marker" / name
    drawn = {}
    with Game(iso, out) as g:
        if trace:
            g.trace_text(lambda reg, text: drawn.setdefault(text.replace("\n", "\\n").replace("\r", "")))
        if scene.endswith('.ppst'):
            g.ws.call('game.state.load', path=str(ROOT / 'work/states' / scene), wait=True)
            g.run.base = g.ws.call('cpu.status')['us']
        elif scene == 'raw':
            pass
        elif scene == 'new':
            g.new_game()
        elif scene == 'title':
            g.boot()
        else:
            _, kind, target, keys, frames, _ = next(r for r in rows() if r[0] == scene)
            g.warp(kind, target)
            g.keys(keys)
            g.go(int(frames))
        def shoot(shot):
            print(g.run.shot(shot + '.png'), g.frame, flush=True)
            if trace:
                (out / (shot + '.txt')).write_text("".join(t + "\n" for t in drawn), encoding="utf-8", newline="\n")
                drawn.clear()

        def shoot_white(shot, box):
            # an overlay is drawn for one frame and is on the screen a few frames later: shoot once `box` is white
            from PIL import Image
            for _ in range(8):
                g.go(1)
                with Image.open(g.run.shot(shot + '.png')) as im:
                    if min(low for low, _ in im.convert('RGB').crop(box).getextrema()) > 200:
                        return shoot(shot)
            raise RuntimeError(f'the window of {shot} never came up')

        for step in steps.split(';'):
            step = {'l': 'ltrigger', 'r': 'rtrigger'}.get(step, step)
            if step.startswith('@'):
                shoot(step[1:])
            elif step.startswith('crop '):
                pass                              # crop X,Y,W,H: what tour.py puts on the contact sheets
            elif step.startswith('walk '):
                # walk N EVERY SHOT KEY,KEY..: press the keys N times over, a shot after every EVERY rounds
                _, n, every, shot, keys = step.split()
                for i in range(1, int(n) + 1):
                    for key in keys.split(','):
                        g.go(4, [] if key == '-' else [{'l': 'ltrigger', 'r': 'rtrigger'}.get(key, key)])
                        g.go(12)
                    if i % int(every) == 0:
                        shoot(f'{shot}{i:03d}')
            elif step.startswith('swap '):
                # swap GROUP TEXT SHOT KEYS: while KEYS (`,` for `;`) make the game draw TEXT (`_` for a space), it draws
                # the texts of the layout group one after the other in its place, inside a longer line too.
                _, group, old, shot, keys = step.split(' ', 4)
                before, _, after = keys.partition('@')
                old = old.replace('_', ' ').replace('\\n', '\n')
                for i, s in enumerate(group_texts(group)):
                    g.swap = lambda drawn, new=s: (drawn if old not in (plain := drawn.replace('\r', ''))
                                                   else plain.replace(old, new))
                    for _ in range(3):              # a lost key press puts a screen that KEYS toggle out of step
                        g.keys(before.replace(',', ';'))
                        if any(s.replace('\n', '\\n') in t for t in drawn):
                            break
                    else:
                        raise RuntimeError(f'{old!r} was not drawn, so {s!r} was not either')
                    shoot(f'{shot}{i:03d}')
                    g.keys(after.replace(',', ';'))
                g.swap = lambda drawn: drawn
            elif step.startswith('replace '):
                # replace OLD NEW (`_` for a space): from here on the game draws NEW for OLD (a text drawn once, on loading)
                old, new = (s.replace('_', ' ') for s in step.split()[1:])
                g.swap = lambda drawn, old=old, new=new: drawn.replace(old, new)
            elif step.startswith('saves '):
                # saves FIRST: fill the save slots with copies of slot 0 that carry the chapter titles and places from
                # number FIRST on, in their PARAM.SFO as the game writes it (the firmware's dialog is where they show).
                import sfo
                folder = next((out / 'memstick').glob('PSP/SAVEDATA/*0000'))
                param = (folder / 'PARAM.SFO').read_bytes()
                story = next(s for s in group_texts('system') if s.startswith('Mode: Story'))
                assert sfo.read(param)['SAVEDATA_DETAIL'][-1].split('\n')[0] == story.split('\n')[0]
                details = [f'{story.split(chr(10))[0]}\nScene: {scene_name}\nPlace: {place}' for scene_name, place in chapter_places()]
                details += [s for s in group_texts('system') if s.startswith('Mode: ') or s in SAVE_TEXTS]
                for i, detail in enumerate(details[int(step.split()[1]):][:SLOTS]):
                    slot = folder.with_name(f'{folder.name[:-4]}{i:04d}')
                    if i:
                        shutil.copytree(folder, slot, dirs_exist_ok=True)
                    (slot / 'PARAM.SFO').write_bytes(sfo.set_str(param, 'SAVEDATA_DETAIL', detail))
                    drawn.update(dict.fromkeys((detail.replace('\n', '\\n'), *detail.split('\n'))))
            elif step.startswith('details '):
                # details PC REG OFFSET LAST SLOTS SHOT: open a unit's sheet with the numbers 1..LAST, SLOTS at a time,
                # written to REG+OFFSET when the code gets to PC (its equipment or its pilot's skill), then its overlay.
                _, pc, reg, offset, last, slots, shot = step.split()
                for first in range(1, int(last) + 1, int(slots)):
                    ids = range(first, min(first + int(slots), int(last) + 1))
                    g.run.press({'triangle'})
                    g.stop_at(BASE + int(pc, 16))
                    g.write(g.reg(reg) + int(offset, 16), struct.pack(f'<{len(ids)}H', *ids))
                    g.keys('60 -;6 circle;60 -;6 circle;60 -')
                    shoot(f'{shot}{first:03d}')
                    g.keys('6 cross;60 -;6 cross;60 -;6 cross;90 -')
            elif step.startswith('say '):
                # say GROUP LO HI SHOT KEYS: a window takes its text from the pointer table LO..HI. Point the whole table
                # at one program string of the layout group after the other, press KEYS (`,` for `;`) and shoot.
                _, group, lo, hi, shot, keys = step.split(' ', 5)
                at = g.u32(g.obj + 0x114) + g.u32(g.obj + 0x124) - 0x1000
                table = range(BASE + int(lo, 16), BASE + int(hi, 16), 4)
                kept = g.ws.mem(table.start, 4 * len(table))
                g.write(table.start, struct.pack('<I', at) * len(table))
                for i, s in enumerate(group_texts(group)):
                    g.write(at, s.encode('cp932') + b'\0')
                    before, _, after = keys.partition('@')
                    g.keys(before.replace(',', ';'))
                    shoot(f'{shot}{i:03d}')
                    g.keys(after.replace(',', ';'))
                g.write(table.start, kept)
            elif step.startswith('save '):
                g.run.save_state(str(ROOT / 'work/states' / (step.split()[1] + '.ppst')))
            elif step.startswith('!'):
                trace(g, int(step[1:], 16))
            elif step.startswith('notices '):
                # notices SHOT: in the system menu, after a save, leaving the save screen asks about system data in the
                # firmware's dialog. Put each text the program shows in that dialog there (sceUtilityMsgDialogInitStart).
                asked = 'There is no system data.\nSaved system data is loaded'.encode()
                texts = [t for t in group_texts('system') if not t.startswith('Mode: ') and t not in SAVE_TEXTS]
                for i, s in enumerate(texts):
                    g.keys('6 circle;300 -;' + ('6 circle;100 -;' if i else '') + '6 left;30 -;6 circle;600 -')
                    g.run.press({'cross'})
                    g.stop_at(BASE + 0x23d070)
                    at = g.ws.mem(g.reg('a0'), 0x300).index(asked)
                    g.write(g.reg('a0') + at, s.encode() + b'\0')
                    g.go(120)
                    drawn[s.replace('\n', '\\n')] = None
                    shoot(f'{step.split()[1]}{i:02d}')
                    g.keys('6 circle;200 -')
            elif step.startswith('briefing '):
                # briefing SHOT: on through the messages until a map's title is drawn, then the pages of its briefing
                import text
                titles = {r[k] for _, rs in text.load()[0] for r in rs if r['box'] == 'map_title' for k in ('jp', 'en')} - {''}
                for _ in range(60):
                    if titles & set(drawn):
                        break
                    g.keys('6 circle;60 -')
                else:
                    raise RuntimeError('no briefing')
                for page, key in enumerate(('circle', 'right', 'down')):
                    g.go(200)
                    shoot(f'{step.split()[1]}{page}')
                    g.go(6, [key])
                g.go(200)
                shoot(f'{step.split()[1]}3')
            elif step.startswith('reward '):
                # reward N SHOT: the reward window with the Nth line. Its window can't be closed: the last step of a row.
                table = BASE + 0x29b528
                g.write(table, struct.pack('<I', g.u32(table + 4 * int(step.split()[1]))) * 5)
                overlay(g, 'reward')
                shoot_white(step.split()[2], (240, 44, 260, 48))
                return
            elif step.startswith('quotes '):
                # quotes GROUP SHOT: every line of the battle cut-ins in turn
                for i, s in enumerate(group_texts(step.split()[1])):
                    overlay(g, 'caption', s)
                    drawn[s] = None                # drawn by a direct call, which the text log does not see
                    shoot_white(f'{step.split()[2]}{i:03d}', (320, 228, 420, 232))
                    g.go(4)
            elif step.startswith('footer '):
                # Replace the status line that 4be60 hands to its window (a1) with `_`-spaced text.
                g.run.press({'triangle'})
                g.stop_at(BASE + 0x4c33c, 1200)
                g.write(g.reg('sp'), step.split()[1].replace('_', ' ').encode('cp932') + b'\0')
            elif step.split()[0] == 'gallery_rows':
                # Substitute scene indices for -1 (locked) for the current page only: 0..6, or the seven given.
                # The textures are all built by 3df08, even with no system save.
                g.stop_at(BASE + 0x3ead8)
                ids = step.split()[1].split(',') if ' ' in step else range(7)
                g.write(g.reg('s0') + 0xe0, struct.pack('<7I', *map(int, ids)))
            elif step == 'win':
                # as the game's own DEBUG VICTORY (465e4): the battle is won when the phase ends
                g.write(g.u32(BASE + 0x295b48) + 0x88038 + 9, b'\1')
            elif step == 'last_turn':
                g.write(g.u32(BASE + 0x295b48) + 0x88038, struct.pack('<H', 99))
            elif step == 'inventory':
                # 2576c and 257f8 enumerate counts for the parts list, IDs 0..254.
                g.run.press({'circle'})
                g.stop_at(BASE + 0x1128e4, 1200)
                g.write(g.reg('a0') + 0x2c05a, struct.pack('<254H', *([2] * 254)))
            elif step == 'part_detail':
                # Populate slot zero of the unit inspected by the stat sheet.
                g.run.press({'triangle'})
                g.stop_at(BASE + 0xf1fa8)
                g.write(g.reg('a2') + 0x56, struct.pack('<H', 1))
            elif step == 'ascii':
                # Byte 5c means yen to the PSP Japanese font.
                s = ''.join(chr(x) if x != 92 else '＼' for x in range(32, 127)) + '  End!'
                for i in range(0, len(s), 60):
                    g.view("Christopher", [s[j:j+20]+'\n' for j in range(i, min(i+60,len(s)),20)],
                           f'ascii{i}.png')
            elif step.startswith('box '):
                _, tag, who, n, h = step.split()
                line = ('1234567890' * 10)[:int(n)-1]+'Z\n'
                g.view('' if who == '-' else who, [line]*int(h), tag+'.png')
            elif step.startswith('map '):
                from warp import sd, script_file
                _, code, slots, _ = sd.inspect(script_file('MAIN/MAIN', iso))
                name = step.split()[1].upper().encode()
                entries = {code[s.pos:s.end].upper(): s for s in slots if s.kind == 'op4a'}
                entry = entries.get(name, entries[b'MAP100.OTM'])
                # The side battles (INTER) have no entry in MAIN: put their name over that of the first one.
                g.write(g.codebase() + entry.pos, name)
                entry = entry.command
                # Include the unit setup sequence following the last ADV message.
                last = max(s.command for s in slots if s.kind == 'line' and s.command < entry)
                g.stop_at(STEP)
                g.set_pc(g.codebase() + last)
            elif step.startswith('choices '):
                # choices N SHOT: the Nth of the fewest choice commands that hold every option there is, as in `choice`
                command = choice_commands(iso)[int(step.split()[1])]
                at = g.u32(g.obj + 0x114) + g.u32(g.obj + 0x124) - 0x1000
                g.write(at, command + b'%' + bytes(5))
                g.set_pc(at)
                g.keys('6 circle;120 -')
                shoot(step.split()[2])
            elif step.startswith('choice '):
                # Use the loaded MAIN scene's normal message wait, like Game.view.
                # Borrow just the command. Do not follow the other bank's label IDs.
                from warp import sd, script_file
                _, code, slots, _ = sd.inspect(script_file(step.split()[1], iso))
                cmd = next(s.command for s in slots if s.kind == 'choice')
                end = max(s.end for s in slots if s.command == cmd) + 1
                at = g.u32(g.obj + 0x114) + g.u32(g.obj + 0x124) - 0x1000
                g.write(at, code[cmd:end] + b'%' + bytes(5))
                g.set_pc(at)
            elif ' ' in step:
                g.keys(step)
            elif step:
                g.keys(f"6 {step};55 -")


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('name')
    ap.add_argument('scene')
    ap.add_argument('steps')
    ap.add_argument('--iso', type=Path, default=ROOT/'build'/'marker.iso')
    ap.add_argument('--original', action='store_true')
    args = ap.parse_args()
    probe(ISO if args.original else args.iso, args.name, args.scene, args.steps, trace=True)
