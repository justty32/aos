Round-3 brief for resource-framework-1221: the open points after round 2, for the three designers to converge on.

# Round 3: converge

All three round-2 texts are in `drafts/` (`fable-r2.md`, `astra-r2.md`, `argon-r2.md`). Much is already shared: assessments with several sources (`self`, source-read, run, human); timing parts with no automatic adding; open traits with the six axes as suggested names; a measurer is any callable that returns an assessment; a resource is JSON or an aos object with its own `.add`/`.sub`, running that code only when the caller chooses; the object–kernel match by a shared name, no inheritance, no registry, no search; signed subtraction for current values; claims are read without running code; `aoslimit.py` and `limits.json` stay.

## The points still apart (opus's list; add any it missed)

1. **Stat shape**: flat object with `at`/`since` (fable) vs envelope `{format, series, epoch, at, value}` (astra, argon).
2. **Reset / continuity**: `since` time vs opaque `epoch`; on a reset, refuse the diff (astra), return later's values with a flag or new `since` (fable), or strict by default with an opt-in (argon).
3. **Missing earlier counter**: counts as 0 (fable r1) vs unknown (astra, argon).
4. **Field arithmetic**: named kinds (`counter`, `gauge`, `max`/`peak`, `label`, `floor`, `last`) vs per-field `add`/`sub` words (astra) vs kinds plus per-op overrides (argon). Extra format keys `limit`, `better`, `rate_of`, `default`: in or out?
5. **Timing parts**: fixed keys (fable `need start rate run after about`; argon `startup per_time run on_event overall` plus `prereq`) vs a list of entries each with `when` (astra).
6. **Prerequisites**: resource amounts that must be free (fable `need`) vs non-resource prerequisites like commands, network, env (astra `needs`, argon `prereq`) — or both?
7. **`est`/`max` in a claim**: a ceiling inside the claim (argon) vs ceilings belong to `limits.json` only (fable).
8. **Self-declaration file name**: `X/cost.json`, `X/exec.json`, `X/profile.json`.
9. **Where others' assessments live**: with whoever made them (fable), or a folder beside the object (argon option).
10. **Who owns executable `.add`/`.sub`**: the value instance with the other operand on stdin (astra), or the resource/format folder taking both operands (argon, fable).
11. **Kernel side of the match**: spec prose plus format files (fable), `K/manages.json` with `formats/reads/acts` (argon), `offers`/`manages` naming contracts such as a readings interface (astra). What exactly is the shared name: a resource format, or an interface contract?
12. **Request word**: `stat` vs `readings`.
13. **Lib surface**: which helpers belong (`merge`, `limit_reading`, `over_limit`, `pick`, `spread`, `match`, `costs`/`part`), and the module name (`aosstat` vs `aosres`).

## What to write: `drafts/<you>-r3.md`, English, at most 6 KB

For each point: your final position in one or two lines, and mark it **agree** (you can live with the option most of you hold; name it), **hold** (you still disagree; say the one reason that matters most), or **user** (only the user can decide this: direction or a name he will see). Then, at most 5 lines: anything the other two r2 texts got wrong that is not in the list. No new design text.

Precedent rule: where Unix, plan9, cgroups, Prometheus/OpenMetrics or existing aos specs already settle a point, say which and mark it agree; don't send it to the user.
