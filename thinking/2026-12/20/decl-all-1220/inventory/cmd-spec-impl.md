This file is the decl-all-1220 reader's inventory of proto9/spec/base/cmd/, spec/ and impl/: rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/base/cmd, proto9/spec/spec, proto9/spec/impl

Read only (cat/grep/wc). Rule counts are my own count of bullets/sentences/table rows; treat as ±10%. A "?" marks an unsure bucket.
Paths below are relative to /home/lorkhan/repo/aos/proto9/spec. No decl.json / .decl exists anywhere in these three subtrees (find checked); the only runnable file is spec/spec/.exec.

## Table

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| base/cmd/readme.md | 2625 | index | none | 0 | 0 | 0 | 0 | 0 |
| base/cmd/main.md | 7970 | command (+format: exit-code table) | the `aos` command (executable) with any folder/file as X | 54 | 20 | 17 | 17 | 0 |
| base/cmd/main-detail.md | 5025 | command (details) | `aos` command; X = file/folder/sock | 28 | 22 | 1 | 5 | 0 |
| base/cmd/req.md | 6787 | command | `aos` command; X = an object with a sock or `.in/.out` | 44 | 22 | 6 | 16 | 0 |
| base/cmd/help.md | 7429 | command (recommended, not required: line 13) | `aos` command; X = proc / tool folder / attached program | 43 | 24 | 4 | 15 | 0 |
| base/cmd/which.md | 3586 | command | `aos` command; X = folder/file (metatable lookup) | 20 | 18 | 0 | 2 | 0 |
| base/cmd/shell.md | 4420 | command (interactive mode) | `aos` with no argv; a pty + zsh | 23 | 2 | 14 | 7 | 0 |
| base/cmd/cost.md | 3896 | command | `aos` command; X = folder with `.cost` or `.decl` | 28 | 19 | 2 | 7 | 0 |
| base/cmd/decl.md | 5559 | command | `aos` command; X = folder with `.decl`, tool folder, or `*.json` file | 32 | 27 | 0 | 5 | 0 |
| base/cmd/decl-check.md | 6005 | command | `aos` command; X = a running proc with `.decl` (req entries) or an exec folder | 23 | 16 | 3 | 4 | 0 |
| spec/readme.md | 1758 | index (+checker usage) | none (checker names the spec folder) | 1 | 1 | 0 | 0 | 0 |
| spec/main.md | 4035 | guide | none (spec folder, in principle) | 23 | 0 | 0 | 20 | 3 |
| spec/structure.md | 7801 | format | spec folder | 50 | 0 | 0 | 12 | 38 |
| spec/structure-run.md | 2279 | format + command (checker) | spec folder; the checker `spec/.exec` | 12 | 5 | 0 | 3 | 4 |
| spec/structure-impl.md | 3979 | format + guide | spec folder (impl.md / impl/) | 28 | 0 | 0 | 20 | 8 |
| spec/writing.md | 6220 | guide (+format) | none (spec .md files) | 38 | 0 | 0 | 30 | 8 |
| spec/.exec | 5130 | code (the checker entry) | is itself the checker | 0 (counted in structure-run.md) | | | | |
| spec/speccheck.py | 6866 | code | — | 0 | | | | |
| spec/specread.py | 2420 | code | — | 0 | | | | |
| spec/specsame.py | 1875 | code | — | 0 | | | | |
| impl/readme.md | 1794 | index | none | 0 | 0 | 0 | 0 | 0 |
| impl/main.md | 6758 | format (code-tree rules) | code tree | 47 | 3 | 3 | 27 | 14 |
| impl/py/readme.md | 758 | index | none | 0 | 0 | 0 | 0 | 0 |
| impl/py/main.md | 4851 | format (code-tree rules) | code tree (Python) | 27 | 0 | 0 | 14 | 13 |
| impl/py/os.md | 2547 | format/guide (unix vs Windows) | code tree (Python); Windows machine | 13 | 0 | 0 | 10 | 3 |
| impl/cpp/readme.md | 631 | index | none | 0 | 0 | 0 | 0 | 0 |
| impl/cpp/main.md | 4840 | format (code-tree rules) | code tree (C++) | 43 | 0 | 2 | 25 | 16 |
| impl/std/readme.md | 1073 | index | none | 0 | 0 | 0 | 0 | 0 |
| impl/std/limit/readme.md | 1712 | index | none | 0 | 0 | 0 | 0 | 0 |
| impl/std/limit/main.md | 5629 | impl (+format limits.json, +command `limit ls/set`) | a manager (llm kernel) with `limits.json` | 46 | 4 | 9 | 24 | 9 |
| impl/std/limit/ways.md | 5466 | impl / guide ("advice, not rules", line 1) | none | 0 | 0 | 0 | 0 | 0 |

