This file continues the reading results of item 2 of alt-audit-1220: contradictions between pages of `proto9/spec`, part 2 of 3 (the remaining MED findings).

# 02 — spec contradictions (2/3)

Paths are under `proto9/spec/`.

## MED (continued)

### M8 — eca kernel: "the slot is returned when its connection is gone" vs "only when its CLI ends" vs orphans

- A: `agent/eca/kernel/main.md:57` "the slot is returned when its connection is gone. No word returns it."
- A2: `agent/eca/kernel/main.md:71` "However the holder ends (cancelled, timed out, killed), its connection is gone, so the slot is returned."
- B: `agent/eca/kernel/main.md:98` "K never starts, signals, slows, or kills a CLI, nor asks a holder to end: a slot is returned only when its CLI ends."
- C: `agent/eca/kernel/main.md:75` "When the holding connection is gone but K still sees the CLI's processes … the slot stays, as an orphan."

Three return conditions sit in one file, and lines 57 and 71 (and `readme.md:7`) do not mention the orphan exception. Line 98 also fails where there is no scope line (no systemd; a Windows CLI). There a dead holder's slot is returned while its CLI still runs.

Confidence: verified by reading.

### M9 — "One computer has one eca kernel" vs one eca kernel per tree

- A: `agent/eca/kernel/main.md:13` "A slot is the right to run one CLI. One computer has one eca kernel."
- B: `agent/eca/kernel/main.md:117` "It holds a slot of the eca kernel of the tree that started it (in WSL)"
- B2: `agent/eca/kernel/impl/main.md:69` "another eca kernel on the computer may use the same slice."

The definition says one per computer, which makes it a global count across trees. The Windows rule and the implementation both assume one per tree.

Confidence: verified by reading.

### M10 — eca kernel cannot be reached: the starter "tries again for a while", but `open` refuses at once

- A: `agent/eca/kernel/main.md:113` "While K cannot be reached, no new CLI starts: the starter tries again for a while, then gives up"
- B: `agent/eca/main-screen.md:45` "The eca kernel cannot be reached: open refuses at once, also with `--wait`."
- B2: `agent/eca/impl/main.md:30` "an unreachable eca kernel is not tried again"

`open` starts the screen's CLI, so it is a starter in K's sense.

Confidence: verified by reading.

### M11 — eca-run examples leave out `--eca-kernel`, so by eca-run's own rule they take no slot

- A: `agent/eca/kernel/impl/run.md:17` "Without `--eca-kernel`, eca-run becomes the command itself, in the same process: nothing is asked or counted."
- B: `agent/eca/kernel/impl/run.md:83-84` `aos-eca-run claude -- claude -p …` / `aos-eca-run --adopt 12 3f9a0c1d2e4b5a69 --how screen claude -- claude …`

The `--adopt` example adopts nothing without a kernel. `agent/eca/impl/main.md:11,31` always pass `--eca-kernel <K>`. This is an impl page, so the weight is lower.

Confidence: verified by reading.

### M12 — The claude implementation maps only two of the three `eca_stop` sources

- A: `agent/eca/claude/hook.md:39` "`"hook"`: the source CLI hook event, `Stop`, `StopFailure`, or `Interrupt`"
- B: `agent/eca/claude/impl.md:47` "Map Claude Code hooks as follows: `SessionStart` to `eca_session`, `Stop` and `StopFailure` to `eca_stop`, and `PostCompact` to `eca_compacted`."

`Interrupt` is registered in `eca-a2a/impl.md`, so the mapping is split across pages. Under the same heading, the claude impl reads as complete when it is not.

Confidence: verified by reading.

### M13 — attention cites limit calls that impl/std/limit does not define

- A: `agent/attention/main.md:61` "`U attention limit ls|status` and `U attention readings` are the calls of aos-spec/impl/std/limit."
- B: `impl/std/limit/main.md:28-34` defines only `R D limit ls` and `R D limit set <number> <max>`.

`limit status` and `readings` appear nowhere in impl/std/limit (grep).

Confidence: verified by reading.

### M14 — attention requires `then: wait` to act as `refuse`; limit allows `wait` on held readings; attention's impl calls it a choice

