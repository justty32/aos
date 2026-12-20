This file is the decl-all-1220 reader's inventory of proto9/spec/proc/ (hook, kernel, ns) and other/ (peer): rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/proc/ (hook, kernel, ns) and proto9/spec/other/ (peer)

Read-only pass (cat/sed/grep only). Rule counts are my own hand count (±10%). `?` = unsure bucket.
Paths are under /home/lorkhan/repo/aos/proto9/spec/. Bytes from `wc -c`.

## Table

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| proc/decl.json | 592 | format (decl v1) | any-proc (with a sock) | 4 | 3 | 1 | 0 | 0 |
| proc/readme.md | 2738 | index | none | 0 | 0 | 0 | 0 | 0 |
| proc/main.md | 5408 | object | any-proc | 27 | 11 | 5 | 9 | 2 |
| proc/main-detail.md | 2145 | object | any-proc | 11 | 2 | 4 | 5 | 0 |
| proc/pause.md | 730 | object (optional branch) | any-proc that pauses | 4 | 0 | 3 | 1 | 0 |
| proc/cwd.md | 822 | object (optional branch) | any-proc that has cwd | 6 | 1 | 4 | 1 | 0 |
| proc/log.md | 6626 | object + format | any-proc (log); log file | 47 | 5 | 8 | 30 | 4 |
| proc/hook/readme.md | 1532 | index | none | 0 | 0 | 0 | 0 | 0 |
| proc/hook/main.md | 4299 | object | hook holder R (any object that has `<D> hook`) | 26 | 4 | 19 | 3 | 0 |
| proc/hook/main-detail.md | 2758 | object | same | 15 | 2 | 9 | 4 | 0 |
| proc/hook/impl.md | 374 | impl | hook holder | 2 | 0 | 2 | 0 | 0 |
| proc/kernel/readme.md | 3212 | index | none | 0 | 0 | 0 | 0 | 0 |
| proc/kernel/main.md | 7415 | object | kernel | 39 | 10 | 16 | 5 | 8 |
| proc/kernel/main-detail.md | 7061 | object | kernel | 30 | 2 | 21 | 7 | 0 |
| proc/kernel/main-restart.md | 5480 | object | kernel | 34 | 5 | 22 | 6 | 1 |
| proc/kernel/main-detail-restart.md | 4027 | object | kernel | 15 | 0 | 12 | 3 | 0 |
| proc/kernel/exec.md | 5321 | object | kernel | 32 | 0 | 26 | 5 | 1 |
| proc/kernel/log.md | 5681 | object | kernel | 30 | 0 | 20 | 10 | 0 |
| proc/kernel/rename.md | 4066 | object | kernel | 23 | 0 | 15 | 8 | 0 |
| proc/kernel/registry.md | 2170 | object + format | kernel, `X/kernel/conf.json` | 9 | 0 | 8 | 0 | 1 |
| proc/kernel/ls.md | 1829 | object | kernel | 15 | 10 | 3 | 2 | 0 |
| proc/kernel/as-kernel.md | 4863 | object | agent that carries kernel (= kernel) | 23 | 0 | 17 | 5 | 1 |
| proc/kernel/impl.md | 2345 | impl | kernel | 13 | 0 | 8 | 5 | 0 |
| proc/ns/readme.md | 2287 | index | none | 0 | 0 | 0 | 0 | 0 |
| proc/ns/main.md | 6268 | object + format | proc started shut in; ns list file; `X/ns/` | 56 | 1 | 44 | 5 | 6 |
| proc/ns/main-detail.md | 6971 | object + format | same | 54 | 0 | 33 | 12 | 9 |
| proc/ns/kernel.md | 7494 | object | kernel (that shuts procs in) | 48 | 1 | 38 | 9 | 0 |
| proc/ns/impl.md | 2499 | impl | ns mechanisms (bwrap, cgroup, Windows) | 14 | 0 | 4 | 10 | 0 |
| other/readme.md | 708 | index | none | 0 | 0 | 0 | 0 | 0 |
| other/peer/readme.md | 2327 | index (+guide) | none | 0 | 0 | 0 | 0 | 0 |
| other/peer/main.md | 6944 | object | peer (port N), attached program `N/peer/.exec` | 54 | 7 | 20 | 22 | 5 |
| other/peer/main-detail.md | 5207 | object | peer | 38 | 2 | 9 | 24 | 3 |
| other/peer/wire.md | 3726 | format | hub (git/files), bundle JSON, list JSON | 26 | 0 | 0 | 12 | 14 |
| other/peer/impl.md | 4681 | impl | peer: `N/peer/` files, `conf.json` | 35 | 0 | 0 | 18 | 17 |

