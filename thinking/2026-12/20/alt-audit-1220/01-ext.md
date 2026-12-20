Audit item 1 (subtree ext): where the ext code (extdom*, agentext*, plugs, claude level, kernel/proc own lists) breaks the English ext spec.

# 01 — ext: code vs spec

Scope read: `proto9/spec/base/ext/*`, `proto9/spec/agent/ext.md`, as-kernel, as-llm, as-attention, eca/claude main+compact, kernel "Its own list"; code `proto9/lib/base/ext/*.py`, `proto9/lib/agent/agentext*.py`, `agent_plug.py`, `agentcalls.py` (dispatch), `attention/attention_plug.py`, `eca/agentclaude.py`, `eca/claude/ecaclaudelist.py`, `proc/procown.py`, `proc/kernel/kerntop.py`, `base/cmd/aosaspect.py` (+ its callers in `aos`, `aoscall.py`, `aosops.py`).

Checked and found matching (not repeated below): source-folder meta resolution (`.aosm` "meta" table, absent/invalid cases), four-key bookkeeping (`enlist`, hand edits, re-add after rm), `ls` order (base first, then list order, then defaults), add/rm exit codes for known/unknown/already, agent cannot be removed, broken instance meta not overwritten at start, sub-level `meta.json` written only while that domain exists, aspect-folder test and the four hint lines, `X/llm/.sock` and `X/attention/.sock` removed on rm, claude-by-default and compact-by-default exceptions (spec-blessed).

## MED-1 — a failed `X ext add kernel` leaves the kernel part live: `X kernel …` is answered while kernel is not carried, and a later add registers kernel with no socket

- Spec: `proto9/spec/base/ext/main-detail.md:15` "Cannot be added (… adding it failed this time): exit code 1, stdout says why in English, and nothing is recorded." `proto9/spec/agent/ext.md:22` "The declaration decides whether that domain's words (for example `X eca …`) are accepted". `proto9/spec/proc/kernel/as-kernel.md:14` add "adds it immediately".
- Code: `proto9/lib/agent/agentextkern.py:18-28` — `kernel_open()` sets `self.kernel = kernlib.Kernel(...)` (line 72-78), then `kernel_serve()` raises `OSError` (bind of `X/kernel/.sock`, e.g. AF_UNIX path too long, EADDRINUSE); the `except OSError` at :27 returns the reason but never resets `self.kernel` (compare `llm_take_on1`, `agentextllm.py:120-123`, which does roll back).
- What happens: add prints `error: ext add: its kernel part could not be made (...)`, exit 1, kernel not in `X ext ls`. But `agentcalls.py:66-69` only tests `self.kernel is not None`, so `X kernel exec …` over `X/.sock` still starts procs; `kernel_env` (`agentextkern.py:61`) hands tools `AOS_KERNEL=X`; the root lock stays held. A second `X ext add kernel` then calls `kernel_open()` → returns False (already set) → skips `kernel_serve()` and `wake_all()` → returns '' → kernel is registered in `X/meta.json` with no `X/kernel/.sock` until restart.
- Confidence: verified by reading (failure path end to end; not run).

## MED-2 — a failed `X ext add attention` leaves its two notify hooks on the agent, saved into save.json

- Spec: `proto9/spec/agent/attention/as-attention.md:23` "While attention is carried, a notify hook `mail_to_user` is on `new_mail`" (and :39 `talk_to_user` on `parked`); `proto9/spec/base/ext/main-detail.md:15` failed add: "nothing is recorded"; `proto9/spec/base/ext/main.md:94` "add first, record only on success".
- Code: `proto9/lib/agent/attention/attention_plug.py:46-50` — `attention_open(first=True)` installs both hooks in `self.hooks` (:33-34) and marks unread mail `before` in the store; then `attention_serve(force=True)` binds `X/attention/.sock`; on `OSError` it returns the reason with no undo (no hook removal, `self.attn` left open). `ExtList.call`'s `after` (`extdom.py:37`) runs `self.save()`, and `hooks` is in `agentsave.py:16` `SAVED`; nothing at start removes them when attention is not listed (`grep HOOKS` → only plug lines 33, 57).
- What happens: `X ext add attention` with an unbindable socket → exit 1 "attention could not be made", `X ext ls` has no attention, yet every `new_mail`/`parked` fires `mail_to_user`/`talk_to_user`, which call `X attention forward …` → refused (`h_attention`, :22-24, "does not carry attention"): a failing hook on each letter, persisting across restarts.
- Confidence: verified by reading.

## MED-3 — claude level (`X eca claude ext`): with a broken `X/eca/claude/meta.json`, add and rm report success but change nothing, not even for this run

