# idna

Internet names in every alphabet, for [BinX](https://github.com/binx-lang/compiler), written in BinX: `café.ca` for people and `xn--caf-dma.ca` for machines, both ways. Also which part of a name somebody registered, and which names try to pass for others.

```sh
binx add github.com/binx-packages/idna
```

```binx
import idna

fn main() -> ! {
  print(idna.to_ascii("Forêt-Boréale.qc.ca"))             // xn--fort-borale-ibbh.qc.ca
  print(idna.to_unicode("xn--fort-borale-ibbh.qc.ca"))    // forêt-boréale.qc.ca

  // Who owns this name? People register names under qc.ca.
  print(idna.registrable("www.cafe.qc.ca"))               // cafe.qc.ca

  // The first letter here is Cyrillic. Nobody can see it.
  print(idna.looks_like("рaypal.com", "paypal.com"))      // true
  print(idna.display("рaypal.com"))                       // xn--aypal-uye.com
}
```

- **The standard, all of it**: UTS #46 with Unicode 18. It passes every line of Unicode's own test, `IdnaTestV2.txt`, with all the checks on and with each one off.
- **The same answers as Rust and Go**, for 6,500 made-up names in 10 alphabets that are in the tests. The few differences with Go are explained there.
- **The public suffix list** is inside, and you can give a newer one while the program runs.
- **Names that look like others** are found (UTS #39), and `display` shows them so that nobody is fooled.
- **A failure says why**: `"a_b" has a sign that a name can't have`.
- **Safe with what strangers send**: no name stops the program or makes it wait.
- **Fast**: 45 ns for a usual name, less than 1 µs for the others. See the [table](#speed).

## Why names have two forms

The internet's directory, the DNS, only knows `a` to `z`, `0` to `9` and hyphens. So a name such as `café.ca` is stored as `xn--caf-dma.ca`: `xn--` says that the rest is *punycode*, a way to write any letter with those few signs. A browser changes one into the other.

- **Before you look a name up, compare it or store it: `to_ascii`.** `Café.ca`, `CAFÉ.CA` and `café.ca` are one name, and it gives the same text for all.
- **Before you show a name to a person: `display`.** It gives letters when that is safe.

| Function | What it gives |
|---|---|
| `idna.to_ascii(name)` | the name for machines, or `Invalid` |
| `idna.to_unicode(name)` | the name in its letters, or `Invalid`. Letters can deceive: to show it, take `display` |
| `idna.display(name)` | the name to show. It never fails |
| `idna.read(name)` | a `Reading`: the `text` that could be made of the name, and its `problems`. It never fails |
| `idna.problem(e)` | which problem a failure was: an `idna.Problem`, or none |
| `idna.rules(profile)` | other [rules](#rules) |
| `idna.punycode(text)`, `idna.read_punycode(text)` | punycode alone, without `xn--` and without rules |
| `idna.UNICODE` | the version of Unicode: "18.0.0" |

```binx
import idna

fn main() -> ! {
  match idna.to_ascii("a_b.ca") {
    ok(name) -> print(name)
    err(e) -> {
      print(e.message)                       // idna: "a_b" has a sign that a name can't have
      print(e.fields["problem"] ?? "")       // sign
      print(e.fields["label"] ?? "")         // 0
    }
  }

  let got = idna.read("a_é.-b.ca")
  print(got.text)                            // a_é.-b.ca
  for p in got.problems {
    print("label {p.label}: {p.problem}")
  }
  print(got.is_right())                      // false

  print(idna.punycode("café"))               // caf-dma
  print(idna.read_punycode("caf-dma"))       // café
}
```

A *label* is a part of a name between two dots. The first is number 0. The problems:

| Problem | What it means |
|---|---|
| `"character"` | a character that no name may have |
| `"sign"` | a sign of ASCII that this name may not have, such as `_` |
| `"hyphen"` | a hyphen first, last, or in the third and fourth place |
| `"punycode"` | `xn--`, and then something that isn't punycode of other letters |
| `"not-composed"` | in punycode, an accent apart from its letter |
| `"mark"` | a label that begins with an accent |
| `"joiner"` | an invisible joiner where it changes nothing |
| `"direction"` | letters from right to left, mixed so that a screen would show them in a wrong order |
| `"empty"` | nothing between two dots, or no name |
| `"long-label"`, `"long-name"` | more than 63 characters in a label, or 253 in all |
| `"not-mapped"` | with `already_mapped`: capitals, or another form |

## Names that look like others

Anybody can register a name with a Cyrillic `а` in it. On a screen it is the same as a Latin `a`:

| What you see | What it is |
|---|---|
| `paypal.com` | `paypal.com` |
| `рaypal.com` | `xn--aypal-uye.com`: the first letter is Cyrillic |
| `paypaı.com` | `xn--paypa-r4a.com`: a Turkish letter without its dot |
| `сахар.com` | `xn--80aa2cbv.com`: the Russian word for sugar, and it could pass for `caxap.com` |

Somebody sends a link with the second one, builds a copy of the site there, and waits for passwords. **So never show the answer of `to_unicode` where a person decides whether to trust a name**: links in messages, senders of mail, confirmations. Use `display`.

```binx
import idna

fn main() {
  print(idna.display("xn--caf-dma.example"))              // café.example
  print(idna.display("рaypal.com"))                       // xn--aypal-uye.com
  print(idna.display("東京shop.jp"))                       // 東京shop.jp
  print(idna.display("сахар.com"))                        // xn--80aa2cbv.com
  print(idna.display("сахар.рф"))                         // сахар.рф

  // Does a new client's name pass for one of yours?
  print(idna.looks_like("cаfe-514.example", "cafe-514.example"))    // true
  print(idna.looks_like("cafe-5l4.example", "cafe-514.example"))    // true

  print(idna.alphabets("рaypal").join(" and "))           // Cyrillic and Latin
  print(idna.mixing("рaypal").text())                     // minimal
  print(idna.mixing("рaypal").within("high"))             // false
  print(idna.skeleton("modern") == idna.skeleton("modem"))    // true

  // Your own rule: letters only in names of Quebec's alphabet.
  let latin = fn(label: String, last: String) => idna.alphabets(label) == ["Latin"]
  print(idna.display_when("пример.ca", latin))            // xn--e1afmkfd.ca
}
```

`display` shows a label in its letters when it has one alphabet, or Latin with Chinese, Japanese or Korean, and when it doesn't look like a word in ASCII. Browsers do nearly the same. A name under a suffix in the same letters (`.рф`) keeps them.

| Function | What it gives |
|---|---|
| `idna.looks_like(a, b)` | whether two different names look alike |
| `idna.mixing(text)` | how it mixes alphabets, the safest first: `"ascii"`, `"single"`, `"high"`, `"moderate"`, `"minimal"`, `"any"` |
| `idna.mixing(text).within("high")` | whether it's that safe or safer |
| `idna.alphabets(text)` | their names, in the order they come |
| `idna.skeleton(text)` | a text to compare: two that look alike have the same. Not to show |
| `idna.display_when(name, rule)` | `display` with your rule: it gets the label and the last label of the name |
| `idna.is_safe(label, last)` | the rule of `display` |

**`display` can't know every danger.** `cafe-l514.example` is all ASCII, and it's shown as it is. For the names that matter to you (yours, your bank's), ask `looks_like` as well.

## Who registered a name

`www.cafe.qc.ca` and `orders.cafe.qc.ca` belong to the same people. `cafe.qc.ca` and `bagel.qc.ca` don't. No rule says so: under `.ca` people register `cafe.ca`, and also names under `qc.ca`. The [public suffix list](https://publicsuffix.org) knows, and browsers use it to decide who shares a cookie.

```binx
import idna

fn main() -> ! {
  print(idna.registrable("www.cafe.qc.ca"))        // cafe.qc.ca
  print(idna.public_suffix("www.cafe.qc.ca"))      // qc.ca
  print(idna.same_site("www.cafe.qc.ca", "orders.cafe.qc.ca"))    // true
  print(idna.same_site("cafe.qc.ca", "bagel.qc.ca"))              // false

  let parts = idna.split("www.orders.cafe.qc.ca")
  print(parts.before)                              // www.orders
  print(parts.registrable)                         // cafe.qc.ca
  print(parts.suffix)                              // qc.ca

  // Companies add names too: each cafe.github.io belongs to somebody else.
  print(idna.registrable("cafe.github.io"))        // cafe.github.io
  print(idna.suffixes().registries_only().registrable("cafe.github.io"))    // github.io
}
```

| Function | What it gives |
|---|---|
| `idna.registrable(name)` | the registered part. `Invalid` for a suffix itself (`qc.ca`) and for an address (`192.0.2.1`) |
| `idna.public_suffix(name)` | the suffix |
| `idna.split(name)` | `Parts`: `before`, `registrable`, `suffix`, `is_listed` (a rule of the list says so), `is_private` (a company's suffix) |
| `idna.same_site(a, b)` | whether both have the same registered part. False for a wrong name |
| `idna.suffixes()` | the list inside: a `SuffixList`, with the same functions (`registrable`, `suffix`, `parts`, `same_site`), its `version`, and `registries_only()` |
| `idna.suffix_list(text)` | a `SuffixList` from the text of the list |

The answer comes in the letters you gave: `www.café.ca` gives `café.ca`.

The list changes every week. The one inside is as old as this package: `idna.suffixes().version`. A program that runs for years can download a new one from time to time and keep it:

```binx
import fs
import idna

fn main() -> ! {
  let list = idna.suffix_list(fs.read("public_suffix_list.dat"))
  print(list.registrable("www.cafe.qc.ca"))
}
```

## Rules

`to_ascii` takes the rules for looking a name up. Other uses have other rules, by name:

| Profile | For | What it does |
|---|---|---|
| `"lookup"` | hosts (what `idna.to_ascii` uses) | every check; a dot at the end is fine |
| `"browser"` | addresses of pages, as browsers read them | hyphens anywhere, `_` and other signs that an address may have, any length |
| `"strict"` | the standard with nothing left out | as `"lookup"`, and no dot at the end |
| `"registration"` | names somebody wants to register | as `"strict"`, and refuses a name not written as the DNS has it (`Café.ca`) |
| `"punycode"` | to look at a name | no rule: only `xn--` and back |

Each setting gives new rules, so they chain:

```binx
import idna

fn main() -> ! {
  // Names such as _dmarc.café.ca, which hold settings for mail.
  let records = idna.rules("lookup").allowing("_")
  print(records.to_ascii("_dmarc.café.ca"))                  // _dmarc.xn--caf-dma.ca

  print(idna.rules("browser").to_ascii("my_café.example"))   // xn--my_caf-gva.example
  print(idna.rules("punycode").to_unicode("xn--caf-dma.ca"))    // café.ca
}
```

| Setting | What it does |
|---|---|
| `signs("host")` | signs of ASCII a name may have: `"host"` (a-z, 0-9, hyphens), `"url"` (all but those that mean something in an address, such as `/` and `@`), `"any"` |
| `allowing("_")`, `forbidding("+")` | some more, or some less |
| `hyphens("strict")` | `"strict"`: not first, not last, not third and fourth. `"inside"`: not first or last. `"everywhere"` |
| `lengths("root-dot")` | what `to_ascii` checks: `"strict"` (63 for a label, 253 in all, nothing empty), `"root-dot"` (the same, and a dot at the end is fine), `"any"` |
| `check_joiners(true)` | invisible joiners, only where they change how letters look |
| `check_direction(true)` | names from right to left (RFC 5893) |
| `keep_bad_punycode()` | a label with `xn--` that isn't punycode stays as it is |
| `already_mapped()` | refuses a name that isn't written as the DNS has it |
| `without_leading_dots()` | leaves out dots at the beginning |
| `transitional()` | the rules of 2003: `ß` becomes `ss`. No browser does it any more |
| `max_label(1000)` | the most characters in one label. Punycode takes a time that grows with the square of it |

Rules have `to_ascii`, `to_unicode` and `read`, as above, and `ascii(name)`: `to_ascii` that never fails, with its problems.

## Compared with Go and Rust

Go: `golang.org/x/net/idna` and `x/net/publicsuffix`. Rust: the crates `idna`, `publicsuffix`, `psl` and `unicode-security`.

| | Go | Rust | this package |
|---|---|---|---|
| To ASCII and back (UTS #46) | ✅ | ✅ | ✅ |
| Unicode's version | 17, with Go 1.27 | 18 | 18 |
| Signs, hyphens, lengths, joiners, direction | ✅ settings | ✅ joiners and direction always checked | ✅ settings |
| Hyphens counted in characters, as the standard says | ❌ in bytes | ✅ | ✅ |
| Your own signs (`_`) | ❌ all or none | ✅ | ✅ |
| Names for registration | ✅ | ❌ | ✅ |
| Transitional | ✅ | ✅ old API | ✅ |
| Keeps bad punycode | ❌ | ❌ | ✅ |
| Leaves out leading dots | ✅ | ❌ | ✅ |
| Punycode alone | ✅ as a profile | ✅ | ✅ |
| Which rule was broken | ❌ a code inside the message | ❌ | ✅ and in which label |
| All the problems of a name | ❌ | ❌ | ✅ |
| A name to show, with your rule | ❌ | ✅ | ✅ and one ready |
| Alphabets, mixing, look-alikes (UTS #39) | ❌ | ✅ `unicode-security` | ✅ |
| Suffix, registered part | ✅ | ✅ | ✅ |
| Company suffixes apart | ✅ | ✅ | ✅ and can be left out |
| `Cafe.QC.CA` asked of the list | ❌ `QC.CA` | ❌ `QC.CA` | ✅ |
| A newer suffix list while it runs | ❌ | ✅ `publicsuffix` | ✅ |
| `cafe.公司.cn` asked of the list, in letters | ❌ a wrong answer | ✅ | ✅ |

## Speed

On an Apple M1, December 2026, with other work running on the computer (load 5 to 9). `bench/run.sh` ran the BinX, Go 1.27 and Rust 1.100 programs in turns, four times, and this is the best of each, in ns for one name. "Tuned" is BinX with `--unchecked`. The fastest is in bold.

| | BinX | BinX, tuned | Go | Rust |
|---|---|---|---|---|
| to ASCII, `orders.cafe.qc.ca` | 45 | **40** | 255 | 41 |
| to ASCII, `Orders.Cafe.QC.ca` | 65 | **60** | 338 | 179 |
| to ASCII, `crème-brûlée.example` | 385 | 365 | 428 | **262** |
| to ASCII, `пример.испытание` and others | 575 | 520 | 592 | **368** |
| to letters, `xn--caf-dma.example` | 525 | 485 | 512 | **232** |
| to letters, other alphabets | 720 | 650 | 877 | **370** |
| registered part | 175 | 165 | 124 | **20** |
| skeleton | 875 | 1020 | - | **689** |

- **Names in ASCII**, nearly all of them, are as fast as Rust's and five times faster than Go's.
- **Other names** are about as fast as Go's, or faster, and slower than Rust's.
- **The registered part** is slower than in both. Here the name is checked and put in small letters first. Go's and `psl` take it as it is, so `Cafe.QC.CA` gives them a wrong answer.

A program carries only the tables it uses. An empty one is 136 KB. With `to_ascii` it's 498 KB, with `display` 680 KB, and with the public suffix list 913 KB.

## Limits

- **Bytes that aren't text**: a visitor's text (`req.body`) may hold some. A name with one is refused with `Invalid`.
- **Unicode 18.** Characters that come later are refused until this package has them.
- **IDNA2008's own list of letters** isn't checked: `☕.example` is right for UTS #46, for browsers, and here. Most registries refuse it. Go and Rust do the same as this package.
- **`looks_like` compares letters, not pictures.** It uses Unicode's list, which knows single letters and a few pairs (`rn` and `m`). In names from right to left, it doesn't look at the order in which a screen shows them (Unicode's *bidiSkeleton*). And it doesn't find `cafe-montreal` in `cafe-montreal-support`.
- **Digits of several alphabets in one name** don't get a warning of their own.
- **`display` isn't exactly what a browser does.** Each one has rules of its own, which change. Chrome also compares with a list of well-known sites.
- **Words in Icelandic with `þ` and in Turkish with `ı`** may be shown as `xn--`, because these letters pass for `p` and `i`. Use `display_when` if your readers write them.
- **The suffix list inside gets old.** It changes every week. See [above](#who-registered-a-name).
- **The path and the mailbox** aren't names: only give what stands between `//` and `/`, or after the `@`.

## Why the suffix list is in this package

Go and Rust have it apart. Here it needs the other half: a name must be in small ASCII letters before anybody can look it up in the list, and forgetting that is the usual mistake. A program that doesn't use the list doesn't carry it, so it costs nothing to have it here.

## License

[Apache License, Version 2.0](LICENSE). The tables come from Unicode and from the public suffix list, under licenses of their own: [NOTICE](NOTICE) says which.
