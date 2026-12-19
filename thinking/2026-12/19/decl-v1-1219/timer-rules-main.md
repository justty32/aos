This is the first half of the timer rule table of decl-v1-1219 step 5: every rule of the old `agent/timer/main.md` (rules 1 to 57), judged kept in the spec, moved to impl.md, split, or shape now in decl.json.

# decl-v1-1219 / timer rules, main.md

← [decl-v1-1219](README.md) | the rest: [timer-rules-detail](timer-rules-detail.md)

The test: would a second, different timer that breaks this rule break a caller? Yes: it stays. No: it moves to `impl.md`. Lettered rows are choices of our program the old pages left open.

| # | Rule (heading: in a few words) | Where | Why |
|---|---|---|---|
| 1 | Where timer accepts requests: called as `X agent timer <sub>` | kept | the address callers use |
| 2 | same: `X/agent` takes the words without `agent` | kept | callers may use either spelling |
| 3 | same: specs and examples write `X agent timer …` | kept | how every spec page writes it |
| 4 | same: everything under `X/agent/timer/`; list storage up to the implementation | kept | instance layout (tools that copy or clear an instance rely on it); the "up to" sentence only leaves a choice open |
| 4a | (lib README) the list is `X/agent/timer/list.json`, with a `cannot_call` field that `ls -j` shows | moved | our storage choice; the spec leaves it open |
| 5 | The timer proc: the agent starts its own proc to run timer | moved | a timer run in the agent's own process breaks no caller; spec now says "whether it runs in a proc of its own is up to the implementation" |
| 6 | same: part of the agent, not another endpoint; no `ctl`, `state`, log of its own | kept | callers must not find or address it |
| 7 | same: not in `X/kernel/procs` or kernel `ls`; kernel start, sleep, wake, kill do not manage it | kept | kernel callers (ls readers, sleep/wake) would see a stray proc |
| 8 | same: requests reach the agent, which forwards them and replaces the end frame | split | kept: the agent answers with its own end frame, without waiting for idle (callers see one reply, at once); moved: "forwards to the proc" (mechanism) |
| 9 | same: the connection between timer and agent is up to the implementation; other paths not guaranteed | kept | leaves the choice open; warns callers off side doors |
| 10 | timer is carried on: list, numbering, schedule and grid, `--missed`, last exit code, one-time timers not yet called; restart per "Missed" | kept | what survives a restart |
| 11 | timer when agent stops and starts: stop timer first, no further runs, runs in progress killed; whole stop within proc's and kill's rules (5 s) | kept | targets and callers see runs killed and none started while the agent stops |
| 12 | same: on restart, first accept messages, then send `started`, then start timer (first start too) | split | kept: no run begins before `started` is sent (a `started` hook may prepare what a target needs); moved: the order of the internal steps |
| 13 | same: a timer request before timer is ready is held, then answered | kept | a `started` hook's `timer add` must not fail |
| 13a | (agentbase) the held request waits at most 15 s | moved | our limit |
| 14 | When the timer proc crashes: the agent restarts it | moved | a helper process exists only in our implementation |
| 15 | same: three consecutive startup failures, then stop trying | moved | our limit |
| 16 | same: warning in status; then `X agent timer …` returns non-zero with an English explanation on stdout | kept | callers and monitors branch on it; rewritten as "when timer cannot run" plus "when it stops trying is up to the implementation" |
| 17 | same: the implementation defines startup failure | moved | it was already an open choice; impl.md says ours (ended before "up", or within 5 s) |
| 18 | same: reset the failure count when the agent stops and starts | moved | follows from 15 |
| 19 | When the agent is gone: the timer proc ends by itself, makes no calls | split | kept: no more calls, nothing left running; moved: how (its stdin from the agent ends) |
| 20 | timer add: the usage line | shape | decl.json `req add` usage |
| 21 | same: runs `<target> [argv...]` when due (exec), written per "Programs to run later" | kept | what a run is |
| 22 | same: add's stdin saved and passed unchanged on each run | kept | what a run gets (also in decl.json `stdin`) |
| 23 | same: exit code 0 means added | kept | exit code callers branch on |
| 24 | same: the last line of stdout is the name | shape | decl.json `stdout.last` |
| 25 | same: `--every`, `--after`, `--at`, `--at` with `--every`: when each fires | kept | what each schedule means |
| 26 | same: `--missed` makes up missed runs; `once` one, `skip` none | kept | its meaning stays in "Missed" (rows 42-43); only the flag line left |
| 27 | same: the `once|skip` list, default `once` | shape | decl.json `enum` and help "(the default)" |
| 28 | same: `-t S`, default 60 | shape | decl.json `-t` item, help "(60)" |
| 29 | same: on timeout the run is killed and counts as failure | kept | failure meaning |
| 30 | same: names follow event id rules | kept | callers choose names |
| 31 | same: without a name `t1`, `t2`, … continuing without reuse | kept | callers rely on names not coming back (ls, rm, `timer_failed`) |
| 32 | same: a name clash fails | kept | exit code callers branch on |
| 33 | timer rm and ls: rm does not kill a call in progress | kept | caller-visible |
| 34 | same: rm of an unknown name: non-zero, English on stdout | kept | exit code callers branch on |
| 35 | same: `ls` one a line, `-j` one JSON a line, columns in details | shape | decl.json `req ls` stdout and `-j` |
| 36 | Due: at most 1 s late | kept | a promise callers schedule against (cron states its granularity too) |
| 36a | (timerproc) the clock is looked at at least once a second | moved | how we keep 36 |
| 37 | same: one-time timers off the list when called; a run killed by a stop is lost | kept | visible in ls, and in what is made up |
| 38 | same: due before the previous call ended: skipped; timers independent | kept | no overlapping runs of one timer |
| 39 | same: cwd, `AOS_AGENT_SELF`, `AOS_TIMER` | kept | what a run gets |
| 40 | same: stdout not kept; only the exit code decides | kept | success meaning; what is kept of a run |
| 41 | same: no `before_tool`; block at add | kept | hook writers rely on it |
| 42 | Missed: when it applies (stopped, asleep, machine sleep, clock back) | kept | missed meaning |
| 43 | same: `once`, `skip`, one-time timers always made up once | kept | missed meaning |
| 44 | same: for every start use a hook on `started` | kept | points callers to the right tool |
| 45 | same: the implementation defines how late counts as missed | kept | leaves the choice open |
| 45a | (timerproc) more than 5 s late while running counts as missed | moved | our number |
| 46 | same: a running timer cannot tell machine sleep from a clock set back | moved | true of how ours watches the clock, not of every timer |
| 47 | Failure: no retry; `timer_failed` and its JSON fields; cannot be called: exit null | kept | what callers and hooks receive |
| 48 | same: `"output"` is the last few lines of stdout | split | kept: the last lines; moved: how many (5) |
| 49 | timer's log: no separate log; lines in the agent's `X/log` | kept | log readers find it there |
| 50 | same: the timer proc's stderr is the agent's stderr | moved | mechanism |
| 51 | same: lines read `<time> timer: <sentence>`, per proc's log "Format" | split | kept: per "Format" of proc's log; moved: the `timer:` wording |
| 52 | same: only failures, skips, missed runs, start and stop; no successes | moved | log wording and selection are ours |
| 53 | same: target output and saved stdin stay out of the log | kept | a caller passing a secret on stdin relies on it |
| 54 | Calls go on when agent is busy: keeps calling while busy or paused; say joins per "How many messages a round takes"; `--queue` | kept | callers rely on it |
| 55 | same: with a parked round, a say starts a new round | kept | caller-visible |
| 56 | It cannot wake itself: stopped with the agent; wake from the managing agent; nothing wakes a top one | kept | callers must know |
| 57 | Who can use timer: anyone who can say | kept | access |
