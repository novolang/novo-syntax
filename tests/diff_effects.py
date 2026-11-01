#!/usr/bin/env python3
"""diff_effects.py — compare the effect rows this package computes with
`novo parse --effects`.

  tests/diff_effects.py LIST STDLIB_ROWS PRELUDE_ROWS EFFECT_ROWS

LIST is one path per line.  For each file the compiler gives rows for, the
`Effects` section (a row per function and method with its declared and
inferred set) and the `Diags` section (E3001, E3003 and E3008, with position
and label) are compared as sets of lines.  A file the compiler refuses is
skipped.  Prints the counts of files that agree and, for every file that
does not, the lines that differ.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def oracle(path):
    out = subprocess.run(["novo", "parse", "--effects", path], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return out.stdout


def sections(text):
    """Rows and diags as sets of lines, from one `Effects`/`Diags` dump."""
    rows, diags, cur = set(), set(), None
    for line in text.splitlines():
        if line.startswith("Effects "):
            cur = rows
        elif line.startswith("Diags "):
            cur = diags
        elif cur is not None and line.strip():
            cur.add(line.strip())
    return rows, diags


def mine_all(lst, sigs, prelude, effects):
    out = subprocess.run(["novo", "run", "tests/effects_tool.nv", "--", sigs, prelude, effects, lst],
                         capture_output=True, text=True)
    per, cur = {}, None
    for line in out.stdout.splitlines():
        if line.startswith("FILE "):
            cur = line[5:]
            per[cur] = []
        elif cur is not None:
            per[cur].append(line)
    return per


def main():
    lst, sigs, prelude, effects = sys.argv[1:5]
    files = [l.strip() for l in open(lst) if l.strip()]
    with ThreadPoolExecutor(8) as pool:
        theirs = dict(zip(files, pool.map(oracle, files)))
    keep = [f for f in files if theirs[f] is not None]
    open("/tmp/diff_effects.list", "w").write("\n".join(keep) + "\n")
    mine = mine_all("/tmp/diff_effects.list", sigs, prelude, effects)
    agree = rows_total = 0
    bad = []
    for f in keep:
        tr, td = sections(theirs[f])
        mr, md = sections("\n".join(mine.get(f, [])))
        rows_total += len(tr)
        if tr == mr and td == md:
            agree += 1
        else:
            bad.append((f, sorted(tr - mr), sorted(mr - tr), sorted(td - md), sorted(md - td)))
    for f, a, b, c, d in bad:
        print("DIFF", f)
        for x in a: print("   compiler row  ", x)
        for x in b: print("   package row   ", x)
        for x in c: print("   compiler diag ", x)
        for x in d: print("   package diag  ", x)
    print("files %d  refused by the compiler %d  compared %d  agree %d  differ %d  rows %d" %
          (len(files), len(files) - len(keep), len(keep), agree, len(bad), rows_total))


main()
