This is fable's round-3 proposal for `.decl` as the header of an aos object: a concrete v1 format, `req` and three more written as whole interfaces, the spec tree afterwards, how `.iface` goes, which way the source of truth runs, and a migration in small steps; it proposes, the user decides.

# think-1219 / fable, round 3

← [think-1219](README.md) | brief: [brief-3](brief-3.md)

Read: brief-3, the rulings in README, astra-2, argon; in `proto9/spec`: base (`decl*`, `call*`, `req/main`, `req/callable`, `req/top`, `ext/main`, `ext/aspect`, `iface/*`, `home/main`, `index`), `proc/main`, `agent/timer/*`, `agent/mail/main/{main,send}`, `spec/structure*`; and my own live `.decl` (read only). I ran nothing. Byte figures are file sizes; shares of a page are estimates from reading, not from a trial. What I say about the code comes from brief-3 §4; I did not check it.

## Summary

1. **v1 is today's format plus two things**: a top-level `"include"`, and keys whose first word is one of the other six base operations. No `types`, `consts`, `implements`, version field or portable field.
2. **An interface is a spec folder**: `decl.json` (the declaration) + its pages (the spec) + its program (named in `impl.md`, or `.exec` when small). Its address is the folder's path. `$AOS_HOME/iface/` already installs exactly these folders.
3. **A mark is an interface with no calls.** portable = including `aos-spec/proc/portable`. The format needs nothing for it.
4. **New meaning = a new folder beside the old one.** No version number inside the file.
5. **The interface's `decl.json` is written by hand and is the source.** Program help and the running `.decl` come from it. `aos decl --check` is the linker.
6. **Slimming is three copies becoming one, not much less English.** In timer about a tenth of the text is shape (lower than the fifth I guessed in round 1).

## 1. The v1 `.decl`

What a running agent writes (`X/.decl/x.json`, then `X/.decl/agent.json`):

```json
{"decl": 1, "from": "x",
 "include": ["aos-spec/proc", "aos-spec/proc/portable"],
 "calls": {"req cwd": {"help": "print the folder the agent works in"},
           "req cwd set": {"usage": "set <absolute folder>"}}}
```

```json
{"decl": 1, "from": "agent",
 "include": [{"path": "aos-spec/agent", "at": "agent"}],
 "calls": {"req agent say": {"cost": {"token": null}}}}
```

What an interface file looks like (`proto9/spec/base/ext/decl.json`):

```json
{"decl": 1,
 "include": ["aos-spec/base/req"],
 "calls": {
  "req": {"help": "what this level carries"},
  "req ls": {"help": "what it carries, one a line", "stdout": {"type": "lines"}, "changes": false},
  "req add": {"usage": "add <name>", "help": "take one on now and record it",
              "args": [{"name": "name", "required": true}], "changes": true},
  "req rm": {"usage": "rm <name>", "help": "take one off now and strike the record",
             "args": [{"name": "name", "required": true}], "changes": true}}}
```

An object that overrides a base operation (only when it does):

```json
"calls": {"read": {"help": "the procs running now, one a line, not the files here",
                   "stdout": {"type": "lines"}, "changes": false}}
```

The rules, each settled by a precedent:

