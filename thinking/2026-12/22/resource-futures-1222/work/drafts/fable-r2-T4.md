fable's round-2 answer on T4 of resource-futures-1222: point by point on astra's draft, then the merged types and forks.

# T4, round 2

Agreed already: a diff is the difference of two readings and can be negative; the project is read at its own boundary, never summed from modules; structural strength is the price of named requirements; counted measures get gamed; forecasts are scored when the real requirement arrives. No fact errors found.

## 1. On astra's draft

- **`code.lifetime/v1`: adopt the content; it corrects me.** I counted unchecked pointer uses. Seven new pointers matter less than one that outlives a call replacing its buffer. Pointer counts become description only. Keep my `sanitizer_faults`, `fuzz_crashes`, and the name `code.safety` (his word).
- **`code.residue/v1` is my `code.tidy/v1`.** Adopt the labels suspected or confirmed, and the build configurations looked at. This corrects my "tool-proven goes straight back": two of astra's three unused functions were alive in another build. Keep my `dup_lines`.
- **`code.coupling/v1`: combine.** Adopt `layout_clients` (who embeds, copies or writes the struct to disk), the most C-specific reading in either draft. Keep my `reach`, `private_uses`, `globals`. I withdraw "to time through reach": being widely used costs nothing until a change.
- **`code.structure/v1`: adopt beside my `code.size/v1`.** Size is counted; roles and ordering are judged. Nine helpers sharing one mutable state is what my size counts reward.
- **`code.change/v1`: same type.** Adopt `p_break`, `upper_sec`, `interfaces_changed`, the compatibility label. Keep mine: a trial change in a scratch copy gives a measured row before the requirement arrives.
- **A module's weight: adopt astra's definition.** I summed everything that touched `util`. Its weight is the difference in project effort against an alternative design.
- **Astra's fork on rating authors: not a fork.** It follows from T2's outcome log; adopt "by what the author controlled".
- **Missing in astra, kept:** `code.history/v1`; rating each measure on whether it predicted fixes here; a new tool version as a new `epoch`.

## 2. Merged types

- `code.size/v1`. `lines`, `functions`, `longest_fn`, `branch_depth_max`. Counted. To tokens and time per read.
- `code.safety/v1`. `unresolved_lifetimes`, `escaping_borrows`, `unbounded_calls`, `casts`, `warnings`; counters `sanitizer_faults`, `fuzz_crashes`; label `coverage`. No hub: evidence for `agent.risk` (T2).
- `code.tidy/v1`. `unused_vars`, `dead_stores`, `unreachable_stmts`, `unused_fns`, `dup_lines`; labels `standing`, `configs`. To time as clean-up effort.
- `code.coupling/v1`. `uses`, `used_by`, `reach`, `public_symbols`, `layout_clients`, `private_uses`, `cycle_members`, `globals`. No hub.
- `code.structure/v1`. `mixed_roles`, `shared_mutators`, `order_constraints`. No hub.
- `code.change/v1`. Labels `requirement`, `compat`. `modules`, `interfaces_changed`, `work_sec`, `upper_sec`, `p_break`, `broke`. To time, then money.
- `code.history/v1`. Counters `changes`, `fix_changes`, `dragged_files`, `rewritten_lines`.

Fields are gauges unless marked. Compare is field by field under equal labels; mixed directions or different requirements are `incomparable`.

## 3. Measured and estimated

Measured, per revision and tool version: size, graph edges, compiler and sanitizer findings, history, a finished or trial change. Judged: lifetimes on unseen paths, roles, whether residue is dead in every build. Predicted: the next requirement's cost and break chance. The design not taken has no outcome.

## 4. Forks

**F1. Does a worse reading stop a change?**
- Fixed ceilings, as the 900-line rule.
- **A ratchet: no module left worse unless the lead signs an exception; hard stops only for confirmed findings (my pick).**
- Report only.

**F2. Which future is code built for?**
- Today's request only.
- **A few named, credible next requirements per key module, tried in a scratch copy on idle capacity (my pick).**
- A standing allowance for speculative flexibility.

**F3. May the system clean up unasked?**
- Only on request.
- **Offer when the forecast pays back within jobs already planned (my pick).**
- A standing share of code spend.
