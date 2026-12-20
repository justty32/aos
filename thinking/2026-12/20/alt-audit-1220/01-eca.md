This file is the alt-audit-1220 item 1 part A report: the eca code (adapter, screen, guard, ledger, steps, eca-usage, claude extension) checked against the English eca spec, kernel and eca-a2a excluded.

# 01-eca: eca code vs spec (part A)

Scope read end to end: `lib/agent/eca/eca-llm`, `ecallm*.py`, `ecaargv.py`, `ecalib.py`, `ecaopts.py`, `ecascreen.py`, `ecamedia.py`, `ecainterject.py`, `agenteca*.py`, `agentscreen.py`, `agentinterject.py`, `agentclaude.py`, `ecaagy.py`, `eca-attach`, `guard/`, `steps/eca-steps-hook`, `claude/` (ecaclaude*, ecausage, eca-usage), plus the agent-side callers (`agentround.py`, `compact/agentcompact.py`, `agentctl.py`, `agenttimeout.py`, `agenthist.py`). Findings are ranked by severity.

## MED-1: a second model call outside the screen is forgotten, so `eca open` can open while a CLI still runs outside it

- Spec: `proto9/spec/agent/eca/main-screen.md:31` "If the screen is closed and a model call is running outside it, open refuses"; `:34` "Both a round's call and the compact extension's call ... count".
- Code: `proto9/lib/agent/eca/agentecacall.py:27` sets one field, `self.llm_call = {...}`; `:33` `llm_end` sets it to `None`. `screen_claim` (`:43-46`) opens when that field is `None`.
- The two calls can overlap. `proto9/lib/agent/compact/agentcompact.py:54-58` skips the pause when `self.paused` is already true. `proto9/lib/agent/agentctl.py:84-85,134-140`: `ctl pause -t S` sets `paused=True` and returns 3 while the round's model call is still running. `compact1` (`agentcompact.py:116`) also counts `self.round` as running, so it expects to run beside a round (and so does the comment at `agentinterject.py:27`).
- Concrete case: a round's CLI call runs → `X agent ctl pause -t 1` returns 3 → `X agent compact` starts the summary call right away. `llm_call` now points at the compact call. When compact ends, `llm_end` sets `llm_call=None`. `X eca open` now passes `screen_claim` and opens the screen while the round's CLI is still on the same conversation. This is the double work the rule is there to prevent. Along the way, two `claude --resume <same id>` run at once off screen.
- Confidence: verified by reading.

## MED-2: codex calls write no ledger line and return no usage

- Spec: `proto9/spec/agent/eca/ledger.md:11` "Whenever the CLI adapter receives a response containing usage from the CLI, append one JSON line to `X/eca/usage.jsonl`"; `:27` "The CLI adapter's usage returned to the agent includes `cache_read`, ... when known."
- Code: `proto9/lib/agent/eca/ecaargv.py:63` runs `codex exec ... --json`, so codex prints its JSONL events on stdout. `proto9/lib/agent/eca/ecallmturn.py:89-90,102-117` (`codex_reply`) reads only `thread.started` and the `-o` file. It never calls `keep_usage`, and its reply has no `usage`.
- Result: every codex round and every codex compact call leaves nothing in `usage.jsonl`, and the agent gets no token counts. codex's `turn.completed` event carries `usage` with `input_tokens`, `cached_input_tokens` and `output_tokens`.
- Confidence: the code path is verified by reading. The codex event shape comes from codex's documented `--json` output and was not run.

## MED-3: `eca open` takes the eca kernel slot before its guard and hooks.json refusals

- Spec: `proto9/spec/agent/eca/main-screen.md:41` "open takes it after its other refusals and before it opens anything."
- Code: `proto9/lib/agent/eca/agenteca.py:119` `slot_take(...)` runs first. Only then does `screen_make` (`:122`) do the refusals at `proto9/lib/agent/eca/agentecaopen.py:56-61`: the guard can't be attached (mode `block` and the llm line has its own `--settings`), and `S/eca/claude/hooks.json` is unreadable (`C.Blocked`). The header comment at `agentecaslot.py:4` says "after its own refusals", but that is not what the code does.
- What happens:
  - Guard mode `block`, `--settings` in the flags, all eca kernel slots in use, no `--wait`: open answers "no eca slot for the screen (...)". The real reason (the guard blocks) is never shown.
  - Same setup with `--wait 600`: open waits up to 600 s in the kernel's line. Then it takes a slot (another waiter may miss it meanwhile), refuses for the guard, and gives the slot back (`slot_drop`, `agenteca.py:124`).
- Confidence: verified by reading.

## LOW-4: a failed open still replaces a lost conversation and leaves its marks

