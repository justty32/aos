Second pass of item 1 for the webchat proc (proto9/lib/webchat) and the peer program (proto9/tool/peer): each spec page read heading by heading against the code, without repeating what 01, 03, 04 and 07 already reported.

# 10 — webchat and peer, second pass (code against spec)

Scope: all 8 files in `lib/webchat` against `spec/webchat/*` (including `decl.json`), and all 15 files in `tool/peer` against `spec/other/peer/*`. Mail was not audited. Already reported elsewhere and not repeated here: webchat no Host check, the token compare, no HTTP timeouts, escape sequences in the log (04 M1, 07 D5/D6), `rm`/`reload-page` exit 3/4 (07 L10), 3 versus llm 3 (02 H3), sessions.json reset (07 F1); peer symlinks in the hub (07 D1), a third-machine `from` (07 D8), `hold help` and a long-time traceback (07 M2/M3), and the hold race with sync (07 F7). Runs were in-process with a temp folder: no sockets, no aos.

## HIGH

### W1. `send -t inf` stops W for every caller until W restarts
- Spec: `webchat/main-send.md:71` "`-t S` … wait at most S seconds". `main-queue.md:13` says sends are taken "first come, first sent".
- Code:
  - `lib/webchat/wcbase.py:117-123` accepts any float above 0, including `inf` (or `1e999`).
  - `wcpage.py:116-118` marks the job `given` before calling `for_tab()`.
  - `for_tab()` (`:36`) runs `int(self.deadline - time.time())`, which raises `OverflowError`. The handler turns that into a 500 (`:258-260`). The job stays `given`, and its `last_beat` stays `None`.
  - In the caller's `wait_job`, `job_check` (`wcsend.py:199`) then runs `now - job.last_beat`, which raises `TypeError`. `aosserve.py:195-199` answers "internal error", exit 1.
- What happens (verified by running a snippet, with `pick`, `t_next` and `job_check` on a real `WebchatProc`):
  - The job is never removed from `self.q`. Its state stays `given`, so `pick()` (`wcsend.py:108`) sees the `running` slots as full and returns `None` from then on.
  - Every later send waits until its own `-t` runs out, then gets 1 "still waiting in line". `status` stays `busy`.
  - `reload-page -t inf` does the same (`wcreload.py:25-40`).
- Reachable without a typo: `webchat-llm` takes `-t` as a float (`lib/agent/wca/webchat-llm:79`). With `-t inf` on an llm line, `budget.left()` is inf, and `wcllmcall.py:53` / `wcllmsession.py:121` send `-t inf` on every call.
- Fix: refuse a timeout that is not finite in `parse_flags`.

## MED

### W2. W measures every interval with the wall clock; setting the clock back stops sends, and the tab looks online after it has gone
- Spec: `main-queue.md:13-17` (queue, gap, offline refusal); `main-send.md:71` (`-t` from receipt); `main-queue.md:27` "seconds from receipt".
- Code: `time.time()` is used throughout:
  - `wcsend.py:113`: `if time.time() - self.last_give < self.conf['gap']: return None`.
  - `wcpage.py:65`: `ONLINE_GRACE`.
  - `wcsend.py:193,199`: deadlines and `gone`.
  - `wcsend.py:249`: the queue's seconds.
- What happens (verified by running `pick()` with `last_give` one hour ahead of now, `gap` 0): `pick()` returns `None`.
  - Gap: after the clock is set back by D seconds, no job is handed to the tab for D seconds, even with the default `gap` of 0, because `negative < 0` is true.
  - Online: for those D seconds a closed tab still counts as online (`now - last_seen < 5`), so new sends are queued instead of getting 1 at once ("do not queue `send`").
  - Gone: a dead tab is never marked gone.
  - Queue: `queue` prints negative seconds, which fails the `^[0-9]+` check in `decl.json` require 3.
  - Clock moved forward: every running send times out at once with 3.
- Fix: use `time.monotonic()` for every interval, and keep the wall clock only for `ls` times.

### W3. `reload-page` jumps the queue and can reload the page while a send is on it
- Spec: `webchat/optional.md:40` "Wait behind earlier sends, but send no message."
- Code: `wcsend.py:110-112` returns the first waiting `reload` job before any waiting send. The only check before that is whether the `running` slots are full (`:108`).
- What happens (verified by running `pick()`): with `running` 2, one send `given`, one send waiting ahead of the reload, `pick()` returns the reload.
  - The tab reloads the page under an answer that is still being written. That send ends with 3 (`gone`/tab silence), or 1 if it was still typing.
  - With `running` 1 the reload does not run during a send, but it still overtakes every waiting send.
