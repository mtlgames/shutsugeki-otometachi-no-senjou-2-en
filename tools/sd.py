"""Container of a "MoesenDX Script 1.00" .SD file (docs/re/script.md). Layout read from the loader at EBOOT 0x1d6bc.

0x000 header: magic, u32 at 0x100 (purpose unknown)
0x184 u32 n, n * (char name[64], u32 offset)   labels; offsets are relative to the code base
      u32 n, n * char[68]                       variables
      u32 n, n * char[268]                      third table
      u32 (purpose unknown), then the bytecode
"""
import struct
from bisect import bisect_right
from typing import NamedTuple

MAGIC = b"MoesenDX Script 1.00\0"
RECORD_SIZES = (68, 68, 268)


def parse(d):
    """-> (labels [(name, offset)], (label, variable, third-table counts), code base)"""
    if not d.startswith(MAGIC):
        raise ValueError("not a MoesenDX script")
    pos, counts, labels = 0x184, [], []
    for i, size in enumerate(RECORD_SIZES):
        n, = struct.unpack_from("<I", d, pos)
        pos += 4
        if pos + n * size > len(d):
            raise ValueError(f"table {i} runs past the end")
        if i == 0:
            for r in range(pos, pos + n * size, size):
                labels.append((d[r:r + 64].split(b"\0")[0].decode("cp932"), struct.unpack_from("<I", d, r + 64)[0]))
        counts.append(n)
        pos += n * size
    return labels, tuple(counts), pos + 4


def rebuild(original, labels, code):
    """Write code-relative labels and bytecode, retaining the header and variable tables."""
    _, counts, base = parse(original)
    if len(labels) != counts[0]:
        raise ValueError("changing the number of labels would invalidate label indices")
    out = bytearray(original[:0x184])
    out.extend(struct.pack("<I", len(labels)))
    for name, offset in labels:
        raw = name.encode("cp932")
        if len(raw) > 64 or b"\0" in raw or not 0 <= offset <= len(code):
            raise ValueError(f"invalid label {name!r} at {offset}")
        out.extend(struct.pack("<64sI", raw, offset))
    out.extend(original[len(out):base])
    out.extend(code)
    return bytes(out)


class String(NamedTuple):
    pos: int
    end: int
    kind: str
    command: int


# Operand widths for the opcodes actually present on ULJS00392.
WIDTH = {
    0x03: 5, 0x06: 4, 0x07: 4, 0x0c: 5,
    0x0e: 9, 0x0f: 9, 0x10: 9, 0x12: 9, 0x14: 0, 0x19: 4,
    0x1c: 0, 0x1e: 35, 0x21: 5, 0x25: 5, 0x2a: 0, 0x33: 0,
    0x3c: 25, 0x3d: 20, 0x41: 10, 0x43: 5, 0x46: 20, 0x48: 15,
    0x4d: 5, 0x5a: 5, 0x5b: 10, 0x5c: 5, 0x5d: 5, 0x5e: 5,
    0x5f: 5, 0x60: 5, 0x61: 5, 0x63: 5, 0x65: 5, 0x67: 5,
}
# Fixed bytes either side of a single cstring.
INLINE = {0x05: (0, 10), 0x1d: (10, 30), 0x20: (0, 5), 0x22: (5, 5),
          0x23: (5, 5), 0x28: (0, 0), 0x2b: (0, 0),
          0x36: (0, 0), 0x3a: (10, 5), 0x4a: (0, 0), 0x6b: (0, 0), 0x6c: (0, 0),
          0x6d: (5, 4), 0x6e: (0, 0)}


