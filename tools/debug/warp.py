"""Debug tool: cold boot PPSSPPHeadless and land on any scene (no save, no playthrough). PPSSPP has no Lua: this
drives psp.py and pokes the script VM over its WebSocket.

  python -X utf8 tools/debug/warp.py regen [NAME ...] [--iso ISO]   rows of scenes.tsv -> work/states + work/qa/warp
  python -X utf8 tools/debug/warp.py view ID [ID ...] [--iso ISO]   show strings in the game's own message box
  python -X utf8 tools/debug/warp.py list                           scene names

A string ID is FILE:OFFSET (FILE under DATA/SCRIPT, OFFSET code-relative hex), e.g. MAIN/MAIN:5cda5.
scenes.tsv columns: name, kind (title|adv|script|view), target, keys, frames, expect
  view    new game, show string ID `target` in the message box
  title  boot to the title menu, run `keys` (route steps, ';'-separated)
  adv     new game, set the script VM pc to MAIN label `target`
  script  new game, load DATA/SCRIPT/<FILE> into the VM, pc = label (target FILE or FILE#label)
`frames` run after the warp (and `keys`, "mash" = circle every 20 frames). Proof: the VM holds the expected file
and pc moved on from the warp point (title rows: the picture changed from the title menu). Column `expect`, when
set, is a script-name prefix that must have been in the VM at some point of the mash (the intermission swaps scripts).
"""
import base64
import functools
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
sys.path.append(SKILL + "/scripts")
import psp  # noqa: E402
import sd  # noqa: E402
import iso9660  # noqa: E402

BASE = 0x08804000          # where the module loads; EBOOT vaddr 0
STEP = BASE + 0x1e4a0      # script VM step(obj): obj+0x114 file buffer, +0x118 code base, +0x11c pc, +0x13c name
LOAD = BASE + 0x1d6bc      # load(obj, name): reads DATA/SCRIPT/<name>.SD; does not set the pc
ISO = ROOT / "rom" / "Shutsugeki Otometachi no Senjou 2.iso"
BOOT = ROOT / "tools" / "routes" / "boot.txt"
TSV = ROOT / "tools" / "debug" / "scenes.tsv"
MSG = 0x15                 # message opcode: u32 id, 2 x (00 ffffffff), 00, speaker, second name (empty), u32 n, lines


@functools.lru_cache(4)
def files(iso, changed):
    """{path: (sector, size)} of an image; `changed` is its mtime, so a rebuilt image is listed again"""
    with iso.open("rb") as f:
        return {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}


def script_file(name, iso=ISO):
    path = "/PSP_GAME/USRDIR/DATA/SCRIPT/" + name.replace("\\", "/").upper() + ".SD"
    at = files(iso, iso.stat().st_mtime_ns).get(path)
    if not at:
        raise SystemExit(f"no script {name}")
    with iso.open("rb") as f:
        f.seek(2048 * at[0])
        return f.read(at[1])


def message(speaker, lines, msg_id=0):
    """bytecode of one message; lines end with '\\n' as in the game's own"""
    enc = lambda s: s.encode("cp932") + b"\0"
    return (bytes([MSG]) + struct.pack("<I", msg_id) + b"\0\xff\xff\xff\xff\0\xff\xff\xff\xff\0" + enc(speaker) + b"\0"
            + struct.pack("<I", len(lines)) + b"".join(enc(x) for x in lines))


def read_string(string_id):
    name, _, off = string_id.partition(":")
    d = script_file(name)
    at = sd.parse(d)[2] + int(off, 16)
    return d[at:d.index(b"\0", at)].decode("cp932")


