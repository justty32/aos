The second part of the yield build plan: the spec pages that change, the tests, and what to check on a real eca.

← [build-plan](build-plan.md)

## Spec pages (proto9/spec/agent/)

`eca/main-screen.md` ("No open while running outside the screen" gets the exception; new section "Giving way to a person", in a page of its own `eca/yield.md`: main-screen is at 7.9 KB), `eca/impl/main.md` (grace, the notes), `eca/eca-a2a/interrupt.md` (Escape on a yielded round), `eca/background.md` (a staying CLI at a yielding open), `eca/kernel/main.md` (`adopt --how`) and its impl (the key), `main/ctl.md` (cancel drops yielded groups too, retry = `eca go` when a screen is open), `main/restart.md`, the `decl.json` files.

## Tests

- Fake CLI, no model: open during a call: cut, group in save.json with its field, `cancelled` not sent; two queued messages do not enter within the hold; `/exit` → yielded first, then queue; `go`; quiet time 0 and 2 s; Escape → held; the open fails after the cut → runs again; the answer comes during the stop; two opens at once; open while paused, parked, compacting, between two calls; restart in the hold.
- Defaults (bin 2) each with a second value: bare `eca open` refuses, with `--yield` cuts; `-a --wait 1` does not cut; quiet time 0 never releases.
- Kernel with a limit of 1 and another caller in line: yield gets the screen, the other goes on waiting; a limit on `how: screen` that is full: refused, the round untouched.
- On a real eca (haiku): V1, V2, V4, V7term, V8 of [proto](proto.md) again; a CLI subagent running; a background job; `/exit` with "move to background" chosen: does a CLI of that conversation live on? If so, wait for its end before the rerun. Not tried here, nor were: compact, a shut-in eca, a restart in the hold, a model other than haiku.
