What the host did with each of Argon's ten findings on the aos-C plan: seven taken, three taken in part, each checked against the files first.

# Adoption table

← [README](README.md)｜[review](review-argon.md)｜changed files: [plan](plan.md), [interfaces](interfaces.md), [samples](samples.md)

| # | Finding | Taken? | What changed, or why not |
|---|---|---|---|
| 1 | Doing nothing passes `split`; copying `parse` without using it passes too; no `split.md`; `docs/` out of scope | mostly | size bound of 70% in the text and the guardian; the entry must use the new module and keep no copy; `split.md` written. Not taken: `docs/` is inside the scope, `tool/blueprint/docs/` exists; the text now gives the full path |
| 2 | `hold` is not an answer in `trial-1`; the new readings have no names | yes | `required` makes `result` answer `no`; thirteen names listed in interfaces, section 4 |
| 3 | The control is one trial, not five; the cutter's time is not counted; the stop rule contradicts itself | yes | control runs once, reading time and tokens counted, cut chosen before any agent result; stop at three or fewer of five, or when better on none of the four other readings |
| 4 | The candidate must be installed before the tests | in part | not true here: blueprint is not installed, `blueprint-cli.sh` runs the `tool/blueprint` beside it. But the danger is real: the exam runs in a fresh copy holding the candidate, and one broken and one untouched candidate must fail first |
| 5 | `team.md` cannot be determined; the letter is untested; `team/dana`; does the clerk run? | yes | a names file beside the text; the clerk runs once; the letter must arrive once and appear in the gap list; `notes/dana` |
| 6 | Who may tighten; missing flags; one flag for two things; language | yes | the text asks for less, never more than granted; `--cap`, `--set prices=`, `--as prose`; status in English, the review page in his language, with the reason |
| 7 | `move_defs` has no contract; no small edit tool | yes | both in interfaces, last section; it reports rebound module variables |
| 8 | Look-before-call and the user as a function are missing | yes | `go_on` is asked before each call; his review is a row `by: user`; refusing by forecast named under "Not now" |
| 9 | Jargon, paths, names that differ | in part | plain words, paths and `model_calls` aligned, `measure.py` optional, two files named. Not taken: `aos-spec/…` is the address form claims use (`spec/claim/function.md`) |
| 10 | Old commits may not run; the keeper refuses an unknown key | yes | only commits whose old tests run; price key `children` |

Argon's verdict before these changes: "Not ready: fix P1 findings 1-5 first (doc edits only)". They are fixed here; it was not asked a second time.