def walk(code):
    """Return instruction starts, string spans (excluding NUL), branch and label operand positions."""
    strings, jumps, labels = [], [], []
    starts = {}

    def string(pos, kind):
        end = code.index(0, pos)
        strings.append(String(pos, end, kind, start))
        return end + 1

    def word(pos):
        return struct.unpack_from("<I", code, pos)[0]

    if code[0] != 0:
        raise ValueError("missing leading zero")
    p = 1
    while p < len(code):
        start = p
        op = starts[p] = code[p]
        p += 1
        if op in WIDTH:
            if op in (6, 0x19):
                jumps.append(p)
            elif op == 7:
                labels.append(p)
            p += WIDTH[op]
        elif op in INLINE:
            before, after = INLINE[op]
            p = string(p + before, f"op{op:02x}") + after
        elif op == 0x6a:
            p = string(string(p, "file"), "label")
        elif op == 8:
            # Conditional operands through the type-2 sentinel.
            while code[p] != 2:
                if code[p] not in (0, 1, 3):
                    raise ValueError(f"invalid condition at {p:x}")
                p += 5
            p += 5
            if code[p] != 0x19:
                raise ValueError(f"expected conditional jump at {p:x}")
        elif op == 0x11:
            n = word(p + 4)
            p += 8
            if n > (len(code) - p) // 4:
                raise ValueError(f"invalid switch count at {start:x}")
            labels.extend(range(p, p + 4*n, 4))
            p += 4*n
        elif op in (0x15, 0x16):
            p = string(p + 14, "voice")
            p = string(p, "speaker")
            p = string(p, "second")
            n = word(p)
            p += 4
            for _ in range(n):
                p = string(p, "line")
        elif op == 0x1a:
            n = code[p]
            p += 1
            labels.extend(range(p, p + 4*n, 4))
            p += 4*n
            for _ in range(n):
                p = string(p, "choice")
        else:
            raise ValueError(f"unknown opcode {op:02x} at {start:x}")
    if p != len(code):
        raise ValueError("overrun")
    return starts, strings, jumps, labels


def inspect(original):
    """Check every control-flow operand. Star labels are string pointers, not executable."""
    labels, _, base = parse(original)
    code = original[base:]
    starts, strings, jumps, indices = walk(code)
    titles = {s.pos for s in strings if s.kind == "op6b"}
    for name, target in labels:
        if name.startswith("*"):
            if target not in titles:
                raise ValueError(f"{name}: bad title offset {target:x}")
        elif target not in (0, len(code)) and target not in starts:
            raise ValueError(f"{name}: bad label offset {target:x}")
    for p in jumps:
        target, = struct.unpack_from("<I", code, p)
        if target not in starts and target != len(code):
            raise ValueError(f"jump {p:x} into operand at {target:x}")
    for p in indices:
        index, = struct.unpack_from("<I", code, p)
        if index >= len(labels) or labels[index][0].startswith("*"):
            raise ValueError(f"bad label index {index} at {p:x}")
    return labels, code, strings, jumps


def rewrite(original, parsed, edits, *, messages=None):
    """Replace cstrings by original code-relative address and relocate all direct references.

    messages: first line offset -> [line, ..] or, for text that needs several boxes, [[line, ..], ..]. Each further
    box is a copy of the message command (same id, face and speaker) with an empty voice path."""
    labels, code, strings, jumps = parsed
    out = bytearray()
    ends, deltas = [], [0]
    cursor = 0
    messages = dict(messages or {})
    spans, speakers = {}, {}
    for slot in strings:
        if slot.kind == "line":
            spans.setdefault(slot.command, []).append(slot)
        elif slot.kind == "speaker":
            speakers[slot.command] = slot
    pages = {v[0].pos: v[-1].end for v in spans.values()}
    used = 0
    for pos, end, _, command in strings:
        if pos in messages:
            boxes = messages.pop(pos)
            if boxes and not isinstance(boxes[0], list):
                boxes = [boxes]
            if pos not in pages or not boxes or any(not 1 <= len(lines) <= 3 or any(
                    b"\0" in s or not s.endswith(b"\n") or s.count(b"\n") != 1 for s in lines) for lines in boxes):
                raise ValueError(f"bad message at {pos:x}")
            out.extend(code[cursor:pos-4])
            who = speakers[command]
            who = edits.get(who.pos, code[who.pos:who.end])
            for n, lines in enumerate(boxes):
                if n:
                    out.extend(code[command:command+15] + b"\0" + who + b"\0\0")
                out.extend(struct.pack("<I", len(lines)))
                for raw in lines:
                    out.extend(raw + b"\0")
            cursor = pages[pos] + 1
            ends.append(cursor)
            deltas.append(len(out) - cursor)
            continue
        if pos not in edits:
            continue
        if pos < cursor:
            raise ValueError(f"overlapping edit at {pos:x}")
        used += 1
        raw = edits[pos]
        if b"\0" in raw:
            raise ValueError(f"embedded NUL at {pos:x}")
        out.extend(code[cursor:pos])
        out.extend(raw + b"\0")
        cursor = end + 1
        ends.append(cursor)
        deltas.append(len(out) - cursor)
    if used != len(edits) or messages:
        raise ValueError("edit outside a string")
    out.extend(code[cursor:])

    def moved(p):
        return p + deltas[bisect_right(ends, p)]

    for p in jumps:
        target, = struct.unpack_from("<I", code, p)
        struct.pack_into("<I", out, moved(p), moved(target))
    return rebuild(original, [(name, moved(p)) for name, p in labels], out)
