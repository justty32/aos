This file continues item 3 of alt-audit-1220 (03-test-gaps.md): the remaining proposed test cases for the agent core domain (main, park, timeout, tokens, hook, mail, timer, tools-call, compact, goal), then attention, wca and aos-mcp; setup names (q, rs, pid9, FAKE, tick) are in 03-test-gaps.md.

# Test gaps — agent core (~510 rules; ~13 tested)

Every case here runs on fake-llm unless noted. The mail cases follow the in-flight spec: `send` has no `--status`, and `ls` has no status column.

## Restart and stop

1. **agent-failed-rides-restart** | 1 | `agent/main/llm.md:32` "messages … stay in history and are sent along the next time"
   - Steps: `q llm set $FAKE --fail`; `q say a`; `rs`; `q llm set $FAKE fake`; `q say b`; `q listen m1`; `q listen m2`.
   - Expected: after the restart, status shows `idle` and `^waiting: m1`. Both listens give `echo: a | b`, from one `done` event with `ids [m1,m2]`.
2. **agent-k9-cut-off-round** | 1 | `agent/main/restart.md:39-41` "stopped round with the reason `the agent was cut off` … does not rerun it on its own"
   - Steps: `q say "slowonce $W/c 30 a"`; wait for busy; `kill -9 $(pid9)`; `kernel start`; sleep 3; `q history ls -a`.
   - Expected: status `waiting: m1 (… cut off`, the log line is there, and no assistant entry appears within 3 s. The next say answers `a | b`.
3. **agent-restart-carries** | 2 | `agent/main/restart.md:13,21`
   - Steps: `q system set <<<S1`; `q llm timeout 7`; `q tools add $W/sl`; `aos req $P cwd set $W`; `q say a`; `rs`; `q say b`.
   - Expected: system `S1`, timeout `7 s`, the tool is kept, cwd is `$W`, the `started` event has `"init": false`, and the next id is `m2`.

## Park and retry

4. **park-restart-retry** | 1 | `agent/park.md:27` "Do not merge a parked round"; `:49`
   - Steps: `q ask "parkuntil $W/go x"` (rc 3); `q say y`; `q listen m2`; `rs`; `touch $W/go`; `q ctl retry m1`; `q listen m1`.
   - Expected: m2 is answered alone. After the restart, status shows `^parked: m1`; the retry gives 0, then `echo: parkuntil … x`.

## Ask, cancel and queue

5. **cancel-running** | 1 | `agent/main/ctl.md:31,42`
   - Steps: `q say "slow 5 x"`; wait for busy; `q ctl cancel`; `q listen m1`; `q ctl cancel`.
   - Expected: rc 0, then listen gives 1 `cancelled`. History is empty, status is `idle` within 2 s, there is a `cancelled` event and no `done`. The second cancel gives rc 1. Note `error: ` is put in front of it (`agentbase.py:31`), which differs from `ctl.md:42`.
6. **cancel-id-retry** | 2 | `agent/main/ctl.md:36,48`
   - Steps: `--fail`; say a; say b; `ctl cancel m1`; `llm set fake`; `ctl retry`; `ctl retry`.
   - Expected: m1 gives `cancelled`; m2 gives `echo: b`; `a` is not in history; the last retry gives rc 1 `nothing to retry`.
7. **two-asks-queue** | 1 | `agent/main/main.md:47` "`--queue` … one answer per message"
   - Steps: `q ask "slow 2 a" &`; `q ask --queue b`.
   - Expected: separate answers and two `done` events. History is u, a, u, a in order.
8. **absorb-during-tool** | 2 | `agent/main/main.md:45`
   - Steps: `q tools add $W/sl`, where `sl` sleeps 2; `q say 'use sl {"n":1}'`; `q say extra`.
   - Expected: one `done` event with `ids [m1,m2]` and `tools 1`.
9. **ask-timeout-withdraw** | 1 | `agent/main/main.md:33-34`
   - Steps: `q say "slow 3 a"`; `q ask --queue -t 1 b`.
   - Expected: rc 124 `withdrawn`; `listen` gives 1 `withdrawn`; no `b` in history. On a fresh agent, `ask -t 1 "slow 3 c"` gives rc 3 with the id; a later listen gets the answer.
