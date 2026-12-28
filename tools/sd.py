"""Container of a "MoesenDX Script 1.00" .SD file (docs/re/script.md). Layout read from the loader at EBOOT 0x1d6bc.

0x000 header: magic, u32 at 0x100 (purpose unknown)
0x184 u32 n, n * (char name[64], u32 offset)   labels; offsets are relative to the code base
      u32 n, n * char[68]                       variables
      u32 n, n * char[268]                      third table
      u32 (purpose unknown), then the bytecode
"""
import struct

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
