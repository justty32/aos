Second-pass audit (item 1) of the agent timer and wca subtrees: every file of proto9/lib/agent/timer and proto9/lib/agent/wca read against every page of proto9/spec/agent/timer and proto9/spec/agent/wca, skipping what 01-agent-ext, 07-* and 03-test-gaps-3/4 already reported.

# 10 timer + wca: details, second pass

Already reported elsewhere and not repeated here: wca's empty tool list ignoring the fence (01 M1), wca `--from` 256 limit and clock-set-back (01 leads), `TIMER_WAIT` 15 s (07-call-contract-2), `timer rm help` (07-call-contract), list.json corrupt → `t<N>` reused (07-crash-concurrency-2).

Method: read end to end; ran `timerwhen`, `timercmds`, `timerclock`, `timerproc.Timers`, `wcllmtext` in-process (TZ=America/New_York, a read-only list folder, fuzzed `fit`). No sockets, no aos.

## MED

### M1. `timer add --at HH:MM` is one hour off when a DST change lies between now and the time
- Spec: `proto9/spec/agent/timer/main-detail.md:9` "T: `09:00` (the next 09:00) … Without a time zone, use local time."
- Code: `proto9/lib/agent/timer/timerwhen.py:24-27`: `base = fromtimestamp(now).astimezone()` gives a datetime with the *current* fixed offset; `.replace(hour=…)` and `+ timedelta(days=1)` keep that offset.
- What happens (TZ=America/New_York): added 2026-03-07 12:00 EST, `--at 09:00` → `2026-03-08T10:00:00-04:00` (10:00 local). Added 2026-11-01 00:30 EDT → `2026-11-01T08:00:00-05:00`. With `--every 1d` this wrong time is the grid anchor, so the timer fires at 10:00 every day until it is re-added. A source-file timer `"at": "08:00"` keeps the wrong anchor across restarts too, because its definition is unchanged (`timersrc.py:89`). ISO times without a zone are fine (`:33-34`, `astimezone()` on a naive datetime uses that date's offset).
- Confidence: verified by running a snippet.

### M2. Any exception in the clock thread stops every timer silently, while `add` and `ls` go on answering 0
- Spec: `proto9/spec/agent/timer/main.md:38` "When timer cannot run, `X agent timer …` returns non-zero with an English explanation on stdout, and the agent's status carries a warning."
- Code: `proto9/lib/agent/timer/timerclock.py:98-103` catches the exception, logs `BUG in the clock`, sets `quit` and returns. The stdin loop `timerproc:97-114` does not look at `quit`, so it goes on answering. `quit` is also the cancel event of every running call (`timerclock.py:79`), so the calls running now are killed. No `warn` is sent. The proc stays up, so the agent never restarts it.
- What happens: `save()` raises OSError (disk full; `X/agent/timer` not writable) inside `due()` → the clock dies. Run with the folder at 0500: log `timer: BUG in the clock: PermissionError`, the clock thread is dead, `ls` → rc 0 with `next` in the past, and after the folder is fixed `add` → rc 0 `t2`, which is never called. Until the agent restarts, no timer runs and status shows nothing. Related case: `add` whose `save()` fails returns 1 "internal error" (`timerproc:111-113`), yet the timer stays in memory (`timercmds.py:127-129`) and runs. That breaks "Exit code 0 means added" (`main.md:50`) the other way round.
- Confidence: verified by running a snippet.

### M3. A timer target's whole stdout+stderr is held in memory until it ends (2.8 GB in 0.5 s for `yes`)
- Spec: `proto9/spec/agent/timer/main.md:72` "Do not keep the target's stdout."; `impl.md` "Failure": `"output"` holds the last 5 lines.
- Code: `proto9/lib/agent/timer/timerclock.py:79` calls `L.run_capture(...)` with no `maxout`. `proto9/lib/base/req/aoscaller.py:86-93` appends every chunk to `buf` and keeps it, even on timeout. Only `[-TAIL:]` lines are used (`timerclock.py:94`).
- What happens: `run_capture('/usr/bin/yes', timeout=0.5)` raised maxrss by 2832 MB. A chatty or looping target under the default `-t 60` drives the timer proc, a child of every agent, into the OOM killer. Hooks share the same caller.
- Confidence: verified by running a snippet.

### M4. wca: when compact's summary call is cut to fit, nobody is told
- Spec: `proto9/spec/agent/wca/long.md:33` cutting applies when content for "Model calls that are not a round" (compact writing a summary) exceeds the limit: "Cut content is absent from the summary". `:39` "Report both forced compacting and cutting: each prints one English line to the agent's stderr … and leaves a one-line warning after status's second line".
- Code: `proto9/lib/agent/wca/webchat-llm:51-56,63-65` puts the cut line only in the reply's `"warnings"` ("in the reply only"). The agent reads `"warnings"` only for round calls (`proto9/lib/agent/agentround.py:194` → `agentwca.wca_warnings`). `proto9/lib/agent/compact/agentcompact.py:165-180` parses the summary reply and never looks at `"warnings"`.
- What happens: a forced compact (exit 6 → `compact -k 0`) on a history larger than W's limit. The summary call is cut from the oldest end, so the summary silently lacks those messages and the history is then replaced by it. The adapter writes nothing to `X/log` and status gets no warning; the only line is "forced compact (exit 0)" (`agentwca.py:89`).
- Confidence: verified by reading.

### M5. wca: an `aos-calls` fence whose JSON contains ``` (a markdown or code argument) is taken as the final answer
- Spec: `proto9/spec/agent/wca/main.md:49` "a reply containing an `aos-calls` fence" counts as tool calls; `:52` readable format → `{"text","calls"}`.
- Code: `proto9/lib/agent/wca/wcllmtext.py:19` `FENCE = r'```aos-calls[ \t]*\n(.*?)\n?```'` is non-greedy and stops at the first ``` anywhere, even inside a JSON string.
- What happens: `[{"name":"write_file","args":{"path":"/tmp/a.md","content":"```py\nprint(1)\n```"}}]` in a correct fence gives `calls=[]`, warning "not JSON (Unterminated string …)", and the raw block becomes the answer. A wca can never write a file or send a letter that contains a code fence. That is common for a model.
- Confidence: verified by running a snippet.

## LOW

### L1. A large D makes `timer ls` fail for every timer
- Spec: `main-detail.md:7` D is any positive integer, optionally with a unit.
- Code: `timerwhen.py:5,12` puts no upper bound. `timercmds.py:141,146` calls `local(t['next'])` → `datetime.fromtimestamp` → ValueError.
- What happens: `add --after 99999999999d -- /bin/true` → rc 0 `t1`. Then `ls` (and `ls -j`, and so the decl check `decl.json` require 4) → rc 1 "internal error in the timer proc: ValueError('year must be in 1..9999…')" until that timer is removed.
- Confidence: verified by running a snippet.

### L2. `-t nan` / `-t inf` are accepted; `ls -j` then prints bare `NaN` / `Infinity`
- Spec: `main.md:54` a run longer than `-t` allows is killed; `decl.json` require 4 wants every `ls -j` line to be a JSON object.
- Code: `timercmds.py:72,80` uses `type=float` and only checks `<= 0` (NaN passes). `timersrc.py:46` lets `"timeout": 1e400` (= inf) through the same way. `aoscaller.py:50,55`: `time.time() > nan` is never true, so the run is never killed.
- What happens: `add -t nan --every 5 -- /bin/true` → `ls -j` line `"timeout": NaN` (Python's json reads it, strict parsers refuse), and a hanging target is never killed.
- Confidence: verified by running a snippet.

### L3. `timer_failed` `"output"` is not "the last lines of stdout" on timeout, and it carries stderr
- Spec: `main.md:84` `"output"` (the last lines of stdout).
- Code: `timerclock.py:79` calls `run_capture` without `partial`. On timeout it returns `124, 'timed out after 60 s\n'` (`aoscaller.py:102-107`) and drops what the target printed. The default `stderr=subprocess.STDOUT` (`aoscaller.py:26`) mixes stderr into the output.
- What happens: a target prints progress, then hangs past `-t`. `output` is "timed out after 60 s", which the `exit` 124 already says, and the target's last lines are lost.
- Confidence: verified by reading.

### L4. A call killed by stop is recorded as last exit 130
- Spec: `main.md:44` on stop "calls in progress are killed"; `:67` the run is "lost and not made up". The `ls` column is the last exit code (`main-detail.md:43-46`).
- Code: `timerclock.py:85-88` runs `update(last=rc)` *before* `if self.quit.is_set() and rc == 130: return`. The final `T.save()` (`timerproc:122`) keeps it.
- What happens: an `--every` timer whose target is running at `ctl stop` shows `130` in `ls` after the restart, a failure that never happened (no `timer_failed` was sent).
- Confidence: verified by reading.

### L5. `wca new` sent while a call is opening a new conversation is dropped
- Spec: `proto9/spec/agent/wca/main-session.md:46` "switch to a new conversation at the next model call … Exit code 0 means the request is recorded".
- Code: `proto9/lib/agent/wca/wcllmsession.py:36` reads the mark once at the start. `:82-83` `if sid is None: rec.drop_newmark()` removes the mark after the answer, whenever it was made.
- What happens: the first call after a switch (a paste) is running. A person runs `X wca new` (rc 0). The answer arrives and the mark is deleted, so the next call continues the conversation the person asked to leave. When the call is continuing an existing conversation, the mark survives, which is correct.
- Confidence: verified by reading.

### L6. Cut and unreadable-fence warnings vanish for an agent that has not declared wca
- Spec: `long.md:35,39` "Without AOS_AGENT_SELF … cut directly", and report the cut in `X/log` and status. `main.md:53` unreadable call → "a one-line warning after status's second line". `main.md:37` says this use is valid without declaring wca.
- Code: the adapter reports only in the reply (`webchat-llm:55`). `agentwca.py:66-67` `if not self.ext_here('wca'): return`.
- What happens: an agent with `webchat-llm` as its llm and no wca in its list (the "another usable approach") gets cut histories and misread calls with no line in `X/log` or status.
- Confidence: verified by reading.

### L7. A fenced call whose `args` is not an object is taken as the answer, not as invalid arguments
- Spec: `main.md:52` "If the format is readable, return `{"text","calls"}` … Invalid arguments follow 'Calling a tool' in aos-spec/agent. The model can see the error, fix it, and call again."
- Code: `wcllmtext.py:192-195` rejects the whole list when any `args` is not a dict. `:220-221` then returns the full text plus a warning.
- What happens: ```` ```aos-calls\n[{"name":"write_file","args":"x"}]\n``` ```` is readable JSON with a known name, yet it becomes the round's final answer. The model gets no error to correct.
- Confidence: verified by running a snippet.

## Unverified leads

- The timer proc gets the agent's cwd only from its first stdin line (`agenttimer.py:58`), and that line is read after `ready` and after the clock thread has started (`timerproc:94-97`). Runs made up at startup (`due(startup=True)`) may run in X instead of a cwd set with `exec --cwd`/`cwd set`. A GIL timing race, not reproduced.
- Targets run in their own session (`aoscaller.py:68-69`). If the timer proc itself dies (OOM per M3), its running targets survive. The restarted proc's `running` set is empty, so the same timer can run twice at once ("skip this run", `main.md:63`), and a later agent stop does not kill the orphans.
- `when()` also accepts forms the spec does not list: a date alone (`2026-12-08` = midnight), week dates (`2026-W50-2T09:00`), basic format (`20261208T0900`). Lenient, harmless.
- After a W exit 3 on a new conversation, `wca session` prints the old conversation id (`wcllmsession.py:70-71`), which the next call will not continue.
- The timer source-file example `"after": "10m"` "runs 10 minutes after each start" (`main-detail.md:31`) conflicts with "same definition … kept as it is" (`main.md:30`) when the previous start's one-time timer was not called yet. The code keeps the old time.