| Point | Choice | Precedent |
|---|---|---|
| Top-level keys | `decl`, `calls` (required, may be `{}`), `include`, and today's `from`, `version`, `spec` | Adding keys does not change `"decl": 1` (`decl-detail.md`) |
| Base operations | The seven of `base/main.md` stay. Any of them may be the first word of a key. `exec` as today. The other six appear only when X overrides that operation on itself; their presence is the override mark | A class declares `operator=` only when it overloads it. `base/main.md` already has both sentences: three ways to use an object, seven operations |
| exec and req keys | Unchanged. `exec <words>` + `args` + `stdin` is argv and stdin, which is what an inst sheet carried | call-abi-1218 |
| `include` | A list. A string is an address: all its keys come in as written. `{"path": A, "at": "agent timer"}` puts those words after the first word of each exec or req key. Including is claiming | C `#include`. `at` is plan9 mount: a file server is written from its own root and does not know where it is mounted. ext needs it: one interface, present at every level |
| Address | Absolute; `$AOS_HOME/…`; `aos-spec/<path>` (looked up in `AOS_IFACE_DEFS`, then `$AOS_HOME/iface/`); anything else relative to the declaring file. A folder means `decl.json` in it. When the path passes through a regular file, the rest of the path is keys inside that JSON | `<…>` and `"…"`; the existing `"spec": "aos-spec/a"` notation; the ruling on `common/iface.json/kkk` |
| Same key twice | Own entry over an included one: overlaid field by field, own fields win. Two includes, or two files of one `.decl` folder: equal entries count once; unequal ones void the key, as today | C composite declarations; conflicting declarations are an error; include guards |
| Include not found | That include declares nothing; one line on stderr; the file's own `calls` still count | Today's "that entry counts as undeclared" |
| Name and version | The interface's name is its address. `"decl"` is the format's version only. `"version"` stays the implementer's own, free text | soname: the number is in the name |
| New meaning | A new folder (`agent/timer2/`) with its own decl, pages and program; the old folder stays while anyone includes it. `at` keeps the call words free: timer2 can still be mounted at `agent timer`. Until promotion (spec 0.x) interfaces change in place, as the 12-14 ruling says | `libfoo.so.1` beside `libfoo.so.2`; `gtk-2.0/` beside `gtk-3.0/` |
| Optional words | Not in the interface. An X that has one declares it itself (`req src`) | POSIX option groups |
| portable | `aos-spec/proc/portable`: `{"decl": 1, "calls": {}}` and one page. The page promises what 12-17 settled: it carries what is needed to start it again, and, stopped, it can be moved to another path on the same machine and carry on; another machine is not promised. The second mark is `aos-spec/proc/portable-exec`, declaring one call, `exec copy <folder>`. Moving is copying, then removing the old one | Rust `Copy` and `Clone`; `mv` across file systems |
| Types, constants | None in v1. `"schema"` already takes inline JSON Schema; let it also take a path to a schema file beside `decl.json` (the letter, the hook event) | 「.decl保持小巧簡潔」 |
| A third convention | Not opened. The first word is a base operation or `req`; readers already ignore other first words | A header names a calling convention; the ABI document and the compiler define it. 12-10: 「後續有其他人想要加，那就不關我們的事」 |

Three consequences:

- `aos decl X` prints the flattened entries, so nobody resolves includes by hand.
- A mark has no entries, so the claims themselves must be readable: `aos decl --claims X` prints one included address a line, with its `at`.
- Operation keys can be honoured today only for `read` (`.ls`) and `exec`: the shipped `aos` does not read the other five override files (brief §4). The format allows the keys; it does not make `aos` read those files.

## 2. Conventions as whole interfaces

They live in the spec tree, one `decl.json` at the top of the spec folder, addressed as `aos-spec/<path>`. It is a plain file, not the folder's `.decl`: a folder's `.decl` says how to call that folder.

| Interface | `decl.json` declares | Pages (meaning) | Program |
|---|---|---|---|
| `aos-spec/base/req` | `req help` | `req/main*.md` (sock, frames, no falling back), `call.md` (word order, exit codes), `call-help.md`, `call-abi.md` | Caller: `aos req`. Callee: the serving library |
| `aos-spec/base/ext` | `req`, `req ls`, `req add`, `req rm`; includes req | `ext/main.md`, `aspect.md` | `extdom` |
| `aos-spec/proc` | `req ctl`, `req state`, `req status`, `req log`; includes req, and ext at `ext` | `proc/main.md` | `proclib` |
| `aos-spec/agent/mail` | `req send`, `req ls`, `req show`, `req rm`, `req put`; the letter as `letter.schema.json`; includes req | `mail/main/*` | `lib/agent/mail` |

`req` written out:

```json
{"decl": 1,
 "calls": {"req help": {"usage": "help [word...]",
   "help": "what this level accepts, one word a line; with words, look deeper",
   "args": [{"name": "words", "many": true}],
   "stdout": {"type": "lines"}, "changes": false}}}
```

