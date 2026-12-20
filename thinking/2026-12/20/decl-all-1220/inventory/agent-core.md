This file is the decl-all-1220 reader's inventory of proto9/spec/agent/ top-level files, main/, mail/, timer/, goal/: rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/agent/ (top-level files + main/ + mail/ + timer/ + goal/)

Read-only reading; nothing run. Bucket counts are my own reading (judgement calls marked "?" in notes). Rule count = bullets/sentences that state what an implementation MUST do/print/exit with/lay out.

## Table

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| ext.md | 1871 | object (+format) | agent, ext/aspect folder | 7 | 1 | 3 | 2 | 1 |
| from.md | 2113 | object | agent (say/ask/chat --from, history) | 12 | 0 | 7 | 5 | 0 |
| hook-tool.md | 4732 | object | agent + hook (before_tool) | 22 | 0 | 17 | 5 | 0 |
| hook.md | 7277 | object | agent (hooks, events, emit, started) | 40 | 2 | 33 | 5 | 0 |
| impl.md | 2716 | impl | agent (standard) | 11 | 1 | 10 | 0 | 0 |
| index.md | 3674 | index | none | 0 | 0 | 0 | 0 | 0 |
| park.md | 3237 | object | agent (+llm exit 3) | 15 | 0 | 14 | 1 | 0 |
| readme.md | 1470 | index/guide | none | 0 | 0 | 0 | 0 | 0 |
| source.md | 6039 | format (+object: S answers calls) | spec folder / agent source S | 32 | 11 | 6 | 2 | 13 |
| timeout.md | 3975 | object | agent (llm timeout) | 20 | 2 | 16 | 1 | 1 |
| tokens.md | 4490 | object | agent (usage, `agent tokens`, `llm` event) | 24 | 3 | 16 | 5 | 0 |
| main/main.md | 4720 | object | agent | 22 | 3 | 14 | 3 | 2 |
| main/ctl.md | 5059 | object | agent (ctl, status, history, system) | 32 | 7 | 20 | 5 | 0 |
| main/llm.md | 6045 | object | agent (llm, tools, cwd) | 31 | 6 | 21 | 4 | 0 |
| main/restart.md | 5222 | object | agent (restart, stop) | 28 | 0 | 22 | 6 | 0 |
| main/detail.md | 5150 | object (details of main/*) | agent | 26 | 8 | 13 | 5 | 0 |
| timer/readme.md | 1568 | index | none (points at decl.json) | 0 | 0 | 0 | 0 | 0 |
| timer/main.md | 6771 | object | timer (via agent) | 52 | 6 | 38 | 7 | 1 |
| timer/main-detail.md | 1452 | object (details) | timer | 10 | 4 | 6 | 0 | 0 |
| timer/impl.md | 2342 | impl | timer | 18 | 0 | 7 | 9 | 2 |
| timer/decl.json | 2107 | format (v1 decl) | timer | 4 calls | 4 | 0 | 0 | 0 |
| goal/readme.md | 1206 | index | none | 0 | 0 | 0 | 0 | 0 |
| goal/main.md | 3832 | object | agent with goal ext | 27 | 2 | 22 | 2 | 1 |
| goal/impl.md | 430 | impl | agent goal ext (hook/tool paths) | 2 | 0 | 0 | 0 | 2 |
| mail/readme.md | 1999 | index | none | 0 | 0 | 0 | 0 | 0 |
| mail/impl.md | 2047 | impl | mail (mail_notify, mail_gate hook) | 13 | 1 | 6 | 3 | 3 |
| mail/main/main.md | 5746 | object (+format: letter) | mail, peer (delivery program) | 36 | 5 | 15 | 14 | 2 |
| mail/main/send.md | 4362 | object | mail | 28 | 11 | 15 | 2 | 0 |
| mail/main/event.md | 5706 | object | mail + agent hooking | 23 | 2 | 14 | 6 | 1 |
| mail/main/detail.md | 2679 | object (+format) | mail | 18 | 11 | 6 | 1 | 0 |
| **total** | | | | **553** (decl.json's 4 counted in R) | **90** | **341** | **93** | **29** |

Notes: (1) The R count of main/detail.md (`history ls` defaults, truncation, `-j`) and mail/main/detail.md (`ls` column format) are "R?" — read-only, but a fresh X may have empty history/mailbox, so nothing to check without setup. (2) `ask`/`say` rules are put in T because they change history/queue; ones that need a model are flagged in section 3(g). (3) A rejected call with no state change (relative path, bad word, bad letter) is R.

## 1. Object kinds in this subtree

- **agent** (X = running agent endpoint, a proc path). Needs to run for every R check (`X agent …`). Pages: ext, from, hook*, park, timeout, tokens, main/*, impl. Also answers at `X/agent/.sock` (main/main.md:13) and declares words in `X/.decl/` (main/main.md:15).
- **agent source S** (source.md): S is a folder or program that is *run per call* (`S agent llm` runs S with argv `agent llm`, source.md:28). AOS_OBJ would be a folder / executable, not a live proc. Does not need a running X (source.md:11 `kernel exec <S>` starts it). Layout rules (S/agent/llm, system, tools/, hooks/…) are file checks.
- **timer** (X agent timer …): inside a running agent; not its own endpoint (timer/main.md:19). Running agent required. Prototype already uses X = fsm-text agent.
- **goal extension**: running agent that carries goal (`X agent ext add goal`, goal/main.md:18). Running required.
- **mail**: two faces. (a) mailbox owner `X agent mail …` (running agent). (b) **delivery program** `R/agent/mail/.exec put` — an executable file that must work while R is stopped/asleep (mail/main/main.md:46, :62; event.md:49). AOS_OBJ for (b) would be R's folder, with no running proc.
- **tool folder / tooldef / hook files**: referenced (tools add, hooks) but specified in llm/proc specs, not here.
- **letter** (JSON object, mail/main/main.md:20-27): a format, checked via `put` or `ls -j`/`show -j`.
- **ext/aspect folder** (`X/<name>`, ext.md:20): folder; only a pointer to aos-spec/base/ext.

## 2. Examples per bucket

R (read-only, exit code, running X):
- main/main.md:25 — unknown word starting with `-` on say: exit 2, message rejected, English on stdout.
- main/ctl.md:55 — `X ctl pause` / `X ctl resume`: exit 2, one English line, nothing done.
- main/ctl.md:64 — `X agent status` first line is one of idle/busy/paused/stopping. (hook.md:67: registering on a nonexistent `before_` event exits non-zero; timeout.md:14 invalid `llm timeout` input exits non-zero with usage.)

T (side effects / waiting / model):
- main/main.md:23 — say replies at once, exit 0, last stdout line is the id (queues a message).
- timer/main.md:65 — a timer runs at most 1 s late (adds timer, waits).
- timeout.md:25 — llm over the limit is killed, round stops, log line, `llm_failed` exit 124 (needs a slow fake model + wait).
- main/restart.md:52-56 — listen/ask at stop exit 1/3 (needs `ctl stop`).

N (not checkable from outside):
- tokens.md:15 — "Whether `in` includes cached input is not specified".
- mail/main/main.md:40 — "Anyone accepting a REQUEST must eventually send a final reply… Nothing checks this."
- main/ctl.md:70 — agent commands never print to stderr (all time) ; hook-tool.md:36 — "The model is not told about changes" (what the LLM sees).

F (file/folder format, read-only inspection):
- source.md:34-38 — `S/agent/llm` one line, `S/agent/system`, `S/agent/llm-timeout` one line of seconds, `S/agent/tools/`, `S/agent/hooks/<event>/notify|blockable/`.
- source.md:69-70 — file lookup order `N > N.json > N.md > N.txt > others`, `.json` auto-detect.
- mail/main/main.md:46 — delivery program fixed at `R/agent/mail/.exec` (argv `put`); goal/impl.md:11-12 and mail/impl.md:11 — paths of shipped hook/tool files.

## 3. Problems for "convert all to decl"

(a) Same word, several kinds.
- Exit 2 on a bad word is not special to agent: proc/kernel also does it. The prototype's own comment says "a kernel also exits 2 for a word it lacks" (proto timer decl: check 3 runs `help add` first). Agent rules that would pass on a kernel: main/main.md:25, main/ctl.md:55 (`X ctl pause` exit 2 — "agent does not implement" these, a kernel may), source.md:15 (unknown calls: only "non-zero").
- `X agent status` first line (ctl.md:64) vs proc `X/state`: kept separate by the spec (ctl.md:58), but `status`/`state` words exist on both; only the agent aspect path `X agent …` distinguishes.
- `help`: source.md:28 says S answers `help` like a running agent (`S help`, `S agent help`); so a source and a running agent look alike on `help` (S is not running, so a "running" requirement separates them only by liveness).
- `ext`/`ls`/`add`/`rm` words (ext.md:13-14) belong to base/ext, shared by all kinds; `X ext ls` vs `X agent ext ls` differ only by level.
- `tools ls` / `hook ls` / `llm` / `system` exist on a running agent (llm/tools.md) and on its source S (source.md:23-26): the same line can be answered by either; R checks pass on S or X.
- mail: `X agent mail …` (owner) and `R/agent/mail/.exec put` (delivery) share the word `mail` but differ in whether R runs.

(b) Only while running / needs model / network / second machine.
- Everything in main/*, hook*, park, tokens, timeout needs a running agent. Round answers need an llm: `ask`, `say`+`listen`, `done` event, `tokens`, `llm` event, parking (llm exit 3), llm timeout all need a model (fake model OK; no real model needed; no network or second machine seen in this subtree).
- Stop/restart rules (main/restart.md:48-76, timer/main.md:30-42, mail/main/event.md:57-68) need a stop and start of X; kill -9 (restart.md:37) needs killing the agent.
- Delivery to a stopped recipient (mail/main/main.md:62) requires a stopped R, and the 5 s kernel kill window (restart.md:62).
- Cross-agent: mail send needs a second agent R (could be the same machine).

(c) Rules about file formats / code layout. source.md (13 F rules, `S/agent/` layout); goal/impl.md (2 paths); mail/impl.md:11 (shipped `mail_notify` path, `mail-gate.json`); timer/impl.md:11 (`X/agent/timer/list.json`); mail letter JSON (mail/main/main.md:22-27). source.md also says "The source's internal layout is not specified" (:28) — layout rules and "S answers calls" coexist.

(d) Guide/prose pages with nothing checkable: index.md, readme.md, timer/readme.md, goal/readme.md, mail/readme.md (0 rules each). Pure N bullets inside object pages: hook-tool.md:48-50 (command-running tools), from.md:19-21, mail/main/main.md:40.

(e) Existing decl.json (v1): only `timer/decl.json` (2107 B). Keys: `decl:1`, `include:["aos-spec/base/req"]` (1 include), `calls` with 4 entries: `req` (help only), `req add` (help, usage, args×8: name, timeout, missed, every, after, at, target, argv; stdin bytes; stdout text, last = name; changes:true), `req rm` (usage `rm <name>`, args name, stdin null, stdout none, changes:true), `req ls` (usage `ls [-j]`, arg json, stdout lines TAB, changes:false). Usage line: `add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]`. Defaults in help: `-t S` (60), `--missed` once (the default). No `requires` yet (v1 = describes shape; calls prefixed `req` because it is mounted at `agent timer`). main/main.md:15 also says a running agent declares its words in `X/.decl/` (x.json, agent.json, eca.json…), per base/decl — not in this subtree.
Prototype (thinking/2026-12/20/decl-require-1220/proto/specs/timer/): decl.json = 5 read-only requires in shell way (1 sub-check of `req`; usage line; defaults `(60)`/`(the default)`; `add` without `--` exits exactly 2; `ls` exit 0 and `ls -j` lines JSON objects) + `test/late.json`+`late.sh` (adds timer `--after 1`, checks ls 6 TAB fields, missed col once|skip, `ls -j` JSON line, fires ≤2 s after add; timeout 8 s).

*Check of "20, 27, 28, 61, half of 35; test/ adds 24, 35, 64, 65":* these numbers are NOT line numbers of agent/timer/main.md. They are rule numbers in `thinking/2026-12/19/decl-v1-1219/timer-rules-main.md` (rules 1-57 of old main.md) and `timer-rules-detail.md` (58-70 of old main-detail.md). Matching lines in today's main.md: 20 blank, 24 heading "Hooking up to agent", 27 blank, 28 carry-on rule, 35 blank, 61 heading "Due, missed, failed", 64 blank, 65 "A timer runs at most 1 second late". Table meaning: 20 = usage line, 24 = last stdout line is name, 27 = once|skip default once, 28 = `-t S` default 60, 35 = `ls` one a line / `-j` JSON, 61 = `--` always required (detail), 64 = ls column list (detail), 65 = missed column is once|skip (detail). The 8 shape rules are real but live only in decl.json now: today's main.md/main-detail.md have no prose for 20, 24, 27, 28, 61, 64, 65 (main.md:9 and readme.md:23 point to decl.json instead); 35 survives as main.md:59 "`ls`: what the columns hold is in details". Rule 36 "at most 1 s late" (main.md:65) is claimed covered by late.sh (limit 2.0 s after a 1 s timer).
**Timer rules uncovered by decl+test:** the table counts 70 old rules (49 kept, 5 split, 8 moved to impl.md, 8 shape) + 4 lettered impl choices (4a, 13a, 36a, 45a). 8 shape are covered → 62 numbered rules not covered by a shape check: 8 of them are now only in impl.md (not required by spec) → **54 normative prose rules uncovered** (49 kept + 5 split), or **53 if rule 36 "1 s late" is counted as covered by late.sh**. Some of the 54 are touched incidentally by late.sh (add exit 0, `--after`, `rm` of the added name, add stdout last line) but not asserted. My own count of the current pages: 62 rules (main 52 + detail 10): R 10, T 44, N 7, F 1; prototype exercises the 8 shape ones.

(f) How conformance is checked. Nothing in this subtree says how conformance is measured or what `ok` means; the only `ok` is the `tool` event field (hook-tool.md:55). ext.md:22 says "Nobody verifies that they match actual capabilities". Index says "Runnable files: none" (index.md:35, timer/readme.md:25, goal/readme.md:22, mail/readme.md:27). No tests for this subtree in proto9/test (dirs: decl, eca, llm [untracked], ns; test/README.md names no agent/timer test). The implementation is proto9/lib/agent (index.md:35; e.g. agenthelptimer.py exists).

(g) Expensive/slow to check. 300 s defaults: llm call (impl.md:11), tool (impl.md:30), ask wait 600 s (impl.md:15), `llm timeout` kill test (timeout.md:23-25; needs a stalling fake model and reduced limit); `ask -t` timeouts (main/main.md:33-37); `ctl pause -t` (ctl.md:21); timer `--after 1` wait + ≤1 s lateness (timer/main.md:65); missed runs (timer/main.md:75-79) need stop/start; kernel kill 5 s (restart.md:62); put into a stopped R. Model-call cost: park (llm exit 3), usage/tokens, `done` event, goal remind chain — fake-model only. All 2 s per-require limit: any T rule over 2 s must go to test/.

Other facts: fsm agent (fsm-text, fake model) is **not specified in this subtree**. Only mention in spec: proto9/spec/llm/kernel/impl/main.md:32-34 (table "Model names": smart-good → `$AOS_HOME/src/fsm-text`, plus fsm-image, fsm-image-gen); code under proto9/src/fsm-text. The agent subtree has no `fsm` text at all (grep).

## 4. Rough share per object kind (rules, R/T/N/F %)

| kind | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|
| agent (top files + main/*, excl. source) | 290 | 11 | 71 | 16 | 1 |
| agent source S (source.md) | 32 | 34 | 19 | 6 | 41 |
| timer spec proper (main+detail) | 62 | 16 | 71 | 11 | 2 |
| timer incl. impl | 80 | 15 | 64 | 20 | 3 |
| goal (main+impl) | 29 | 7 | 76 | 7 | 10 |
| mail (impl+main/*) | 118 | 25 | 47 | 22 | 5 |
| **whole subtree** | 553 | 16 | 62 | 17 | 5 |

Reading: T is the largest bucket everywhere (~60%): the spec is mostly behavior over time, so a read-only decl (R) reaches ~16% of rules; the F share is concentrated in source.md. mail has the highest N (letters/status semantics, "nothing checks this").
