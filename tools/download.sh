#!/bin/sh
# Gets the files that the tables are made of, in tools/data (not kept in git),
# and makes the tables again:
#
#   tools/download.sh            everything, for a new version of Unicode
#   tools/download.sh suffixes   the public suffix list only, which changes every week
set -eu
cd "$(dirname "$0")/.."
unicode=18.0.0
data=tools/data
mkdir -p "$data"

get() {
  curl --fail --silent --show-error --output "$data/$1" "$2"
}

get public_suffix_list.dat https://publicsuffix.org/list/public_suffix_list.dat
get psl_tests.txt https://raw.githubusercontent.com/publicsuffix/list/main/tests/tests.txt
python3 -I tools/suffixes.py "$data/public_suffix_list.dat" > tables/suffixes.bx
cp "$data/psl_tests.txt" tests/data/

if [ "${1:-all}" != suffixes ]; then
  from=https://www.unicode.org/Public/$unicode
  for file in IdnaMappingTable IdnaTestV2; do
    get "$file.txt" "$from/idna/$file.txt"
  done
  for file in confusables IdentifierStatus; do
    get "$file.txt" "$from/security/$file.txt"
  done
  for file in UnicodeData Scripts ScriptExtensions DerivedCoreProperties DerivedNormalizationProps PropertyValueAliases; do
    get "$file.txt" "$from/ucd/$file.txt"
  done
  for file in DerivedBidiClass DerivedJoiningType; do
    get "$file.txt" "$from/ucd/extracted/$file.txt"
  done
  python3 -I tools/names.py "$data" > tables/names.bx
  python3 -I tools/looks.py "$data" > tables/looks.bx
  python3 -I tools/check.py "$data" > tests/data/characters.txt
  cp "$data/IdnaTestV2.txt" tests/data/
fi
binx fmt tables
