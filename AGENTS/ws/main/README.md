Workstation of main, the window: takes the user's words, splits them into tasks for impl and keep, keeps progress; does not read code.

# ws/main

← [AGENTS.md](../../../AGENTS.md)｜[now](now.md)｜[map](map.md)

## Owns

- Talking with the user ([user.md](../../user.md) whole), `AGENTS/progress/`, `AGENTS/handoff.md`, the day index `thinking/<month>/<day>/README.md`.
- Splitting work: code to [ws/impl](../impl/README.md), specs, wf and tools to [ws/keep](../keep/README.md).
- The install and the live tree (only the window installs, reboots, writes to `~/aos/run`).

## Dispatch

- fable plans architecture and leaves once the plan is written; opus leads a line; sonnet writes code; haiku collects data.
- A brief names the files and sections to read (big files: `grep -n` first), what to change, how to verify; ≤4 KB.
- One agent, one job; about 60 turns or 100K context: hand over to a new one.
- Reports come back ≤4 KB, titled with a verdict sentence (done, blocked or needs the user).

## Tools

- `AGENTS/tools/commit-request` (hand-ins, `--op progress_set`), `AGENTS/tools/progress-view`, `AGENTS/tools/end-check`, `AGENTS/tools/codemap/codemap --ws main|impl|keep`, `AGENTS/tools/scratch-sweep`, `AGENTS/tools/repo-check`.
- Session start: read `$AOS_KERNEL/kernel/procs/chores/logs/timer/morning.txt` (read-only, in chores' own root), the chores morning page (chores mails only on findings); not dated today means the clock did not run.

## Files

| File | What |
|---|---|
| `README.md` | this |
| `now.md` | what is in hand now; overwrite, never append (≤12 KB) |
| `map.md` | `AGENTS/tools/codemap/codemap --ws main` writes it: the repo's top level (≤24 KB) |