- Spec: `proto9/spec/base/ext/main-detail.md:17` broken instance meta: "it is not overwritten; `add` applies only to this run"; :33 same for `rm`; :67-68 "This run uses that level's list from the source folder … Then `add` and `rm` apply only to this run".
- Code: `proto9/lib/agent/eca/claude/ecaclaudelist.py:77-82` builds a fresh `ExtList` per call over a local `names` from `level()` (:38-55), which re-reads the source every call when the register is broken; with `meta=None` nothing is kept anywhere.
- What happens (run with a temp X whose `eca/claude/meta.json` is `{broken`, source list `[]`): `add memory` → 0 `carries memory now`; `ls` → `compact` only; `rm memory` → 0 `it does not carry memory`. Exit 0 and "carries … now" for an add that has no effect at all. `items()` (:58-63), what the CLI start reads, also never sees it.
- Confidence: verified by running a snippet (`ecaclaudelist.ext_call` against temp dirs).

## LOW-1 — `rm` of a name carried by default is refused when the level's instance meta is broken, instead of applying to this run

- Spec: `proto9/spec/base/ext/main-detail.md:33` "When that level's `meta.json` in the instance is broken …, it is not overwritten; `rm` applies only to this run." `proto9/spec/agent/eca/claude/main.md:27` `X eca ext rm claude` takes it off.
- Code: `proto9/lib/base/ext/extdomlist.py:92-94` returns 1 whenever the name is not in `items()` and `meta[0]` (the path) is None. For the agent's eca level a broken register gives `meta=(None, doc_in_memory, tmp)` (`agentext.py:207, 231`), so an in-memory `"ext-deleted"` that `by_default()` reads (:42-45) is available but not used.
- What happens (run): eca level, `meta=(None, {...})`, defaults `['claude']` → `ext rm claude` → exit 1 `claude is carried by default and taking it off cannot be registered: … (fix it, then call again); nothing changed`. Same for `X eca claude ext rm compact` with a broken claude register.
- Confidence: verified by running a snippet (ExtList with meta path None).

## LOW-2 — kernel (and any `ExtList` with `fixed` names) gives a false reason and a non-zero exit for names it does not carry

- Spec: `proto9/spec/base/ext/main-detail.md:24` "A name this level knows but does not currently carry: also 0"; :25 unknown: non-zero; `proto9/spec/proc/kernel/main.md:26` only says `ext add` of anything else and `ext rm kernel` exit 1. `proto9/spec/base/ext/main.md:43` failure output must "explain in English on stdout why".
- Code: `proto9/lib/proc/kernel/kerntop.py:21` `ExtList('X', (), list, base=['kernel'], fixed=('agent','eca'))`, `why_fixed` only for kernel; `extdomlist.py:83-85` treats every `fixed` name as "there anyway".
- What happens (run): `K ext rm agent` → exit 1 `ext rm: agent cannot be taken off (it is there anyway at this level)` — a kernel does not carry agent; the reason is false, and by the code's own model (agent is "known" via `fixed`) the spec wants exit 0 "does not carry". `K ext add agent` → `cannot be taken on while running (only nothing can)` (broken English; exit 1 is right).
- Confidence: verified by running a snippet.

## LOW-3 — rm refusals do not say what to do

- Spec: `proto9/spec/base/ext/main.md:43` "If it cannot be removed, return a non-zero exit code, explain in English on stdout why and what to do".
- Code: `proto9/lib/base/ext/extdomlist.py:98-99` (`ext rm: the agent is stopping; nothing changed`), :85 (`… cannot be taken off (it is this agent itself); nothing done`), `agentext.py:170`. Only the "not known" (lists known names) and default-carried (`fix it, then call again`) cases give a next step.
- Confidence: verified by reading.

## Unverified leads

- Start: `ext_load` (`agentext.py:214-215`) calls `kernel_open()` and `ext_serve` (:183) calls `kernel_serve()` with no `try`; `kernlib.Kernel` raises `kernold.RootTaken` / `kernreg.Unreadable` / `OSError` (`kernlib.py:62-78`). A listed kernel whose registry is unreadable seems to kill the agent's start rather than run without kernel with a warning (as as-llm.md:34 does for llm). The spec has no explicit rule for kernel at start, so not ranked.
- `ExtBase.add`/`rm` (`extdomlist.py:67-74`, :105-113): if `write_meta` raises `OSError` after `on_add` succeeded, the name is already in `items()` (carried, listed by `ls`) but the call ends in an exception (non-zero) — conflicts with main-detail.md:13/15. Did not trace how `L.serve` reports the exception.
- A failed llm take-on at start (`agentext.py:216-228`) moves `llm` into `"ext-deleted"` though no `rm` happened (main.md:73 "What `rm` removed"); as-llm.md:34 only says "not registered", so possibly intended.
