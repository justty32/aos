This is the second half of the timer rule table of decl-v1-1219 step 5: the rules of the old `agent/timer/main-detail.md` (rules 58 to 70) and the counts.

# decl-v1-1219 / timer rules, main-detail.md

← [decl-v1-1219](README.md) | the first half: [timer-rules-main](timer-rules-main.md)

| # | Rule (heading: in a few words) | Where | Why |
|---|---|---|---|
| 58 | details, timer add: D's form, fixed duration, at least 1 s | kept | the meaning of a value (not only its spelling) |
| 59 | same: T's forms, local time without a zone | kept | the meaning of a value |
| 60 | same: a past one-time T fails; with `--every`, next on the grid | kept | exit code and schedule meaning |
| 61 | same: `--` always required; everything after it is the target, not parsed | shape | decl.json target `required` and `dashdash`, argv `many` |
| 62 | same: `<target>` absolute path or a replaced word; not checked to exist | kept | what is accepted |
| 63 | same: send a request through a program as the target | kept | usage the spec promises works |
| 64 | details, timer rm and ls: the column list | shape | decl.json `req ls` stdout help |
| 65 | same: the missed column is `once` or `skip` | shape | the enum of `--missed` |
| 66 | same: not yet called: `-` | kept | value callers parse |
| 67 | same: could not be called: `cannot-be-called` | kept | value callers parse |
| 68 | same: times in local time with the zone | kept | value callers parse |
| 69 | same: target column unreplaced | kept | value callers parse |
| 70 | details, It cannot wake itself: the example | kept | example |

Counts over the 70 rules of the old pages: kept 49, moved 8, split 5 (the promise kept, the mechanism moved), shape 8. The 4 lettered rows (4a, 13a, 36a, 45a) are choices of our program the pages left open; impl.md now states them.
