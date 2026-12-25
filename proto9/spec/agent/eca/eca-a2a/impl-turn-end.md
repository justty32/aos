This file is the "end of a turn" branch of the eca-a2a extension's implementation file: how the hook of an eca screen tells a turn that ended at the CLI's Stop from one that goes on.

# eca-a2a: implementation (the end of a turn)

← [eca-a2a](readme.md)

Nothing here is required by the spec. The rules: see "The turn goes on after a Stop" in [events.md](events.md). The busy mark: see "Delivered" in [impl.md](impl.md).

## The end of a turn

Claude Code runs all `Stop` hooks at once, and none sees what the others answer. At `Stop` the hook writes `X/eca/a2a/stopping` (the turn's `prompt_id`, its text) and leaves a process behind, which reads:

- `sessions/<pid>.json` under Claude Code's config folder: `status` is `busy` or `waiting` while the turn goes on, another word some 10 ms after its end. Idle later than 0.5 s after the `Stop` counts after 1 s more: an `Interrupt` or `StopFailure` may be coming.
- The conversation file: a `turn_duration` line at each true end. It decides when the status stays `busy`: a background subagent runs, or a waiting message starts the next turn at once; the mark `busy` then gets that turn's `prompt_id`.

The CLI's next hook may come first. `Stop` with `stop_hook_active`, `StopFailure`, or `Interrupt` of the same `prompt_id` drops the kept `Stop`; a hook of another turn ends it. No `status` in that file, or no file: the turn ends at its `Stop`. Seen with Claude Code 2.1.358; neither file is a documented interface (`claude agents --json` is, but it says `busy` for background work too).
