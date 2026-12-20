This file continues item 3 of alt-audit-1220 (03-test-gaps.md): remaining test cases for llm, webchat, peer and eca, ranked per domain; base setup names are in 03-test-gaps.md.

# Test gaps — llm, webchat, peer, eca

## Setups

- **LK** (llm kernel):
  - `S=$W/lk`; `ln -s $H/lib/llm/kernel/llm-kernel $S/.exec`.
  - `$S/llm/conf.json` = `{"limit":1,"models":[{"name":"fake","llm":["$FAKE"],"media":["image"]},{"name":"txt","llm":["$FAKE"]}]}`.
  - `kernel exec --name lk $S`; `L=$R/kernel/procs/lk`.
  - `c(){ printf '{"history":[{"role":"user","text":"%s"}]}' "$2" | aos req $L llm call --model "$1" --from "${3:--}"; }`.
- **HTTP** (fake OpenAI endpoint): a python `http.server` on 127.0.0.1, free port, never 4000.
  - It logs each POST to `$W/hits` and the Authorization header to `$W/auth`.
  - Modes: `429` (Retry-After 7, body naming the key), `sleep5`, `ok` (one tool_call).
  - A model `{"name":"up","openai":{"url":"http://127.0.0.1:$P/v1/chat/completions","model":"x"},"key_file":"$W/key"}` (key mode 600).
- **WC** (webchat):
  - `$W/wc/.exec` → `lib/webchat/webchat`; conf `{"port":0,"limit":20,"timeout":30,"token_file":"$W/tok","max_sessions":2,"features":["rm","hook"],"gone":3}`.
  - A python fake tab polls `/script/next`, beats, and answers `ans:<text>`. Modes: `answer`, `hang` (beats `sent`, never answers), `typing`.
- **PEER**:
  - Roots RA and RB, each with `main` and a port agent (fsm-text on fake-llm), and a bare hub `$W/hub.git`.
  - Port folder `$W/pa/b` → RA's `peer-b`, with `peer/.exec` → `lib/peer/peer` and conf `{"self":"a","addr":"$W/pa/b","root":"$RA","repo":"$W/hub.git"}`. The other side mirrors this.
  - `pa(){ aos exec $W/pa/b/peer "$@"; }`.
- **ECA**:
  - eca-kernel K with limits `[{"cost":"running","cli":"pi","who":"all","per":"now","max":1,"then":"wait"}]`; a stub `pi`.
  - E = `src/eca-claude` with `agent llm set $H/lib/agent/eca/eca-llm pi --eca-kernel $K`.
  - `HOLD`: `aos req $K eca-kernel take pi </dev/null &` holds a slot.

## llm interface + llm kernel (~305 rules; ~3 tested)

1. **llmk-oai-429-no-retry** | 1 | `llm/kernel/main.md:170` "return 1 immediately without requeueing"
   - Steps: LK + HTTP `429`; `c up hi`.
   - Expected: rc 1 `too fast (HTTP 429)`; the key is masked as `***`; `hits` = 1; `auth` = `Bearer <key>`; one ledger line with `rc 1`.
2. **llmk-hangup-frees-queue** | 1 | `llm/kernel/main.md:134` "If the caller fully disconnects … remove its queued call. If already sent, also disconnect"
   - Steps: a stub model `pid` (`echo $$ >$W/pid; sleep 30`); `c pid x &`; `timeout -s KILL 1 c fake hi`; kill the first caller.
   - Expected: the queue drops the second call; the stub's pid is gone within 2 s; both ledger lines have `rc null`.
3. **llmk-hold-across-restart** | 1 | `llm/kernel/queue.md:56` "L keeps the hold across its restarts"
   - Steps: `llm hold 1h fixing --from alice`; `ctl stop`; `kernel start lk`; a call; `llm go`.
   - Expected: the queue line shows `held by alice`; the call finishes only after `go`. A 2 s hold expires while L is down, with a log line. `hold 0` gives rc 2.
4. **llmk-exit-codes-from-behind** | 1 | `llm/kernel/main.md:158,166` "For a returned 3, pass stdout unchanged"
   - Steps: `c fake park`; `c fake llmfail`; a stub that exits 2; a stub that exits 5.
   - Expected:
     - `park`: rc 3, with stdout passed through byte for byte;
     - `llmfail`: rc 1 `model "fake" failed (exit 1)`;
     - the two stubs: rc 2 and 5, as booked.
5. **llmk-limit-fifo-move** | 1 | `llm/kernel/main.md:130` "first-come, first-sent"; `queue.md:76-78`
   - Steps: calls a (`slow 3`), b and c; `llm move_to 3 0`; `llm move_to 1`.
   - Expected: the ledger order is a, c, b; moving the running call gives rc 1 `being sent`.
