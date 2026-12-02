# Changelog

## 0.1.3 — 2026-12-02

### Changed

- `nsycheck.binding_at`, `nsytoken.line_index` and `nsytoken.index_at` search with `list.lower_bound_by` in place of their loops, 20 lines. The answers are the same, the last entry that starts at or before the offset, and 0 when none does. Over 3,000 entries the call takes 31 ms for 900,000 lookups where the loop took 41 ms.

## 0.1.2 — 2026-11-30

### Changed

- `nsycheck` calls `list.lower_bound_by` with a lambda in `lower_bound` in place of its hand-written binary search, 8 lines.  The call runs as fast as the search (400,000 lookups over 3,000 symbols).  No signature or answer changes.
- The package declares `novo = ">= 0.26.7"`, the release whose lambda at the call compiles to the same loop.

## 0.1.1 — 2026-11-29

### Changed

- The byte classes of the lexer, the token module, the parser and the
  query module are `ascii.is_digit`, `ascii.is_ident_start`,
  `ascii.is_ident`, `ascii.is_hex_digit` and `ascii.is_upper`, and the
  hex digit values and the upper-case hex digit of an escape are
  `ascii.hex_value` and `ascii.hex_digit`.  The private helpers
  `is_digit`, `is_letter`, `is_hex_digit`, `hex_value`, `is_hex`,
  `hex_val`, `hex_char`, `is_word_start` and `is_name_byte` are removed.
- No signature and no answer of any function changes.
- The package declares `novo = ">= 0.26.3"`.

## 0.1.0 — 2026-11-01

The first release with bodies. All nine layers are implemented: `nsytoken`
and `nsylex` (the lexer), `nsyast` (the tree), `nsyparse`, `nsyprint`,
`nsydump`, `nsyvisit` (the walker, the rewriter, the child lists), `nsycheck`
(name resolution), `nsyeffect` (effect rows) and `nsyquery` (the editor's
questions). Every line under `src/` is covered by the suites in `tests/`, and
the release carries no `todo()` body.

### Added

- `nsytoken.escape_at` and the record `NsyEscape`: the one decoder for a
  string escape. The lexer checks a literal's escapes with it,
  `unescape_into` applies them with it, and a printer can ask how far an
  escape reaches. The interface had no function for this.
- `NsyKwReadonly` and `NsyKwWrapping` in `NsyKeyword`. The compiler's
  lexer produces both as keywords in one position each (`readonly` in
  front of a type, `wrapping` alone on a line), and a token stream
  without them would not match `novo parse --tokens`. `keyword_of`
  answers `None` for both, since neither is reserved.
- `NsyRadixOct` in `NsyRadix`, for `0o17`.
- `NsyLexer` has six more fields (`last_binop`, `cont_pending`,
  `cont_ends_match`, `held`, `blank_from` and `blank_to`), which the
  compiler's lexer keeps as module state and which a lexer that stops
  between two chunks has to carry.

### Changed

- `NsyLexer.at` is the offset of the first byte not yet turned into
  tokens, which is where `carry` starts, and not the offset of the next
  byte a feed will read. A token that touches the end of a chunk is held
  in `carry`.
- `NsyTkInt`'s `digits` span is the digits after the prefix, with any
  separators inside it, since a span cannot skip them.
- `nsytoken.faults` also finds the faults inside interpolation holes.
- `punct_continues_line` answers true for a bare `|`, as the compiler's
  lexer does. The interface said otherwise, and so did one assertion in
  `tests/nsytoken_tests.nv`, which now agrees with the compiler.
- The fixture of `test_comments_are_tokens_not_omissions` in
  `tests/nsylex_tests.nv` expected no NEWLINE for a file that opens with
  comment lines. The compiler emits one at the end of the first comment
  line and one for the `#` comment line, which counts as a code line, so
  the stream is `NEWLINE NEWLINE IDENT NEWLINE EOF`.
- `unescape_into` reads a span that reaches past the end of the source
  as far as the source goes.
- A `\n` that ends a line is where its NEWLINE token sits, also in a
  `\r\n` ending.

### The syntax tree (`nsyast`)

`nsyast` is implemented: the tree types, the effect words, the operator
tables and levels, the key an impl is filed under, the text of a type, and
the accessors that answer one fact about any declaration. The planned
interface was audited against `SPEC.md` and `compiler/lib/parser.mly`, and
changed where the grammar says more than it did. The tree records the
program as it was written; the compiler's own tree is lowered, and a
formatter cannot work from a lowered one.

