# Contributing to idna

Thanks for helping! idna reads and writes internet names in every alphabet, knows which part of a name somebody registered, and finds names that look like others.

## Reporting a problem or an idea

Questions and open-ended ideas go to the [discussions board](https://github.com/orgs/binx-lang/discussions), shared by every BinX repository. For a bug or a concrete change, use the issue forms: they ask for what's needed to act on it (the name, the rules, the answer you expected and who gives it, `binx --version`, your system). Search the issues first; it may already be there. A security problem (a name that stops the program or takes much time, or one that `display` shows and shouldn't) goes to GitHub's private [Report a vulnerability](https://github.com/binx-packages/idna/security/advisories/new) form, never a public issue.

A name that is missing from the public suffix list, or wrong in it, is for [the list's own project](https://github.com/publicsuffix/list).

## Pull requests

Every change comes with a test, and `./test.sh` passes: it runs Unicode's own test, compares with what Rust and Go answer (`tests/data/`), and requires every line of the package to run. The programs that ask Rust and Go are in `tools/compare/`. Format with `binx fmt`, and say what changed in the README. A change that touches speed comes with the numbers of `bench/` before and after.

For anything bigger than a fix, open an issue first. One pull request per change.

## The tables

Nobody edits `tables/` by hand.

- **A newer public suffix list**: `tools/download.sh suffixes`, then `./test.sh`.
- **A new version of Unicode**: change the version in `tools/download.sh`, run it, then `./test.sh`. `tests/tables_test.bx` compares each of the 1,114,112 characters with Unicode's files. `tools/looks.py` has a list of the alphabets of everyday use, from UAX #31, table 5: check that it's still the same.
- **What Go and Rust answer**: `tools/compare/run.sh`.

The functions that do the work on each name are written so that LLVM compiles them: lists are made at the start of a function, never in a loop, and only `push` and `xs[i] = n` change them. A `slice` or a `truncate` there makes a name take twice as long.

Everything else (how to behave, what makes a good change) is in the [BinX contributing guide](https://github.com/binx-lang/compiler/blob/main/CONTRIBUTING.md).

## License of contributions

This repository is licensed under the [Apache License, Version 2.0](LICENSE). By sending a pull request, you agree that your contribution is licensed the same way (section 5 of the license), including its patent grant. Only send code you wrote yourself, or code whose license allows it.