- That is all of it. What req *is* (who runs, how words travel, env, terminal, frames, exit codes 0 to 3) has no field and should get none: it is the ABI, and it stays in the pages. Including req claims: X takes requests as those pages say, and this level answers `help`.
- The smallest request taker: `{"decl": 1, "include": ["aos-spec/base/req"], "calls": {}}`.
- Stacking: every level interface includes req, so mounting mail at `agent mail` yields `req agent mail help` with no row written. The agent's interface includes `{"path": "aos-spec/agent/mail", "at": "mail"}`; X includes the agent's at `agent`; the `at` words join.
- This removes the rows copied into every level today (`req ext ls|add|rm`), and gives the sentence that is missing today: "I implement ext".
- Shared action words (`ls add rm get set status ctl`) stay prose: they are vocabulary, not calls.

## 3. Spec slimming

| What happens | Pages |
|---|---|
| Gain a `decl.json`; signature lines, flag lists, defaults, enums, column lists leave the pages | `base/req`, `base/ext`, `proc`, `proc/hook`, `proc/kernel`, `llm/kernel`, `webchat`, `agent` (say, ctl, status), `agent/mail`, `agent/timer`, `agent/hook`, the other agent subdomains, `llm` tooldef |
| Stay prose | `base/main*`, `call.md`, `call-abi.md`, `call-help.md`, `req/main*`, `req/later*`, `cmd/*`, `cost.md`, `home/*`, `spec/*`, `impl/*` |
| Go | `base/iface/*` (9.2 KB), `req/callable.md` (2.6 KB) |
| Change | `decl.md`, `decl-detail.md` (include, operation keys, same key twice), `cmd/decl.md` (`--check`, `--claims`), `base/main.md` "Interface", `spec/structure*.md`, `req/top.md` |

I keep `call.md` and `call-abi.md` as prose, against brief §3b: their cells (who runs, env, terminal, exit codes) are the definition of a side, not the shape of a call.

A spec folder afterwards:

```
agent/timer/
├── readme.md        what it is, why, contents
├── decl.json        the declaration (.h)
├── main.md, main-detail.md   meaning only (man page)
└── impl.md          where our program is and what it chose (.c)
```

`spec-zh` gets no `decl.json`; its readme points to the master's.

**First trial: timer.** Before: `main.md` 7.5 KB, `main-detail.md` 1.7 KB, and the same signatures typed a second time in `spec-zh` and a third time in the agent's help rows. After, `decl.json` holds this (abridged) and the pages lose it:

```json
{"decl": 1, "include": ["aos-spec/base/req"],
 "calls": {
  "req": {"help": "calls run at set times: add, rm, ls"},
  "req add": {
   "usage": "add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]",
   "help": "a new timer; prints its name",
   "args": [{"name": "timeout", "flag": "-t", "type": "number", "help": "at most S seconds a run (60)"},
            {"name": "missed", "flag": "--missed", "enum": ["once", "skip"]},
            {"name": "target", "dashdash": true, "required": true, "many": true}],
   "stdin": {"type": "bytes", "help": "kept and given to each run"},
   "stdout": {"type": "text", "last": "the timer's name"}, "changes": true},
  "req rm": {"usage": "rm <name>", "changes": true},
  "req ls": {"usage": "ls [-j]", "stdout": {"type": "lines"}, "changes": false}}}
```

- Leaves the pages: the usage line of `add`, the two defaults, the `once|skip` list, "the last line of stdout is the name", `-j`, the column list of `ls`. About 1 KB of 9.2 KB.
- Stays: when each schedule fires, names without reuse, due, missed, failure, start and stop order, waking. That is behaviour, and it is most of timer.
- So the gain in timer is not size. It is one hand-kept copy of each signature instead of three, and help text that cannot differ from the spec. Surface-heavy domains (mail, agent ctl, kernel) should shrink more; I have not counted them.

## 4. `.iface` retirement

| What `.iface` did | What does it now |
|---|---|
| Claiming | `include` in X's `.decl` |
| Checking | `aos decl --check X`, shape only. Tests are written apart, outside the interface |
| Layout comparison | Nothing in the spec. No program does it today (`iface/check/` was removed 12-19). If borrowed later, it is a program with its own page, and its `layout` keys go there |

