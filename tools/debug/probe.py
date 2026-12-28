"""Measure the marker image. Run a scene followed by keys, @shot and optional breakpoints."""
import argparse
import struct
from pathlib import Path
from warp import Game, ROOT, BASE, ISO, rows, STEP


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
        if scene == 'raw':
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
            elif step.startswith('!'):
                trace(g, int(step[1:], 16))
            elif step == 'gallery_rows':
                # Substitute scene indices for -1 (locked) for the current page only.
                # The textures are all built by 3df08, even with no system save.
                g.stop_at(BASE + 0x3ead8)
                g.write(g.reg('s0') + 0xe0, struct.pack('<7I', *range(7)))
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