Changed, breaking against the planned interface:

- `NsyAssignOp` has the seven compound forms the planned one lacked:
  `NsyAsgMod`, `NsyAsgBAnd`, `NsyAsgBOr`, `NsyAsgBXor`, `NsyAsgShl`,
  `NsyAsgShr` and `NsyAsgShrLogical`.
- `NsyTyResult` is gone. The grammar has no `Result` type of its own, so
  `Result<T, E>` is `NsyTyGeneric`. `NsyTyFamily` is new, for the heapless
  `Vec[T; N]`, `Deque[T; N]`, `String[N]` and `Map[K, V; N]`, whose capacity
  is an expression. `NsyTyParen` keeps `(T)`, because `-> (fn() -> Unit)
  [mutate]` and `-> fn() -> Unit [mutate]` bind the clause differently.
- `NsyLitChar` is new. `NsyPaLit` and `NsyPaRange` carry the sign of a
  negative literal. `NsyPaEnum` says whether the source wrote parentheses.
  `NsyPaCons.rest` is `""` for `...` and `"_"` for `..._`.
- `NsyExTernary` is the one-line `if c then a else b`, apart from `NsyExIf`.
  `NsyIf` is a condition (`NsyCondition`: an expression, or `let`/`var`
  binding a pattern) and a list of `NsyBranch`, each an `elif`, an `else if`
  or the final `else`. `NsyExParen`, `NsyExSplice` (`...e` in a list) are new.
  `NsyCallArg.is_var` is the call-site `var`. `NsyLambda.params` are names
  and `parens` says whether they were parenthesised. `NsyExInterp` carries
  the string form, and each part its span.
- `NsyStLet` says `let mut`. `NsyStLetTuple` and `NsyStLetElse` are new,
  `NsyStFor` carries the optional type of `for x: T in xs`, `NsyStWrapping`
  is new, and a match arm's body can be one statement (`NsyAbStmt`).
  `NsyAsmBlock` is rebuilt around the grammar's two forms: a template, the
  `inline` flag, and a list of `input`, `output` and `clobber` items.
- `NsyDcPeripheralType` and `NsyDcWhen` (`@when(cond)` on its own line) are
  new. Declarations the grammar does not let take annotations or `pub` no
  longer have those fields: `NsyErrorKind`, `NsyStateMachine`, `NsyRegister`,
  `NsyPeripheral`, `NsyPeripheralType` (which keeps `is_pub`), `NsyImpl`,
  `NsyPrompt`, `NsyConst` and `NsyStatic` (which keep `is_pub`).
- `NsyFn` has `has_body` (the body-less `@ffi` form) and `ret_readonly`.
  `NsyTypeParam.bounds` is a list of `NsyBound`, each with its own
  `binds_effect`; the planned shape allowed one effect binding for all of a
  parameter's bounds. `NsyParam` has a mode (`NsyPmPlain`, `NsyPmMut`,
  `NsyPmVar`) and a type that is `None` for `self`.
- `NsyField.endian` is gone; `nsyast.endian_of` reads it from the member's
  annotations. `NsyRegField.offset` is `None` when the source wrote no `@`.
  `NsyMemoryMap` is a list of `NsyMapItem`, in source order, with `NsySize`
  for a size and its unit. `NsyBsp` members are `text`, `number`, `irq`,
  `block`, `memory_map` and `peripheral` members, and a `board` or `devices`
  block is a list of word lines. `NsyUse.names` carry renames, `NsyPrompt` has
  items (`append "…"` and `name = expr`), `NsyFrame` has `NsyFrameLayer`, and
  `NsyImpl` says whether its body is the single line `pass`.
- The levels `binop_level` answers are even numbers, so that `not` fits
  between `and` and the comparisons: `level_pipe`, `level_null`,
  `level_not`, `level_unary` and `level_postfix` are new beside it.
  `decl_annots` answers a `readonly` list. `nsyast.lit_text` is new.
  `type_text` shows a heapless capacity that is not an integer literal as `_`.

### The parser (`nsyparse`) and the tree as text (`nsydump`)

