This file is the "eca-usage" branch of the eca spec's implementation file: how `eca-usage` is called, how it reads an idle screen, how it sends `/usage`, and what it prints.

# eca: implementation (eca-usage)

← [implementation](readme.md)

Nothing here is required by the spec: another eca may read the account's use another way. The command, the screen, and peek: see the branches eca-usage and main-screen of the spec. Below, X is the endpoint of an eca.

## Calling eca-usage

- The program is `eca-usage` with its module `ecausage.py`, in `proto9/lib/agent/eca/claude`; install puts it in `bin/` as `aos-eca-usage`.
- `-t` defaults to 15 seconds.

## Only on an idle screen

- eca-usage asks `X eca peek status` (20 seconds at most). If that fails, X is not running or not an eca with a screen. Claude Code means the first word of the `cli:` line is `claude`; open means the `screen:` line starts with `open`; eca-a2a is on when the `a2a:` line starts with `on`.
- It reads the screen with tmux on the screen's own server (`capture-pane` with escapes). A turn is running when `esc to interrupt` is on the screen.
- The input box is the lines between the last two full-width `─` rules, the first starting with `❯`, with at most 3 non-empty lines below the lower rule. It is empty when that one line holds nothing after `❯` but the dim placeholder. More than one line counts as typed; anything else is unknown, which refuses.

## Sending /usage

- It types `/usage` with `send-keys -l`, waits 1 second, and sends Enter only if a line reads `❯ /usage` (dim text left out). Otherwise it takes its text back with 6 backspaces.
- After Enter it reads the screen every 0.5 seconds (`capture-pane -J`) until two reads in a row give the same windows. If time runs out, it prints the last windows it read, if any. Then it presses Escape.

## Output of eca-usage

- A window is a line with `N% used`. Its title is the nearest non-empty line above it; when that line also has `N% used`, this line is not a window.
- `resets` is the next non-empty line below when it starts with `Resets`: the text after `Resets`, up to ` · `.
- The marks it reads (the panel's lines, `esc to interrupt`, `❯`, `─`) are those Claude Code shows now. If they change, eca-usage refuses or returns 4 rather than typing at random.
