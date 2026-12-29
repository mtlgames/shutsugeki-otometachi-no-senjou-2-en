"""Measure the marker image. Run a scene followed by keys, @shot and optional breakpoints."""
import argparse
import struct
from pathlib import Path
from warp import Game, ROOT, BASE, ISO, rows, STEP


def overlay(g, kind):
    """Run the game's reward window or RF caption draw block on a paused map."""
    hook = BASE + 0x5a0
    g.stop_at(hook)

    def call(pc, *args, end=None):
        for r, v in zip(('a0', 'a1', 'a2', 'a3', 't0'), args):
            g.set_reg(r, v)
        g.set_reg('ra', hook)
        g.set_reg('pc', BASE + pc)
        g.stop_at(end or hook)
        return g.reg('v0')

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
        g.write(obj + 0x400, b'disc0:/PSP_GAME/USRDIR/RF/TEX.BIN\0')
        count = call(0xe09c, g.u32(BASE + 0x2fd290), obj + 0x400, obj + 0x240)
        if count <= 0:
            raise RuntimeError('missing RF texture')
        call(0xd7dc, g.u32(BASE + 0x2fd290), g.u32(obj + 0x240))
        # Use CHARADAT's first quote in the current image.
        import iso9660
        with g.iso.open('rb') as f:
            lba = next(lba for p, lba, _, _ in iso9660.listing(f) if p.endswith('/CHARADAT.BIN'))
            f.seek(2048*lba + 0x339)
            g.write(obj + 0x400, f.read(64))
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
    print(g.run.shot(kind + '.png'), flush=True)
    for i in range(7):
        g.go(1)
        g.run.shot(f'{kind}{i}.png')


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


def probe(iso, name, scene, steps):
    out = ROOT / "work" / "qa" / "marker" / name
    with Game(iso, out) as g:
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
        for step in steps.split(';'):
            step = {'l': 'ltrigger', 'r': 'rtrigger'}.get(step, step)
            if step.startswith('@'):
                print(g.run.shot(step[1:] + '.png'), g.frame, flush=True)
            elif step.startswith('save '):
                g.run.save_state(str(ROOT / 'work/states' / (step.split()[1] + '.ppst')))
            elif step.startswith('!'):
                trace(g, int(step[1:], 16))
            elif step in ('reward', 'caption'):
                overlay(g, step)
                return  # single-use window, no parent to dispose it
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
                entry = next(s.command for s in slots if s.kind == 'op4a'
                             and code[s.pos:s.end].upper() == step.split()[1].upper().encode())
                # Include the unit setup sequence following the last ADV message.
                last = max(s.command for s in slots if s.kind == 'line' and s.command < entry)
                g.stop_at(STEP)
                g.set_pc(g.codebase() + last)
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
    probe(ISO if args.original else args.iso, args.name, args.scene, args.steps)