`nsyparse` is implemented: the whole grammar of `compiler/lib/parser.mly`,
declarations, statements, expressions, patterns and types, the embedded
declarations (`error_kind`, `state_machine`, `register`, `peripheral`,
`memory_map`, `vector_table`, `bsp`, `prompt`, `static`, `frame`) and `asm`,
`system`, `wrapping` and `unsafe_discharge` blocks. It is a recursive-descent
parser over the token stream, written afresh for the tree of `nsyast` and
guided by `orbit/novo-front/src/parser.nv`; that program builds the
compiler's lowered tree as text and covers a subset, and this one covers the
grammar and keeps the written form.

It never answers "no tree". A fault is recorded, the statement, declaration or
match arm it broke becomes an error node covering the lines that were skipped,
and parsing resumes at the next line at the same level. The fault says how
much was skipped (`resumed_at`).

`nsydump` is new, beyond the planned interface: the tree as indented text in the
line format of `novo parse --ast`, which the suites compare trees by and
`tests/diff_corpus.py` compares with the compiler's. It is in `src/` because a
test suite cannot import a helper that sits beside it in `tests/`.

Changed against the planned `nsyparse` interface:

- `parse_expr` and `parse_type` answer `NsyExprResult` and `NsyTypeResult`
  with the faults; what follows the construct, a newline aside, is a fault.
- `parse_hole` takes the `NsyStrSeg` and parses its tokens, which the lexer
  already holds in file coordinates. A literal run is a fault.
- `NsyParseKind` is as planned. `NsyPfUnexpected` is declared and not
  produced; the parser says what it expected.

Agreement with the compiler: the declarations and the counts of the nodes the
compiler's lowering leaves alone agree with `novo parse --ast` over the
repository's `.nv` files the compiler accepts, and no clean file gets a fault.
The numbers are in the commit message.

### The printer (`nsyprint`)

`nsyprint` is implemented. Its criterion is round-trip tree identity: parsing
the printed text gives the tree that was printed, and printing that tree gives
the same text again. Every child is printed at the binding level its place
requires, by comparing `nsyast.binop_level` and its companions; a literal is
printed from its span and, when the span lies outside the source, from its
value; an interpolated string keeps its literal runs as the source spelled them
and prints each hole as `${expr:format}`; an error node prints the source it
covers.

Changed against the planned interface:

- The printer takes the tree and the source, not the token stream. Comments and
  blank-line runs are tokens, and re-interleaving them by span is not done, so
  `NsyStyle.trivia` and `NsyStyle.width`, the `toks` parameters, `is_canonical`,
  `first_difference` and `write_tree` are not in this release. Printed text has
  no comments in it.
- `NsyStyle` is an indentation and a count of blank lines between top-level
  declarations. `print_type` and `print_pat` take no style.

Agreement: parsing, printing and parsing again gives the same tree, by
`nsydump` text, for every `.nv` file in the repository that the compiler
accepts (19,439 files), and printing the second tree gives the first printed
text again.

### The walker (`nsyvisit`)

`nsyvisit` is implemented: the trait `NsyVisitor[e]` with an enter and a leave
hook for declarations, statements, expressions, patterns and types, an entry
hook for annotations, `visit_lit` and `visit_name`, and the walkers
`walk_tree`, `walk_decl`, `walk_stmts`, `walk_stmt`, `walk_expr`, `walk_pat` and
`walk_type`. No match in it has a wildcard, so a node kind added to `nsyast` is
a compile error there. The walk is effect polymorphic.

Added after the walker: the `NsyRewriter[e]` trait with its post-order
`rewrite_tree`, `rewrite_decl`, `rewrite_stmts`, `rewrite_stmt`, `rewrite_expr`,
`rewrite_pat` and `rewrite_type`, and `expr_children`, `stmt_children` and
`decl_bodies`. The rewriter rebuilds every node kind and keeps each span; the
embedded declarations hold no expressions and pass through. It is tested
against the walker: over every fixture it is offered as many nodes of each
category as the walker enters. The rewrite functions are loops and not
`list.map`, because the rewriter is threaded through them as `var` and a
closure cannot capture a `var`.

Changed against the planned interface: `visit_name` is given the span of the
node that carries the name, because a name is a string in the tree and has no
span of its own.

### Name resolution (`nsycheck`)

`nsycheck` is implemented. `resolve` binds every name occurrence in a file to
the declaration it names, in the order: the block's locals, the file's own
declarations, what `use` brought in, the prelude, and the modules the table has.
The table is an argument, and the standard library's signatures are not in the
package: they change with each release of the compiler, so the caller supplies
them with `table_from`. A fault does not stop the walk.

