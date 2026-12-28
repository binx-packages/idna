"""
check.py: one number for every 4096 characters, made from what Unicode's own
files say of each: tests/tables_test.bx makes the same numbers from the package's
tables. It reads the files by itself, without tools/names.py.

    python3 -I tools/check.py tools/data > tests/data/characters.txt
"""
import sys

DATA = sys.argv[1]
END = 0x110000
BIDI = "L R AL AN EN ES CS ET ON BN NSM B S WS".split()


def lines(name):
    with open(f"{DATA}/{name}", encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.split("#")[0].split(";")]
            if cells[0]:
                first, _, last = cells[0].partition("..")
                yield range(int(first, 16), int(last or first, 16) + 1), cells[1:]


maps, allowed = {}, set()
for chars, cells in lines("IdnaMappingTable.txt"):
    for c in chars:
        if cells[0] in ("valid", "deviation"):
            allowed.add(c)
        elif cells[0] == "mapped":
            maps[c] = [int(x, 16) for x in cells[1].split()]
        elif cells[0] == "ignored":
            maps[c] = []

bidi, joining, marks, classes = {}, {}, set(), {}
for chars, cells in lines("DerivedBidiClass.txt"):
    bidi.update((c, cells[0]) for c in chars)
for chars, cells in lines("DerivedJoiningType.txt"):
    joining.update((c, cells[0]) for c in chars)
with open(f"{DATA}/UnicodeData.txt", encoding="utf-8") as f:
    for line in f:
        cells = line.split(";")
        c = int(cells[0], 16)
        if cells[2][0] == "M":
            marks.add(c)
        if cells[3] != "0":
            classes[c] = int(cells[3])

h = 0
for c in range(END):
    if c % 4096 == 0:
        h = 2166136261
    if 0xD800 <= c < 0xE000:
        values = []
    else:
        values = [*maps.get(c, [c]), 0x200000]
        if c in allowed:
            t = joining.get(c, "U")
            values += [BIDI.index(bidi[c]) if bidi[c] in BIDI else 14, "ULRDTC".index(t), int(c in marks), classes.get(c, 0)]
    for v in values:
        h = ((h ^ v) * 16777619) & 0xFFFFFFFF
    if c % 4096 == 4095:
        print(h)