Totals (rules): cmd 295 (R 170, T 47, N 78, F 0), spec/ 152 (R 6, N 85, F 61), impl/ code rules 130 + std/limit 46 (see section 4).

## 1. Object kinds in this subtree

### base/cmd pages (command pages)
Every page in base/cmd describes a PROGRAM (`aos` and its subcommands), not a live thing that answers. Two readings of "X" exist and the pages use both; I say which:
- X = the command itself: `aos` (executable, e.g. `$AOS_HOME/bin/aos`). Rules like "unknown subcommand: usage on stderr, exit 2" (main.md:34), "usage on stdout for `aos -h`" (main.md:41), exit codes (main.md:43-49), `aos which` words (which.md:15) are about the command and need no target object. AOS_OBJ would be a path to the aos executable (or nothing). Not "running": the command is run fresh each time.
- X = the object the command talks to. The pages themselves use "X" this way (e.g. main.md:9 "X is the target object", cost.md:7 "X is the object asked about"):
  - `aos stat/ls/read/cat/write/create/remove/wstat/mv/exec` (main.md): X is a file or folder, maybe with a metatable (a `.ls` etc. file). No running needed for default behaviour; side effects for write/create/remove/wstat/mv.
  - `aos req / aos call` (req.md): X is an object with a sock (`X`, `X/.sock`, `X.sock`) or `.in/.out` (req.md:15-22): must be RUNNING for any success; "not running" is itself a rule (req.md:35, 36, 92, 93).
  - `aos help` (help.md): X is a running proc (request side) and/or a folder with exec metatable / `tooldef.json` / attached programs (exec side). Running needed only for the `# aos req` group; with a `.decl` and X stopped, help prints from the declaration (help.md:64-75).
  - `aos which` (which.md): X is a folder or file path; runs nothing, needs no running proc.
  - `aos cost` (cost.md): X is a folder with `.cost` (table or program) or `.decl`; runs nothing except an optional `.cost` program (cost.md:44). No running needed.
  - `aos decl` (decl.md): X is a folder with `.decl`/`.decl/*.json`, a tool folder (counts as one exec entry, decl.md:27) or a regular `*.json` file (decl.md:28). Only reads files.
  - `aos decl --check` (decl-check.md): X as above, but it ASKS `help` of live X for `req` entries (decl-check.md:34, 43), so X must run for those; `exec` side needs no running proc.
  - `aos` (no args, shell.md): no X; needs a pty and zsh. Prompt/target rules refer to cwd as target (shell.md:22).

### spec/ (how specs are laid out)
- X = a spec folder or a whole tree (AOS_OBJ = a folder path). The checker `spec/.exec <target> [--same-as <other>]` takes exactly that (structure-run.md:22; .exec:5-7). Not a live object; never running. AOS_SPEC and AOS_OBJ would both be folders. The page rules are about files in X.
- main.md / writing.md / structure-impl.md are also about the prose of spec files; X would be a spec folder but most rules are about meaning.

### impl/ (code rules)
- X = a code tree (e.g. proto9/lib/..., a program folder with README.md and entries): a folder path, never running. impl/std/limit/main.md is the one exception: X = a manager with a `limit` domain (kernel) plus a `limits.json` file in `R/D/` (main.md:31-33, 44).

## 2. Examples (file:line)

R (read-only exit code on X):
- main.md:34 unknown subcommand: usage on stderr, exit 2. main-detail.md:9 usage error = one `aos: ` line, exit 2.
- which.md:18 `aos which` returns 0 if a metatable exists, 1 if not; which.md:26 `--any` returns 0/1, prints nothing.
- decl.md:47-51 exit codes of `aos decl` (0 printed, 1 nothing declared, 2 wrong use); decl.md:86 keys sorted.
- cost.md:52-57 exit codes of `aos cost` (0/1/2).
- help.md:95-99 exit codes of `aos help`.