Changed against the planned interface, breaking:

- `NsySymbol` has `min_args` and `max_args`, the number of arguments a call may
  pass, `-1` when the table does not know; the arity check needs them.
- `NsySymKind` has `NsySymVar`, a `var` at file level, which `nsyeffect` charges
  as `[mutate]`. A `let` at file level is `NsySymConst`.
- `NsyBinding` has `is_def`, true where the occurrence is the declaration.
- `NsyCkUnknownMethod` is gone, and `NsyCkUnknownField` covers the fields of a
  struct literal or a struct pattern only: a field read or a method call needs
  the receiver's type, which is the compiler's. A name after a `.` whose
  receiver is a value is left unbound.
- `table_from`, `symbol` and `symbol_with_effects` are new, for building a table
  from a registry.
- A module is known by the last segment of its path, except the dotted modules
  of the device layers.

Agreement with the compiler: over the 2,605 files of the repository that the
compiler accepts and whose modules the standard library table covers, 2,571
resolve with no fault, and the 100 faults in the other 34 files are names the
supplied tables lack (the variants of built-in enums, the constants of gated
modules) and four files under `tests/typecheck/fail` that the compiler refuses
in full builds. Renaming one use in a file to a name nothing declares is noticed
by both the compiler and `resolve` in 89 of 103 cases (`tests/diff_names.py`).

### Effect rows (`nsyeffect`)

`nsyeffect` is implemented. `rows_of` answers, for every function and method,
the clause it wrote and the row its body costs, as a fixed point over the call
graph. A call is charged by what it resolves to: a function of the file by its
written or inferred row, a function of the table by the effects the caller
recorded, a method by name and arity, a function-typed field or parameter by its
type, a bound effect parameter by its name. A lambda is charged where it is
written, a function named as a value as if called, a module variable as
`mutate`, `await` as `async`, a register accessor as `hw`, and a discharge
block erases what it names.

Changed against the planned interface:

