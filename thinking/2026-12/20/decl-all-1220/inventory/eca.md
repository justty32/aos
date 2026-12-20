This file is the decl-all-1220 reader's inventory of proto9/spec/agent/eca/: rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/agent/eca/ (eca agent, eca-a2a, claude, eca kernel, impl)

Read-only pass (cat/grep/wc). Nothing run. Rule counts are my own reading and are approximate (about ±2 per page; bucket "?" cases noted below).
Paths are relative to `/home/lorkhan/repo/aos/proto9/spec/agent/eca/`.
"Needs real CLI" = a real Claude Code (and so a real model call, cost) in a tmux screen. "Screen" = open tmux screen / terminal.

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| index.md | 2411 | index | none | 0 | 0 | 0 | 0 | 0 |
| readme.md | 1505 | object (eca) + index | eca | 2 | 2 | 0 | 0 | 0 |
| main.md | 7912 | object | eca (CLI adapter) | 26 | 3 | 14 | 9 | 0 |
| main-screen.md | 7664 | object | eca (screen: open/close/watch/peek) | 28 | 9 | 14 | 4 | 1 |
| as-eca.md | 5333 | object + format | eca, ext/aspect folder (`X/eca`) | 24 | 4 | 11 | 3 | 6 |
| timeout.md | 1891 | object | eca (llm time limit) | 7 | 1 | 4 | 2 | 0 |
| ledger.md | 2019 | format | eca (`X/eca/usage.jsonl`) | 10 | 0 | 6 | 1 | 3 |
| restart.md | 2742 | object | eca (fresh-conversation mode, compact) | 9 | 2 | 4 | 3 | 0 |
| events.md | 1728 | format | eca (`X/eca/steps/events.jsonl`) | 11 | 0 | 3 | 4 | 4 |
| guard.md | 4006 | object (hook) + format | eca guard (hook + `X/eca/guard/`) | 24 | 0 | 14 | 8 | 2 |
| eca-usage.md | 3153 | command | aos-eca-usage (arg X = an eca with open screen) | 19 | 9 | 8 | 2 | 0 |
| impl/readme.md | 1108 | index (impl) | none | 0 | 0 | 0 | 0 | 0 |
| impl/main.md | 6261 | impl | eca, tmux screen | 31 | 8 | 12 | 8 | 3 |
| impl/guard.md | 1917 | impl + format | eca guard | 13 | 0 | 3 | 5 | 5 |
| impl/eca-usage.md | 2315 | impl | aos-eca-usage | 12 | 2 | 3 | 7 | 0 |
| eca-a2a/readme.md | 2001 | index + guide | eca-a2a ext | 3 | 0 | 2 | 1 | 0 |
| eca-a2a/main.md | 7736 | object (extension) | eca-a2a ext of an eca | 38 | 2 | 27 | 6 | 3 |
| eca-a2a/interrupt.md | 3358 | object | eca-a2a ext | 13 | 0 | 9 | 4 | 0 |
| eca-a2a/events.md | 2227 | format | eca-a2a (`X/eca/a2a/events.jsonl`) | 12 | 0 | 3 | 3 | 6 |
| eca-a2a/impl.md | 3319 | impl | eca-a2a ext | 15 | 1 | 5 | 5 | 4 |
| claude/readme.md | 2380 | index + guide | claude ext | 0 | 0 | 0 | 0 | 0 |
| claude/main.md | 7791 | object (ext) + duty table | claude ext of an eca | 29 | 3 | 7 | 14 | 5 |
| claude/memory.md | 3069 | object | claude ext (`memory` item) | 14 | 0 | 3 | 9 | 2 |
| claude/skills.md | 3055 | object + format | claude ext, tool folder, `S/eca/claude/skills/` | 16 | 2 | 3 | 9 | 2 |
| claude/hook.md | 3689 | object + format | claude ext, `S/eca/claude/hooks.json` | 19 | 0 | 8 | 9 | 2 |
| claude/compact.md | 6010 | object | claude ext (`compact` item), eca | 23 | 5 | 11 | 6 | 1 |
| claude/session.md | 3261 | object | claude ext (conversation) | 10 | 0 | 7 | 3 | 0 |
| claude/keep.md | 4010 | guide (+object) | claude ext | 16 | 1 | 1 | 14 | 0 |
| claude/impl.md | 4852 | impl | claude ext / eca-llm | 14 | 0 | 0 | 11 | 3 |
| kernel/readme.md | 2341 | index + object | eca kernel | 3 | 0 | 1 | 2 | 0 |
| kernel/main.md | 8149 | object | eca kernel K (a proc) | 44 | 7 | 22 | 11 | 4 |
| kernel/main-detail.md | 2456 | object (details) | eca kernel K | 15 | 8 | 3 | 3 | 1 |
| kernel/queue.md | 3708 | object | eca kernel K (queue/drop/move_to) | 22 | 5 | 14 | 3 | 0 |
| kernel/impl/readme.md | 1008 | index (impl) | none | 0 | 0 | 0 | 0 | 0 |
| kernel/impl/main.md | 7779 | impl + format | std eca kernel, `K/eca-kernel/` files, ledger | 34 | 4 | 9 | 10 | 11 |
| kernel/impl/run.md | 4851 | impl + command | aos-eca-run (executable), `X/eca/slot` | 26 | 6 | 14 | 3 | 3 |