T (side effects / waiting / pty):
- main.md:21 `aos create` makes a file; main.md:85 `write` of stdin to X; main.md:102 `aos mv` renames.
- shell.md:11 enters an interactive sub-zsh on a terminal (pty needed); shell.md:13 `aos` typed again inside prints one line, exit 0.
- req.md:37 exit 125 for an incomplete reply (needs a broken server to start); help.md:81 / cost.md:47 timeout for a program that never answers (>2 s).
- impl/std/limit/main.md:72 a blocked call returns 5 (needs a real call that exceeds a limit); main.md:37 `limit set` changes `limits.json`.

N (not checkable from outside):
- main.md:67 "aos hands over to the program and leaves no wrapper layer ... replaces itself ... signals reach it directly".
- help.md:79-82 "aos help starts nothing": at most one request, never run a file, wake nothing.
- cost.md:44-47 "aos cost calls nothing"; decl.md:40-42 "aos decl calls nothing"; which.md:11 "runs nothing".
- spec/main.md:37-45 order of specs, "try not to mention later specs"; spec/writing.md:9-11 wording ("plain English, short sentences").
- impl/main.md:21 "one job, stated in first line; if it needs 'and' split"; impl/main.md:63 "Judge calls... Ask no model and use no randomness" is in std/limit/main.md:63.
- impl/py/os.md:19-20, 34-37 Windows behaviour (needs a Windows machine).

F (file/folder format, read-only):
- spec/structure.md:22-30 file names table (`readme.md` entry, `decl.json` etc.); structure.md:37 sizes 4 KB / 8 KB; structure.md:89 contents must list every item including `.exec`.
- spec/structure-run.md:17 `decl.json` and programs only in master tree.
- impl/main.md:39 code files ≤ 300 lines and 8 KB; impl/main.md:43 lines ≤ 200 chars; impl/main.md:53 README.md ≤ 4 KB, other docs ≤ 8 KB; impl/main.md:59-61 names (`aos-` for commands, `AOS_` env).
- impl/py/main.md:13 entry has no suffix, shebang `#!/usr/bin/env python3`, modules `<name>.py`; impl/cpp/main.md:37 `#pragma once`; impl/cpp/main.md:47 `-std=c++20`.
- impl/std/limit/main.md:44-56 `limits.json` is a JSON array of objects with keys cost/who/per/max/then.

## 3. Problems for "convert all of it to decl"

### What the spec checker (`spec/.exec`) already checks, and its exit codes
From spec/structure-run.md:20-27 and .exec:3-28, speccheck.py, specsame.py, specread.py:
- Usage: `.exec <target> [--same-as <other>]` or `.exec help` (.exec:5; .exec:83-85 `help` single word: prints two-column "usage TAB sentence" lines, exit 0, checks nothing; a target named help needs `/`).
- Answer on stdout only, nothing on stderr, changes nothing (.exec:9). Exit codes (.exec:10-12, 39): 0 = line 1 `ok` (`note:` lines may follow, e.g. over-size files); 1 = one reason a line `<path>[:<line>]: <reason>`; 2 = one `error: <reason>` line (wrong argument, `--same-as` without value, not exactly one target, target/other not a folder: .exec:65-79).
- Checks (.exec:14-23, speccheck.py):
  - sizes: note only (speccheck.py:80-81), exit stays 0 — readme.md 4 KB, every other `.md` 8 KB. Only `.md` files are measured (check_file). decl.json is never measured.
  - names: stem lowercase words joined by "-" (NAME_RE, speccheck.py:13, 37-38); folders readme/index/usage forbidden (39-40); `x.md` next to `x/` forbidden (41-42); a readme.md in every folder except `main/` (22-28). Non-`.md` files and non-dirs (decl.json, `.exec`) skip the name check (35-36); dot-names skipped (31).
  - contents: every item of a folder must be named (link or backticked code) in its readme.md `## Contents` or index.md; Contents must be the last `##` section; index.md must be linked (speccheck.py:45-73). Hidden folders are not entered (specread.py:60-65) but dot-FILES in a listed folder are items, so `.exec` must be named in code ticks.
  - links: target exists; only same folder, one up, one down (speccheck.py:108-113).
  - skeleton: first line is a sentence, exactly one `#`, a `←` line with one link to the right readme, no heading deeper than `####`, no `1.` lists (speccheck.py:87-107).
  - `--same-as`: same folders and `.md` names, and the same sequence of heading levels in every `.md` (specsame.py:22-35). Non-`.md` files not compared.
