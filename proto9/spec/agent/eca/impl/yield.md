This file is the "giving way to a person" branch of the eca spec's implementation file: the words between the two programs, how the call is stopped, the slot, the quiet time, the reminder, and the lines shown.

# eca: implementation (giving way to a person)

← [implementation](readme.md)

Nothing here is required by the spec. The rules: see "Giving way to a person" in [yield.md](../yield.md).

## Which open gives way

- Claude Code only. With Codex and pi, open refuses as without this.
- The program `X/eca/.exec` sends `eca open --yield` for `open -a` without `--wait`. The word is between these two programs only: it is in no usage text or help. An agent that does not know it answers 2 with its usage, and is then asked `eca open`, once.
- `eca open --yield --wait` is a usage error.

## Stopping the call

- A round's call: SIGTERM to the CLI on record, once. After 3 seconds, or with no CLI on record by then, the model call's whole process tree is killed. A compact's call ends as a cancelled compact's does.
- open waits until the call, the round, and the CLI with all that was below it are gone; what is left after 5 seconds is killed. After 30 seconds in all, open refuses.
- The slot: `take --how screen --nowait`; if none is given, the slot in `X/eca/slot` is passed on with `adopt <number> <key> --how screen` (see "X/eca/slot" in aos-spec/agent/eca/kernel/impl).

## The hold's end

- The quiet time is 600 seconds, unless `X/eca/conf.json` says otherwise: `{"quiet_s": 1800}`, a number over 0, or `null` for never. No file or no key: 600. A file that is not a JSON object, or a `quiet_s` that is something else: 600, and one warning line in X/log for each new wrong content.
- The file is read when a hold starts and at each look, so a change counts within a second.
- The agent looks once a second. Typing is seen by the tmux session's activity time, which attaching and detaching move too and the agent's own keys do not. A running turn counts as activity.
- A screen that is gone ends the hold once the pane's processes are gone too. A tmux that cannot be run is not taken for a gone screen.
- A hold on a round that could not be put into the screen, or whose turn a person stopped, has no quiet release, also after a restart.

- `ctl retry` where X carries no eca-a2a answers 1: `nothing to retry now: a person has the screen; the kept messages run after it is left`.

## The reminder

N is how many seconds the call had run when it was cut:

```
(a person opened your screen N s into this and it was stopped; a tool shown as killed or interrupted may have run; what was asked may have been finished in the screen since: look at the conversation and the files, do not repeat what is done, then answer)
```

## The lines shown

The line of `X agent status`, one of:

```
yielded: <ids> since <UTC> (a person has the screen; cut after 312 s), 7 messages wait; they run after the screen is left or 10 min quiet
yielded: no round since <UTC> (a person has the screen), 1 message waits; it runs after the screen is left or 10 min quiet
```

`10 min quiet` stands for the quiet time: whole minutes as `30 min quiet`, else `90 s quiet`. Without eca-a2a, after a person stopped the yielded round's turn, or with `"quiet_s": null`, the `or … quiet` part is left out everywhere.

open's reply: `gave way: 1 round cut after 312 s, 7 messages wait; they run after /exit or 10 min quiet`. The screen's status line, on its left: ` gave way: 1 cut, 7 wait; run after /exit or 10 min quiet `.

One message is `1 message waits` (on the screen's line `1 waits`); with none waiting that part is left out: `gave way: 1 round cut after 12 s; it runs after /exit or 10 min quiet`. `it runs` when one thing waits, else `they run` (on the screen's line `runs`, `run`).
