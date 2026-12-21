Plan for `agent listen` with no id, after the user chose "A+B" (12-21, through alt); built by sol8, run by a sonnet.

# listen with no id: plan

## The user's choice (12-21, through alt)

"A+B":

- **A:** give the earliest reply not yet listened to, one per call, then exit.
- **B:** if there is no such reply yet, wait for the reply to the earliest message still waiting, and give that one when it comes.
- **Neither** (nothing unheard, nothing waiting): keep today's behaviour for a listen without an id, exit 2 (usage). The line now also says why: `usage: agent listen [<id>]: nothing to listen for (no reply unheard, no message waiting)`.

How this differs from 07's A: B waits for that one message, not for whichever reply comes first. A parked or stalled earliest message therefore holds the listen until it is answered, retried or cancelled, which is the user's choice.

## Semantics (spec)

- **Heard.** A reply is heard once it is returned to a caller: by `listen` (with or without an id), by `ask` returning that answer, or by `chat` printing it.
  - An `ask` that times out with exit 3 has not heard it.
  - Answers made `cancelled` or `withdrawn` are replies like any other.
- **Earliest.** By message number (`m2` before `m10`).
- **Waiting.** A message with an id and no answer yet: in the inbox, in the running round, stalled, parked, or queued for retry.
- **Output and exit code.** Exactly as `listen <id>` for that message. As today, nothing goes to stderr.
- **Agent stopped while B waits.** Exit 1 `agent stopped`, as `listen <id>`.
- **Restart.** The heard marks are saved with the answers. A save from before this change counts every reply in it as heard, so the first `listen` after the upgrade does not return an old reply.
- **clear.** clear does not touch the heard marks, the answers or the ids.

## Code (files no other line claims)

We avoid `agentround.py`, `agentctl.py` and `agent_state.py`, which other lines have claimed.

- **`agenttalk.py`.**
  - Add the class attribute `heard = frozenset()`. Update it by assignment (`self.heard = self.heard | {mid}`), so no `__init__` change is needed.
  - `listen(mid)` marks the reply heard when it returns it.
  - New `listen_next()` does A, then B, under `self.cv`. B calls `self.listen(mid)`.
- **`agentask.py`.** `ask` marks the reply heard when it returns `self.answers[mid]`. `chat` marks it heard where it prints an answer.
- **`agentsave.py`.** Save `heard=sorted(self.heard)` next to `answers`.
  - Restore with `set(d['heard'])` when the key is there.
  - Otherwise restore with `set(self.answers)` (an old save: everything counts as heard).
- **`agentcalls.py`.** With no argument, `listen` calls `listen_next()`. More than one argument is still a usage error: `usage: agent listen [<id>]`.
- **`agenthelpagent.py`.** The listen row becomes `('listen [<id>]', 'the answer to that message; without an id, the earliest reply not yet heard, or else the answer to the earliest message still waiting')`.

## Spec, handbook

- `spec/agent/main/main.md` "### listen": the semantics above.
- `spec/agent/main/restart.md` "### Stopped rounds and answers are saved too": add the heard marks.
- Handbook `install/handbook/agent.md`: one or two lines where listen is shown.

## Tests

New harness `test/base/listen-next.sh` (`listen-next`), on the fake llm:

- **A, order.** say m1, m2 and wait until both are answered. Then `listen` gives m1's answer, `listen` gives m2's, and a third `listen` exits 2 with "nothing to listen for".
- **ask counts as heard.** After an `ask`, a bare `listen` does not return that reply.
- **listen with an id marks heard.** `listen m3` gives the answer, then a bare `listen` skips m3.
- **B, wait.** Use the slow fake-llm line (`slow 3`). say, then bare `listen` waits and returns that answer.
- **cancelled counts as a reply.** Use the failing line (`llmfail`). say and poll until it is stalled. `ctl cancel`, then a bare `listen` exits 1 with "cancelled".
- **Restart.** After stop and start, the heard marks hold and a bare `listen` still exits 2.

Register it in `test/run`. The same edit also registers `('ns-shell', 'ns/shell.sh')`, as alt asked for wca-sandbox.
