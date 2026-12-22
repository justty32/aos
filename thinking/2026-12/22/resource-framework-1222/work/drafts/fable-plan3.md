fable's review 3 (last) of plan.md version 3 and design.md (resource-framework-1222): all points of review 2 are met; three small notes, none blocking.

# Plan review 3: fable

Read: plan.md version 3 and design.md, whole. Not read: adoption.md, README.md.

The six points and the small one of review 2 are met:

1. `claim/` and `hourly.md` are in design §12 and U1; §13 follows the plan.
2. Decimal text and "a program rounds what it produces" are in amendment 2 and design §2.
3. Money has a `.scalar` program and no declared scalar (amendment 7, design §5, step 1).
4. Step 3: one epoch, the cgroup's life; booked CPU is not offered live; the test fits.
5. Step 2: the epoch token beside the ledger, with the limit on hand edits stated.
6. `llm.price/1` carries `currency` (amendment 8, step 2).
- Small: `attention.used/1` states kinds and compare.

Nothing new is broken. Notes for the writers, no new review needed:

a. The second half of amendment 8 (price carries `currency`, `.convert` copies it) is in the plan only. design.md does not contradict it, but the heading says "already written into design.md". Add half a sentence to design §2's last paragraph, or reword the heading.
b. Step 4 states no epoch rule for `attention.used/1`, as steps 2 and 3 do. This was already so in version 2; I missed it. The attention spec should say when its totals reset and that the epoch changes then.
c. "Size and order" says 3 small programs; with money's `.scalar` it is 4.

agree