class Game:
    def __init__(self, iso, out, extra=()):
        self.iso = Path(iso)
        self.run = psp.Run(psp.find_emu(None), str(iso), str(out), extra=extra)
        print(f"PPSSPP pid {self.run.p.pid}", flush=True)
        self.ws = self.run.ws
        self.ws.s.settimeout(300)
        self.frame = 0
        self.obj = None
        self.seen = set()          # script names held by the VM during mashing
        self.last_stop = None
        self.repeat = 0
        self.hooks = {}            # address -> function called there; the run goes on after it
        self.swap = lambda drawn: drawn    # with trace_text: the text to draw instead
        self.run.wait_stop = self.wait_stop

    def trace_text(self, seen):
        """Call seen(register, text) for every string the game turns into a picture: 14d50 (menus) and 14080 (plates)."""
        def hook(reg):
            def read():
                raw = self.ws.mem(self.reg(reg), 512)
                end = next((i for i in range(0, 512, 2) if raw[i:i + 2] == b"\0\0"), 512)
                drawn = raw[:end].decode("utf-16-le", "replace")
                other = self.swap(drawn)
                if other != drawn:                 # unused stack below the current frame, as in load()
                    self.write(self.reg("sp") - 0x4000, other.encode("utf-16-le") + b"\0\0")
                    self.set_reg(reg, self.reg("sp") - 0x4000)
                seen(reg, other)
            return read
        for at, reg in ((0x14d50, "a0"), (0x14080, "a1")):
            self.hooks[BASE + at] = hook(reg)
            self.ws.call("cpu.breakpoint.add", address=BASE + at)

    def wait_stop(self, end):
        psp.Run.wait_stop(self.run, end)
        st = self.ws.call("cpu.status")
        if st["stepping"] and st["pc"] in self.hooks:
            self.hooks[st["pc"]]()
        here = (st["us"], st["pc"])
        self.repeat = self.repeat + 1 if here == self.last_stop else 0
        self.last_stop = here
        if self.repeat > 8:
            log = getattr(self.run.log, "path", self.run.log.name)  # .name in skill versions before CappedLog
            raise RuntimeError(f"CPU stalled at {st['pc']:#x}, see {log}")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.run.close()

    def go(self, frames, keys=()):
        buttons = set(keys)
        if buttons - psp.BUTTONS:
            raise ValueError(f"unknown PSP input: {buttons - psp.BUTTONS}")
        self.run.press(buttons)
        self.frame += frames
        self.run.run_to(self.frame)

    def keys(self, spec):
        for _, step in enumerate(filter(None, spec.split(";"))):
            n, _, k = step.strip().partition(" ")
            if k == "mash":
                for _ in range(int(n) // 20):
                    self.go(6, ["circle"])
                    self.go(14)
                    self.seen.add(self.name())
            else:
                self.go(int(n), [] if k in ("", "-") else k.split("+"))

    def boot(self):
        for n, k in psp.parse_route(BOOT.read_text()):
            self.go(n, k)

    def u32(self, addr):
        return struct.unpack("<I", self.ws.mem(addr, 4))[0]

    def write(self, addr, data):
        self.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

    def reg(self, name):
        return self.ws.call("cpu.getReg", name=name)["uintValue"]

    def set_reg(self, name, value):
        self.ws.call("cpu.setReg", name=name, value=value)

    def stop_at(self, addr, frames=900):
        """run until the CPU is at addr"""
        self.ws.call("cpu.breakpoint.add", address=addr)
        try:
            end = self.run.base + round((self.frame + frames) * psp.FRAME_US)
            while True:
                st = self.ws.call("cpu.status")
                if st["stepping"] and st["pc"] == addr:
                    break
                if st["us"] >= end - 100:
                    raise RuntimeError(f"breakpoint {addr:#x} not hit")
                self.ws.call("cpu.runUntilTime", us=end)
                self.run.wait_stop(end)
        finally:
            self.ws.call("cpu.breakpoint.remove", address=addr)
        self.frame = self.run.frame()

    def new_game(self):
        self.boot()
        self.keys("30 -;6 circle;100 -;6 circle")
        self.run.press(set())
        self.stop_at(STEP)
        self.obj = self.reg("a0")

    def name(self):
        return self.ws.mem(self.obj + 0x13c, 64).split(b"\0")[0].decode("cp932").replace("\\", "/").upper()

    def load(self, name):
        """make the VM load another script: divert one step() call into load(obj, name)"""
        self.stop_at(STEP)
        ptr = self.reg("sp") - 0x4000          # unused stack below the current frame
        self.write(ptr, name.replace("/", "\\").encode("cp932") + b"\0")
        self.set_reg("a1", ptr)
        ret = self.reg("ra")
        self.set_reg("pc", LOAD)               # ra is step()'s caller, which gets load()'s "1 = go on"
        self.stop_at(ret)                      # not STEP: the loader yields while reading and steps run meanwhile
        assert self.codebase(), "script did not load"

    def set_pc(self, addr):
        self.write(self.obj + 0x11c, struct.pack("<I", addr))

    def codebase(self):
        return self.u32(self.obj + 0x118)

    def warp(self, kind, target):
        """-> (script name, warp address or None)"""
        if kind == "title":
            self.boot()
            return None, None
        self.new_game()
        name, _, label = target.partition("#") if kind == "script" else ("MAIN/MAIN", "", target)
        if kind == "script":
            self.load(name)
        else:
            self.stop_at(STEP)
        labels = dict(sd.parse(script_file(name, self.iso))[0])
        at = self.codebase() + labels[label or "start"]
        self.set_pc(at)
        return name, at

    def view(self, speaker, lines, shot):
        """show one message in the game's box (call while the VM waits on a message); circle moves on to ours"""
        code = message(speaker, lines) + b"%"
        at = self.u32(self.obj + 0x114) + self.u32(self.obj + 0x124) - 0x1000   # tail of the loaded file: unused here
        self.write(at, code)
        self.set_pc(at)
        for _ in range(6):      # a click may only finish the current message's printing
            self.go(6, ["circle"])
            self.go(60)
            if self.u32(self.obj + 0x11c) > at:
                break
        else:
            raise RuntimeError("the injected message was not read")
        self.go(90 + 11 * sum(map(len, lines)))  # allow the last glyph to finish fading in
        self.run.shot(shot)


def rows():
    for line in TSV.read_text(encoding="utf-8").splitlines()[1:]:
        if line and not line.startswith("#"):
            f = line.split("\t")
            assert len(f) == 6, f"scenes.tsv needs 6 columns: {line!r}"
            yield ["" if x == "-" else x for x in f]        # "-" = empty


def run_scene(iso, name, kind, target, keys, frames, expect):
    out = ROOT / "work" / "qa" / "warp" / name
    with Game(iso, out) as g:
        if kind == "view":      # proof of the string viewer: the VM consumed the injected message
            g.new_game()
            g.go(600)
            g.view(target[-12:], [read_string(target).rstrip("\n") + "\n"], f"{name}.png")
            g.run.save_state(str(ROOT / "work" / "states" / f"{name}.ppst"))
            return
        script, at = g.warp(kind, target)
        before = Path(g.run.shot("before.png")).read_bytes() if kind == "title" else None
        g.keys(keys)
        g.go(max(int(frames), 1))
        shot = g.run.shot(f"{name}.png")
        if psp.blank(shot) and kind != "script":
            raise RuntimeError("flat screen")
        if kind == "title":
            if Path(shot).read_bytes() == before:
                raise RuntimeError("screen did not change from the title menu")
        else:
            if expect:
                if not any(s.startswith(expect) for s in g.seen):
                    raise RuntimeError(f"never held {expect}: {sorted(g.seen)}")
            elif g.name() != script.upper():
                raise RuntimeError(f"VM holds {g.name()}, not {script}")
            if g.u32(g.obj + 0x11c) == at:
                raise RuntimeError("pc never moved from the warp point")
        g.run.save_state(str(ROOT / "work" / "states" / f"{name}.ppst"))


def main(argv):
    iso = ISO
    if "--iso" in argv:
        i = argv.index("--iso")
        iso = Path(argv[i + 1]).resolve()
        argv = argv[:i] + argv[i + 2:]
    cmd, args = argv[0], argv[1:]
    if cmd == "list":
        print("\n".join(r[0] for r in rows()))
    elif cmd == "regen":
        todo = [r for r in rows() if not args or r[0] in args]
        if args and len(todo) != len(set(args)):
            raise SystemExit("unknown scene name")
        failed = []
        for r in todo:
            t = time.time()
            try:
                run_scene(iso, *r)
                print(f"ok   {r[0]}  {time.time() - t:.0f}s", flush=True)
            except Exception as e:  # report every failing scene, not just the first
                failed.append(r[0])
                print(f"FAIL {r[0]}: {e}", flush=True)
        print(f"{len(todo) - len(failed)}/{len(todo)} scenes reached")
        sys.exit(1 if failed or not todo else 0)
    elif cmd == "view":
        texts = [(i, read_string(i)) for i in args]
        out = ROOT / "work" / "qa" / "view"
        with Game(iso, out) as g:
            g.new_game()
            g.go(600)          # let the opening scene draw its background and box
            for n, (i, s) in enumerate(texts):
                g.view(i[-12:], [s if s.endswith("\n") else s + "\n"], f"v{n:03d}.png")
                print(f"v{n:03d} {i}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