Notes on counts:
- Shares of R are low because most rules need the side effect of starting/stopping/adding something. Rules "a refused call changes nothing" (e.g. `cwd set` of a relative path, `exec` of a relative target, `hook add` of a bad event) I put in T (they live next to a mutating call), but they are harmless to run; if a checker allows "refusal tests", about 25–30 of the T rules in kernel/exec.md, kernel/log.md, kernel/main.md, hook would move to R.
- proc/log.md: 30 N is mostly the Details section (who connects stderr, append mode, "stays out of the log"). I counted the `X log` content rules (1 KiB, 20 lines) as R; the order `log > log.json > …` (log.md:26) as T? (needs several files).
- ns tables (merging, fs keys, `rest` values): each row counted as a rule and put in T (checkable only by starting a shut-in proc and probing from inside, or by reading `X/ns/list.json`).
- ns/main.md:29-37 and :49-56 key tables: counted F 3 (list is JSON object, keys, fs object) because they are format of a list file; the behaviour of each key is T.
- peer/main.md table of addresses (:22-26) counted N (needs a machine M).

## 1. Object kinds in this subtree

| kind | AOS_OBJ would be | must be running for R? |
|---|---|---|
| any-proc (proc/main, main-detail, pause, cwd, log) | endpoint folder of ANY live proc: a kernel, an agent, a timer-like proc… e.g. `$AOS_KERNEL/kernel/procs/<id>` or the top kernel's folder X (the folder that has `.sock` or `.in`/`.out`). Spec: "A proc with a sock also accepts…" (proc/main.md:47-49) | Yes for `X state/log/help/unknown` (they are requests). `X/state` is a file (main.md:34) but it exists only while running (main.md:38). Rules for a proc without a sock (read `X/state` directly) exist: main-detail.md:17, log.md:144 |
| kernel (proc/kernel/*) | endpoint X of a running kernel (top kernel, or one under a kernel, or an agent carrying `kernel`, as-kernel.md:16). `X/kernel/` is the aspect folder (kernel/main.md:15-25), `X/kernel/procs/<id>` the child instances (main.md:112) | Yes. Even `ls -j`, `procs`, `ls -l` need the kernel answering. A kernel not running = not a fit |
| agent carrying kernel | an agent endpoint whose `X ext ls` prints `kernel` (as-kernel.md:11-14) | Yes |
| hook holder (proc/hook/*) | any endpoint R that has a domain D with `D hook …` (hook/main.md:7). Which domain is not in this spec: "A domain that uses the hook interface defines…" (hook/main.md:21) | Yes. And hook rules R-ls need at least one registered hook to say anything (main.md:54) |
| proc started shut in / ns (proc/ns/*) | a proc endpoint X with `X/ns/list.json` (ns/main.md:151-157). Rules about the list are about a JSON file (list), which is F | Behaviour rules: running proc, and probing from inside it. `X/ns/list.json` is a file |
| ns list file | a `.json` file (ns/main-detail.md:18) | No |
| `X/kernel/conf.json`, `X/kernel/ns.json` | files (registry.md:13, ns/kernel.md:22) | No |
| peer / port | N = endpoint of an agent (or a link to it) (peer/main.md:13). The attached program `N/peer/.exec`, called `aos exec N/peer <action>` (main.md:50): an executable folder, not a running object | The port agent need not run for `ls`, `status`, `help` (program runs in caller's process, main.md:50); `sync` needs a hub |
| hub | a git repo / store of files (wire.md:11) | No process. Needs the store |
| stub | folder `N/root/<path>` (peer/main.md:32) | No |

Not an object: `proc/decl.json` (a decl file; its X is "any-proc with a sock", see 3(e)).

## 2. Examples

**R (read-only, exit code only, against a running X)**
- proc/main.md:36-37 + :51: `X state` stdout equals `X/state`; `X status` equals `X state`. (`aos req X state` vs `cat X/state`.)
- proc/main.md:66: unknown call (also no argv, main.md:66) -> exit code 2.
- proc/main.md:56-58: `X help` exit 0, one line per word, lists `ctl state status log`.
- proc/kernel/ls.md:17 and :32-36: `ls -j` prints one JSON object per line with keys `id kind status target` always.
- proc/kernel/main.md:106: `procs <missing id> …` -> exit 127.
- proc/kernel/main.md:81: kernel commands never print to stderr (compare stderr to empty).
- other/peer/main.md:52: `aos exec N/peer <unknown>` -> exit code 2; `ls`/`status` change nothing (:81).

**T (side effects or waiting)**
- proc/main.md:20 `ctl stop` exit 0; :24-27 pending calls answered before stopping.
- proc/kernel/main.md:41-42 `exec` returns proc id on last line within 1 s; main.md:71 `kill` waits up to 5 s (kernel/impl.md:19 then SIGKILL; 20 s for a kernel).
- proc/kernel/rename.md:11-16 `rename` exit 0, old path gone.
- proc/hook/main.md:34-37 `hook <event> add …`, :80 blocking hook non-zero exit blocks; hook/impl.md:11 60 s timeout.
- proc/ns/kernel.md:11 `exec --ns <file> <target>` shuts in; ns/main.md:140 start refused when a list cannot be applied (exit non-zero).
- other/peer/main.md:64 `sync` exit 0/1; :85-100 `hold`/`go`; :66 only one `sync` at a time.

**N (not checkable from outside)**
- proc/main.md:76-78 `ctl` and `state` belong to proc: other domains add no `ctl` subcommands (cross-spec property over all domains).
- proc/log.md:60 passwords, keys, env, conversations stay out of the log (security / "never").
- proc/kernel/main.md:63, :77 "Each kernel decides…", "may take extra arguments"; kernel/rename.md:46 "Never both names, never neither" (crash recovery).
- proc/ns/main.md:62 writes to unwritable paths "fail immediately. Do not stage them or ask a person"; ns/main-detail.md:63 Windows `net: off` leaves local TCP and browser URL open.
- other/peer/main.md:43 letters with other `from` are answered with `FAILED` (needs M); :112-116 the model of the port "does not change… never given titles"; main-detail.md:24-30 table of what the receiving port does.

**F (file/folder format, read-only inspection)**
- proc/log.md:26 file choice `log > log.json > log.md …` is about names on disk (counted T? above); log.md:119 `X/log` is 0600 (stat); log.md:131 UTC time form `2026-12-07T14:46:38Z`.
- proc/kernel/main.md:24 `X/meta.json` has `"ext"`, `"ext-original"` = `["kernel"]`; :27 `X/.decl/x.json`, `kernel.json`; :112 `X/kernel/procs/<id>` folder; :118 added instance is a symlink.
- proc/ns/main.md:151-157 `X/ns/list.json`, `X/ns/` holds `list.json` and `tmp/`; ns/main-detail.md:72-73 `mem`/`cpu` value format.
- other/peer/wire.md:18 layout `mail/<to>/<from>/<UTC>-<n>.json`, `tree/<m>.json`; wire.md:30-33 bundle keys; :53 `"aos_peer": 1`; peer/impl.md:29-39, :45-56 `conf.json` keys.

## 3. Problems for "convert all of it to decl"

### (a) Same words answered by different kinds: kernel vs agent (vs any proc)

What the spec says each answers:

| call | any proc with a sock | kernel | agent |
|---|---|---|---|
| `X help` | exit 0, one line per word: proc's own words (`ctl state status log`, `src` if any) and each domain X carries (proc/main.md:56-59) | nothing of its own; domain `kernel` is a domain X carries (kernel/main.md:13, :24). `X kernel help` is only through base call-help.md:15-21 (every level answers `help`). No kernel page says what `kernel help` must list | nothing of its own in the pages I read; agent is a domain X carries (agent/main/main.md:13) |
| `X state` / `X status` | stdout = `X/state`; first line `running` or `stopping` (proc/main.md:36, :51) | same (a kernel is a proc: kernel/main.md:22 "A running kernel is a proc like any object"; main-restart.md:101 says a nested kernel answers `state` (`status`), `log`, `ctl stop`) | same proc `X state` (running/stopping) AND a different `X agent status` (= `X agent state`) whose first line is `idle`/`busy`/`paused`/`stopping` (agent/main/ctl.md:62-66). So `state` means two things on an agent, split by the domain word |
| `X kernel status`, `X agent status` | unknown for a proc not in that domain: exit 2, nothing done (proc/main.md:66-68). The spec **tells people to use this as a probe** ("send a read-only call of another domain… to ask whether it belongs to that domain", main.md:68) | `X agent status` -> exit 2 | `X kernel ls` -> exit 2 unless the agent carries `kernel` (as-kernel.md:11-14) |
| unknown word at top level `X foo` | exit 2, do nothing, stdout says what is accepted or says to call `help` (proc/main.md:66) | same, since a kernel is a proc. (Kernel spec repeats it only for `X kernel foo`, kernel/main.md:83-85, citing proc main "Unknown calls") | same by proc. For `X agent say -x` exit 2 (agent/main/main.md:25); `X agent ctl pause`/`resume` exit 2 (agent/main/ctl.md:55) |
| `X ctl stop` | exit 0 (proc/main.md:20) | exit 0, and kills its procs first (main-restart.md:103; kernel/main-detail.md:57) | exit 0; plus extra step if it carries kernel (as-kernel.md:27) |
| `X ctl pause` / `resume` | optional (proc/pause.md:11); exit 0 | not defined for a kernel | proc's `X ctl pause` is NOT implemented by agent: exit 2 (agent/main/ctl.md:55). So "optional" in proc/pause.md:11 = exit 2 on an agent |
| `X log` | last 20 lines / 1 KiB; non-zero + English if no `X/log` (main-detail.md:24, log.md:66, :142) | same; kernel's own log is none by default (kernel/log.md:39) | same |
| exit 2 on unknown (checks that "unknown word exits 2") | holds for all three | holds | holds |

So a check written for `help`, `state`, `status`, `log` or `exit 2 on unknown` from proc/decl.json passes the same on a kernel, an agent, and any other proc. It cannot tell them apart. Concrete cases where a check can pass on the wrong object:
- `aos req X foo` exit 2 passes on every proc, including a non-agent and a non-kernel (proc/main.md:66).
- `X help` lists `ctl state status log` on every proc (main.md:58); a check "X is a kernel" has to look at the `kernel` line (or `X kernel help`) — and an agent that carries kernel (as-kernel.md:16-18) answers both. An `X agent status` check passes only on an agent; but `X agent status` exit 2 on a kernel is the same code a wrong/absent word gives.
- A kernel's own `X/state`: first line `running`; an agent's `X/agent/status`: `idle|busy|paused|stopping` (ctl.md:64). A check `X status first line is running|stopping` passes on both kernel and agent; on an agent, `X agent status` has different words, so the same word `status` has two meanings (proc/main.md:37 vs agent/main/ctl.md:64).
- The proc spec says exit 2 is also for "an unimplemented optional item" (main.md:66): so `X cwd` on a proc without `cwd` exits 2 and a proc with `cwd` exits 0; a check on `cwd` cannot say "X lacks it" apart from "X is not a proc".
- Which rules hold for any proc vs only a kernel: proc/ rules in main.md, main-detail.md, pause.md, cwd.md, log.md = any proc. hook/ = any object that has a `D hook`. kernel/* = kernel only (and agent carrying `kernel`). ns/main* = any proc started shut in (the starter is "what starts it": kernel or exec). ns/kernel.md = kernel only. The word `kernel` is a domain, not a proc kind (kernel/main.md:13).
- proc/readme.md:7 says "a proc that accepts requests also accepts the two requests `state` and `log`". `help` is added in main.md:54-60 but is NOT in proc/readme.md:7 and not in decl.json (3(e)).

### (b) Rules that only hold while running / need a model / network / second machine
- Almost everything in kernel/* and hook/* needs a running kernel / holder (see section 1).
- Second machine: peer/main.md:38-44 (carried to M), :40, :43; main-detail.md:24-30 (table, receiving port); wire.md:57; all of "Letters through a port". Peer `sync` needs the hub; impl.md:11 the hub is a private git repo with the user's push key (network / credential).
- Model: peer/main.md:11, :112-116 (the model sees only envelopes); main.md:68-74 (timer-run `sync` says a message to the port's agent, waits a set time — the message is an LLM turn through `say`).
- Windows only: ns/main-detail.md:63; ns/impl.md:31-41; kernel/exec.md:51 (Windows device names).
- Needs a privileged/ system feature: ns (bwrap/cgroup v2, ns/readme.md:13, impl.md:11-25): a machine without unprivileged user namespaces cannot even start a shut-in proc; ns/main.md:134-140 says then the proc "is not started".

### (c) Rules that are really file formats / code layout
- ns/main.md:27-37, :49-56 (list format), ns/main-detail.md:18-31, :72-80 (path, mem, cpu, env value formats), :121-125 (`X/ns/list.json`).
- kernel/registry.md:13 (`conf.json` has `{"registry":"off"}`); kernel/main.md:112-122 (instances); kernel/ls.md:32-40 (keys of `-j`: read through `ls -j`, so R, not F).
- peer/wire.md in full (layout, bundle, list, version); peer/impl.md:29-56 (`N/peer/` file table, `conf.json` keys and defaults).
- proc/log.md: file naming, 0600, UTC format, 1 MiB trim (log.md:26, :49, :119, :131).
- Only "where do the files live" rules in kernel/main.md:15-18 (`X/kernel/.sock` only, `X/kernel/kill` not accepted).

### (d) Pages with nothing checkable (guide/prose)
- Index pages: proc/readme.md, hook/readme.md, kernel/readme.md, ns/readme.md, other/readme.md, other/peer/readme.md. All end with "Runnable files: none".
- Mostly N: proc/log.md "Suggestions" (:70-90, :146-151); proc/main.md:93-97 "Write little"; kernel/rename.md:43-54; peer/main.md:102-120 ("The port as an agent": model behaviour, authority); peer/main-detail.md:20-35 table; ns/impl.md (mechanisms).
- Impl pages that say "Nothing … is required by the spec" (hook/impl.md:7, kernel/impl.md:7, ns/impl.md:7, peer/impl.md:7): numbers like 60 s, 0.8 s, 5/20 s, `-2`/`-3` ids, 500 letters/16 MiB. A decl for them would be a test of our implementation, not of the spec.

### (e) Existing decl.json (v1): proc/decl.json
Only one in this subtree (592 bytes, 11 lines). Keys:
- `"decl": 1`
- `"include": ["aos-spec/base/req"]` — 1 include
- `"calls"`: 4 calls (each `help`, `usage`, and `changes`):
  - `"req ctl"`: help "stop this proc", usage `ctl stop`, `changes: true` (decl.json:4)
  - `"req state"`: usage `state`, stdout text "the content of X/state", `changes: false` (:5-6)
  - `"req status"`: usage `status`, "the same as state", `changes: false` (:7-8)
  - `"req log"`: usage `log`, stdout text, `changes: false` (:9-10)
- Not in it: `help` (main.md:54-60), `src`, `cwd`, `ctl pause` (said in readme.md:27), exit code 2 for unknown, `X/state` first-line words, `ctl stop` details. `ctl` has only `stop`; `usage` strings give no exit code.
- readme.md:27 says the declaration is the interface `aos-spec/proc` and "the words main requires of a proc with a sock". Therefore as a decl it applies to any proc with a sock, so it would be run against kernels and agents alike. Where a kernel or agent has its own decl, the spec says a running object declares words in `X/.decl/` (`x.json` for top-level, `kernel.json`, `agent.json`) (kernel/main.md:27, agent/main/main.md:15); the `x.json` is the object's top-level words — and `ctl`, `state`, `status`, `log` are top-level words, so the same words are declared both by proc/decl.json (as interface) and by every object's `x.json`.
- No decl.json or `.decl` exists in kernel/, hook/, ns/, other/ (find found only proc/decl.json).

### (f) Existing statements on conformance, and tests
- No page in this subtree says how conformance is checked (grep for "conform|measured|ok" found nothing relevant; kernel/main.md:42 "measured from when the caller starts writing" is the only "measured" and is about the 1 s reply). Every spec page ends "Runnable files: none".
- proc/decl.json is the only machine-checked object description (readme.md:27).
- Tests: proto9/test/ has `decl/` (reader, linker `aos decl --check`), `ns/exec-link.sh` (kernel exec --ns of a folder whose `.exec` is a link; boots its own kernel; relates to ns/main-detail.md:55 and ns/kernel.md:11), `eca/peek-llm.sh`, `llm/edge.sh` + `edge.py` (new, untracked; includes `hook_seal`, which is a hook-seal of the code, not a hook spec rule in this subtree). **No test program exists for proc/main (state/log/unknown), kernel (exec/kill/ls/rename/…), hook (add/rm/ls) or peer.** Peer program is at proto9/tool/peer (peer, peersync.py, peerhold.py, …) with no test file beside it (ls found none).

### (g) Expensive or slow to check
- hook/impl.md:11-15 timeouts 60 s (wait for a blocking hook to time out); hook/main-detail.md:30 notify timeout.
- kernel/main.md:71 + impl.md:19 `kill` waits 5 s then SIGKILL (20 s for a kernel); `rm --kill` / `kill` on an added proc waits up to 10 s (main-detail.md:25, :27); kernel/main.md:42 reply within 1 s; kernel/impl.md:29 lock retry 2 s.
- Restart rules (main-restart.md:70-73, main-detail-restart.md:19-30, registry.md:26, as-kernel.md:48-63): need to stop the kernel and start it again — heavy, and `kill -9` cases need destroying a kernel.
- peer: `sync` run by a timer waits 120 s before loading (peer/impl.md:53, main.md:68-74); `hold` limit is 86400 s (impl.md:54, main.md:89); `stuck_after` 21600 s; peer-clock every 30 min (impl.md:63); the port's agent is an eca on a small model (impl.md:19), so timer-run `sync` costs a model call.
- ns: `mem`/`cpu` limits (ns/main.md:93-96) need a probe proc that eats memory/CPU. ns rules on `net`/`ps` need a probe from inside.
- 2 s per require (BRIEF): kernel `exec` + `start` + `kill` cycles, `sync`, anything with sleep, do not fit in 2 s each; they go to S/test/ anyway (T).

### Which peer rules could still be checked on ONE machine
Spec says two machines (peer/readme.md:9 "need not be on at the same time"; the hub is a store, wire.md:11), but the port talks only to the hub (wire.md:11), so a local store plays both machines:
- Without any hub: `aos exec N/peer <word>` unknown word -> exit 2, English on stdout (main.md:52); `help` lists the five actions; `ls` TAB format (:78); `status` `key: value` lines (:79); neither changes anything (:81); `hold <bad time>` exit 2 (main-detail.md:65); `go` with no hold -> exit 0 "nothing held" (main-detail.md:74). Hold/go state files `N/peer/hold.json` (impl.md:36).
- Stub layout (main.md:32, :34-36, main-detail.md:15): `mail send --to <stub>` works and `to` a path without stub fails at once.
- Hub formats (wire.md): all F rules (layout, names, bundle keys, list keys, `aos_peer: 1`) can be read from a local hub repo, or from a fixture; `sync` against a local bare git (peer/impl.md:11) — even one machine with two roots and two ports (self names `a` and `b`) can run the full round trip: sync, bundle in the hub, unload, FAILED answers, hold limit, the "one `sync` at a time" lock (main.md:66).
- Still NOT checkable on one machine without a stand-in: real separate trees, "letters keep absolute paths" across machines (main.md:28), "A port does not check who wrote a bundle" (wire.md:13: a trust property over hub write rights), model rules (main.md:112-116), and git push rejections by another real writer (main-detail.md:44).
- Any of these needs a port set up (`aos-peer-setup`, an agent, timer), i.e. writing into a tree: they are T, not R.

## 4. Rough share per object kind (of my rule counts)

| group | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|
| any-proc (proc root: decl, main, detail, pause, cwd, log) | 99 | 22 | 25 | 46 | 6 |
| hook (+impl) | 43 | 14 | 70 | 16 | 0 |
| kernel (incl. as-kernel, registry, ls, impl) | 263 | 10 | 64 | 21 | 5 |
| ns (incl. impl) | 172 | 1 | 69 | 21 | 9 |
| peer (other/, incl. impl) | 153 | 6 | 19 | 50 | 25 |
| all of this subtree | 730 | 9 | 51 | 30 | 10 |

(Each group's counts: R 22/6/27/2/9, T 25/30/168/119/29, N 46/7/56/36/76, F 6/0/12/15/39; total R 66, T 371, N 221, F 72.)
Impl pages (hook, kernel, ns, peer) contribute 64 of the 730 (peer/impl alone 35); leaving them out shifts nothing much but drops N and F.
