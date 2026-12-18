Declaration: what an object X says it can be called with, read before calling it. Read the declaration first, then call; a key is the side (`exec` or `req`) and the words, as `aos decl X` prints it.

# what

## declaration

A file `X/.decl`, or a folder of `*.json` files, that lists X's calls. Each entry is a key and its fields: help, usage, args, stdin, stdout, needs, cost, example.
Spec: `iface/base/decl.md#/.decl`

## key

`exec` or `req`, then the words, e.g. `req agent mail send`. A word `<name>` takes any one word there. The longest key that fits answers.
Spec: `iface/base/decl.md#/Which declaration entry answers`

## args

An entry whose arguments all have a `name` is typed: each says its flag, type, whether it is required, many or one. Otherwise it is the minimal form: only `usage` and `help`, words you place yourself.
Spec: `iface/base/decl-fields.md#/One argument item`

## a statement

A declaration is X's own claim, not a check. It may be old or missing; not declared does not mean not taken, so `help` can still be asked.
Spec: `iface/base/decl.md#/A declaration is only a statement`

# exec

## decl

- See every call X declares:
  `aos decl X`
- See the calls under some words:
  `aos decl X req agent mail`
- Without a shell:
  call `aos_decl` with `{"object": "X", "words": ["req", "agent", "mail"]}`

Mind: a line is the key, a TAB, then the entry as JSON. More on the command: `doc/handbook/home.md#/exec/decl`
Spec: `iface/base/cmd/decl.md#/aos decl`

## read an entry

- `usage` and `help` say the words; `args` say each one; `stdin` says what goes in; `needs` says what it must have, e.g. `tty`.
- Then type the call: `aos req X agent mail send --to R --status DONE hello < letter.txt`

Spec: `iface/base/decl-fields.md#/The fields of one call`

## compose

From a typed entry the words go: the key's words, then flags (a `bool` alone when true), then the rest in order; `--` before a `dashdash` one, or before the first when a value starts with `-`; at most one `--`.
Spec: `iface/base/decl-fields.md#/Composing a call from a declaration`

## call

- Let `aos` pick the side from the declaration:
  `aos call X agent mail ls`
- See which side it would pick:
  `aos which call X agent mail ls`

Mind: when both sides answer, `aos call` sends nothing and exits 2; type `aos exec` or `aos req` yourself. `doc/handbook/home.md#/exec/call`
Spec: `iface/base/cmd/req.md#/aos call looks at the declaration first`

## aos_call

A tool that calls X by one entry: the key as `aos_decl` prints it, and `args` by name, or `argv` for the minimal form. It refuses a key not declared and an entry that needs `tty`. It is not given by default: someone gives it to X. `doc/handbook/tool.md#/req/tools add`
Spec: `iface/base/decl-fields.md#/Composing a call from a declaration`

# works

## who answers

1. `aos decl` finds `X/.decl` as `.cost` is found, a file or a folder, and calls nothing. `iface/base/decl.md#/.decl`
2. A broken file is left out, with one warning line; a key two files declare counts in neither. `iface/base/decl-detail.md#/One declaration`
3. The longest key that fits the words answers; at the same length a written word beats `<name>`. `iface/base/decl-detail.md#/Which declaration entry answers`
4. With no `.decl`, a tool folder with `tooldef.json` counts as one `exec` entry. `iface/base/decl.md#/Who writes declarations`