- It does NOT check: the four blocks and order; "rules have a heading / heading unique / details keys match headings" (structure.md:99-101); topic split at >8 rules (structure.md:112); the reserved names `main`, `detail`, `impl` misuse (structure.md:33); no empty shells; `impl.md` layout; no `decl.json` rules; wording rules (writing.md); "no `../..` links" is covered only by the one-level rule; mention-order between specs (main.md:41-57). Its docstring says: text wins when text and program disagree (.exec:28; structure-run.md:27).
- structure-run.md:26 already says: "Its `ok` means only that what can be measured without changing anything conforms." (this is the (f) statement.) The checker is read-only and needs python3 only; it needs no running object.
- No test harness for the checker in proto9/test (test/ has decl/, eca/, llm/, ns/ only). impl/py/main.md:45 names a second copy `proto9/tool/speccheck` (entry + package `lib/aosspeccheck/`); `ls proto9/tool` shows `speccheck`; I did not read it.

### (a) same word answered by more than one kind
- base/cmd pages describe `aos`, one program, so the same subcommand word gives the same answer for kernel, agent, any X. Nothing in these pages says "a kernel vs an agent": `aos help X`, `aos decl X`, `aos cost X` apply to ANY X (kernel, agent, tool folder, plain folder with `.decl`). A require like `aos decl X | grep -q ...` therefore passes on whichever object has such a `.decl`; nothing ties it to a kind. Wrong-word exit 2: help.md:99 (no queried side knows the words), decl.md:51, cost.md:56. Unknown word at a level is that level's own answer ("not aos's error", main-detail.md:11), so the exit code comes from X, and kernel vs agent cannot be told by `aos`.
- `aos call X words` can choose req or exec side: both sides → exit 2 (req.md:53, main... which.md:56). A running proc with an attached program has both sides (req.md:79), so the same X gives different answers when running vs stopped (help.md:64-66 prints from `.decl` only if X takes no requests now).
- spec/structure rules: a `decl.json` file exists in a spec folder as v1 declaration of "the folder's interface" (structure.md:30, 80; structure-run.md:17); the new decl form uses the same name `decl.json` with other keys. Same filename, two meanings — a checker walking `decl.json` will meet both. (Observation, no design.)

### (b) rules that need a running X, a model, network, or a second machine
- req.md:15-22, 35-37: requests need a sock; "not running" gives 127/126 (req.md:35-36).
- help.md:42 request group only if X accepts requests; decl-check.md:34 `req` entries need X running, 126/127 otherwise (decl-check.md:43).
- shell.md:11-13: needs a pty and zsh; shell.md:43-44 needs a missing/broken zsh to test 127/126.
- impl/py/os.md:19-20, 34-37: Windows machine. impl/std/limit/main.md:72: a call that really costs tokens/calls to hit a limit (may call a model).
- No rule in these three subtrees needs network or a model by itself, except the limit exit-5 case above (?).

### (c) rules that are about file formats or code layout, not a live object
- Whole spec/ folder except structure-run.md:22-27 (the checker) is format/prose: structure.md (F 38 of 50), structure-impl.md, main.md, writing.md.
- impl/main.md, impl/py/main.md, impl/cpp/main.md: code tree layout (sizes, names, shebang, file naming). Checkable by wc/grep/head/ls on a path; "live" nothing. Some tool-dependent: `python3 -m py_compile` (impl/py/main.md:112) writes `__pycache__` unless disabled (changes files → T? or F?); C++ build and sanitizer runs (impl/cpp/main.md:117) write `build/` → T.
- impl/std/limit/main.md:44-56 `limits.json` format; base/cmd has no pure-format page.

### (d) pages that are guides/prose with nothing checkable
- spec/writing.md: 30 of 38 rules N (tone, short sentences, "avoid vague adjectives" table at lines 15-24); F 8 (one `#`, no `#####`, no `1.` lists, link rules, ← line).
- spec/main.md: ordering and mention rules (lines 37-57) N; four blocks (17-22) need meaning to judge.
- spec/structure-impl.md: "the test: could another implementation do this differently?" (line 13) is judgement; N 20 of 28.
- impl/std/limit/ways.md: "advice, not rules" (line 1): 0 rules.
- base/cmd/readme.md, spec/readme.md, impl/**/readme.md: indexes.
- help.md:13 says the whole page is a recommendation, "not required".

