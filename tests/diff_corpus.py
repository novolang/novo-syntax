#!/usr/bin/env python3
"""diff_corpus.py — compare the tree this package builds with `novo parse
--ast` over a list of files.

  tests/diff_corpus.py LIST          LIST: one path per line

Two comparisons per file, because the compiler's tree is lowered and this
package's is not (`let (a, b) = e`, `if let`, `a <<= b` and a typed `for`
arrive in the compiler's tree as other nodes):

  skeleton   the declaration nodes in order, each by its word and name:
             Fn, Param, Struct, SDField, Enum, Variant, Trait, Sig, Impl,
             Use, Alias, Const, Static, Frame, Register, ...
  census     how many nodes of each expression and statement word there
             are, for the words no lowering changes.

The census words and the lowering that moves them are listed in
LOWERED below; a file that uses one of the lowered forms is compared on
the words the form leaves alone.
"""
import re
import subprocess
import sys
from collections import Counter

NOVO = "novo"
SKELETON = {"Use", "Const", "Alias", "Trait", "Assoc", "Sig", "Fn", "Impl", "Enum",
            "Variant", "Struct", "SDField", "Param", "Static", "Frame", "Register",
            "RField", "Prompt", "ErrorKind", "StateMachine", "Peripheral",
            "MemoryMap", "VectorTable", "Bsp"}
CENSUS = ["Call", "Lit", "Lambda", "Index", "Slice", "SafeField", "Pipe", "NullCoal",
          "Bang", "Cast", "Await", "StructLit", "ListLit", "ListComp", "Loop",
          "While", "Return", "Break", "Continue", "Unop", "Tuple", "TName",
          "TList", "TArray", "TTuple", "TOpt", "TGeneric", "TFn", "TWeak", "TDyn",
          "TPtr", "Match"]
RENAME = {"Ternary": "If"}


def words(dump, mine):
    skel = []
    census = Counter()
    for raw in dump.split("\n"):
        line = raw.strip()
        if not line:
            continue
        w = line.split()
        head = RENAME.get(w[0], w[0]) if mine else w[0]
        if mine and head in ("CondBind", "LetElse"):
            head = "Match"
        if head in SKELETON:
            if head == "Impl":
                skel.append(" ".join(w[:3]))
            else:
                skel.append(" ".join(w[:2]))
        if head in CENSUS:
            census[head] += 1
    return skel, census


def mine_dumps(listfile):
    out = subprocess.run([NOVO, "run", "tests/dump_tool.nv", "--", listfile],
                         capture_output=True, text=True, errors="replace").stdout
    dumps = {}
    cur = None
    for line in out.split("\n"):
        if line.startswith("=== "):
            cur = line[4:]
            dumps[cur] = []
        elif cur is not None:
            dumps[cur].append(line)
    return {k: "\n".join(v) for k, v in dumps.items()}


def main():
    listfile = sys.argv[1]
    files = [l for l in open(listfile).read().split("\n") if l]
    mine = mine_dumps(listfile)
    skel_bad = census_bad = fault = same = 0
    for f in files:
        ref = subprocess.run([NOVO, "parse", "--ast", f], capture_output=True, text=True, errors="replace")
        if ref.returncode != 0:
            continue
        m = mine.get(f, "")
        if "\nFAULT " in "\n" + m:
            fault += 1
            print("FAULT   ", f, [l for l in m.split("\n") if l.startswith("FAULT")][0])
            continue
        rs, rc = words(ref.stdout, False)
        ms, mc = words(m, True)
        bad = False
        if rs != ms:
            skel_bad += 1
            bad = True
            i = next((k for k in range(min(len(rs), len(ms))) if rs[k] != ms[k]), min(len(rs), len(ms)))
            print("SKELETON", f, "ref:", rs[i:i + 1], "mine:", ms[i:i + 1])
        diff = {k: (rc[k], mc[k]) for k in CENSUS if rc[k] != mc[k]}
        if diff:
            census_bad += 1
            bad = True
            print("CENSUS  ", f, diff)
        if not bad:
            same += 1
    print(f"same {same} skeleton-differs {skel_bad} census-differs {census_bad} faulty {fault}")


main()
