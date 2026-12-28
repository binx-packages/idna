#!/bin/sh
# Makes the names and what Go and Rust answer: tools/compare/run.sh. Go's newest
# tables of Unicode need Go 1.27.
set -eu
cd "$(dirname "$0")"
names=../../../tests/data/names.txt
python3 -I names.py ../data/public_suffix_list.dat > ../../tests/data/names.txt
(cd go && GOTOOLCHAIN=go1.27.0 go run . $names > ../../../tests/data/go.txt)
(cd rust && cargo run --release --quiet -- $names ../../data/public_suffix_list.dat > ../../../tests/data/rust.txt)
