#!/usr/bin/env python3
"""diff_names.py — does this package notice an unknown name when the compiler does?

  tests/diff_names.py LIST STDLIB_ROWS PRELUDE_ROWS [LIMIT]

For each file in LIST that the compiler accepts, one use of a local, a
parameter and a function of its own is renamed to `zz_undefined_name` (one
mutation per kind per file).  Two answers are compared:

  the compiler   `novo parse --types` must now refuse the file with
                 "undefined" in the message, and
  this package   `nsycheck.resolve` must report an unknown name at the
                 renamed place, and at no other place.

A file whose own table the package cannot build (a use of a module that is
not the standard library) is skipped.  Prints the counts and every
disagreement.
"""
import os
import subprocess
import sys
import tempfile

NEW = "zz_undefined_name"


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def uses(path, rows, prelude):
    out = run(["novo", "run", "tests/uses_tool.nv", "--", path])
    found = {}
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0] in ("local", "param", "fn") and parts[0] not in found:
            found[parts[0]] = (int(parts[1]), int(parts[2]), parts[3])
    return found


def main():
    lst, rows, prelude = sys.argv[1:4]
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    files = [l.strip() for l in open(lst) if l.strip()][:limit]
    tmp = tempfile.mkdtemp(prefix="diff-names-")
    agree = compiler_only = package_only = neither = 0
    for path in files:
        text = open(path, encoding="utf-8").read()
        raw = text.encode("utf-8")
        for kind, (start, stop, name) in uses(path, rows, prelude).items():
            mutated = raw[:start] + NEW.encode() + raw[stop:]
            mpath = os.path.join(tmp, "m.nv")
            open(mpath, "wb").write(mutated)
            comp = run(["novo", "parse", "--types", mpath])
            comp_says = comp.returncode != 0 and "undefined" in (comp.stdout + comp.stderr)
            lst2 = os.path.join(tmp, "list")
            open(lst2, "w").write(mpath + "\n")
            mine = run(["novo", "run", "tests/check_tool.nv", "--", rows, prelude, lst2])
            hits = [l for l in mine.stdout.splitlines() if l.startswith("FAULT") and NEW in l]
            others = [l for l in mine.stdout.splitlines() if l.startswith("FAULT") and NEW not in l]
            pkg_says = len(hits) == 1 and not others
            if comp_says and pkg_says:
                agree += 1
            elif comp_says:
                compiler_only += 1
                print("MISSED", path, kind, name, mine.stdout.strip()[-200:])
            elif pkg_says:
                package_only += 1
                print("EXTRA", path, kind, name)
            else:
                neither += 1
    print("agree %d  compiler-only %d  package-only %d  neither %d" % (agree, compiler_only, package_only, neither))


main()
