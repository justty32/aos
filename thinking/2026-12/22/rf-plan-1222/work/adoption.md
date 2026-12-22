Adoption table for rf-plan-1222: how each round-2 difference and each point of argon's review landed in plan.md.

# Adoption

← [README](../README.md)｜[plan](../plan.md)｜drafts in `drafts/`

## Round-2 differences (fable vs astra)

| # | Topic | Outcome |
|---|---|---|
| 1 | Expanded values | Both: precedent, `/v1` stays flat, projection in a new module, missing `"."` invalid (S5). |
| 2 | Escalation | Merged: caller's layer list (fable) + no new op answer (astra); `unsupported` goes up, exit 3 stops the chain (S6). |
| 3 | Self-deadlock | Merged: general no-hold-and-wait (astra) in S6; the limit judge does not wait while judging (fable, narrowed) in S7. |
| 4 | `holds` | Split; opus took fable's (one place: gauge/peak under `cost.start`/`cost.run`). Reopen if a holding fits no timing key. |
| 5 | Risk home | Both: `risks` on the assessment (S4). Departs from rf-talk risk.md "expansion of a cost" (an unanswered proposal). |
| 6 | Formal decls | Both, finally: page in S1, shape checks `open`/`expandable` in S5. |
| 7 | Strict tables | Both: one sentence of why in each. |
| 8 | User questions | Astra's Q1 (quantity must reach a hub) dropped: his sentence 6 answers it. Fable's Q1 (home of claims/judgments) kept as README Q2. Risk combination: both recommend strictest (cgroup), decided by precedent. |
| 9 | Order | Both: S3 does not wait for RF3. |

## Argon's review

| # | Point | Outcome |
|---|---|---|
| A1 | `{".": V}` with V an object is ambiguous | Taken: only non-object V; nested invalid (S1). |
| A2 | Walker contradicts his 11-13 `#` rule (`refpath.py:1-8`) | Taken: S2 and S10 use `#`; objects are not walked as folders. This overrides rf-talk variable.md's self-decided "one path walks both". |
| A3 | Per-type `value/` folders edit existing Contents | Taken with proposal B1: one `cost/type/value/` check, type folder handed in env; `be_time` rule written; negative fixtures. |
| A4 | Labels; expanded claims break flat readers | Taken: labels never expand; S5 after S4 with claim opt-in and an expand-aware reader (B2); more tests. |
| A5 | `touches` vs `traits.effects`; type names; `never` gate; test harness | Taken: effects stays the short list; type names need a handed map; `never` passes only by the authority it names; `p-claim.sh`; Contents replace "No separate files". |
| A6 | Judgment key, two operands, escalation set, pending | Taken: key adds audience and judge rev; each operand carries rev; `unsupported` goes up; exit 3 stops the chain; tests listed. Env var name goes with the names question. |
| A7 | S7 leaves judgments nothing to decide; no-wait narrows ruling 17 | Taken: no-wait is a rule of this implementation's limit judge only; anyone else may wait; no limit reads a judgment until S8. |
| B1, B2 | One parameterized value check; S4 before S5 | Taken (see A3, A4). |
