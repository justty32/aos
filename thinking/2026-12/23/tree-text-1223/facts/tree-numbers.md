Sizes of one live aos tree (45 nodes, 2026-12-23 12:48:48 CST) and what turning it into text would cost in model tokens.

Method: read-only; listings and stat, `meta.json`, `@state`, settings; ledgers only for newline counts. History, mail, system text, tool list, llm line and goal share one file per agent (`agent/save.json`), so a script parsed that file and printed only lengths, counts and settings tallies, never content. The tree is live: history grew by about 0.1 MB within a minute.

## 1. Totals

- Nodes 45 (root included). Depth below root: 0:1, 1:5, 2:33, 3:4, 4:2.
- Running 43; not running 2 (one fsm agent, one service; neither has `@state`).

| Kind | Count | How decided | Also a kernel |
|---|---|---|---|
| eca agent | 15 | `ext` has `eca`, no `peer/` folder (one also carries `llm`) | 5 |
| fsm agent | 15 | agent state, no `eca`, model llm line | 1 |
| peer or remote door | 3 | has a `peer/` domain folder (these are eca agents too) | 0 |
| human-desk agent | 3 | llm line is `human-llm` (no model tokens) | 1 |
| kernel only | 5 | `ext` is just `kernel` | 5 |
| llm kernel only | 1 | `ext` is just `llm` | 0 |
| service | 3 | one eca slot kernel; two web front ends without `meta.json` | 0 |

## 2. What each kind has

Number of nodes with each item. "system" = non-empty system text; "src" = source recorded by its kernel; "cwd" = cwd set in that record; "history", "mail", "tools" = non-empty; "ledger" = any ledger or usage file; "timers" = timer list file (non-empty in brackets, judged by size).

| Kind (n) | meta | state | system | src | llm line | cwd | tools | history | mail | ledger | goal | timers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eca (15) | 15 | 15 | 15 | 15 | 15 | 13 | 14 | 15 | 12 | 15 | 0 | 15 (3) |
| fsm (15) | 15 | 14 | 15 | 15 | 15 | 15 | 15 | 15 | 2 | 0 | 2 | 15 (1) |
| door (3) | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 0 | 2 | 0 | 3 (3) |
| human (3) | 3 | 3 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 0 | 3 (1) |
| kernel (5) | 5 | 5 | 0 | 4 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| llm kernel (1) | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| service (3) | 1 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

Absent: kernels, the llm kernel and services have no system text, llm line, tools, history, mail, goal or timers. The root has no source or cwd record.

Bytes per node as min / median / max / total. History, mail and tools are compact UTF-8 JSON; system is UTF-8 text; mail includes undelivered spool files; log is the node's log files.

| Kind | history | mail | system | tool list | logs |
|---|---|---|---|---|---|
| eca | 503 / 20896 / 513447 / 1513676 | 0 / 7903 / 200002 / 663179 | 1153 / 1153 / 7998 / 32494 | 0 / 591 / 731 / 8167 | 0 / 0 / 19313 / 21735 |
| fsm | 16291 / 734681 / 1982024 / 13259026 | 0 / 0 / 37384 / 63455 | 325 / 720 / 6017 / 24265 | 620 / 731 / 731 / 10844 | 0 / 1960 / 12154 / 44495 |
| door | 0 / 1888 / 2757 / 4645 | 0 / 0 / 0 / 0 | 2657 / 2681 / 2695 / 8033 | 293 / 305 / 313 / 911 | 61 / 276 / 1104 / 1441 |
| human | 0 / 0 / 198 / 198 | 0 / 0 / 2869 / 2869 | 0 / 154 / 313 / 467 | 0 / 0 / 297 / 297 | 0 / 0 / 33985 / 33985 |
| llm kernel | 0 | 0 | 0 | 0 | 5942 (one node) |
| service | 0 | 0 | 0 | 0 | 0 / 741 / 2269 / 3010 |
| all 45 (total) | 14777545 | 729503 | 65259 | 20219 | 110608 |

- History entries 6853; mail letters kept 463.
- eca and door agents: the real conversation is kept by the CLI in its own folder outside the node (not visited). The node's history is only what aos saw.
- eca nodes also hold event and step records: 19258804 bytes (median 40729, max 6538516 per eca agent), not counted above.
- Image copies: 0 bytes.

## 3. Llm calls (ledgers)

| Ledger | Files | Bytes | Lines |
|---|---|---|---|
| llm kernel | 6 | 1090619 | 5752 |
| eca usage record (per node) | 17 | 716614 | 331 |
| eca slot kernel (slot events) | 3 | 42780 | 190 |
| attention (not llm calls) | 3 | 14148 | 68 |

## 4. Settings

- Distinct model values: 12 (6 through a CLI, 6 through an API or llm kernel; "no model flag, CLI default" counts as a value).
- Agents with an llm line: 36, in 20 distinct effective cwds; 32 have a set cwd, 4 use their own node folder. Two cwds are shared, by 15 and by 3 agents.
- Description or purpose field: none exists in instance or source `meta.json` (keys seen: `ext*`, `mapping`), and no tool has an added description. The nearest thing is a goal, set on 2 agents (runtime state, not config).

## 5. Mount against `@real`

- The mount lists only child nodes, `@real`, `@state` and `.sock`. `meta.json` opens by name but is not listed.
- Everything else is only behind `@real`: history, mail, system text, tools, llm line, goal (all in `agent/save.json`); cwd and source (the parent kernel's registry); timers, ledgers, logs, event records.
- No permission errors. Sockets cannot be read as files. Two nodes have no `meta.json`. Two `secret` folders were not entered.

## 6. Cost

ASSUMPTION: 3 to 4 bytes per token. Byte totals are raw; prompt overhead and output are extra unless stated. Tool schemas and CLI built-in prompts are not measured.

**(a) Shape only, by program:** 45 lines, 1373 bytes, 0.11 s (coordinator's measurement; a rerun took 0.2 s). Model tokens to make it: 0. Reading it: 1373 / 4 to 3 = about 340 to 460 tokens.

**(b) One agent reads everything once:**
- history 14777545 + mail 729503 + system 65259 + config 30271 = 15602578 bytes. Config = `meta.json`, `@state`, llm line, tool list, cwd.
- / 4 to 3 = **3.9M to 5.2M tokens** = 20 to 27 windows of 200k.
- With eca event records: 34861382 bytes = 8.7M to 11.6M tokens, 44 to 59 windows.
- fsm history is 85% of the 15.6 MB.

**(c) Bounded digest per node:**
- config 30271 + system 65259 + last 8 KB of history (capped at what exists) 218930 + last 2 KB of mail 30553 = 345013 bytes (largest node 16232).
- In: 86k to 115k tokens. Out: 45 x 300 = 13.5k.
- **Total 100k to 129k tokens.**

**(d) Ask each model agent one question** (33 = 15 eca + 15 fsm + 3 doors; one of them is not running):
- Visible: 33 x (100 in + 300 out) = 13200.
- fsm re-read, (history + system + tool list) capped at 200k each: 1.89M (4 B/token) to 2.00M (3 B/token). The cap applies to 7 to 9 of the 15.
- eca and doors, 13 that keep a conversation: ASSUMED 20k to 200k each, since node sizes understate the CLI's history = 0.26M to 2.6M.
- eca and doors, 5 with `--fresh`: ASSUMED 10k to 30k each (CLI's own prompt plus system text) = 0.05M to 0.15M.
- **Total 2.2M to 4.8M tokens**, for one model call per agent; tool use in an answer re-reads the context again.