- A: `agent/attention/standard.md:98` "`then: wait` is treated as `refuse`" (a branch rule)
- A2: `agent/attention/standard.md:93` "| `waiting` | held | asks not yet answered |"
- B: `impl/std/limit/main.md:67` "Held readings allow `wait` or `refuse`."
- C: `agent/attention/impl.md:62` lists the same `wait`→`refuse` under "Choices of ours".

The one rule is stated as required (standard.md), as an implementation choice (impl.md), and against the shared rule (limit). attention's rule pages also depend on aos-spec/impl/std (exit 5, `limits.json`). By `readme.md:18` impl comes last in the order ("base, proc, llm, webchat, agent, other, then impl"), and `impl/std/limit/readme.md:11` says "The specs require none of this".

Confidence: verified by reading.

### M15 — `proxied` is called an ended ask and also one the user can still answer

- A: `agent/attention/main.md:49` "exit 1 when the item ended with no answer, the first line saying which way: … `proxied`"
- B: `agent/attention/butler.md:51` "the user may still answer: the ask then becomes `answered`, `listen` exits 0 with the user's words"
- C: `agent/attention/main.md:86` "An ask stays open, counted as waiting, until it is answered, dropped, expired or withdrawn." This list leaves out `proxied`, so a proxied ask stays open.

`listen` on a proxied ask exits 1 by main.md:49, but it should keep waiting by main.md:86 and butler.md:51.

Confidence: verified by reading.

### M16 — peer relies on a full mailbox that agent/mail never defines

- A: `other/peer/main-detail.md:16` "Each of the two storages has the limits of a stopped agent's mailbox. When one is full, sending to the stub fails at once."
- B: `agent/mail/main/main.md` has no limit and no full state for a stopped recipient's storage. `agent/mail/main/send.md` says of kept letters "there is no limit".

Confidence: verified by grep of agent/mail. The mail line was editing these files during the audit, so re-check after it lands.

### M17 — `notify.json` and `window.json` both own `hold_first`, with opposite rules on who may change it

- A: `llm/kernel/impl/notify.md:31` "| held long | the line has been held `hold_first` |"
- A2: `llm/kernel/impl/notify.md:88` "`L/llm/notify.json` holds the thresholds named in "Conditions". The worker may change it."
- B: `llm/kernel/impl/notify.md:97-100` `{"window": "<root>", "hold_first": 600, …}`, then "The worker does not change this file"

This is an impl page, so the weight is lower.

Confidence: verified by reading.

### M18 — `llm call` exit codes: main makes 5 an optional implementation choice, but two branches require it

- A: `llm/kernel/main.md:158` "Map other non-zero codes … to 1 unless the implementation preserves some codes, for example 5 when a limit blocks a call. The implementation decides which to preserve."
- B: `llm/kernel/hook.md:56` "Return 5: blocked … This adds a code to "llm call exit codes" in main."
- B2: `llm/kernel/queue.md:67` "Its caller gets exit code 5"

The table in main (0–3) and "llm call exit codes" in main-detail leave out the 5 that the branches require.

Confidence: verified by reading.

### M19 — compact's `compacting` status line goes in a different place in compact and in agent's impl

- A: `agent/compact/main.md:43` "the first line of `X agent status` is paused, with an extra `compacting` line after the second line."
- B: `agent/impl.md:19-21` "After the first line come, in this order: - `compacting`, …"

Also, `agent/main/ctl.md:64` says that lines after the first are not specified, yet compact (a spec page) fixes one.

Confidence: verified by reading.

### M20 — `which call` exit code in the "neither side, not a folder" case

- A: `base/cmd/which.md:32` "Returns 0 if `aos call` would send a request or run something, 1 if it would not: both sides answer, neither does, or X is not a folder and has nothing to run."
- B: `base/cmd/which.md:57` "Neither, X not a folder: `call <X>: exec, default (<X>)`."
- B2: `base/cmd/req.md:54` "Neither side: if X is a folder, exit code 126 …; otherwise use `aos exec X [argv…]`."

When neither side answers and X is an executable file, `aos call` runs it, which should give 0. Line 32 lists "neither does" under 1 without the folder condition.

Confidence: verified by reading. The text can be read as ambiguous rather than wrong.
