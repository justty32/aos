This file is part 2 of w3-collect-a.md: the end of section 1 (llm/kernel, agent/eca, webchat, peer) and sections 2–3 (what wave 3 needs, rough count and cost).

← [w3-collect-a.md](w3-collect-a.md)

### llm/kernel

| Spec | Rule | Test needs | s | Harness |
|---|---|---|---|---|
| main.md:140-145 | `ctl stop`: queued/new calls `stopping` 1; sent calls finish; `kill` cuts after ≤5 s | D llm kernel, `slow 4`, limit 1, 3 callers | 8 | hook-robust (blocking hooks end on kill) |
| queue.md:13,54-60; as-llm.md:43 | hold kept across restart; timed hold over while down + log; queue lost; numbers from 1 | D, `llm hold 3`, stop, wait 4 s, start | 8 | none |
| as-llm.md:28-36,64-76 | X carries llm after stop; unreadable list → no llm + warning; `ext add` while `rm` waits fails after a few s | D agent+llm, `slow` call; ledger continues (as-llm:42) | 10 | audit-tails (`outbox.json` unreadable only) |

### agent/eca, webchat, peer

| Spec | Rule | Test needs | s | Harness |
|---|---|---|---|---|
| eca/as-eca.md:28-35 | stop closes open screen, keeps conversation and round; no reopen; blocked rounds rerun after restart | D eca (stub CLI, tmux), `open`, stop, start | 10 | none |
| eca/kernel/main.md:103-109 | `ctl stop`: waiting takers `stopping` 1, CLIs run on; restart: numbers from 1, `take --again` at once | D eca kernel, stub `pi`, 2 takers | 8 | eca-kernel-line, p-eca (no slot while stopping) |
| eca/main-screen.md:31-46 | `open --wait [s]`: one deadline for call outside + slot | stub CLI 4 s, `--wait 2` / `8` | 10 | none |
| eca/kernel/main.md:111 (impl 30 s) | starter retries a while, then turn fails | K down >30 s | **35** | none; slow opt-in |
| eca/timeout.md:12-18; eca-a2a/main.md:27-29,48 | limit kills CLI process group, counts slot wait; a2a closes with eca; T undelivered = block | stub CLI, limit 2 s, `--a2a-wait 3` (limit part: wave 2) | 6 | none |
| webchat/main-queue.md:36-48 | `max_sends` (reset at W start), named-session limit: 5 + English + status line | D W (conf.json `max_sends` 2, `max_sessions` 2), offline sends (check an offline send is counted), restart | 6 | none |
| webchat/main-queue.md:56-60, main-stage.md:44-46 | stop: queued sends `stopping`; records kept, undecided tidied after restart | needs a page: prose; records part: restart W, `ls` | 5 | webchat-http, p-webchat (port, `-t`) |
| webchat/main-send.md:76-84 | over `limit` → 2, total over → 6 | D W with `limit` 10 (a real-size message is tens of KB; wave 2) | 2 | none |
| other/peer main.md:83-108, main-detail.md:16 | `hold <time>` ends alone; hold limit refuses; N stopped: loading goes on; storage full | two roots + local bare git; short hold | 15 | peer-link (hostile commit only) |

Not here: defaults only in impl.md pages (agent 300 s, ask 600 s, tool 300 s, hook 60 s, eca 10800 s, butler 600 s, image 5 MiB/8/25 Mpx, peer 500/16 MiB, outbox 50): not requires (writing-decl). Explicit small forms (`butler_wait`, `-t`, `llm timeout 2`) are wave 2. agent/eca/restart.md is "a new conversation every round", not a restart.

## 2. What wave 3 needs

1. **Owner helper**: one script (e.g. `proto9/spec/proc/kernel/test/owner.sh`) printing K and id from `$AOS_OBJ`, exit 1 when X is not `K/kernel/procs/<id>`. First line of every restart test, after the probe.
2. **D objects** (`tree-test-*.sh`, fit-test only): D-agent (fsm-text, fake-llm), D-plain (traps TERM, leaves stale `.sock`), D-added (`ctl stop` hangs), NK (2 children, one ignores TERM), D-llm, D-eca and D-eca-kernel (stub CLI, tmux), D-wc (`max_sends`, `max_sessions`, small `limit`). About 8, over the plan's two per sub-line: give wave 3 its own `tests-restart.tsv`. A test wakes D in its trap; X is "as found" only because D is its own, never a shared fixture object (open question for the lead).
3. **Run by K**: `aos req K kernel sleep|wake|start|kill <id>` from the test; fit-test already has K's path, no new right. NK tests follow ns-nest-ro and kernel-race.
4. **Slow opt-in**: `fit-test --slow` with `slow-*.tsv` for >10 s (two 11 s added-proc cells, eca-kernel 35 s, NK of NK 20 s). Plan §4 caps fit-test at 4 min.
5. **Keep as harnesses**: portable-move, updatable-follow, kernel-race, agent-save (own roots, minutes). Wave 3 adds a note, or a narrow cell.
6. Timing tests use a tolerance (kill 5 s: accept 4.5-8 s) and `date +%s.%N` as `late.sh` does.

## 3. Rough count and cost

| Group | Rules | Cells | s |
|---|---|---|---|
| proc/kernel, proc, ns, hook | 24 | 14 | ~110 (+22 for two 11 s cells) |
| base ext | 4 | 3 | 15 |
| agent (main, timeout, park, hook, tokens, timer, mail) | 22 | 14 | ~95 |
| agent extensions | 8 | 4 | 40 |
| llm/kernel | 8 | 4 | 32 |
| eca, eca kernel, a2a | 8 | 5 | 40 (+35 slow) |
| webchat, peer | 9 | 5 | 30 |
| **Total** | **~83** | **~50** | **~365 s default (6 min) + ~60 s slow-only** |

portable and updatable stay in `run` (about 2 min each). Most cells are 3-8 s; a shared D-agent and one NK cut the objects to about 8.
