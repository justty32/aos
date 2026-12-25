This file gives the trunk steps T1-T3 and the separate memory step P1: files, size, tests, risks, what he tries, where it may stop, what proves it wrong, and the way back.

# Steps: trunk and P1

Read [interface.md](interface.md) first. The Lua steps are in [steps-lua.md](steps-lua.md). **[C]** = corrected after the probe or the code check.

**Who.** Opus leads and reviews, sonnet writes and runs the tests in a scratch aos.
**Times** are agent time per step, start to checked, inferred. Basis: the probe built and measured three counters, a folded timer and a coroutine server in under ten minutes; the four measuring agents took 8 to 17 minutes each; the whole test suite was recorded at 16-20 minutes. Waiting for his answers is not in them.
**Where.** T and L steps live in one new folder under `proto9/tool/` (name open), run from the repo, not installed. One line outside it: the installer stops with exit 3 for a tool folder it does not know, so the name goes into `tool_not_installed` in `proto9/install/install`, and a row into the tool README.
**Way back** for every T and L step: delete that folder and those two lines.

## T1. One counter, three backings, one check

- **Files, new:** `counter-sh/.exec` and `counter-sh/counter/count`; `counter-py/.exec`, `counter.py`; `counter-lua/.exec`, `counter.lua`; `obj.lua` (from [try/](try/obj.lua)); `check` (one script); `README.md`. Changed in aos: none.
- **Size:** about 100 new lines beside about 200 that exist.
- **Tests, all in `check`:**
  1. `aos call X counter help|get|inc|frob` and no word: output bytes and exit codes, a diff across the three.
  2. **[C]** At the top level only exit codes are compared, not bytes: live objects list the proc words there.
  3. The two live ones pass `aos-spec/proc`. The probe's prototypes failed 2 of 22: `help` wrote `state:` for `state`, and `log` gave 0 with no log file. The version on `Proc` passed 22 of 22.
  4. 200 `inc`, 8 at once: 200 on each.
  5. **[C]** `aos call` on a live source folder: exit 2 and a hint, nothing started.
- **Risks:** a check that compares what callers never use. Lua texts drift from the Python ones, since `Proc` writes the Python ones.
- **He sees and tries:** runs `check`, reads one table; then `aos call <each> counter inc` by hand and `cat` of the three `count` files.
- **Stop here:** the claim "a caller need not know" is shown for one object.
- **Wrong if:** a byte or exit code differs at the `counter` level, or a live one cannot pass the fit check without a change to aos.
- **Time:** about 15 min.

## T2. The value rule in the counter

- **Files:** the two live counters and `check` change; `race` (from [try/race.py](try/race.py)) comes in.
- **Size:** about 80 lines.
- **What:** `get` with its version, `set --if-version N`, `inc`, and the alarm for a foreign edit. **[C]** One `.theirs` file, the newest, not one per edit.
- **Tests:** 200 rounds each of ask-with-`inc`, ask-with-version, and an editor that saves by rename.
- **Risks:** the person keeps building on a file that was refused already (seen in the race). The alarm is only useful if he looks at status.
- **He sees and tries:** opens the file in vim while a loop counts, saves, reads who was told what.
- **Stop here:** the rule is known for one value; nothing else depends on it yet.
- **Wrong if:** asking loses a change on either side in 200 rounds; over 2% of foreign edits vanish without a report; his own save at human speed is lost without a word.
- **Time:** about 20 min, most of it the race runs.

## T3. Started and loaded

- **Files, new:** `host` (entry), `hostlib.py`; `check` gets a hosted column. Changed in aos: none.
- **Size:** about 180 lines. **[C]** More than the design's 150: `Proc.run` serves one root per process and sets signal handlers, so the host needs its own open and close for each object, a list "name -> source", and cleanup of old `.sock` and `state` files at start.
- **Tests:**
  1. T1 through the host, five objects.
  2. `kill -9` of the host in a loop of `inc`: after `kernel start` every answered `inc` is there, for all five; the open calls gave 125, none gave 0.
  3. One object busy for 5 s: the others answer within 0.1 s (0.04 s measured).
  4. A looking word on the busy object itself (hole H2): record what happens; the fix is his or fable's to choose.
  5. **[C]** Object code that ends the process. The design's "object code can end the host" cannot be passed in Python: `os._exit` cannot be caught. The test is: `raise`, `sys.exit()` and a bad return fail only that call. `os._exit(1)` ends the host, and then test 2's rule holds and `kernel ls` says stopped.
- **Risks:** the host grows into a second kernel (start, stop, list, restart). Hold it to: load, unload, list.
- **He sees and tries:** starts the counter alone with `kernel exec`, then five in the host; `kernel ls` shows one proc, the host's own `ls` shows five; kills it, starts it, reads the counts.
- **Stop here:** the interface exists in small. No crowd of small objects waits for it today.
- **Wrong if:** T1 differs when hosted; an answered change is lost; a neighbour waits over 0.1 s; the host needs a change in `proclib.py`.
- **Time:** about 30 min.

## P1. Less memory for the timer

It uses nothing of T1-T3. Measured: an idle agent holds about 18.8 MB plus 8.3 for its timer process. 36 such processes held 374 MB on the live tree. **[C]** There are two ways, not one.

**P1a. Start the timer process only when there is something to time** (not in fable's design; found while checking the code). On the live tree today 32 of 36 timer lists were empty, 31 when counted again an hour later (read only).

- **Files changed:** `lib/agent/timer/agenttimer.py`, one call in `lib/agent/agent.py`, one sentence in `spec/agent/timer/impl.md`, one new test. About 30 lines.
- **How:** start it at agent start if the kept list or the source's `timers.json` holds a timer; else at the first `agent timer` request.
- **Saves** about 8-10 MB for each agent without timers, about 250-330 MB now (inferred). Every wall stays: own process, restart, nothing left after `kill -9`.
- **Risk:** the first `timer add` waits for a Python start (inferred about 0.1 s).
- **Wrong if:** an idle agent without timers holds over 20 MB; a timer test fails; a kept timer does not run after a restart.
- **Time:** about 15 min plus the suite.

**P1b. Fold it into the agent** (fable's P1, probed).

- **Files:** the same folder; about 150 of the 192 lines on the agent's side go; `timerproc` stays as a module; `impl.md` changes in four sections.
- **Saves** 7.7 MB per idle agent, 10.2 after a timer has fired; about 280-370 MB in all (inferred), not 374.
- **[C] Loses:** after `kill -9` of the agent a running target lived on. The timer spec forbids that: "timer makes no more calls and nothing of it remains running." It needs a small guard process while a target runs. Also lost: restart of the timer alone; a hard crash in it takes the agent.
- **Held:** timers fired; at most 0.07 s late during a 30 s model call.
- **Wrong if:** over 21 MB idle; a target outlives the agent; a timer due in a model call is over 1 s late.
- **Time:** about 35 min plus the suite.

**Recommended: P1a.** Most of the saving, no wall lost. **He sees** `aos-top` or `ps` with 32 processes fewer. **Way back:** revert one commit. **Stop:** after P1a; P1b only if many agents get timers. **Watch out:** `agent.py` has uncommitted work of another line today.
