#!/bin/sh
# Runs the package's tests with coverage: ./test.sh [binx test arguments]
#
# Every line must run (100%). tests/data/ holds Unicode's own test, and what Rust and
# Go answer for made-up names (tools/compare makes it).
set -eu
cd "$(dirname "$0")"

binx test --coverage --min 100 "$@"