6. **llmk-hook-block-no-content** | 1 | `llm/kernel/hook.md:37` "Include no conversation content"; `:56-59`
   - Steps: a `-b` before_call hook that saves its stdin and exits 1; `c fake secretword`.
   - Expected: rc 5 `blocked by before_call hook quota`; the saved event has no `secretword`; the ledger has `rc 5`. A `--content` hook gets `content` last.
7. **llmk-wrong-call-not-booked** | 2 | `llm/kernel/main.md:99,112,122`; `key.md:13`
   - Steps: no `--model`; an unknown model; `txt` with media; a model whose key file has mode 644.
   - Expected: rc 2 each and no ledger file; the 644 model is left out of `llm models`, with a log line.
8. **llmk-drop** | 2 | `llm/kernel/queue.md:67-69`
   - Steps: `llm drop 2 too big --from bob`; `drop 99`; `drop 1`.
   - Expected: b gets rc 5 `dropped by bob: too big`; `drop 99` gives rc 1; the running call ends with 5 within 1 s.
9. **llmk-tokens-totals** | 2 | `llm/kernel/tokens.md:38,56-58`
   - Steps: `usage 10 3` twice; `nousage`; `llmfail`; a junk ledger line; `llm tokens`.
   - Expected: exact totals, and `(1 bad lines skipped)`.
10. **oai-text-timeout** | 2 | `llm/impl.md:34,38`
    - Steps: HTTP `sleep5`; `openai-text --url … --key-file $W/key --timeout 1`.
    - Expected: rc 1 `no answer … within 1 s` in under 3 s.
11. **oai-text-refuses-before-send** | 2 | `llm/impl.md:21,36` "exit code 2, without printing the key"
    - Steps: a history entry with media; a key file with mode 644.
    - Expected: rc 2 each; no `hits` file; the key does not appear.
12. **llmk-as-llm-rm-add** | 2 | `llm/kernel/as-llm.md:15,40-48`
    - Steps: `ext add llm` on an agent with no conf; then with conf; `ext rm llm`; add again.
    - Expected: refused at first; the ledger is kept after rm; call numbers restart at 1.

## webchat (~140 rules; 0 tested)

1. **wc-timeout-after-sent-3** | 1 | `webchat/main-send.md:74` "W presses stop … exit code 3"
   - Steps: tab `hang`; `aos req $Wc webchat send --from a -t 2 hi`.
   - Expected: rc 3, last line `s1`; the next beat gets `cancel:true why timeout`; s1 is `removing`, and then the tab gets an `rm` job.
2. **wc-restart-undecided-cleanup** | 1 | `webchat/main-stage.md:40,46` "treat conversations undecided at stop as unanswered"
   - Steps: one send taken, one queued; `ctl stop`; start; tab `answer`.
   - Expected: the taken send gives 3; the queued one gives 1 `stopping`; s1 is removed after restart.
3. **wc-offline-and-queued-timeout** | 1 | `webchat/main-queue.md:16-17`
   - Expected:
     - no tab: rc 1 within 1 s, `offline`;
     - a `typing` tab plus a second `-t 2` send: rc 1 `still waiting in line; nothing sent`.
4. **wc-bridge-token** | 1 | `wcpage.py:222` (the account boundary, `webchat/main.md:15`)
   - Steps: `curl /script/next?wait=0` with no header, with a wrong token, and with the right one.
   - Expected: 403, 403, 204. Add the no-`token_file` case once the spec says what it wants.
5. **wc-too-long-and-full** | 2 | `webchat/main-send.md:78,82`; UTF-16 length
   - Steps: 11 then 10 "😀"; then `aaaaaaaaaa`; then `b`, with `limit 20`.
   - Expected: rc 2, 0, 0, then 6 `over the limit of 20`, with no job sent.
6. **wc-tidy-named-vs-unnamed** | 2 | `webchat/main-send.md:44-45`
   - Expected: a named session is replaced only after an answer; an unnamed one is `kept`; a throwaway is deleted.
7. **wc-cancel-on-hangup** | 2 | `webchat/main-send.md:122`
   - Steps: `timeout -s KILL 1` around a send.
   - Expected: a sent message gets `cancel why caller`; a queued one leaves the queue.
8. **wc-hook-and-max-sends** | 2 | `webchat/hook.md:35,41`; `main-queue.md:52`
   - Expected: a blocked send gives rc 5 and does not count; the event has `chars` and no text; with `max_sends 2`, the third send gives 5 `send budget used up`.

