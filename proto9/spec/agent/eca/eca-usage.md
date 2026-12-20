This file is the "eca-usage" branch of the eca spec: the command that reads how much of the Claude account's quota is used, from Claude Code's `/usage` panel in an idle eca screen.

# eca: eca-usage

← [eca](readme.md)

`eca-usage` is a command, not a request. It types `/usage` into the screen of an idle eca running Claude Code, reads the panel, closes it, and prints how much of each quota window is used. It calls no model.

The screen, open, and peek: see main-screen. "Which agent is an eca": see the branch [as-eca.md](as-eca.md). `X agent status`: see aos-spec/agent. eca-a2a and `X/eca/busy`: see aos-spec/agent/eca/eca-a2a. Below, X is the endpoint of an eca, and the screen is X's screen.

## Calling eca-usage

`aos-eca-usage [-t S] X`. X is a running eca whose CLI is Claude Code, with its screen open.

- `-t S`: after sending `/usage`, wait at most S seconds for the panel. S is a number greater than 0. Without `-t`, the implementation's default applies.
- The screen must be idle and nobody may type in it while eca-usage runs. Use a spare eca that does nothing else.

## Only on an idle screen

Before typing any key, check all of these. If one fails or cannot be checked, refuse: type nothing and exit 1.

- X is running and is an eca with a screen.
- The screen's CLI is Claude Code (`/usage` is its command).
- The first line of `X agent status` is `idle`.
- The screen is open.
- If X carries eca-a2a, its busy mark `X/eca/busy` is absent (the CLI is not running a turn). Without eca-a2a there is no mark; the next check covers it.
- The screen shows no turn running, and its input box is empty.

How to learn these is up to the implementation.

## Sending /usage

Type `/usage` into the input box. Send it only if the box then holds exactly `/usage`. Otherwise someone typed at the same time: take back only what eca-usage typed, send nothing, and exit 1.

After sending, wait until the panel's windows can be read and stop changing, or until S seconds pass. Then close the panel, whether it was read or not.

## Output of eca-usage

On success, stdout is one JSON line:

```
{"at": 1797000000, "windows": [{"title": "Current week (all models)", "used_pct": 37, "resets": "Dec 20, 9am"}]}
```

- `at`: when it was read, in whole seconds since the Unix epoch.
- `windows`: one entry for each quota window the panel shows, in screen order. Their number and titles are not fixed.
- `title`: the window's title as the panel writes it.
- `used_pct`: the percentage used, a number; an integer when the panel shows no fraction.
- `resets`: when the window resets, as the panel writes it; null if the panel shows none.

## The numbers are for the whole account

The panel shows the Claude account that the screen's Claude Code uses. Use of that account elsewhere (other screens, sessions, machines) is counted in and cannot be told apart.

## Exit codes of eca-usage

| Code | Meaning |
|---|---|
| 0 | Read; stdout as in "Output of eca-usage" |
| 1 | Refused, or `/usage` taken back: nothing was sent |
| 2 | Wrong usage, for example `-t` not greater than 0 |
| 4 | Keys were sent to the screen (or sending them failed), but no window could be read |

On failure, stdout is empty and stderr is one English line starting with `error: `.