Total about 582 rules (impl pages about 145 of them). 35 files, 139015 bytes.

## 1. Object kinds in this subtree

| kind | what AOS_OBJ would be | must it run for R checks? |
|---|---|---|
| eca (agent carrying `eca`) | endpoint folder X of a live agent proc, with `X/eca/` aspect | Yes. `aos req X eca ...` and `X agent ...` need it. Several R rules also need the llm to be a CLI adapter, or a screen to exist (`peek`). |
| eca kernel K | folder of a live proc (`.../procs/eca-kernel`, `K/.sock`, `K/eca-kernel/`) | Yes for `eca-kernel status/queue/help`. `take`, `adopt`, `drop` and `move_to` change state. |
| aos-eca-usage | X (an eca) given as argument. The program is `bin/aos-eca-usage`. | Needs a live eca with an open screen and real Claude Code for success. Refusal paths (exit 1/2) only need a live X. |
| aos-eca-run | an executable (`bin/aos-eca-run`), no running object | No. Without `AOS_ECA_KERNEL` it only execs the command (impl/run.md:17). Exit 126/127 need no K. |
| eca-a2a ext (on an eca) | the same X, with `X/eca/a2a/` and `X eca ext ls` | Live X. Almost all rules need an open screen and real Claude Code. |
| claude ext (on an eca) | the same X, with `X/eca/claude/` and `S/eca/claude/` | Live X. `ext ls`/`add`/`rm` are R/T. The content rules need a real Claude Code round. |
| eca guard | folder `X/eca/guard/` (mode, conf.json, log.jsonl) plus a hook in the CLI | The hook only runs inside a real Claude Code Bash step. |
| file formats | `X/eca/usage.jsonl`, `steps/events.jsonl`, `a2a/events.jsonl`, `X/eca/slot`, `K/eca-kernel/ledger/<date>`, `limits.json`, `S/eca/claude/hooks.json`, `skills/<name>/` | F rules need only the file. The file exists only after real CLI traffic. |
| spec folder S | `S/eca/meta.json`, `S/eca/claude/meta.json`, `skills/`, `hooks.json` | No. These are file rules. |

## 2. Examples (line numbers checked with cat -n)

R (read-only, exit code, live X):
- main-screen.md:27: `aos req X eca open -a` returns exit 2 with one sentence, opens nothing.
- main-screen.md:66: first line of `peek status` equals first line of `X agent status`. Line 67 adds `slot:`.
- restart.md:20: on a fresh-mode eca, `X agent compact` exits 0 with `nothing to compact`.
- kernel/queue.md:18-27: `eca-kernel queue` first line `running <held>[/<limit>] waiting <w>; mem ..; cpu ..`.
- kernel/main-detail.md:14: `K ext ls` prints `eca-kernel`; `ext rm eca-kernel` exits 1.

T (side effects, waiting, real CLI):
- main.md:35: with the screen open, a call through the llm is blocked at once with non-zero (not 3). Needs `open` first.
- kernel/main.md:56: `take` prints `slot <n> <key>` and the request stays open and holds the slot.
- kernel/queue.md:43-44: `drop` gives exit 5 to the waiter, and 1 for a held slot.
- eca-a2a/main.md:48: delivery fails if the CLI has not taken the message in within T (default 30 s, eca-a2a/impl.md:23). Needs real Claude Code.
- impl/main.md:26: `--wait` default is 600 s.
- impl/run.md (kernel/impl/run.md:25): K unreachable gives exit 125 after 30 s.

