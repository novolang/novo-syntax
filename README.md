# novo-syntax

novo-lang's own front end, as a library. The grammar is the one in
novo-lang's language specification, `SPEC.md`, and the authority for every
answer here is the compiler in the
[novo-lang repository](https://github.com/klhjensen/novo). Nothing in this
package opens a file. Source arrives as a string the caller already holds,
and every answer is a value.

The package has these layers, each its own module. `nsytoken` and `nsylex` are
the lexer and the types it produces. `nsyast` is the syntax tree's types and the
functions on them, `nsyparse` the parser, `nsyprint` the printer, `nsydump` a text
form of the tree, and `nsyvisit` the walker, the rewriter and the child lists.
`nsycheck` resolves names, `nsyeffect` computes the effect row of every function,
and `nsyquery` answers the questions an editor asks.

## What it is

A **lexer** turns source text into a list of **tokens**. A token here carries
no text of its own. It carries a **span**, a half-open byte range
`{ start, stop }` into the source the caller holds. An **`NsySource`** is that
text paired with a line table, built once, so a span can be turned into a line
and a column.

novo-lang's layout is **indentation-sensitive**, which means the lexer emits
tokens the author did not type: a NEWLINE at the end of a logical line, an
INDENT when a block opens and a DEDENT when it closes. It also suppresses
newlines inside brackets, allows a block lambda to escape that suppression, and
continues a line that begins with an operator. Those rules are what the
language's layout is.

A **parser** turns the tokens into a tree. It reads the whole grammar, the
embedded declarations (`register`, `memory_map`, `bsp` and the others) included,
and it never answers "no tree". A file being typed is broken most of the time it
is looked at, so a fault is recorded, the statement or declaration it broke
becomes an error node covering the lines that were skipped, and parsing goes on
at the next line. The result is the tree and the list of faults.

The tree is the program **as written**. The compiler's own tree is lowered:
`let (a, b) = e` arrives in it as a temporary and two field reads, `if let` as a
two-arm `match`, and `a <<= b` as `a = a << b`. A formatter or an outline
cannot work from that, so here each of those has a node of its own.

A **printer** turns a tree back into source. Its criterion is not that the text
looks tidy but that parsing it gives the tree that was printed. It parenthesises
a child that binds more loosely than its place allows, prints a literal from the
source the node's span covers, and prints an error node as the source it covers.

**Trivia** are comments and runs of blank lines. In this package they are
tokens, in source order, with spans, rather than being skipped. A lexical
mistake is a token too, so a bad escape halfway down a file does not cost the
tokens below it.

## Install

```
novo pkg add novo-syntax
```

## Example

```novo
use nsytoken
use nsylex

fn main() [io]
    // Pair the source text with its line table. Every span indexes into it.
    let src = nsytoken.source("fn main() [io]\n    println(\"hi\")  // greet\n")

    // Lex the whole file. Comments and blank lines are tokens in this list.
    let toks = nsylex.lex(src)

    // Print each token that was typed, with the text its span covers.
    for t in nsytoken.without_trivia(toks)
        if not nsytoken.is_layout(t)
            println("${nsytoken.kind_name(t.kind)} ${nsytoken.slice(src, t.span)}")
```

The parser takes the same source and answers the tree:

```novo
use nsytoken
use nsyparse
use nsyast

fn main() [io]
    let src = nsytoken.source("pub fn add(a: Int, b: Int) -> Int\n    a + b\n")
    let result = nsyparse.parse(src)
    for d in result.tree.decls
        println("${nsyast.decl_kind_name(d)} ${nsyast.decl_name(d)}")
    println("clean: ${nsyparse.is_clean(result)}")
```

Names and effects take the parse and a table, here an empty one:

```novo
use nsytoken
use nsyparse
use nsycheck
use nsyeffect

fn main() [io]
    let src = nsytoken.source("fn shout(s: Str)\n    println(s)\n")
    let tree = nsyparse.parse(src).tree
    let res = nsycheck.resolve(src, tree, nsycheck.empty_table())
    for r in nsyeffect.rows_of(src, tree, res).rows
        println("${r.name} ${nsyeffect.row_text(r.inferred)}")
```

Build and test with `novo pkg build` and `novo test tests`.

## What the package contains

| Module | Contents |
| --- | --- |
| `nsytoken` | The span, the source with its line table, the keyword and punctuation tables, the trivia kinds, the lexical faults, the token itself, and the decoders for string escapes. |
| `nsylex` | The lexer as a value. Feed it bytes and drain the tokens they completed, or lex a whole file in one call. |
| `nsyparse` | The parser: `parse` for a source, `parse_tokens` for a stream the caller already has, `parse_expr`, `parse_type` and `parse_hole` for one construct, the faults it records, and the recovery points an editor re-parses from. |
| `nsyprint` | The printer: `to_source` for a file, `print_tree`, `print_decl`, `print_stmt`, `print_expr`, `print_type` and `print_pat` into a `str.builder` the caller owns, and `print_signature` for a hover. |
| `nsyvisit` | The walker: a trait `NsyVisitor[e]` whose hooks default to descending and recording nothing, and `walk_tree`, `walk_decl`, `walk_stmts`, `walk_stmt`, `walk_expr`, `walk_pat` and `walk_type`. Every identifier is reported with its role. The rewriter: a trait `NsyRewriter[e]` and `rewrite_tree`, `rewrite_decl`, `rewrite_stmts`, `rewrite_stmt`, `rewrite_expr`, `rewrite_pat` and `rewrite_type`. The children of a node as lists: `expr_children`, `stmt_children` and `decl_bodies`. |
| `nsycheck` | Name resolution. `NsySigTable`, the symbols a project and its libraries declare, which the caller builds with `table_of_tree`, `table_from`, `table_merge` and `table_add`; `resolve`, which binds every name in a file to the declaration it names and lists the faults; `binding_at` and `references_at`; and `prelude_names`. |
| `nsyeffect` | The effect row of every function. `rows_of` answers, for each function and method, the clause it wrote and the row its body costs, with the faults; `row_of` and `row_at` find one; `union`, `difference`, `holds`, `within` and `row_text` are the algebra of labels; `check_budget` and `discharges` answer the two questions a layer rule asks. |
| `nsyquery` | The editor's questions. `path_at`, `node_at`, `token_at`, `enclosing_fn`, `enclosing_decl` and `enclosing_body` say what is at an offset; `place_at` says what can be written there; `outline`, `fold_ranges` and `selection_ranges` summarise a file; `definitions`, `references`, `definition_at` and `rename_spans` read a resolution; `doc_comment`, `doc_text` and `doc_examples` read the comment above a declaration. |
| `nsydump` | The tree as indented text in the line format of `novo parse --ast`, for tests and for comparing with the compiler. |
| `nsyast` | The syntax tree as types, with a span on every node. It records the program as written, so `let (a, b) = e`, `if let` and `a <<= b` have nodes of their own. Beside the types: the effect words, the operator spellings and binding levels, the key an impl is filed under, and the accessors that answer one fact about any declaration. |

## How to choose an entry point

**A tool that reads a whole file calls `nsylex.lex`.** It is the same machine
as `feed` followed by `finish`, over a source the caller already holds.

**A tool that re-reads a file on every keystroke uses the lexer as a value.**
`nsylex.new` starts one, `feed` takes the next run of bytes and answers a new
lexer and the tokens that run completed, and `finish` closes the file.
`nsylex.needs_more` says whether the input so far ended mid-construct, which is
the question a read-eval loop asks. `nsylex.relex_from` and `nsylex.splice` are
how an edit is applied to a token list without re-lexing the whole file.

A token that touches the end of a chunk is not complete, because the next
chunk may continue it: `b` may become `b2`, `>` may become `>>`, and a string
may close. Such a token waits in the lexer's `carry` until more input arrives
or `finish` says none will. Feeding a file in any pieces answers the same
tokens, with the same absolute spans, as lexing it whole.

**A tool that reads a file calls `nsyparse.parse`.** It lexes, parses, and
answers an `NsyParseResult`: the `tree` and the `faults`. `nsyparse.is_clean`
says there was none. A caller that holds the tokens already, because it edits a
file and re-lexes part of it, calls `parse_tokens` and passes them with the
trivia in.

**A tool that wants one construct calls `parse_expr` or `parse_type`**, with the
tokens of just that text. `parse_hole` reads the expression inside an
interpolation from the tokens the lexer already holds for it.

**A tool that shows a fault calls `nsyparse.fault_message`** for a one-line
description. A fault names the token the parser was at, and `resumed_at` is the
span of source that was skipped to get back to a place parsing could continue.

**A tool that writes a tree back calls `nsyprint.to_source`**, with the source the
tree was parsed from, because a literal is printed from its span. A tree built
by hand has spans that lie outside the source, and its literals are rendered from
their values. `nsyprint.canonical` is the one style: four spaces, one blank line
between declarations.

**A tool that analyses a tree implements `nsyvisit.NsyVisitor[e]`** and overrides
the hooks it cares about. `enter_*` answers whether to descend, so an outline
refuses a function body and a search stops once it has its answer. The walk is
effect polymorphic: a visitor that writes diagnostics is charged `[io]` and a
counter is charged nothing. A name is reported with its role (`NsyRoleDefine`,
`NsyRoleBind`, `NsyRoleUse`, `NsyRoleType`, `NsyRoleMember`, `NsyRoleModule`,
`NsyRoleArgLabel`) and with the span of the node that carries it.

**A tool that maps a tree implements `nsyvisit.NsyRewriter[e]`.** Each method
answers the node to put in place of the one it was given; the default answers it
unchanged, and the rewrite still descends into it. Children are rewritten before
the parent is offered. Every rebuilt node keeps its span.

**A tool that needs to know what a name means calls `nsycheck.resolve`** with the
tree and a table. The table is an argument: `table_of_tree` makes the part that
comes from source, one call per file, and a caller that has the standard library's
signatures from its own compiler makes the rest with `table_from`. A caller with
neither passes `empty_table()` and gets everything the file declares, and a fault
for each name it cannot find. A fault does not stop the walk. `binding_at` and
`references_at` answer by offset.

**A tool that needs the effects a function performs calls `nsyeffect.rows_of`**
with the resolution. The standard library's rows are the `effects` of the symbols in
the table, so a library that gains an effect changes the answer without a new
version of this package. `check_budget` is the arithmetic of a layer rule, with
the budget as an argument.

**An editor calls `nsyquery`.** `place_at` reads the tokens and not the tree,
because the offset a completion fires at is in a file that does not parse.

## The rules a user needs

1. **A token carries a span, not text.** `nsytoken.slice` turns a span into a
   string against the source it came from. A span from one `NsySource` means
   nothing against another.
2. **A span is half-open.** `start` is the first byte and `stop` is one past the
   last. An empty span has `start == stop`, which is what an insertion point is
   and what a zero-width layout token gets.
3. **Comments and blank lines are in the token stream.** Use
   `nsytoken.without_trivia` for a list without them. A formatter reads them
   from the stream, and there is nothing to re-scan.
4. **A lexical mistake is a token, not a stop.** `NsyTkFault` sits at the span
   that went wrong and lexing continues. `nsytoken.faults` collects them,
   including those inside an interpolation.
5. **The lexer emits tokens nobody typed.** NEWLINE, INDENT and DEDENT are what
   the language's layout is, and any assertion about the stream has to account
   for them. A NEWLINE sits on the `\n` byte that ended its line. Language
   specification, section 2.
6. **An interpolation hole carries its own tokens.** `"a${b + 1}"` has a literal
   segment and a hole segment, and the hole holds the tokens of `b + 1` with
   spans in the file's coordinates.
7. **A string's value is decoded on request.** The token keeps the source
   spelling of each literal run. `nsytoken.str_value` and
   `nsytoken.unescape_into` apply the escapes, and a triple-quoted string also
   loses the indentation its lines share.
8. **A hexadecimal, octal or binary literal is a bit pattern.**
   `0xFFFFFFFFFFFFFFFF` is -1, and a literal wider than 64 bits is a fault.
   The bare 2^63 is its own token, legal only under a unary minus.
9. **`Vec[`, `Deque[`, `String[` and `Map[` are an identifier and a bracket.**
   The compiler's token dump joins them into one token named FAMILY_OPEN. Here
   the two tokens touch, and a parser joins them by their spans.

10. **A parse never answers no tree.** A fault is recorded, an error node
    (`NsyExError`, `NsyStError`, `NsyDcError`, `NsyPaError`, `NsyTyError`)
    stands where the construct was, and the faults carry what went wrong. An
    error node carries nothing: the fault list is the one place that says why.
11. **The tree is the written form.** `NsyStLetTuple`, `NsyStLetElse`,
    `NsyCondBind`, `NsyExTernary` (the one-line `if`), `NsyExParen` and the
    compound assignment operators are nodes, where the compiler's tree has
    lowered them. The keyword spelling of `and` and `&&`, `or` and `||`, and
    `not` and `!`, is read from the node's span.
12. **A missing effect clause and an empty one are different.** `NsyEffects`
    says whether the brackets were written, because `fn go() []` asserts the
    function is pure and `fn go()` asks for inference.
13. **A comparison is not associative, as in the compiler.** `a < b < c` is a
    fault, and so is `a .. b .. c`.

14. **A printed tree parses back to itself.** `parse(print(t))` equals `t`, node
    for node, and printing that tree gives the same text again.

15. **A name after a `.` whose receiver is a value is not resolved.** `p.x` and
    `s.trim()` need the receiver's type, which is the compiler's. A module
    (`str.trim`), an enum (`Color.Red`) and the fields of a struct literal or a
    struct pattern are resolved, because a name decides them.
16. **A method call is charged the methods of that name and that many
    arguments.** When the receiver's type would pick one of them, the compiler's
    row can be smaller than the one here.
17. **A module is known by the last segment of its path,** except for the
    dotted modules of the device layers (`core.rt`, `hal.uart`), which keep their
    path. `use std.str` makes `str`.

## What is not included

- **Type checking.** Inference, trait selection, monomorphisation and the
  error-type bound belong to the compiler. A package that did half of them would
  be a second authority saying something slightly different from `novo build`.
  Resolution stops at the names a name decides; the members of a value, the type
  of an expression and the method a call lands on are not answered.
- **The standard library's signatures and effect rows.** They change with each
  release of the compiler, so they are the caller's, in the table. Nothing is
  baked in. A name the table lacks is reported unknown.
- **The checks the compiler makes inside its grammar actions.** A struct with no
  fields, a member whose default is written twice, a board device line with the
  wrong words, and the sizes of an embedded declaration are accepted here.
  These checks are **NOT IMPLEMENTED**. The parser reads more than the compiler's
  does: a trailing comma is accepted in every bracketed list, and a declaration
  without its block is a declaration.
- **Error codes.** This package mints no `E1002`-style identifiers. The compiler
  owns that namespace.
- **Comments in the printed text.** Comments and blank-line runs are tokens, and
  the printer takes the tree alone, so a comment does not survive being printed.
  Printing a file for any purpose that must keep its comments is not what this
  release does.
- **Blank lines inside brackets.** A newline inside a bracket is suppressed, so
  a blank line there is not reported as trivia. A comment there is.
- **A file reader.** A caller that has a path reads it. There is deliberately no
  `lex_from<S: Read[e]>` entry point either: a span is a byte range into source
  the caller holds, so a caller that streamed bytes past this package and did
  not keep them could not resolve a single token it got back.
- **Dependencies.** The lexer is a hand-written character machine, not a pattern
  set, so no regular-expression engine is needed.
- **Running on a microcontroller.** A lexer allocates a token list, a stack for
  the indentation and a string for each decoded literal, and `str.builder`,
  which the decoders write through, is not available on a device with no heap
  allocator.

## Related packages

- `std.str` in the standard library holds the `str.builder` handle that
  `nsytoken.unescape_into` and `nsytoken.escape_into` append into.

## Tests

```bash
novo test tests/nsytoken_tests.nv        # spans, the keyword and punctuation tables, trivia
novo test tests/nsytoken_edge_tests.nv   # every punctuation, escape and string value
novo test tests/nsylex_tests.nv          # the layout contract, and the lexer as a value
novo test tests/nsylex_edge_tests.nv     # numbers, strings, comments, faults, pieces, re-lexing
novo test tests/nsyast_tests.nv          # the tree's functions, over values built by hand
novo test tests/nsyparse_tests.nv        # the parser, against fixtures with golden trees
novo test tests/nsyprint_tests.nv        # the printer, by round trip over the same fixtures
novo test tests/nsyvisit_tests.nv        # the walker, the rewriter and the child lists
novo test tests/nsycheck_tests.nv        # tables, resolution, use, faults
novo test tests/nsyeffect_tests.nv       # rows, the label algebra, faults, budgets
novo test tests/nsyquery_tests.nv        # paths, places, outline, names, doc comments
```

The vectors in the first and third suites are the reference front end's own. The
reserved-word table is the compiler lexer's keyword table word for word, and the
punctuation table is its operator rules in longest-match order. The layout
assertions are the ones the differential harness already makes against the
compiler, restated over this package's stream with the trivia filtered out. The
token stream was also compared name for name with `novo parse --tokens` over the
repository's `.nv` files, whole and fed in seven-byte pieces.

`novo run tests/roundtrip_tool.nv -- LIST` parses, prints and parses again each
file in the list and compares the two trees by their `nsydump` text.

Each fixture under `tests/fixtures` is a source file (`.src`) with a `.golden`
beside it: the text `nsydump` makes of its tree, then a line for each fault.
`bash tests/golden.sh NAME` rewrites one. The fixtures the compiler accepts were
compared with `novo parse --ast`, and so was the rest of the repository:
`python3 tests/diff_corpus.py LIST` compares, for each file in the list, the
declarations in order (each by its word and name) and the count of each
expression and statement word the compiler's lowering leaves alone.

Three more comparisons use the compiler as the oracle. `tests/check_tool.nv`
resolves a list of files against the compiler's own signature and prelude tables
(`novo parse --types=stdlib` and `--types=prelude`) and prints the names it does
not find; `tests/diff_names.py` renames one use in each file to a name nothing
declares, and asks the compiler and this package whether they notice;
`tests/diff_effects.py` compares the rows `rows_of` computes with
`novo parse --effects`, row for row and diagnostic for diagnostic.

## Licence

Apache-2.0. See `LICENSE`.

<!-- docs/writing-a-readme.md is the style guide for this page. -->
