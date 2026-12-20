Continuation of 10-webchat-peer.md: the remaining LOW peer findings, what was checked and matched, and the unverified leads.

# 10 — webchat and peer, second pass (part 2)

## LOW (continued)

### P6. `tell_after` 0 is accepted but then nothing is ever told; `hold_max` 0 makes every hold fail
- Spec: `other/peer/main-detail.md:45` "Failures in a row reach a set number | The port's agent is told once". `impl.md:54-55`.
- Code: `peerconf.py:79-81` accepts any whole number of 0 or more. `peersync.py:152` tells only when `fails == tell_after`, and `fails` is at least 1, so `tell_after` 0 never tells. With `hold_max` 0, `peerhold.place` refuses every hold, because `now >= chain_at + 0`.
- Run: `place()` with `hold_max = 0` → `(1, ['hold: refused: … held for 0 s in all …'])`. Nothing had been held before.
- Confidence: verified by running (hold_max) and by reading (tell_after).

### P7. Every port on a machine writes the same `tree/<me>.json`, so when the agent list changes, a second port's push hits a rebase conflict
- Spec: `wire.md:23` "A port for M on this machine writes only `mail/<M>/<this machine>/` and `tree/<this machine>.json` … Two ports never change the same bundle". `wire.md:11`: every port uses one hub.
- Code:
  - `peersync._own_list` (`peersync.py:69-78`) rewrites the list with a new `listed_at` whenever this machine's agents differ from the hub's.
  - Ports for M1 and M2 on this machine both do this, in separate syncs.
  - If both write before either pushes, the second push is refused. `peergit.publish` (`:94-100`) then fetches and rebases. Both commits changed the same file to different bytes (`listed_at`), so the rebase stops, and the code aborts and raises `GitError`.
- Effect: the sync gives exit 1 and counts as "failures in a row" without the hub being unreachable. The next sync sees the list as equal and recovers.
- Confidence: verified by reading. It was not run with git.

### P8. Removing a stub deletes its `.exec`, even when that is not the port's link
- Spec: `main-detail.md:17` "Removing a stub removes only the empty folders the port made. Anything else found there stays."
- Code: `peerstub.drop` (`peerstub.py:99-102`) unlinks `agent/mail/.exec` whatever it is, before the `rmdir`s. If a later `rmdir` fails because of an extra file, the stub is left without a delivery program.
- Confidence: verified by reading.

## Checked and found matching (details, not repeated from 01)

- **webchat numbers:**
  - `--from` 1–256, no blank (`wcbase.py:115`).
  - Too long is `n > limit`, counted in UTF-16 units. "Does not fit" is `used + n > limit` → 6, checked when the send's turn comes.
  - `max_sends` is counted after the hook and before the queue. A hook block (5) or a refusal before queueing is not counted.
  - `max_sessions` counts every named record plus named opens that are on the page.
  - `rm` retry backoff is 2, 4, 8, 16 s; rm-by-hand after 5 tries that reached the tab. Tries cut by stopping are not counted.
  - Long poll at most 30 s, online grace 5 s, quiet at most 600 s, body at most 8 MiB, ended jobs forgotten after 600 s.
- **webchat order and state:**
  - Checks run in this order: flags, then text, then limit (2), then unknown or removing `--session` (4), stopping (1), offline (1, or 5 when a person is needed), then the hook, then `-t` again, then `max_sends`.
  - The conversation is chosen when the send's turn comes. A second no-flag send from the same name waits for a `default`/`new` send that is on the page.
  - A current conversation gone from the page is forgotten, and the send is queued again at the front.
  - Tidy-up after the first answer matches main-send:44-45 for named, unnamed, throwaway and `--keep`, including a cancel by the caller. Undecided conversations are settled on restart.
  - On stop, waiting sends get 1, a sent message gets 3, one still being typed gets 1. W then waits up to 3 s for the tab to hear cancel.
  - `status`/`port` are removed in `down()`. The `limit` file is written at start.
- **webchat formats:**
  - `ls` has seven TAB columns in the spec's order. `-j` gives `stage` as null when undecided, `used` as an int, plus `id`, `state`, `opened`, `last`, `from`, `model`, `effort`.
  - The `queue` header counts sends only.
  - A 3 prints the conversation id on the last line.
  - The hook event is `{webchat, from, session (null unless --session), chars}`.
  - `features` lists only what conf has. `models` is always 2.
- **peer numbers** match `impl.md`: wait 120, hold_max 86400, tell_after 3, stuck_after 21600, 3 pushes, 500 letters / 16 MiB a bundle, 64 MiB read limit, log rotated at 1 MiB, at most 20 envelopes in the notice, 16 names of at most 64 characters.
- **peer order:** pending items flushed, then fetch, finish a pushed bundle, prune, unload, stubs, own list, hold check, load, push, take letters out of the stubs, `sailed`. A held sync does not push, so deletions and the list wait. The timer wait re-checks the hold. The hold limit counts from the chain and starts over in `sailed()`.
- **peer refusals:**
  - `hold 0`, `hold 05m` and `hold 3x` give 2.
  - The port's own agent cannot replace or release another caller's hold (1).
  - `go` with nothing held gives 0.
  - The window's delivery refusing a report (rc 1) drops it with a log line. 125–127 keep it pending (`peernode.py:57`).
- **peer wire:**
  - The name must match `\d{8}T\d{6}Z-\d{6}\.json`.
  - A bundle's `from`/`to` must match its folder. Every item must be `kind: mail`.
  - An unreadable bundle is left in place and told once per name. An unreadable list keeps the stubs.
  - A letter from M with no stub makes the stub.
  - A letter that is itself a report or bounce (`peer_note`) is not answered.
- **peer-setup and eca-peer:** setup makes six allow lines, one for each action; `system.md` lists the same six lines. The timer is `-t 600`.

## Unverified leads

- The notice and the allow rules both write the full path of `aos`, but they take it from two places. The notice uses the sync runner's `$AOS_HOME` (`peerload.py:66`); the allow rules use setup's `$AOS_HOME` (`peer-setup:79`). If one is a symlinked spelling of the other, the lines the model is told would not match its allow rules. Not tried.
- Worst-case length of one timer sync: wait 120 s, then fetch (120 s), then 3 × (push + fetch) at 120 s each, then 30 s for each bounce or report. This can pass the timer's `-t 600`. A killed sync is handled by "dies part way"; this was not run.
- `peerconf.load_state` turns an unreadable `state.json` into `{}`. That loses `unloaded`, so bundles that were held or partly settled would be delivered again (a pattern like 07 F1). Not run.