### (e) existing decl.json (v1)
None in base/cmd, spec/spec, impl/ (find for decl.json, .decl*, `.exec`: only spec/spec/.exec). The pages describe decl.json only as a file: structure.md:30 "written by hand; in the master tree only"; structure.md:80, 89 (listed separately in Contents). Other spec folders may have them; not in my subtree.

### (f) conformance statements and existing tests
- structure-run.md:26: "Its `ok` means only what can be measured without changing anything conforms."
- Test programs for this subtree: proto9/test/decl/ (README.md in proto9/test:37-45 table): `reader-include`, `reader-ops`, `link` (aos decl --check, starts two tiny help servers, kills by pid), `same-decl/same-cmds/same-check` (aos decl / aos help / which / cost / decl --check over every corpus, old home vs new, byte for byte; needs `--base`). These cover decl.md, decl-check.md, and byte-compat of help/which/cost. Nothing for main.md/req.md/shell.md (not read: other harness files). Runner: `proto9/test/run <home> ...`: exit 0/1/2, prints PASS/FAIL (proto9/test/README.md:20-25); needs an installed scratch home under ~/aos/scratch.
- impl/main.md:124 "Run changed code with at least one successful and one failing call... Run the implemented spec's checker if one exists" — a human step, nothing checks that it was done.

### (g) expensive or slow to check
- help.md:81, cost.md:47, decl-check.md:50: "give up" timeouts, "up to the implementation" (no number): a test of "does not wait indefinitely" exceeds a 2 s limit unless the timeout is small (?).
- shell.md: a pty session, plus zsh startup.
- impl/std/limit/main.md:72-76, 80-84: blocked call needs real usage; `day` windows (main.md:102, 119) need a day/clock fixture.
- spec checker over a whole tree: runs in pure python, fast; `--same-as` needs both trees.
- py_compile / build / sanitizers (impl/py/main.md:112, impl/cpp/main.md:117): minutes for C++.

### Size of decl.json / json files in specs
- No rule found. structure.md:37 "Suggested limits: `readme.md` 4 KB, every other file 8 KB" is the only general size rule in spec/; the sentence says "every other file", and in practice the checker only measures `.md` (speccheck.py:79, check_file only called for `.md`; decl.json is skipped from names too: speccheck.py:35-36). It is a suggestion (note, exit 0), not an error.
- impl/main.md:37-41 limit code files to 300 lines/8 KB and 200 chars per line, "Count all lines and bytes"; "code files" is not defined to include JSON. impl/main.md:51-53 documents: README.md 4 KB, other files 8 KB. Neither mentions JSON. grep for `decl.json`, `.json` + size words over spec/ and impl/ found no size rule for json (only `limits.json` format, impl/std/limit/main.md:44).
- The brief says every file in proto9/spec is ≤ 8 KB (also decl files); that matches "every other file 8 KB" by reading, but it is not stated for JSON.
- grep in base/decl*.md for KB/bytes: only a `bytes` stdin type (decl-fields.md:86); no size limit.

## 4. Rough share per object kind (sums of the table; rounded)

| group | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|
| base/cmd (command pages, 9 content files) | 295 | 58 | 16 | 26 | 0 |
| spec/ (layout/checker/guide) | 152 | 4 | 0 | 56 | 40 |
| impl/ code rules (main, py, cpp) | 130 | 2 | 4 | 58 | 35 |
| impl/std/limit | 46 | 9 | 20 | 52 | 20 |
| whole subtree | 623 | 29 | 10 | 42 | 19 |

Per command page: main 54 (R 37, T 31, N 31), main-detail 28 (R 79, T 4, N 18), req 44 (R 50, T 14, N 36), help 43 (R 56, T 9, N 35), which 20 (R 90, N 10), shell 23 (R 9, T 61, N 30), cost 28 (R 68, T 7, N 25), decl 32 (R 84, N 16), decl-check 23 (R 70, T 13, N 17).
Notes on the R figures: nearly all command-page "R" rules are read-only against a FIXTURE (a folder with a `.decl`/`.cost`/metatable), not against an arbitrary live object; X is only "running" for req/call and `decl --check` on `req` entries. For `which`, `cost`, `decl` the checks work the same on a stopped or plain-folder X.