10. **chat-exit-3** | 2 | `agent/main/main.md:59`
    - Steps: `--fail`; `printf 'a\n' | aos req $P agent chat`.
    - Expected: rc 3; `(llm failed: …)` then `m1`.

## Timeout and hooks

11. **llm-timeout-reminder** | 1 | `agent/timeout.md:25-35`
    - Steps: `q llm timeout 1`; `q ask "slowonce $W/so 5 hi"`; `q say "show round"`.
    - Expected: rc 3 within 3 s, `timed out after 1 s (killed, with all it started)`. `llm_failed` has `exit 124`. The next round carries `cut off after 1 s; check what is already done`, which is not in history.
12. **timeout-kills-tree** | 2 | `agent/timeout.md:25` "kill it and every process it started"
    - Setup: a stub llm `sleep 300 & echo $! >$W/c; wait`; `q llm timeout 1`.
    - Expected: the ask gives rc 3; `kill -0 $(cat $W/c)` fails.
13. **block-received-timeout** | 2 | `agent/hook.md:74`
    - Steps: `q hook before_received add -b -t 1 --name z -- $W/sleep30`; `q say hi`.
    - Expected: rc 1 in under 3 s, `not taken: the before_received hook "z" blocked it`. History is empty and there is no `received` event. Model: none.
14. **block-llm-retry** | 2 | `agent/hook.md:75`
    - Steps: a `-b` `before_llm` hook (`echo nope; exit 1`); ask; `hook before_llm rm nb`; `ctl retry`.
    - Expected: rc 3 `llm blocked: … nope`, then `echo: x`.

## Compact

15. **compact-hist-changed** | 1 | `agent/compact/main.md:71` "If it differs … do not replace"
    - Steps: 16 entries; `q compact sumslow 3 &`; `q history rm 1`.
    - Expected: rc 1 `history changed`. History equals the saved copy minus line 1, with no summary entry.
16. **compact-stop-midway** | 2 | `agent/compact/main-detail.md:34`
    - Steps: `q compact sumslow 10 &`; `ctl stop`; start.
    - Expected: rc 1 `agent stopped`; history unchanged; no `compact_failed` event.
17. **compact-ok-shape** | 2 | `agent/compact/main.md:72,103`
    - Steps: `q compact -k 4` on 16 entries.
    - Expected: `compacted 12 entries into 1, kept 4`; 5 lines, line 1 `(summary of 12 earlier entries, compacted …)`; a `compacted` event. `tokens` line 1 is `last - -`.
18. **compact-keeps-open** | 2 | `agent/compact/main.md:51`
    - Steps: a parked message in the middle; `compact -k 0`.
    - Expected: the range ends before it, and `ctl retry m5` still answers.

## Goal

19. **goal-nudge-stops** | 1 | `agent/goal/main.md:60,66`
    - Steps: `q goal set -n 2 finish it`; `q say hi`; wait 10 s.
    - Expected: user lines `hi`, `(reminder 1)`, `(reminder 2)`, `goal paused …`; status `idle`; `goal` shows `paused`. This guards against a runaway loop.

## Mail

20. **mail-to-stopped** | 1 | `agent/mail/main/main.md:49`; `event.md:15` "Combine letters arriving while stopped … into one event"
    - Setup: agent B has a rec hook on `new_mail` and is stopped.
    - Steps: two `q mail send --to $PB hello` calls; start B; `aos req $PB agent mail ls --new`.
    - Expected: each send gives rc 0, with line 1 `… is not running; the letter will be read when it starts.` and then its number. B gets exactly one `new_mail` event, with 2 letters. The history line is `[mail] 2 new`.
21. **mail-k9-no-loss** | 1 | `agent/mail/main/main.md:55` "Exit code 0 from `put` means the letter was received"
    - Steps: send to a running B; immediately `kill -9` B; `kernel start`; `mail ls`.
    - Expected: the letter is there, exactly once, with one number.
22. **mail-no-reuse** | 2 | `agent/mail/main/send.md:11`
    - Steps: `send --keep` twice; `rs`; send again.
    - Expected: numbers 1, 2, 3.
