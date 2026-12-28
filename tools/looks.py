"""
looks.py: writes tables/looks.bx, the alphabets of the characters a name can
have, and which characters look alike (UTS #39), from Unicode's files.

    tools/download.sh
    python3 -I tools/looks.py tools/data > tables/looks.bx
    binx fmt tables/looks.bx
"""
import importlib.util
import sys

from pathlib import Path

spec = importlib.util.spec_from_file_location("names", Path(__file__).parent / "names.py")
names = importlib.util.module_from_spec(spec)
spec.loader.exec_module(names)
ranges, signs, constant, trie = names.ranges, names.signs, names.constant, names.trie

# UAX #31, table 5: the alphabets people use every day.
RECOMMENDED = """Arabic Armenian Bengali Cyrillic Devanagari Ethiopic Georgian Greek
Gujarati Gurmukhi Han Hangul Hebrew Hiragana Kannada Katakana Khmer Lao Latin Malayalam Myanmar
Oriya Sinhala Tamil Telugu Thaana Thai Tibetan""".split()

# Alphabets written together: UTS #39, section 5.1.
TOGETHER = {"Han": ["with Bopomofo", "with Latin", "Japanese", "Korean"], "Hiragana": ["Japanese"], "Katakana": ["Japanese"],
            "Hangul": ["Korean"], "Bopomofo": ["with Bopomofo"], "Latin": ["with Latin"]}


def main():
    # Taking apart (NFD), from the same version of Unicode as the rest.
    parts, order_of = {}, {}
    for line in open(names.DATA / "UnicodeData.txt", encoding="utf-8"):
        f = line.split(";")
        order_of[int(f[0], 16)] = int(f[3])
        if f[5] and not f[5].startswith("<"):
            parts[int(f[0], 16)] = [int(x, 16) for x in f[5].split()]

    def apart(text):
        out = []

        def add(c):
            if c in parts:
                for p in parts[c]:
                    add(p)
            else:
                assert not 0xAC00 <= c < 0xD7A4
                out.append(c)

        for c in map(ord, text):
            add(c)
        for i in range(1, len(out)):
            j = i
            while j > 0 and 0 < order_of.get(out[j], 0) < order_of.get(out[j - 1], 0):
                out[j - 1], out[j] = out[j], out[j - 1]
                j -= 1
        return "".join(map(chr, out))

    valid = set()
    for a, b, f in ranges("IdnaMappingTable.txt"):
        if f[1] in ("valid", "deviation"):
            valid.update(range(a, b + 1))

    long = {}
    for line in open(names.DATA / "PropertyValueAliases.txt", encoding="utf-8"):
        f = [x.strip() for x in line.split("#")[0].split(";")]
        if f[0] == "sc":
            long[f[1]] = f[2]

    script, allowed, hidden = {}, set(), set()
    for a, b, f in ranges("Scripts.txt"):
        for c in range(a, b + 1):
            script[c] = [f[1]]
    for a, b, f in ranges("ScriptExtensions.txt"):
        for c in range(a, b + 1):
            script[c] = [long[s] for s in f[1].split()]
    for a, b, f in ranges("IdentifierStatus.txt"):
        if f[1] == "Allowed":
            allowed.update(range(a, b + 1))
    for a, b, f in ranges("DerivedCoreProperties.txt"):
        if f[1] == "Default_Ignorable_Code_Point":
            hidden.update(range(a, b + 1))

    # The alphabets that count, the recommended ones first, then the others.
    seen = {s for c in valid if c in script for s in script[c]} - {"Common", "Inherited"}
    order = RECOMMENDED + sorted(seen - set(RECOMMENDED)) + ["with Bopomofo", "with Latin", "Japanese", "Korean"]
    number = {s: i for i, s in enumerate(order)}
    assert len(order) < 255

    def together(c):
        its = script.get(c, ["Unknown"])
        if "Common" in its or "Inherited" in its:
            return ()
        out = set(its)
        for s in its:
            out.update(TOGETHER.get(s, []))
        return tuple(sorted(number[s] for s in out if s in number))

    sets, values = {(): 0}, []
    for c in range(names.END):
        if c not in valid:
            values.append(0)
            continue
        n = sets.setdefault(together(c), len(sets))
        values.append(n * 2 + (c in allowed))
    assert all(c < names.END for c in valid)

    pool, where = [], ""
    for s in sets:
        where += signs(len(pool) << 6 | len(s), 3)
        pool += s

    # What a character looks like. Texts are taken apart first (NFD), so a
    # character with parts isn't here.
    looks = {}
    for a, b, f in ranges("confusables.txt"):
        looks[a] = "".join(chr(int(x, 16)) for x in f[1].split())
    kept = {}
    for c in sorted(valid):
        if c in hidden:
            kept[c] = ""
        elif c in looks and c not in parts:
            kept[c] = apart(looks[c])
    texts, places = [], ""
    known = {}
    for c, t in kept.items():
        if t not in known:
            known[t] = len(texts)
            texts += [ord(x) for x in t]
        places += signs(c, 3) + signs(known[t] << 5 | len(t), 3)

    version = next(l for l in open(names.DATA / "confusables.txt", encoding="utf-8") if "Version:" in l).split(":")[1].strip()
    index, middle, last = trie(values, 16, 32)
    print(f"""/*
  looks: the alphabet of each character that a name can have, and which ones
  look alike: Unicode {version}. Made by tools/looks.py: change that, then run it
  again.

  From Unicode's Scripts.txt, ScriptExtensions.txt, IdentifierStatus.txt,
  DerivedCoreProperties.txt and confusables.txt (Unicode License V3, see NOTICE).

  Each number is written in signs of 6 bits, `0` (48) to `o` (111).
*/

// ================================================================ alphabets

/*
  Three steps from a character under 40000 (hexadecimal) to a number of two
  signs: the row of its alphabets in SETS, times 2, plus 1 when UTS #39 allows
  it in names (Identifier_Status).
*/""")
    constant("INDEX", index)
    constant("MIDDLE", middle)
    constant("LAST", last)
    print("// Each row, 3 signs: a place in SCRIPTS (from bit 6) and how many there are\n// (none: a sign of every alphabet). SCRIPTS has their numbers, 2 signs each.")
    constant("SETS", where)
    constant("SCRIPTS", "".join(signs(s, 2) for s in pool))
    print("// The alphabets by number. The first RECOMMENDED are those of everyday use; the\n// last four stand for alphabets that are written together.")
    print(f"let RECOMMENDED = {len(RECOMMENDED)}\n\nlet ALPHABETS = [{', '.join(chr(34) + s.replace('_', ' ') + chr(34) for s in order)}]\n")
    print(f"""// ================================================================ alike

// {len(kept)} characters in order, each with what it looks like: the character, then a
// place in LIKENESS (from bit 5) and how many characters, 3 signs each.
let ALIKE_COUNT = {len(kept)}
""")
    constant("ALIKE", places)
    constant("LIKENESS", "".join(signs(c, 3) for c in texts))


main()
