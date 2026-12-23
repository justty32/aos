The review-1223 findings on the watchdog aos-watch and on aos-refs, with input, effect and what was done; the rest is in findings.md.

# Findings: aos-watch, aos-refs

← [README](README.md) | [findings.md](findings.md)

## aos-watch (5fa27b9ef, e05713286; line numbers of 5fa27b9ef)

R21, R22, R23 and R24 are older than today, but this watchdog runs on the live tree every minute.

- **R21** `lib/proc/watch/watchact.py:270`. A try was counted in memory and saved only at the end of the pass. With a state file that cannot be written (full disk, read-only folder) every pass started the proc again and the budget of 3 never filled. Ran: 8 passes, 8 starts. Fixed: saved before the start; a try that cannot be recorded is not made.
- **R22** `watchact.py:303`. A hung but running proc was killed when the budget allowed no start after it (3 starts used within 600 s, or `tries: 0`), and stayed dead. Ran. Fixed: it is left running and reported.
- **R23** `watchact.py:220, 255`. After the clock stepped back, a start or failed probe recorded in the "future" held up every restart until the clock caught up, with no letter. Ran. Fixed: a time in the future counts as none.
- **R24** `watchact.py:375, 418`. "not told: ..." (the letter could not be delivered) goes to stdout; the live crontab sends stdout to /dev/null, so a proc given up on can be known to nobody. With `-j` the line also breaks the JSON. Ran. Not fixed: `test/misc/p-watch.sh:237` reads the line from stdout, and that file is held by a stale claim of agent-ops-1222. The change is `file=sys.stderr` in both prints, and `2>&1` in that test and in the three `act` calls of p-watch-fail.sh that read it.
- **R25** `aos-watch:88-93`. A listed proc that its kernel could not wake after a restart is `sleeping` or `stopped` with `by` `shutdown` or none; the verdict is `left`: no start, no letter, and an open incident is closed as recovered. Most likely right after an install. Verdict ran, kernel side traced. Not fixed: whether to tell or to start is a choice, see README.
- **R26** `lib/proc/kernel/kernreg.py:12`. `left` (processes of the earlier run still alive) is not kept in the registry. After a second hard cut of the kernel the refusal is forgotten, and since 5fa27b9ef the watchdog then starts the proc beside them. Traced. Not fixed: code-tails-1223 holds the file. Suggested: add `left` to `KEPT`.
- **R27** `aos-top:152-167`. The WATCH column says `ok` for a listed proc that is stopped: the verdict is not saved, so the column guesses from other keys. Ran. Not fixed: `aos-watch` is held by code-tails-1223. Suggested: save the verdict in the entry and show it when it is not `ok`.
- **R28** `watchact.py:108-147`. A damaged state file makes every pass exit 2 before looking at any proc; only `watch.log` tells. Ran for an empty file. Left: say it by letter, or start from an empty state, is a choice.
- **R29** `test/misc/p-watch.sh:208`. `c1` lives 1.5 s and `kernel start` waits 0.8 s, so the pass has about 0.7 s to see it running: flaky on a busy machine. Traced. Not fixed: same stale claim.
- By design, only noted: a proc that crashes every few minutes never has 3 starts in 600 s, so it is restarted for ever with no letter (360 starts in a simulated day).

## aos-refs (138b8f9c4)

- **R30** `wf/tools/aos-refs`, `root_for`. `--root ""` (an unset variable) counts as not given, so the default root is taken: the live tree, and with `--do` its llm lines are changed. Traced. Not fixed: tree-tools-1223 is still working on this tool. Suggested: refuse an empty value of `--root`.

## Second pass

R24, R25, R28, R29 fixed in ad0dd6087; R26, R27 by code-tails-1223 in 78a495e29; R30 by tree-tools-1223 in 5a035ffea. The "Not fixed" notes above are from the first pass.

- R25: verdict `not_woken`. Grace runs from the first pass that sees it, not from the row's `since`. A listed proc made with `exec --stopped` and never started looks the same in `ls -j`, so it gets the letter too.
- R28: any state file that cannot be read counts, also one without read permission. A second damage overwrites the first `.bad`.
- 78a495e29 read cold: no defect found.
