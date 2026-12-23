What argon and an opus reviewer found in the first design of srv-self-1223, and what was taken, changed or refused.

# Review of the design

← [README](README.md)｜[design](design.md)

A = argon, O = opus (read the code, ran nothing). The host checked each against the code. Nothing taken adds a file or a word the user sees.

| Finding | Decision |
|---|---|
| A2, O1: nested kernel killed, its service dies later: dead link in a healthy tree | **Taken.** T sweeps every 2 s, in a thread of the top `Kernel`; the one-time sweep by the kernel above is dropped |
| A1, O11: a stopped holder is forgotten, two procs hold one role | **Taken, another way.** The call looks through the registries of the tree and refuses, stopped holders too |
| A6, A3: one owner map `T/kernel/srv.json` instead of the registry key | **Refused.** The role must move with the instance when a kernel or its parent is renamed or moved; a map of paths would go wrong there, and be a second truth. The one gain, surviving an older version, is worth little: an older T has no sweep at all. The runbook says to undo first |
| A4a: a crashed service leaves `check` silent | **Taken.** `check` lists roles that have no link, exit 1 |
| A4b: a box whose list names the link cannot start while the service is down | **No change.** Such a list names the link's `.sock`, which is gone with the service today too; the page says so |
| A4c, O9: `aos-mv` cut half-way loses the role | **Taken.** Declared at staging and again before the old entry goes |
| A5: `--rm` has no look at the callers | **Refused.** It is an explicit word on one proc, like `kill`, which takes the service itself away unasked; `aos-srv rm` keeps its check |
| A5: `ROLES` as a warning only | **Refused.** His ruling: each name approved by him. Tests use the three names |
| A6: do not `flock` the srv folder itself | **Taken.** The lock is on T/kernel, never made again |
| O2: link put up after the proc has ended | **Taken.** Under K's lock, only while running |
| O3, O4: "anything alive" is the wrong test; sweep racing a kernel that starts | **Taken.** A running kernel keeps its own links; for a dead one only pid, start time, boot id |
| O5: the spec sentence is dropped, not kept | **Taken.** Narrowed, see design 7 |
| O6, O7: an error or a slow lock inside `mark_ended` | **Taken.** Hooks never raise; bounded wait; lock order written down |
| O8: rename of a dead nested kernel orphans its links | **Taken.** Sweep first |
| O10: link before record | **Taken.** Record first, then link; for `--rm` the reverse |