- `base/iface/`: removed. `base/main.md` "Interface" is rewritten to: declaration + spec + program, claimed by include.
- `req/callable.md`: removed (it only extends a `layout` key).
- `req/top.md`: stays as a suggestion; `.iface` in its list becomes `.decl` and `.cost`. Same string in `layout-check`.
- `call.md`: the checker row and the checker's `help` bullet go.
- `spec/structure.md`, `structure-run.md`, `spec/readme.md`, `spec/.exec`: `.iface` lines go; `decl.json` gets a row; `.exec` in a spec folder means the implementation.
- The word "iface" in `$AOS_HOME/iface/`, `AOS_IFACE_DEFS` and p9ft `--view NAME=IFACE` stays. It now means exactly what is there: the installed interfaces. `home/main.md` already rules that paths into home are not renamed.

## 5. Source of truth

`decl.json` in the spec tree → the program's help rows → the running `X/.decl`.

- **Interface files** are written by hand, like a `.h`. The pending type-filling (`call-abi-rest`) is done there, not in python rows.
- **Running procs** read their interfaces' `decl.json` from `$AOS_HOME/iface/` at start and print help from them. Words outside any interface keep rows in the program. `X/.decl/<domain>.json` becomes an include plus those extra rows, written at start and on `ext add`/`rm` as today.
- **Sources at install**: generated as today until the domain has an interface file; after that, a checked-in `.decl` that includes it.
- **Tool folders**: unchanged. `tooldef.json` is the source and is read as one `exec` entry.
- **`aos decl --check X`** becomes the linker. For each key X declares, own or included: a `req` key must be answered by X's live `help` at that level; an `exec` key or an operation key must have its metatable or attached program, executable. A miss prints one line. Nothing is enforced at start or at call: included but not provided is X's risk, as ruled. Given an interface file instead of an object, it checks that includes resolve and no key clashes.

## 6. Migration

Each step is one commit set that can be reverted alone.

| # | Step | Check | Breaks |
|---|---|---|---|
| 1 | `.iface` clean-up: the spec pages of §4, one string in code | The spec checker passes; no page mentions `.iface` | Nothing: brief §4 found no `.iface` file anywhere |
| 2 | Format: `decl.md`, `decl-detail.md`; the reader learns `include`, operation keys, equal entries count once; `aos decl --claims` | Every existing `.decl` prints byte-identical `aos decl` output | Nothing: old files have no `include` |
| 3 | First interfaces: `base/req`, `base/ext`, `proc` get `decl.json`; the writer emits `x.json` as include plus extras | `aos decl X` has every key it had before, plus the `help` rows | A reader older than step 2 sees only the extras and falls back to looking at files. Home is replaced whole, so reader and writer change together |
| 4 | `--check` as linker | Zero misses on kernel, an fsm agent, an eca agent, llm kernel, webchat | — |
| 5 | Timer trial: `decl.json`, trimmed pages, help rows read from it | `aos help X agent timer` unchanged; bytes before and after written down | The first place a program needs `$AOS_HOME/iface/` at run time |
| 6 | `proc/portable/` and `proc/portable-exec/`: a `decl.json` and a page each | Nobody has to claim them yet | — |
| 7 | The other domains, one at a time. Mail last: astra's first file reports that the spec and the code disagree on delivery, and that must be settled before its interface is written | As step 5 | — |
| 8 | Generators: tool descriptions from typed entries | Already listed in `call-abi-rest` | — |

What gets worse: a raw `cat X/.decl/x.json` no longer shows the rows, only the includes. A model must use `aos decl` (the `aos_decl` tool already does).

## 7. Left for him

One question, and it can wait for the numbers of step 5.

**How far the slimming goes.** He said the spec would be 「精簡很多」. Moving shape into `.decl` does not do that by itself: in timer it moves about a tenth. The rest is behaviour, and shortening it means dropping rules, not moving them.

- A. Move shape only. Every rule stays; each signature is kept once instead of three times.
- B. Also cut the meaning pages to a budget (say one page an interface). What does not fit moves to `impl.md`, so it is no longer required of another implementation. Much shorter, and weaker: another timer could then treat missed runs differently and still claim the interface.