- Spec: `proto9/spec/agent/eca/claude/session.md:25` "Only an open that goes ahead does this: when open refuses ..., the recorded conversation and its marks stay as they were."
- Code: `proto9/lib/agent/eca/agentecaopen.py:63-65` calls `CL.screen_session`, which writes `session.json` with a new id, plus `lost.json`, `recap.json` and the `X/log` line (`claude/ecaclaudellm.py:152-158`). This happens before `screen_start`. After that, open can still fail: `tmux new-session` fails (`agentecaopen.py:97-100`, exit 1), or the pane's eca-run does not adopt the slot (`agentecaslot.py:121-126`, screen shut, exit 1).
- Result: open reports failure, but the old conversation id is already replaced, a recap is owed, and the log says a new conversation replaced it.
- Confidence: verified by reading.

## LOW-5: the steps hook writes lines without the lock, with `seq: null`

- Spec: `proto9/spec/agent/eca/events.md:19` "Each line has a `seq`, one greater than the last in the file"; `:25` "Check the size, rename, and write only while holding the lock `X/eca/steps/.lock`."
- Code: `proto9/lib/agent/eca/steps/eca-steps-hook:134-155`. If `flock` is not taken within `LOCK_S`=2 s, `locked` is False. `seq` becomes `None`, the size check and rename are skipped, and the line is appended anyway.
- Result: under contention (many parallel tool hooks, or a stuck holder) you get lines with `"seq": null`, written without the lock, and `events.jsonl` can grow past 4 MiB.
- Confidence: verified by reading.

## LOW-6: `aos-eca-usage` usage errors break the stderr contract

- Spec: `proto9/spec/agent/eca/eca-usage.md:64` "On failure, stdout is empty and stderr is one English line starting with `error: `."
- Code: `proto9/lib/agent/eca/claude/eca-usage:105-109` uses `argparse`. With a missing `X`, or with `-t abc`, argparse prints two lines to stderr: `usage: aos-eca-usage [-h] [-t S] X` and then `aos-eca-usage: error: ...`. It exits 2. Only the `-t <= 0` check (`:110-111`) goes through `fail()`.
- Confidence: verified by reading (this is standard argparse behaviour).

## LOW-7: `eca watch` ends, or says no round is running, while a paused round is still unanswered

- Spec: `proto9/spec/agent/eca/main-screen.md:60` "`X eca watch`: follow what it is doing; end when this round is answered."
- Code: `proto9/lib/agent/eca/agentecapeek.py:20-23,31-32` treats "busy" as `state == 'busy'`. `proto9/lib/agent/agent_state.py` (`update_state`) reports `paused` when `self.paused and (self.round is None or self.gate_waiting)`, which includes a round that has stopped between two steps.
- Result:
  - Watch is following a round, and then `ctl pause` takes effect between steps: watch returns 0 although the round is not answered.
  - Watch is started while a round sits paused: it prints `no round running (agent status: paused)`.
- Confidence: verified by reading.

## LOW-8: agy's ledger line is not the CLI response

- Spec: `proto9/spec/agent/eca/ledger.md:17` "`cli` is the CLI response unchanged except for removing the answer text."
- Code: `proto9/lib/agent/eca/ecallmturn.py:33-34` writes `keep_usage(root, {'usage': u}, ...)`. That is a wrapper made up here. The rest of agy's `session/prompt` result (for example `stopReason`) is dropped (`ecaagy.py:158,167-170`).
- Confidence: verified by reading.

## LOW-9: when the llm line has its own `--settings`, Claude Code starts without the source's blocking hooks

- Spec: `proto9/spec/agent/eca/claude/hook.md:22` "If hooks that should block cannot be attached, the CLI must not run." But `proto9/spec/agent/eca/claude/main.md:66` says that with the line's own settings file, features "may then not work, and the agent bears that risk". The two rules pull against each other.
- Code: off screen, `proto9/lib/agent/eca/claude/ecaclaudellm.py:66-68` only warns and does not read `S/eca/claude/hooks.json`. On the screen, `proto9/lib/agent/eca/agentecaopen.py:56-61` uses `elif cl`, so hooks.json is not checked either.
- Result: a valid `hooks.json` with `PreToolUse` deny hooks plus `--settings` in the llm line → the CLI runs with none of those hooks, and only a warning line is written.
- Confidence: the behaviour is verified by reading. Whether it is a bug depends on which spec rule wins.

## Unverified leads

- `proto9/lib/agent/eca/ecascreen.py:51-57`: `screen_open` returns False if `tmux` is not on eca-llm's PATH, or if `has-session` hangs past 20 s. eca-llm would then start a second CLI while the screen is open (main.md:35). Not reproduced.
- `proto9/lib/agent/eca/ecallmusage.py:55`: `at` is taken with `utc_iso()` once per line. The lines of one call (several results) can differ by a second, but ledger.md:18 says `at` is the same for all of them.
- `proto9/lib/agent/eca/ecaagy.py:104-116`: off screen, the adapter approves every agy tool request (`allow_once`). No eca rule covers agy here. It goes further than claude/hook.md:30, which pre-approves only the agent's tools for Claude Code.
- `proto9/lib/agent/eca/claude/eca-usage:59`: it checks `X/eca/busy` only when peek's `a2a:` line starts with `on`. The spec (eca-usage.md:26) says to check whenever X carries eca-a2a, and the two differ with `--no-a2a` or a line that cannot be called now.
