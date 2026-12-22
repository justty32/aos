Round-4 brief for resource-framework-1221: opus's tally of round 3, the points settled by majority or precedent, the forks left for the user, and the task of writing the joint design.

# Round 4: one joint design

opus tallied the three r3 texts. Majority (2 of 3) or precedent settles a point; a name the user will see, or a reading of his words that the three read differently, goes to him.

## Settled

1. **Stat**: `{format, value}`; a snapshot adds `series`, `epoch`, `at`. An existing ledger row is a valid `value` as it stands. (all three)
2. **Continuity**: opaque `epoch`; `diff` refuses (gives unknown for) a pair with different epochs or a counter that went down. No generic lower-bound option in the first build; eca `--again` rebases at its first new sample. (astra, argon r3; fable wanted an opt-in)
3. **Missing earlier counter**: unknown, never 0, unless the producer writes the 0. (all three)
4. **Kinds**: `counter`, `gauge` (signed sub, add = sum), `peak` (no sub; `peak`, not `max`, to avoid `max` in `limits.json`), `last`, `floor`, `label`; key `unit`. No per-op overrides, no `limit`/`better`/`rate_of`/`default`: a format that needs other arithmetic is a resource object with its own ops. (astra, argon; fable accepted kinds)
5. **Timing parts**: fixed keys `start`, `rate` (per second), `run`, `event` (event name → part), `overall`. They may overlap and are never added automatically. (key words: start/rate/run from fable+argon, event/overall from fable+astra)
6. **Prerequisites**: one open key `needs`, holding non-resource needs (commands, network, env) and, if wanted, amounts that must be free. (fable r3, argon r3)
7. **Claim values**: one number per field, `null` = used but size unknown, absent = no claim. Ceilings stay in `limits.json`. (all three)
8. **Others' assessments**: kept by whoever made or asked for them; X's folder holds only X's own claim. (all three)
9. **Human score**: a value in a format (it needs a unit and a scale), not a trait. (fable, argon)
10. **Measurer**: any callable that returns an assessment. Exit codes follow base `call.md`: 3 already means "accepted, not finished yet", so a slow run or a human answer uses 3 and delivers later; no new code. (argon; fable's objection was wrong: base defines 3 exactly so)
11. **The match**: the shared name is an interface: a format plus the way it is offered, a claim (the file) or live `readings`. The object's side is its claim file and the words it answers; the kernel's side is a list in its spec (JSON data if wanted), no runtime `manages.json`. (astra's contract point, fable's "claim or live", argon's spec/decl)
12. **Request word**: `readings` (all three; existing `limit/ways.md`, `attention/main.md`; `stat` is a base operation). The concept stays the "stat interface".
13. **Lib**: `proto9/lib/base/aosstat.py`: `check`, `add`, `sub`, `diff`, `merge(by=)`, `ops` (runs a resource object's `.add`/`.sub` only when the caller asks, with a timeout), `part` (returns matching entries, never combines), `match`, `limit_reading`. Out: `pick`, `spread`, `over_limit`, `.cmp`. (fable+astra on the name; astra+argon on part/match)
14. Not a universal law: `add(e, diff(e, l)) == l` holds only where the format promises it. A startup cost needs a known startup boundary; the first reading after launch is not it. (astra)

## For the user (do not settle these)

- **A. Name of the self-declaration file**: `X/cost.json` (astra agrees; fable, argon recommend it), `X/exec.json`, `X/profile.json`.
- **B. Where a resource's own `.add`/`.sub` live**: in the resource (format) folder, taking both operands (astra, fable agree; argon recommends), or on each value object, taking the other operand. His words: 「資源這塊可以是json或一個aos物件，底下可以有.add/.sub等自己定義的東西」.
- **C. The request word**: settled as `readings` above, but `stat` was his own word; show him both.
- Anything else you find that only he can decide (at most one more).

## Task: fable writes `design.md`; astra and argon check it

**fable**: write `thinking/2026-12/21/resource-framework-1221/design.md`, English, at most 12 KB, as the joint design of all three. Sections: summary; resource (JSON or object); stat and snapshot; diff; assessment (self and others; timing; needs; traits); measurer; the match; the lib; the four users and migration; what is left out; the forks A–C (options and consequences, recommendation first). Use the settled points as written; where you think a settled point is wrong, write it as settled and add one line under "Dissent". Write in several write_file calls (mode new, then append), each part under about 3 KB: a single model call past 590 s fails.

**astra, argon** (after fable): read `design.md`; reply with at most 2 KB: "sign" or a list of specific errors (section, what, why). Not new design.