N (not checkable from outside):
- guard.md:52-55: "What it cannot stop" (four negatives).
- main.md:56-58: "Three things left alone". main.md:30-31: how the conversation is shared is up to the implementation.
- kernel/main.md:97-98: K never starts, signals or kills a CLI.
- claude/main.md:89-103: the duty table, which assigns jobs between aos and Claude Code.
- claude/keep.md:25: the entry checks only the OS user (security property).

F (file format, read-only):
- ledger.md:14: usage.jsonl line has `at`, `sec`, `kind`, `cli`.
- events.md:19: each line has `seq`, one more than the last.
- kernel/impl/main.md:83-91: ledger keys `t, from, cli, how, wait, sec, mem_peak, cpu_sec, rc, measured`.
- kernel/impl/run.md:66-72: `X/eca/slot` keys `state, number, since, cli, how, kernel, pid, start`.
- kernel/main-detail.md:13: `K/meta.json` has `"ext"` and `"ext-original"` both `["eca-kernel"]`.
- claude/hook.md:19: `S/eca/claude/hooks.json` has the format of the `"hooks"` part of a Claude Code settings file.

## 3. Problems for "convert all of it to decl"

(a) Same word answered by more than one kind (a check can pass on the wrong object):
- Domain prefix collision: readme.md:7 says eca accepts "words starting with `eca`". The kernel's domain is `eca-kernel` (kernel/main.md:23), which also starts with `eca`. Other names are `eca-a2a` and `eca-usage`. Whether `aos req X eca-kernel ...` on an eca means a word of eca or an unknown word is not said. Spec does not state it.
- `status`: three different answers.
  - `X agent status` and `X eca peek status` have a first line that is `idle` (eca-usage.md:24, main-screen.md:66).
  - `K eca-kernel status` first line is `idle`, `busy` or `stopping` (kernel/main.md:39).
  - A check "first line is idle" passes on an idle agent and on an idle kernel. `K/state` (aos-spec/proc) is a fourth thing, set apart at kernel/main.md:37.
- `help`: eca has `X eca help` (main-screen.md:25) and the attached program prints only the `open -a` line. Kernel has `K eca-kernel help` (kernel/main.md:23). No text of either help is required, so a `grep -qF` on help text is per-object but not shown.
- Exit-code vocabularies differ per word. eca-usage: 0/1/2/4 (eca-usage.md:57-62). eca-kernel: 0/1/2/5 (kernel/main.md:122-127). aos-eca-run: 75/125/126/127 (kernel/impl/run.md:35-42). `1` means "refused" in all, `2` means "wrong call" in all, and `5` and `4` mean different things.
- Unknown-word exit 2: no page in this subtree says that an unknown word on eca or on K exits 2. That is left to aos-spec/base/req, outside my subtree. kernel/main.md:15 says only that K has none of exec/kill/ls/procs. `kernel` can mean proc kernel, llm kernel (kernel/main-detail.md:11) or eca kernel. Checking "K is not a proc kernel" is done by the absence of words.
- eca and eca-a2a and claude are all X. The "object" for three specs is the same folder; only `X eca ext ls` tells which are carried. claude is carried without being listed (claude/main.md:21-25), so a check on the list file F gives a different answer than `ext ls` R.

(b) Rules that need a running thing, a model, network, or another machine:
- Real Claude Code and a model: nearly all of main.md "Joining a running turn" (:40-50), main.md:28 "messages must still be answered", eca-a2a/main.md (:33-96), claude/compact.md:30-39, claude/session.md:15-25, claude/hook.md three events (:36-40), guard.md block/log (:20-26, :32-34). Cost: each is at least one model turn.
- Terminal/screen: open, close, peek, `open -a` (main-screen.md), eca-usage (whole page), eca-a2a (screen must be open), impl/main.md tmux rules.
- Network / other machine: claude/keep.md:17 (Anthropic servers) and claude/session.md:13 (instance moved to another machine) are statements only; they cannot be checked. Kernel on Windows (kernel/main.md:116) needs WSL.
- Environment variables set at start: `AOS_ECA_KERNEL` (kernel/main.md:27-33, main.md:15, main-screen.md:41, 67) means two runs with and without it. Not checkable if the live eca was started without it. Also `AOS_AGENT_SELF` (restart.md:22-26).
- systemd: kernel/impl/main.md:68-73 and run.md:50-60 need systemd user scope and cgroups; the readings come every 10 s.

