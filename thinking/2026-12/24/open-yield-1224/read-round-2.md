The second half of the reading of a round today: what askers see, and the rerun of a round the screen blocked.

← [read-round](read-round.md)

## 4. What askers of a cancelled round see
- `agent ask`, `ask --queue` (if taken into that round), `ask -k`: stdout "error: cancelled", **rc 1** (agentround.py:258; agentcalls ask -> reply). A still-queued `--queue` ask is untouched and gets the next round's answer.
- `say` then `listen <id>` / `listen`: same "error: cancelled", rc 1. `chat`: "(cancelled)".
- mail: senders get nothing. Letters are only new|seen (mail/agentmail.py:94-110); no "in progress". **A letter the round already read with `mail show` without --keep is deleted** (:110) and the round's history goes too; only the CLI transcript has it. Unread letters stay. The notice message is dropped with the round: mail_notify agents hear of them again only at next start ("unread"); mail_gate counts them as told (mail/mailgatetell.py:102-108,116) until restart, but letters it was *holding* are said when status turns idle: **a new round right after cancel**.
- goal: reminders hang on `done`, which cancel does not fire (goal/agentgoal.py:120,158): goal stays active, nothing drives it (inference).
- timer round: dropped, not re-said (not verified).
- attention: item ended `dropped`, "the round was cancelled outside attention" (attention/attention_fwd.py:386-387).

## 5. "Blocked while the screen is open" and rerun
eca-llm sees the screen at start (E/eca-llm:97-104): a2a on (claude) -> types into the screen; else rc 1 "the eca screen is open (tmux session X): no answer by this path …". -> finish(stall=True) -> `self.stalled`, reason "llm failed: …". Status "waiting: ids (their round stopped: …)".
Rerun only if the reason contains "the eca screen" (E/ecalib.py:23; E/agentscreen.py:85-100):
- eca close: at once; /exit, tmux killed: a 1 s poll thread (:14,:126-148); agent restart: screen_after_start (:68-83).
- a new message meanwhile takes the stalled ids along (agentround.py:36-42) and is blocked again. If a later failure overwrites the reason, no auto-rerun.
- retry run takes in no new messages and none join (E/agentinterject.py:42).

Holders of an unanswered round: `stalled`, `parked` (rc 3; `ctl retry` only), `retryq`. A live call becomes stalled by: llm timeout, `ctl stop`, kill -9, call failure. No state means "a person opened"; cancel cannot be undone. Timeout/stop/cut-off groups wait for the next message, not for the screen to go.
Record (save.json `groups`, agentsave.py:47-82): `ids`; `added` (history indices); `entries` (id -> index of its user entry, holding text/from/media); `reason`; `seq`; `where` (stalled|parked|running); `cut` optional; `kind` for running. Entries must stay in history.
Rerun prompt: only the round's sentences (E/ecamedia.py:65-66), same ids, via --resume of the same session: **a conversation holding the first half gets the same words again**, with no notice. The one notice is for timeouts: "(the last try at this was cut off after N s; check what is already done before doing it again)" (agenttimeout.py:8, via `cut`). before_llm is asked again; before_received is not.