- Fix: give a reload only when no job is `given`, and only when it is first among the waiting jobs.

## LOW

### W4. `ls` last-send column: shows `-` while the first message is out, and records the answer time instead of the send time
- Spec: `main.md:66` "time of the last send"; `:70` "If no message has been sent, the last-send time is `-`."
- Code: `wcsession.py:72` creates the record with `'last': None` when the tab says `sent`. `last` is set only in `job_ended` (`:99,112`), to the time the job ended, and only for rc 0 or 3.
- Effect:
  - During a long answer, a new conversation is listed `busy` with last-send `-`, although a message was sent.
  - After the answer, the time shown is the answer time, not the send time.
- Confidence: verified by reading.

### W5. A `gone` from the tab on a new conversation reaches a caller with no `--session` as exit 4
- Spec: `main-send.md:102` "Without `--session`, `send` never returns 4".
- Code: `wcpage.py:181` maps code `gone` to 4. `end_job` (`:84`) asks `requeue_gone` (`wcsend.py:172`), which returns False when `job.opens` is true. So a `--new`, `--throwaway`, or no-flag send that opens a conversation ends with 4.
- Confidence: verified by reading. Whether the page script ever sends `gone` for a new chat is outside this repo.

### P1. `hold`/`go` keep the sync lock while they mail the window, so a sync that starts then is skipped
- Spec: `other/peer/main.md:66` "Only one `sync` of a port runs at a time. A second one prints that one is running".
- Code: `tool/peer/peer:63-68` takes the lock and then runs `peernode.report`. That is a subprocess `aos req … mail send` with `REQ_WAIT` 30 s (`peernode.py:9,30`), or several when pending items are flushed. `peersync.run` (`peersync.py:164-169`) waits 0.3 s once and then gives up.
- Effect: a `peer-clock` sync that starts during a slow report prints "a sync of this port is already running; nothing done", exits 0, and skips a whole interval (30 min). No sync was running.
- Confidence: verified by reading.

### P2. A bundle does not take the oldest letters first, so a busy stub can hold back the others indefinitely
- Spec: `other/peer/main-detail.md:49` "More letters wait than one bundle holds | The oldest are loaded; the rest sail with the next `sync`".
- Code: `peerload.py:29-55` goes through the stubs in path order (`stubs_there` is sorted) and, inside each stub, by file name. At 500 letters it `continue`s. The byte cap at `:51` also `continue`s, so a smaller, newer letter after a large one gets in while the older large one waits.
- Effect: input of 501 new letters in stub `a/x` and one old letter in `z/y` → `z/y` is left behind. If `a/x` gets ≥ 500 letters a trip, `z/y` never sails.
- Confidence: verified by reading.

### P3. `status` creates `N/peer/lock` the first time it runs
- Spec: `main.md:81` "Neither changes anything". `decl.json` require 4 compares a `find` of `N/peer` before and after `ls` and `status`.
- Code: `peerview.py:21` calls `peerconf.phase()`, which calls `take_lock()`, which runs `os.open(..., O_CREAT)` (`peerconf.py:130`).
- Run: in a fresh `N/peer` holding only `conf.json`, `status` left `['conf.json', 'lock']`. On a port that has never synced, require 4 fails.
- Confidence: verified by running.

### P4. Bundle names sort by the wall clock, so after the clock is set back the newer bundle is unloaded first
- Spec: `other/peer/wire.md:22` "names sort in the order they were loaded and are never used twice".
- Code: `peerwire.py:34` writes the time first and the number second (`% 1000000`). `peerunload.py:109` reads `sorted(os.listdir)`.
- Run: bundle 11 at 08:00 and then bundle 12 at "07:00" (the clock went back 1 h) sort as `…T070000Z-000012` before `…T080000Z-000011`. The letters reach their receivers in reverse order.
- Confidence: verified by running `bundle_name`.

### P5. The result line of a held `sync` does not end as the spec says
- Spec: `main-detail.md:39` "When sending is held it ends `sending held by <who> until <time>` in place of `sent <n>`."
- Code:
  - `peerhold.describe` (`peerhold.py:97`) adds ` (<why>)`.
  - `peersync._held` (`peersync.py:88`) adds `; to send, run go first` when not run by a timer.
  - `_sail` (`:158`) adds ` (<counts>)`.
- Example: `sync M: received 2, sending held by a shell until 2026-12-20T10:00:00Z (look first); to send, run go first (stubs made 1)`. A reader that matches the end of the line misses it.
- Confidence: verified by reading.