- `NsyRow` has `owner`, `is_async`, `is_pub` and `is_boundary`.
- `NsyEfMissingClause` is new: a boundary that writes no clause while its body
  performs effects (the compiler's `E3008`). `NsyEfUndeclared` is `E3001`.
- `discharges` answers `[NsyDischarge]`, a record of the labels and the span,
  where the planned interface answered faults.

Agreement with the compiler, by `tests/diff_effects.py` against
`novo parse --effects` over 3,841 files of the repository: 3,635 files agree on
every row and every `E3001`, `E3003` and `E3008`, and 29,641 of the 30,239 rows
(98.0%) agree. The rows that differ are calls whose target only the compiler's
typing can name (the methods of a value whose type is inferred, and the
standard library's gated modules, which the supplied tables do not list).

### The editor's questions (`nsyquery`)

`nsyquery` is implemented, as planned, with two changes: `place_at` is given the
token stream, which the caller already holds, and `fold_ranges` is given the
source and the tokens and no tree, since folds are the blocks and brackets of
the layout.

### Known

- `Vec[`, `Deque[`, `String[` and `Map[` are an identifier and a bracket
  that touch, where the compiler's token dump has one FAMILY_OPEN token.
  The parser joins them by their spans.
- A blank line inside brackets is not reported as trivia, since the
  newline there is suppressed. Comments inside brackets are.
- `NsyFtMalformedNumber` is declared but the lexer never answers it: a
  digit the radix lacks, or an exponent with no digits, lexes as the
  number before it and a word after it, as the compiler's lexer does.
- A reserved word that opens a line after a line ending in `.` is a
  keyword here. Releases of the compiler up to 0.22.0 read it as an
  identifier; the fix is in the novo-lang repository and ships after
  0.22.0.

This release requires novo 0.23.0 or later.

## 0.0.4 — 2026-10-25

A call that passes a variable to a `var` parameter now writes the `var` marker, which the 0.21.1 compiler asks for (E2050).  The package needs Novo 0.21.1 or later.  A file that names a sibling module's type, function or constant now has the `use` line for that module (E2033, E2003).  No signature and no behaviour changed.

## 0.0.3 — 2026-09-25

The interface follows novo 0.10.0, which adds slices to the language:
`xs[lo:hi]`, `xs[lo:hi:step]`, `xs[:]` and `xs[::-1]`, with Python's
rules.  Every body is still `todo()`.

- `NsyExprKind` has a new arm, `NsyExSlice(recv, lo, hi, step)`, beside
  `NsyExIndex`.  Each bound is optional.  This changes a public
  declaration: a `match` over `NsyExprKind` that names every arm and has
  no wildcard needs one more arm.
- `place_at` is documented to answer an expression place after a `:`
  inside a postfix `[…]`, where the colon separates slice bounds.  After
  a parameter or field name, a `:` still starts a type.
- `expr_children` is documented to list only the bounds a slice has.
- New tests cover parsing a slice, printing one back byte for byte, its
  children, and the place after its colon.
- The fields of the test visitors are declared `var`, since the walk
  assigns them and novo 0.10.0 assigns only a `var` field.  The sources
  spell the marker on a written-through parameter and receiver `var`,
  as the 0.10.0 formatter prints `mut`.  The two spellings mean the same
  thing.

## 0.0.2 — 2026-09-15

README rewritten to the package README style guide (docs/writing-a-readme.md); no change to the interface.

## 0.0.1

- The interface, published before anything is implemented: nine
  modules, every `pub` body a `todo()`, the signatures and the effect
  rows checked by the compiler as claims.
- Cut from `orbit/novo-front`, which stays in orbit as the differential
  harness against the compiler's own front end.

### Design notes

- **What stayed in `orbit/novo-front`.** That package is the
  differential harness against the compiler's own front end and is not
  replaced by this one. It keeps `main.nv` and its `--tokens` /
  `--ast` / `--types` / `--effects` modes; the wire-format rendering in
  `token.nv` and `ast.nv`, which is fixed byte for byte by the
  compiler's own dump so the two can be diffed; `check.nv` and
  `effects.nv` in full, with the three generated tables they read
  (`stdlib_table.nv`, `stdlib_effects.nv`, `prelude_table.nv`, 4,700
  lines dumped out of one compiler build, right for a harness and
  wrong for a package); and `lexer_tests.nv` and `SUBSET.md`.
- **The tree is typed, and novo-front's is not.** novo-front's
  `ast.nv` is a homogeneous `Node` — a line of text and the nodes
  indented under it — because what that program produces is a dump.
  Nothing there type-checks the shapes. `nsyast` is derived from
  `compiler/lib/ast.ml` instead, and one homogeneous node becomes six
  category pairs. `impl_target_key` is the one function that crosses
  unchanged, over `NsyType` instead of over a `Node`, with the same
  rule: one function computes the key so a definition site and a use
  site cannot disagree, and `[T; N]` keys as `[T]` because the length
  erases.
- **The seven position fields that became one rule.** The reference
  tree positions expressions, statements and declarations and leaves
  types, patterns and members bare, then carries `sf_pos`, `ev_pos`,
  `fs_pos`, `rg_addr_pos`, `mr_base_pos`, `mr_size_pos`, `ms_pad_pos`,
  `vt_addr_pos` and `bsp_member_lines`, each added after a formatter
  bug. A span on every node states that fact once.
- **Four divergences from the reference, each deliberate.** `pub` is a
  field rather than a synthetic annotation named `"pub"`, because a
  formatter that printed the annotation list verbatim wrote `@pub` on
  a line of its own and the formatted file stopped parsing. `a += b`
  is not expanded at parse time. Resolution is not type checking. No
  error codes are minted.
- **The consumers this interface was shaped for.** `novols` takes
  `nsyparse.parse`, `nsyquery.path_at`, `place_at`, `outline`,
  `nsycheck.resolve` and `rename_spans`, replacing a hand-built symbol
  index over the compiler's AST. `novo fmt` takes
  `nsyprint.print_tree`, `is_canonical` and `first_difference`,
  replacing its own comment-recovery scanner, its own parenthesisation
  table and two raw-literal accessors. `orbit/novo-treesitter` takes
  `nsylex.lex` plus `nsytoken.kind_name`, replacing a corpus
  comparison that shells out to `novo parse --tokens`.
- **Something has to own the style, and nothing does.** `nsyprint`
  publishes the printer's contract and one canonical `NsyStyle`, but
  what canonical is — four spaces, where a wrapped signature breaks,
  how many blank lines survive between declarations — lives in
  `compiler/bin/novo.ml` and is written down nowhere a package can be
  held to. Until `docs/tooling.md` has a `novo fmt` specification,
  `nsyprint.is_canonical` is checkable against the current `novo fmt`
  and against nothing else.
