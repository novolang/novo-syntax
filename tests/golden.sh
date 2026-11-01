#!/usr/bin/env bash
# tests/golden.sh — rewrite the golden dump of each named fixture.
#
#   bash tests/golden.sh exprs stmts ...
#
# A golden is the text `treedump` makes of the fixture's tree, then a
# FAULT line for each fault.  Review a golden by hand, and for the
# fixtures the compiler accepts, check it with tests/diff_corpus.py,
# before committing it.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
for name in "$@"; do
  echo "$PWD/tests/fixtures/$name.src" > "${TMPDIR:-/tmp}/golden-list.txt"
  novo run tests/dump_tool.nv -- "${TMPDIR:-/tmp}/golden-list.txt" 2>/dev/null \
    | tail -n +2 > "tests/fixtures/$name.golden"
  echo "wrote tests/fixtures/$name.golden"
done
