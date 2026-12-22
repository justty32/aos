fable's review 2 of plan.md version 2 and the amended design.md (resource-framework-1222): the ten points are met; six new points, each with a fix.

# Plan review 2: fable

My ten points are met. Amendments 1, 3, 4, 5, 6 are right and are in design.md. New:

1. **`claim/` and `hourly.md` are not in design.md.** §12 and U1 still say `{type,money,time}`, though the plan says "in U1"; the user answers U1 from design.md. Fix: §12 and U1 name `{type,claim,money,time}/` and `hourly.md`. Bring the step list in §13 in line with the plan.
2. **Amendment 2 leaves two guesses.** (a) A dict from plain `json.loads` already holds a binary float. Fix: the lib and programs take a `decimal` field through its shortest decimal text (`parse_float=Decimal` or `Decimal(repr(x))`) and write a JSON number. (b) `ops` bound to tokens does not know money's `type.json`, so nobody rounds a `.convert` reply. Fix: a program rounds the `decimal` fields it produces; `check-type` samples test it.
3. **Money's declared scalar has no fixed unit** (the unit is the currency). Fix: money ships a `.scalar` program returning `unit` = `currency`; no declared scalar.
4. **Step 3 gives one snapshot two epochs** ("the booked counter's epoch"). A snapshot has one `epoch`. Fix: `eca.scope/1` `cpu_usec` reads the cgroup counter only, epoch = the cgroup's life; booked CPU is not offered live (it is in the ledger). The `--again` test becomes: epoch and counter go on.
5. **Step 2 does not say how the llm kernel knows history was deleted.** Fix: the epoch is a token in a file beside the ledger, made with it; a missing token or ledger makes a new one; whatever deletes rows renews it. Hand edits are not detected, and the spec says so.
6. **`llm.price/1` fixes USD in the format.** Fix: the reading carries `currency`; `.convert` copies it to the result.

Small: `attention.used/1` should state its kinds and whether compare is declared.

No policy found.

not yet
