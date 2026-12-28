"""
suffixes.py: writes tables/suffixes.bx from the public suffix list
(https://publicsuffix.org).

    tools/download.sh suffixes
    python3 -I tools/suffixes.py tools/data/public_suffix_list.dat > tables/suffixes.bx
    binx fmt tables/suffixes.bx
"""
import sys

BUCKETS = 4096
PARTS = 4


def signs(value, count):
    assert 0 <= value < 64**count
    return "".join(chr(48 + ((value >> (6 * (count - 1 - i))) & 63)) for i in range(count))


def ascii_form(label):
    return label if label.isascii() else "xn--" + label.encode("punycode").decode()


def mixed(name):
    """The same number as `mixed` in suffixes/list.bx, from the last letter."""
    h = 0
    for b in reversed(name.encode()):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def main():
    version, private, rules = "", False, {}
    for line in open(sys.argv[1], encoding="utf-8"):
        line = line.strip()
        if line.startswith("// VERSION:"):
            version = line.split(":", 1)[1].strip()
        if "===BEGIN PRIVATE DOMAINS===" in line:
            private = True
        if not line or line.startswith("//"):
            continue
        rule = line.split()[0]
        kind = 0
        if rule.startswith("*."):
            rule, kind = rule[2:], 1
        elif rule.startswith("!"):
            rule, kind = rule[1:], 2
        assert "*" not in rule and "!" not in rule, rule
        name = ".".join(ascii_form(x) for x in rule.lower().split("."))
        rules[name] = rules.get(name, 0) | 1 << kind | private << (kind + 3)

    buckets = [[] for _ in range(BUCKETS)]
    for name in sorted(rules):
        buckets[(mixed(name) >> 12) % BUCKETS].append(name)
    texts, starts = [""] * PARTS, ""
    for i, b in enumerate(buckets):
        part = i * PARTS // BUCKETS
        starts += signs(len(texts[part]), 3)
        for name in b:
            texts[part] += signs(rules[name], 1) + signs(len(name), 2) + name
        texts[part] += "0"
    assert not set("".join(texts)) & set("'{}")
    assert max(map(len, texts)) < 65536, "more PARTS: a longer text is slow to read"

    print(f"""/*
  suffixes: the public suffix list, {len(rules)} names under which people register
  theirs. Version {version}. Made by tools/suffixes.py:
  don't change it here.

  From https://publicsuffix.org/list/public_suffix_list.dat. This Source Code
  Form is subject to the terms of the Mozilla Public License, v. 2.0. If a copy
  of the MPL was not distributed with this file, You can obtain one at
  https://mozilla.org/MPL/2.0/.
*/

let VERSION = "{version}"

// The most labels in a name of the list.
let DEEPEST = {max(n.count(".") + 1 for n in rules)}

/*
  Names are found by a number made of their letters (`mixed` in
  suffixes/list.bx), which says one of {BUCKETS} groups. The names are in {PARTS} texts, a
  quarter of the groups in each. STARTS says where each group begins in its text, 3
  signs of 6 bits each, `0` (48) to `o` (111).

  Each name has a sign for its rules (1 itself, 2 with `*.` in front, 4 with `!`,
  and 8, 16, 32 when that rule is a company's), two for its length, and the name in
  ASCII. A `0` ends the group.
*/""")
    for name, table in (("STARTS", starts), *((f"NAMES_{i}", t) for i, t in enumerate(texts))):
        print("let %s = '%s'\n" % (name, table.replace("\\", "\\\\")))


main()
