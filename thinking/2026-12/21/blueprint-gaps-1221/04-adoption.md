Opus's adoption table for Argon's review (05-argon.md) of the blueprint-gaps-1221 plan, plus a scratch probe that settles the post-exec wait; with these, 03-plan is final.

# 04 adoption

← [README](README.md)｜plan: [03-plan](03-plan.md)｜Argon: [05-argon](05-argon.md)

## Scratch probe (12-21, `~/aos/scratch/blueprint-gaps-1221/probe`, `src/kernel` + `src/human`, no model)

- `kernel exec h2` then at once `h2 agent ext add goal` → exit 127 "takes no requests now (no .sock…)"; the same for `goal set`. So the race is real on an idle machine: **the wait comes back** (plan change 1 reversed; fable's r1 rule: one failure → add it back).
- `mail send` to a proc exec'd a moment ago → exit 0, "is not running; the letter will be read when it starts"; `mail ls --in` then shows it (spool).
- An empty kernel's `kernel/procs/` is empty; a human with no kernel has no `kernel/procs/`. `kernel rm --kill` returned in 0.7 s with the folder gone.

## Argon (A) review

| # | Point | Adopt? | What changes |
|---|---|---|---|
| A1 | `aos()` inherits stdin; `-` in goal/topic; send's title/topic rules | yes | `aos(home, words, stdin='')` always passes `input=`; goal text on stdin; mail `--topic=<T>` and title after `--` if send takes `--` (builder checks `parse_words`; else keep the `-` refusal); call-time letter checks copy send.md (no TAB/control chars, topic ≤ 80, nonempty) |
| A2 | 0.8 s exec wait → race | yes (probe agrees) | before the first request to a proc this run exec'd: poll `aos req <x> agent status` (target has `agent/`) every 0.1 s, ≤ 30 s; timeout → Stop, exit 1 |
| A3 | forcing `ext_add goal` clashes with sources that carry it | yes | `goal=` needs `goal` in the effective agent ext (base `agent/meta.json` ext + src ext_add − ext_rm + proc ext_add − ext_rm), checked in `check()`; call time only refuses `proc(goal=, ext_rm={'agent': ['goal']})`. Test (b) uses a `src()` of `src/human` with `ext_add={'agent': ['goal']}` |
| A4 | refs in `mail.from`; `_refs_built` misses a ref to a left proc itself; Src targets | yes | `check_refs`/`_refs_built` look at `mail[].from` too and include the left proc itself; for a Src, check `<base>/agent`; a ref'd sender's target/base must have `agent/` |
| A5 | destroy must not run build's check; compare read-only | yes | `check_destroy()`: `bin/aos`, root answers, `--src` given/absolute/outside home when the blueprint has `src()` (folder may be missing); `compare()` returns "missing" when absent and builds its temp copy in the system temp dir |
| A6 | post-order walk; `AOS_PROC_SELF` prefix; `log`/`ns` | yes | recursive post-order per level, reverse dict order; realpath on both, `self == x or self.startswith(x + os.sep)`; destroy also keeps a proc whose ls row has `log` or `ns` (build's `_differs` unchanged) |
| A7 | timers checks | yes, within spec | checks as listed by Argon, values from spec `timer/main-detail.md`; deep-copy; `timers is not None` so `{}` writes an empty file; `bsrc.check()` needs `base/agent/` |
| A8 | duplicate `--src`, unknown flags; `_vars` reset; S5 path | yes | parser refuses a repeated `--src` and unknown `-` words (exit 2); `load()` resets in `finally`, `var()` outside load → BlueprintError, read twice is fine; S5 runs `<env>/repo/proto9/test/run <env>/home` |

## Argon (B) proposals

| # | Proposal | Adopt? | Why |
|---|---|---|---|
| B1 | stdin plumbing, goal on stdin, `--topic=` | yes | = A1 |
| B2 | readiness poll | yes | = A2 |
| B3 | effective ext for goal | yes | = A3 |
| B4 | destroy matching, post-order, own check | yes | = A5, A6 |
| B5 | `team.py` mails `from=ref('main')` | yes | needs only `--var work=`; also shows `ref()` in `mail`; fable r1 point 4 (needs a live sender) no longer applies, README says the sender is `main` |
| B6 | keep `var()` and `not there`, list for him | yes | already in 03-plan "Names" |

No new names from this round.
