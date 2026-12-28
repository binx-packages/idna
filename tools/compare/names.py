"""
names.py: made-up names in many alphabets, right and wrong ones, for the Go and
Rust programs beside this file and for the tests.

    python3 -I tools/compare/names.py tools/data/public_suffix_list.dat > tests/data/names.txt
"""
import random
import sys

random.seed(2026)

POOLS = {
    "latin": "abcdefghijklmnopqrstuvwxyz" * 2 + "0123456789",
    "capitals": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "accents": "éèàçêôûîïœæßøåäöüñłşţžıþÉÈÀÇŒẞ",
    "cyrillic": "абвгдежзиклмнопрстуфхцчшщыэюяёіїў",
    "greek": "αβγδεζηθικλμνξοπρσςτυφχψωάέή",
    "arabic": "ابتثجحخدذرزسشصضطظعغفقكلمنهوي",
    "hebrew": "אבגדהוזחטיכלמנסעפצקרשת",
    "han": "東京中国日本山川大小学校加拿大蒙特利尔",
    "kana": "あいうえおカキクケコヤマダー",
    "hangul": "가나다라마바사한글도메인",
    "jamo": "각힣한",
    "devanagari": "कखगघङचछजझञतथदधन",
    "virama": "्ािी",
    "joiners": "\u200c\u200d",
    "marks": "\u0301\u0300\u0308\u0327\u0323\u05b0\u064b\u0670",
    "digits": "٠١٢۰۱۲०१२０１２",
    "wide": "ａｂｃＡＢＣ①②㎏ﬁⅣ",
    "signs": "_ -+*'!~$&,;=()/:?#@%<>[]\\^`{|}\"",
    "odd": "\u00ad\u2060\ufe0f\u3002\uff0e\u2024\u2260\u226f☕😀\u0085\u00a0",
}
WEIGHTS = {"latin": 12, "accents": 4, "signs": 1, "odd": 1, "joiners": 1, "virama": 1}


def label():
    kinds = random.choices(list(POOLS), [WEIGHTS.get(k, 2) for k in POOLS], k=random.choice([1, 1, 1, 2, 2, 3]))
    text = "".join(random.choice(POOLS[random.choice(kinds)]) for _ in range(random.choice([1, 2, 3, 5, 8, 12, 30])))
    if random.random() < 0.12:
        i = random.randrange(len(text) + 1)
        text = text[:i] + random.choice(["-", "--"]) + text[i:]
    if random.random() < 0.25:
        try:
            text = "xn--" + text.lower().encode("punycode").decode()
        except UnicodeError:
            pass
        if random.random() < 0.2:
            i = random.randrange(4, len(text) + 1)
            text = text[:i] + random.choice("abz09-é") + text[i + 1:]
    if random.random() < 0.01:
        text = text * random.choice([2, 3, 7])
    return text


rules = []
for line in open(sys.argv[1], encoding="utf-8"):
    if line.strip() and not line.startswith("//"):
        rules.append(line.split()[0].replace("*", "cafe").replace("!", ""))

seen = set()
while len(seen) < 5000:
    name = ".".join(label() for _ in range(random.choice([1, 1, 2, 2, 3])))
    if random.random() < 0.05:
        name += "."
    if random.random() < 0.02:
        name = "." + name
    seen.add(name)
for name in random.sample(rules, 1500):
    seen.add(random.choice(["", "cafe.", "www.cafe.", "www.café."]) + name)
for name in sorted(seen):
    print(name)