(c) Rules about file formats or code layout, not a live object:
- events.md, ledger.md, eca-a2a/events.md, kernel/impl ledger, `X/eca/slot`, claude/hook.md:19 (hooks.json), claude/skills.md:17 (`S/eca/claude/skills/<name>/`), claude/impl.md:12 (`ext-deleted` in `X/eca/meta.json`), impl/guard.md:19 (`conf.json`, `log.jsonl`), main-screen.md:21 (`X/eca/.exec`), as-eca.md:21-26 (where things are, `no X/eca/.sock`).
- Index pages state code location: index.md:23 and impl/readme.md:17 "the implementation is `proto9/lib/agent/eca`".

(d) Pure guide or prose with nothing checkable: index.md, claude/readme.md, impl/readme.md, kernel/impl/readme.md, most of claude/keep.md (14 of 16 are N), claude/main.md duty table.

(e) Existing decl.json (v1): none in this subtree (`find` for `*decl*` found nothing). Related older declarations are mentioned: eca declares `"cost"` with kind `slot` in `X/.decl/` (as-eca.md:30-33: `req eca open` = `{"slot":1,"mem":null}`, `req agent say/ask` = `{"slot":[0,1],"sec":[0,<limit>]}`), and the std eca kernel writes `K/.decl/x.json` and `K/.decl/eca-kernel.json` from its help rows (kernel/impl/main.md:15). These belong to aos-spec/base/decl, not the new form.

(f) How conformance is checked / existing tests:
- No sentence like "`ok` means only what can be measured without changing anything" found in this subtree (grep found none).
- Existing tests: `proto9/test/eca/peek-llm.sh` (test/README.md:43-47): `eca peek status` a2a line, with a stub `claude` first on PATH ("never a real CLI"), boots its own tree. Also `proto9/test/llm/` (llm client and hook seal, untracked) and `proto9/test/decl/` (reader/linker harnesses for the old `.decl`). So the repo already tests eca only with a stub CLI, not a real model.

(g) Expensive or slow:
- Real model/CLI: all rounds (main.md, a2a main, compact item, hooks events, guard stops).
- Waits over 2 s: `--wait` 600 s (impl/main.md:26), a2a T 30 s (eca-a2a/impl.md:23), eca-run 30 s retry (kernel/impl/run.md:25) and 3 s again, kernel judge every 10 s (kernel/impl/main.md:58), eca-usage `-t` default 15 s (impl/eca-usage.md:12), CLI wait on close 5+3 s (impl/main.md:36), llm limit 10800 s (impl/main.md:64), orphan check 1 s.
- Files: events.jsonl rotation at 4 MiB (events.md:24), usage.jsonl 1 MiB (ledger.md:21), a2a 1 MiB (eca-a2a/events.md:26), guard log 8 MiB (impl/guard.md:19): each needs a big file written to see rotation.

Other things seen:
- Several rules are conditional on an unreadable state: "Nobody checks whether its llm is a CLI adapter" (as-eca.md:11); "Which CLIs" is "up to the implementation" in about 12 places (e.g. main-screen.md:15, main.md:50, eca-a2a/main.md:9). A decl cannot assert them.
- Many pages open with a "see" line pointing into other specs (aos-spec/agent, base/ext, llm). A sub-check on those specs is implied but not written as such.
- Rules whose behavior is defined by order or time among internal steps (N): restart.md:26-28 (which refusal first), main.md:21-22 (image check before screen check), eca-a2a/main.md:35.

## 4. Rough share per object kind (of counted rules)

| object kind | pages | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|---|
| eca agent (top-level pages except eca-usage) | 9 | 141 | 15 | 50 | 24 | 11 |
| aos-eca-usage (command) | 1 | 19 | 47 | 42 | 11 | 0 |
| claude ext | 7 | 127 | 9 | 31 | 50 | 9 |
| eca-a2a ext | 4 | 66 | 3 | 62 | 21 | 14 |
| eca kernel (spec) | 4 | 84 | 24 | 48 | 23 | 6 |
| impl pages (all four folders) | 8 | 145 | 14 | 32 | 34 | 20 |
| whole subtree | 35 | 582 | 14 | 42 | 31 | 12 |

(R=84, T=245, N=182, F=71 out of 582. T and N together are about 73%. The eca kernel has the best R share among the spec parts apart from eca-usage because `status`, `queue`, `help` and the exit-2 argument rules can be called without side effects and without a model.)