23. **mail-concurrent-numbers** | 2 | `agent/mail/main/send.md:11` "one sequence … continuing without reuse"
    - Steps: 10 parallel `mail send` to B.
    - Expected: 10 distinct numbers and 10 letters in `ls`.

## Timer

24. **timer-oneshot-overdue** | 1 | `agent/timer/main.md:79` "make up one run, then remove them"
    - Steps: `--after 3`; stop at once; sleep 5; start; `rs` again.
    - Expected: 1 tick in total, and it is gone from `ls`. Model: none.
25. **timer-dies-k9** | 2 | `agent/timer/main.md:42` "makes no more calls"
    - Steps: `--every 1`; `kill -9` the agent.
    - Expected: no ticks after it; no `timerproc $P` left.
26. **timer-oneshot-lost-at-stop** | 2 | `agent/timer/main.md:67` "If the agent stops while the target is still running, that run is lost and not made up"
    - Steps: `--after 1 -- sh -c "sleep 5; tick x"`; stop at 2 s; start.
    - Expected: no tick, the timer is gone from `ls`, and the target ran only once (so it was not made up).

## Tokens and tools

27. **tokens-survive** | 2 | `agent/tokens.md:32-45`
    - Steps: `ask "usage 10 5 cache_read=3 ctx=7 a"`; `ask "nousage b"`; `rs`; `q tokens`.
    - Expected: exactly `last - -` / `total 2 10 5 cache read 3` / `(1 calls without usage)`.
28. **tools-call-exit4** | 2 | `agent/tools-call/main.md:42,55`
    - Steps: tool `fl` prints `partial` and exits 5; `echo '{}' | aos req $P agent tools call fl`.
    - Expected: rc 4, `partial`, history unchanged, a `tool` event with `ok false` and `exit 5`.
29. **tool-bad-args** | 3 | `agent/main/llm.md:74` "do not run the tool"
    - Steps: `q ask 'use sl {"n":"x"}'`.
    - Expected: `tool results: invalid arguments:`, and the tool's marker file is absent.

# Test gaps — attention, wca, aos-mcp (setups U/A: two `src/human` agents, U with `ext add attention`; wca page stub as in -4.md WC)

##  attention, wca, aos-mcp (~255 rules; 0 tested)

1. **attention-restart-no-dup** | 1 | `agent/attention/as-attention.md:64` "the queue, the ids … no item appears twice"
   - Steps: kill and start U.
   - Expected: the same ids and states; the next id is not reused; `listen` still works.
2. **attention-butler-unscreened** | 1 | `agent/attention/butler.md:13-25` "nothing is lost"
   - Steps: a butler that never reads; `butler_wait 2`; `attention sweep`; butler stopped.
   - Expected: the item is marked `unscreened`; with the butler down, the item appears at once.
3. **attention-listen-codes** | 2 | `agent/attention/main.md:39-72`
   - Expected: ask gives 3, and asking twice gives the same id; `rm` gives `withdrawn`; past `--by` gives `expired`, plus one FAILED letter.
4. **attention-talk-round** | 2 | `agent/attention/as-attention.md:39`
   - Steps: `agent ask` to U while U uses human-llm `--mode park`; `attention answer u1 yes`.
   - Expected: the ask prints `yes`, rc 0.
5. **aos-mcp-concurrent-cancel** | 2 | `agent/aos-mcp/readme.md:30-50`
   - Steps: 3 slow calls; cancel id 3; stop the agent.
   - Expected: 2 answers within 4.5 s; the cancelled call's process is gone; `tools/list` errors and does not hang. Also check that content is stdout only (finding 4).
6. **wca-exit-map-switch** | 2 | `agent/wca/exit.md:13,18`
   - Steps: the page answers, then sends error `sent`, then answers again.
   - Expected: exit 0, then 1 (never 3), then 0 in a new conversation starting `[aos]`.
7. **wca-over-limit** | 2 | `agent/wca/long.md:13-28`
   - Expected: a history over the limit gives 6 with no job sent; system + tools alone over the limit gives 5.
