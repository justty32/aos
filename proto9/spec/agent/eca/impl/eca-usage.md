This file is the "eca-usage" branch of the eca spec's implementation file: how `eca-usage` asks `eca quota`, how the agent reads an idle screen and sends `/usage`, and what is printed.

# eca: implementation (eca-usage)

← [implementation](readme.md)

Nothing here is required by the spec: another eca may read the account's use another way. The command, the screen, and peek: see the branches eca-usage and main-screen of the spec. Below, X is the endpoint of an eca.

## Calling eca-usage

- The program is `eca-usage`, in `proto9/lib/agent/eca/claude`; install puts it in `bin/` as `aos-eca-usage`. It runs no tmux: it sends `eca quota -t S` and waits S + 60 seconds.
- The agent's side is `ecaquota.py`, with `ecausage.py`, in the same folder.
- `-t` defaults to 15 seconds.

## Only on an idle screen

- The agent goes by what `peek status` prints. Claude Code means the first word of the `cli:` line is `claude`; open means the `screen:` line starts with `open`; eca-a2a is on when the `a2a:` line starts with `on`.
- It reads the screen with tmux on the screen's own server (`capture-pane` with escapes). A turn is running when `esc to interrupt` is on the screen.
- The input box is the lines between the last two full-width `─` rules, the first starting with `❯`, with at most 3 non-empty lines below the lower rule. It is empty when that one line holds nothing after `❯` but the dim placeholder. More than one line counts as typed; anything else is unknown, which refuses.
- When it is unknown, the screen is searched for Claude Code's questions (lower case, whitespace joined) to name one in the error. The trust question comes first: `trust this folder`, `trust this repository`, `trust the files in this folder`. Then:

| On the screen | Called |
|---|---|
| `Select login method` | login question |
| `Choose the text style that looks best` | first-run theme question |
| `running in Bypass Permissions mode` and `Yes, I accept` (both) | Bypass Permissions warning |
| `New MCP server found in this project`, `new MCP servers found in this project` | question about this project's MCP servers |
| `Allow external CLAUDE.md file imports?` | question about external CLAUDE.md imports |
| `Do you want to use this API key?` | question about an API key in the environment |

  These dialog phrases are taken from the text of Claude Code 2.1.358; not seen on a real screen.

## Sending /usage

- It types `/usage` with `send-keys -l`, waits 1 second, and sends Enter only if a line reads `❯ /usage` (dim text left out). Otherwise it takes its text back with 6 backspaces.
- After Enter it reads the screen every 0.5 seconds (`capture-pane -J`) until the windows have been the same, and not empty, on every read for 1.5 seconds with no mark of loading; a changed read or a mark starts the count again. Claude Code first draws the windows it already has with such a mark and redraws when the server answers. Then it presses Escape.
- The marks of loading are `Loading usage data…` and `Refreshing usage…`.
- The result is complete when it settled and the panel shows none of `Couldn't refresh usage data`, `Couldn't load usage data`, `Partial usage data`, `Showing last-known usage`, `Per-model breakdown unavailable`. If time runs out first, it prints the last non-empty windows it read, if any, as not complete.
- All these marks are taken from the text of Claude Code 2.1.358; not seen on a real screen.

## Output of eca-usage

- A window is a line with `N% used`. Its title is the nearest non-empty line above it; when that line also has `N% used`, this line is not a window.
- `resets` is the next non-empty line below when it starts with `Resets`: the text after `Resets`, up to ` · `.
- The marks it reads (the panel's lines, `esc to interrupt`, `❯`, `─`) are those Claude Code shows now. If they change, `eca quota` refuses or returns 4 rather than typing at random.