## peer (~105 rules; 0 tested, 7 read-only in flight)

1. **peer-unreadable-bundle-left** | 2 | `other/peer/wire.md:67` "leaves the whole bundle in the hub"
   - Steps: push a bundle with a bad `items`; `pb sync`.
   - Expected: `unreadable 1`, and the file is still in the hub.
2. **peer-bounce-no-loop** | 2 | `other/peer/main-detail.md:27,33` "never answered with FAILED"
   - Steps: send a letter to `b/root/nobody`, plus one that is itself a report.
   - Expected: a gets exactly one FAILED letter, and `dropped 1`.
3. **peer-hold-rules** | 2 | `other/peer/main.md:66,89-100`
   - Steps: hold and go from a shell and from the port's own agent; `hold 5x`; `hold_max`; `sync` under `flock`.
   - Expected: rc 0, 1, 2, 1 as specified; a second sync gives `already running`. No boot.

## eca (~520 rules; 4 at HEAD, +7 with kernel-line)

1. **eca-timeout-while-in-line** | 1 | `agent/eca/timeout.md:17` "time a call waits in the line … counts inside the limit"
   - Steps: E + HOLD; `agent llm timeout 3`; say; sleep 6.
   - Expected: a failed call, `running 1 waiting 0`, and `pi` never ran. After `kill $HOLD` and `ctl retry`, the answer is `ok`.
2. **eca-run-term-while-waiting** | 1 | `agent/eca/kernel/impl/run.md:42` "128+N … nothing was started"
   - Steps: HOLD; `aos-eca-run --eca-kernel $K pi -- pi -p &`; TERM it while it waits.
   - Expected: rc 143; `waiting 0`; the stub did not run; the slot file is removed.
3. **eca-run-killed-orphan** | 1 | `agent/eca/kernel/main.md:73-75` (orphan)
   - Steps: `kill -9` eca-run while its CLI runs.
   - Expected: an `orphan` line counted until the CLI ends, then `running 0`; never a slot held with no holder.
4. **eca-kernel-restart-again** | 1 | `agent/eca/kernel/main.md:105,109` (`take --again`)
   - Steps: kill and start K while a CLI holds a slot.
   - Expected: the slot comes back within 6 s; when the CLI ends, `running 0` and eca-run exits with the CLI's code.
5. **eca-run-exit-codes** | 1 | `agent/eca/kernel/impl/run.md:33-43`
   - Expected:
     - broken limits.json: 75;
     - a missing program: 127, with the queue unchanged;
     - `then refuse` while held: 125 with one `eca-run:` line, and via eca-llm rc 1 `no eca slot:` (never 3).
6. **eca-screen-blocks-then-reruns** | 1 | `agent/eca/main.md:35`; `main-screen.md:54` "automatically rerun"
   - Steps: `eca open`; say; `eca close`.
   - Expected: exactly one `-p` run of the stub after close, and one assistant `ok`.
7. **eca-screen-slot** | 1 | `agent/eca/main-screen.md:41-46`
   - Steps: HOLD; `eca open`; `--wait 2`; free the slot; open; close.
   - Expected: refused while held, with no tmux session; then `held … pi screen`; `running 0` within 10 s after close.
8. **eca-stop-closes-screen** | 1 | `agent/eca/as-eca.md:30-34`
   - Steps: `kernel kill e` with a screen open.
   - Expected: the tmux server is gone, the slot is back, and the status is `idle` after start.
9. **eca-guard-unattached** | 1 | `agent/eca/guard.md:59-67`
   - Steps: mode `block`; a stub `claude`; `eca-llm claude --settings …`.
   - Expected: rc 1 `cannot be attached` and the stub did not run. In mode `log`, the stub runs and a warning is logged.
10. **eca-open-refused-after-take** | 2 | `agent/eca/impl/main.md:32`
    - Steps: a guard that cannot attach; `eca open`.
    - Expected: rc 1, and `running 0` (the slot is returned at once).
11. **eca-claude-lost-session** | 2 | `agent/eca/claude/session.md:17-21`
    - Steps: a stub claude that refuses `--resume` once a flag file is set.
    - Expected: still answered; a new session id; the recap is sent; a log line.
12. **eca-a2a-hook-busy** | 2 | `agent/eca/eca-a2a/interrupt.md:28`, `events.md:20,25`
    - Steps: Interrupt events for the wrong prompt and for the right one.
    - Expected: `busy` is kept, then cleared, with one `interrupt` line. No boot.

(attention, wca, aos-mcp: see the end of 03-test-gaps-3.md.)
