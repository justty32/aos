This file holds the alt-audit-1220 item 1 part B findings: the eca kernel and eca-a2a code (proto9/lib/agent/eca/kernel, eca-a2a, the kernel-line handling in lib/agent/eca) checked against the English spec, after today's redesign 85de59327.

# 01 eca kernel + eca-a2a: code vs spec

Scope read end to end: spec `proto9/spec/agent/eca/kernel/**`, `eca-a2a/**`, the slot parts of `eca/main.md`, `main-screen.md`, `impl/main.md`. Code: every file in `lib/agent/eca/kernel/` and `lib/agent/eca/eca-a2a/`, `eca-llm`, `ecaopts.py`, `ecallmslot.py`, `ecallmrun.py`, `ecallmturn.py`, `ecallmclaude.py`, `ecallmstream.py`, `ecaagy.py`, `ecallmscreen.py`, `agenteca.py`, `agentecaopen.py`, `agentecaslot.py`, `agentecapeek.py`, `agentscreen.py` (rerun part). Test `test/eca/kernel-line.sh`.

After 85de59327 the code and the spec agree: K comes only from `--eca-kernel` in the llm line (eca-llm via `ecaopts.own_opts` → `ecallmslot.kernel`; eca open and peek via `agenteca.eca_a2a(llm_seen())`). No `AOS_ECA_KERNEL`, no env read, no walk up the tree is left in code. Every CLI start of the adapter goes through `ecallmslot.wrap` (turn json, stream-json, the "No conversation found" second run, compact, codex, pi, `agy acp`). The leftovers are in docs and one spec example (finding 8).

Counts: HIGH 0, MED 1, LOW 8 (findings 6 to 9 and the leads are in 01-eca-kernel-2.md).

## 1. MED — while K stops, a waiting caller can still be given a slot

- Spec: `proto9/spec/agent/eca/kernel/main.md:105` "On `ctl stop`, waiting callers and new `take` and `adopt` calls get `stopping` with exit code 1."
- Code: `proto9/lib/agent/eca/kernel/ecakturn.py:37-66` `dispatch()` has no `self.stopping` check and calls `give(e)`. During stop it is still reached from `ecaktake.py:146` `release → finish → leave → dispatch` (every held connection is closed at stop, `ecaktake.py:104-108`), from `ecakmeasure.py:102,113` (the tick keeps running during stop, `ecakpart.py:47-51`), and from an orphan ending. `ecaktake.py:62` `wait_given` loops only `while e['state'] == 'waiting'`, so once given it returns None and `take` writes `slot <n> <key>` (`ecaktake.py:55`) before `hold` sees `stopping` and answers 1.
- What happens: limit `running max 1 wait`; slot 1 held, take 2 waiting; `ctl stop`. `stop()` sets `stopping` and wakes everyone. If slot 1's handler releases before take 2's thread re-checks, `dispatch` gives slot 2. Take 2's caller then gets `slot 2 <key>`, then `stopping` and 1, and the ledger books slot 2 as a given slot (`sec` not null). If eca-run reads the slot line before the closing frame (`ecakconn.py:39-42`), it starts the CLI (`eca-run:112-114`) and then loops on `take --again`. So a new CLI starts while K is stopping.
- Snippet (no sockets, the real `EcaPart`): entries 1 held and 2 waiting, `p.stop()`, `p.finish(a,'stopping')` → `after stop + holder released: held None`. Take 2 went from `waiting` to `held` after stop.
- Confidence: verified by running a snippet for K's side. eca-run starting the CLI depends on how the two frames arrive (suspected).

## 2. LOW — eca open takes the slot before its guard and hooks refusals

- Spec: `proto9/spec/agent/eca/main-screen.md:41` "open takes it after its other refusals and before it opens anything."
- Code: `proto9/lib/agent/eca/agenteca.py:119` calls `slot_take` before `screen_make`. `screen_make` has more refusals: `agentecaopen.py:56-59` (the guard cannot be attached with the CLI's own `--settings`) and `agentecaopen.py:60-61,66-67` (`C.Blocked`, hooks.json unreadable).
- What happens: with no slot free, `eca open` reports "no eca slot …" even though it would be refused for the guard anyway. With a slot free, it takes a slot, then refuses, and `slot_drop` returns the slot. K writes a ledger line, and a waiting caller may have been held up meanwhile. `lib/agent/eca/docs/02-choices.md:22` describes this order as intended, which contradicts the spec line.
- Confidence: verified by reading.

## 3. LOW — eca open deletes events.jsonl and waiting only when it opens with eca-a2a on

- Spec: `proto9/spec/agent/eca/eca-a2a/events.md:29` "eca open deletes `events.jsonl` and `waiting`." (no condition)
- Code: `proto9/lib/agent/eca/agentecaopen.py:70-75` calls `A2A.reset` (which also removes `stopped` and `X/eca/busy`, `eca-a2a/ecaa2a.py:27-34`) only when `a2a.get('a2a') and kind in A2A.HAS_INBOX`.
- What happens: an a2a screen is killed mid-turn, then `X eca ext rm eca-a2a` (or the line gets `--no-a2a` or its own `--settings`, or changes to codex/pi), then `eca open`. The old `events.jsonl` (with the dead CLI's `start` and socket), `waiting`, `stopped` and `busy` stay. The claude session-only hook clears `busy` at SessionStart (`eca-a2a-hook:81`). The CLI's own `--settings`, codex and pi do not, so `X/eca/busy` stays and mail_gate (`lib/agent/mail/mailgatefree.py:11`) treats the agent as busy for up to 3 h.
- Confidence: verified by reading.

## 4. LOW — the event-file writer goes ahead without the lock after 2 s

- Spec: `proto9/spec/agent/eca/eca-a2a/events.md:27` "The writing hook does this only while holding the lock `X/eca/a2a/.lock`."
- Code: `proto9/lib/agent/eca/eca-a2a/ecaa2aevents.py:93-102`: `locked()` tries `flock` for `LOCK_S = 2.0` s, then `break` and `yield` without the lock. `put_event` (`:64-83`) then restarts the file (writes `events.jsonl.tmp`, `os.replace`) unlocked.
- What happens: two hooks (for example Stop and a queued UserPromptSubmit) while a third holds the lock past 2 s. Both write the same `.tmp` with `O_TRUNC` and rename it, so a `prompt` receipt or a `stop` line can be lost. The waiting round then times out as "not delivered", or waits for a stop that never comes. The same unlocked fallback hits `mark_busy` (`ecaa2a.py:51-58`), which interrupt.md relies on to compare `busy` with the turn's prompt_id.
- Confidence: verified by reading (the race itself is not run).

## 5. LOW — `drop` and `move_to` presses that fail write no log line; the drop reason is not passed on unchanged

- Spec: `proto9/spec/agent/eca/kernel/queue.md:61` "K writes one log line for each press, saying who pressed." `:62` "A reason reaches the dropped caller unchanged."
- Code: `proto9/lib/agent/eca/kernel/ecakline.py:66-68` and `:91-93` return 1 before `self.log(...)`, so a press on a held slot, an orphan or an unknown number leaves no log line. `ecakline.py:56`: `reason = ' '.join(' '.join(words[1:]).split())` collapses every run of white space, including tabs and newlines inside one argument.
- What happens: `K eca-kernel drop 12 --from window` on a held slot 12 → 1, and the log has no line with `window`. `drop 17 "two  spaces"` → the caller gets `dropped by -: two spaces`.
- Confidence: verified by reading.
