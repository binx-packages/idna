"""
names.py: writes tables/names.bx, what UTS #46 says of each character, from
Unicode's files.

    tools/download.sh
    python3 -I tools/names.py tools/data > tables/names.bx
    binx fmt tables/names.bx

How a table is stored: BinX keeps a constant text in the program itself, and
`TEXT.byte(i)` is a single load. A number is written in signs of 6 bits, `0`
(48) to `o` (111). A program holds only the tables it uses.
"""
import sys

from pathlib import Path

DATA = Path(sys.argv[1])
END = 0x40000  # above, only the ignored E0100..E01EF

BIDI = ["L", "R", "AL", "AN", "EN", "ES", "CS", "ET", "ON", "BN", "NSM", "B", "S", "WS", "other"]
JOINING = ["U", "L", "R", "D", "T", "C"]


def ranges(name):
    for line in open(DATA / name, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line and not line.startswith("@"):
            fields = [f.strip() for f in line.split(";")]
            first, _, last = fields[0].partition("..")
            yield int(first, 16), int(last or first, 16), fields


def signs(value, count):
    assert 0 <= value < 64**count, (value, count)
    return "".join(chr(48 + ((value >> (6 * (count - 1 - i))) & 63)) for i in range(count))


def constant(name, text):
    print("let %s = '%s'\n" % (name, text.replace("\\", "\\\\")))


def trie(values, small, middle):
    """Three stages: values in blocks of `small`, blocks of those in blocks of `middle`."""
    blocks, firsts = {}, []
    for i in range(0, len(values), small):
        firsts.append(blocks.setdefault(tuple(values[i : i + small]), len(blocks)))
    upper, index = {}, []
    for i in range(0, len(firsts), middle):
        index.append(upper.setdefault(tuple(firsts[i : i + middle]), len(upper)))
    return (
        "".join(signs(v, 2) for v in index),
        "".join(signs(v, 2) for block in upper for v in block),
        "".join(signs(v, 2) for block in blocks for v in block),
    )


def main():
    everything = 0x110000
    status, target = ["disallowed"] * everything, {}
    for a, b, f in ranges("IdnaMappingTable.txt"):
        for c in range(a, b + 1):
            status[c] = f[1]
            if f[1] == "mapped":
                target[c] = [int(x, 16) for x in f[2].split()]

    # A character that isn't listed has the class its `@missing` line gives;
    # those are all disallowed, so it doesn't matter.
    bidi, joining, combining, mark, doubt = {}, {}, {}, set(), set()
    for a, b, f in ranges("DerivedBidiClass.txt"):
        for c in range(a, b + 1):
            bidi[c] = f[1]
    for a, b, f in ranges("DerivedJoiningType.txt"):
        for c in range(a, b + 1):
            joining[c] = f[1]
    for a, b, f in ranges("DerivedNormalizationProps.txt"):
        if f[1] == "NFC_QC":
            doubt.update(range(a, b + 1))

    pairs = {}
    for line in open(DATA / "UnicodeData.txt", encoding="utf-8"):
        f = line.split(";")
        c = int(f[0], 16)
        combining[c] = int(f[3])
        if f[2][0] == "M":
            mark.add(c)
        if f[5] and not f[5].startswith("<") and status[c] != "mapped":
            pairs[c] = [int(x, 16) for x in f[5].split()]
            assert len(pairs[c]) == 2 and status[c] != "disallowed", hex(c)

    def kind(c):
        s = status[c]
        if s == "disallowed":
            assert not combining.get(c) and c not in doubt
            return 1
        if s == "ignored":
            return 2
        b = BIDI.index(bidi[c]) if bidi[c] in BIDI else 14
        j = JOINING.index(joining.get(c, "U"))
        return b << 2 | j << 6 | (c in mark) << 9 | (c in doubt) << 10 | combining.get(c, 0) << 11

    # Numbers under `kinds` are kinds of characters; the others are texts that
    # replace a character. A character that becomes the next one is a kind too.
    NEXT = 3
    kinds, ones, more = {1: 0, 2: 1, NEXT: 2}, {}, {}
    for c in range(END):
        if status[c] != "mapped":
            kinds.setdefault(kind(c), len(kinds))
        elif target[c] != [c + 1]:
            t = tuple(target[c])
            (ones if len(t) == 1 else more).setdefault(t, len(ones if len(t) == 1 else more))

    values = []
    for c in range(END):
        if status[c] != "mapped":
            values.append(kinds[kind(c)])
        elif target[c] == [c + 1]:
            values.append(kinds[NEXT])
        else:
            t = tuple(target[c])
            values.append(len(kinds) + (ones[t] if len(t) == 1 else len(ones) + more[t]))
    for c in range(END, everything):
        assert status[c] == ("ignored" if 0xE0100 <= c <= 0xE01EF else "disallowed"), hex(c)

    pool, where = [], ""
    for t in ones:
        where += signs(t[0], 3)
    for t in more:
        where += signs(len(pool) << 5 | len(t), 3)
        pool += t

    version = next(l for l in open(DATA / "IdnaMappingTable.txt", encoding="utf-8") if "Version:" in l).split(":")[1].strip()
    index, middle, last = trie(values, 16, 32)
    print(f"""/*
  names: what UTS #46 says of each character, for names on the internet: Unicode
  {version}. Made by tools/names.py: change that, then run it again.

  From Unicode's IdnaMappingTable.txt, UnicodeData.txt, DerivedBidiClass.txt,
  DerivedJoiningType.txt and DerivedNormalizationProps.txt (Unicode License V3,
  see NOTICE).

  Each number is written in signs of 6 bits, `0` (48) to `o` (111).
*/

let UNICODE = "{version}"

// ================================================================ characters

/*
  Three steps from a character under 40000 (hexadecimal) to its number, of two
  signs each. Under KINDS_COUNT, it's a kind; from there on, a text that takes
  its place.
*/""")
    constant("INDEX", index)
    constant("MIDDLE", middle)
    constant("LAST", last)
    print(f"""let KINDS_COUNT = {len(kinds)}

/*
  Each kind, a number:

    bits 0-1    0 stays, 1 not allowed, 2 left out, 3 the next character takes
                its place
    bits 2-5    bidi class: {" ".join(f"{i}={b}" for i, b in enumerate(BIDI))}
    bits 6-8    joining type: {" ".join(f"{i}={b}" for i, b in enumerate(JOINING))}
    bit 9       a mark, which can't start a name
    bit 10      may join with the character before it (NFC)
    bits 11-18  canonical combining class
*/""")
    print("let KINDS = [" + ", ".join(map(str, kinds)) + "]\n")
    print(f"// What takes a character's place, 3 signs each: a character for the first\n// ONES_COUNT; then a place in POOL (from bit 5) and how many characters.\nlet ONES_COUNT = {len(ones)}\n")
    constant("TEXTS", where)
    constant("POOL", "".join(signs(c, 3) for c in pool))

    by_parts = sorted(pairs, key=lambda c: pairs[c])
    order = {c: i for i, c in enumerate(sorted(pairs))}
    print(f"""// ================================================================ composition

/*
  The {len(pairs)} characters made of two others (é is e and an accent), in order: the
  character and its two parts, 3 signs each. BY_PARTS has their numbers in the
  order of the parts, 2 signs each. Hangul is calculated.
*/
let PAIRS_COUNT = {len(pairs)}
""")
    constant("PAIRS", "".join(signs(x, 3) for c in sorted(pairs) for x in (c, *pairs[c])))
    constant("BY_PARTS", "".join(signs(order[c], 2) for c in by_parts))


if __name__ == "__main__":
    main()
