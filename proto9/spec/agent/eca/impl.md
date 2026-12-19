This file is the implementation file of the eca spec, the standard eca's own choices: the screen is a tmux session (its name, keys, and env), closing and noticing it gone, peek's lines, how a message joins a running turn, the default time limits, what it reads from Claude Code's replies, the `--fresh` flag, how `eca-usage` reads the screen, and how the guard is attached; a section that fills in a rule has that rule's heading.

# eca: implementation

← [eca](readme.md)

Nothing in this file is required by the spec: another eca may keep its screen another way and choose other numbers.

## open

- The screen is a tmux session on its own tmux server, named after the screen, not the user's usual server. The standard eca therefore runs only where tmux runs: on unix, and on Windows inside WSL.
- Of the CLIs the standard eca runs (Claude Code, Codex, pi, and agy, the Antigravity CLI), agy has no screen: its interactive mode cannot take the aos tools, so open refuses it.
- To attach by hand: `tmux -L xxx attach -t xxx`, where xxx is the name open prints. `open -a` attaches even if the person is already in tmux.
- The name is `aos-eca-` and the first 10 hex digits of the sha1 of X's endpoint.
- On that server the prefix key is Ctrl-] instead of Ctrl-b, and the status line says `detach: Ctrl-] d`.
- tmux gives the screen its server's env, not the agent's. So open passes the agent's own `AOS_HOME`, `PATH`, `CLAUDE_CONFIG_DIR`, and `CODEX_HOME` (unsetting those the agent lacks), `AOS_AGENT_SELF`, and the `AOS_KERNEL` its tools get. Screens opened by kernels of two accounts each reach their own account's conversations.

## No open while running outside the screen

`--wait` without seconds waits at most 600 seconds.

## close

close kills the screen's entire tmux server. Stopping does the same (see "When eca is stopped"). close then waits for the CLI to end: 5 seconds, then SIGTERM and 3 seconds, then SIGKILL.

## When eca is stopped

Stopping also kills the server, then waits for the CLI: 1.5 seconds, then SIGTERM and 1.5 seconds, then SIGKILL and 0.5 seconds; all within the kernel's 5 seconds before it kills the agent.

## When the screen is gone

The screen is also gone when something else closed its tmux server. While a round stopped by the screen waits, the agent looks once a second whether the screen is still there; with no such round it does not look.

## peek

`peek status` prints, after the first line, `cli: <the CLI and its flags>`, `session: <the conversation id, or none yet>`, `screen: …`, and, for Claude Code, `a2a: on, wait T s` or `a2a: off (<why>)`.

## Blocked while the screen is open

The screen xxx still exists when the tmux server named xxx contains xxx.

## Joining a running turn

- Only Claude Code with `AOS_AGENT_SELF`, only a round whose prompt does not start with `/`: `claude -p --input-format stream-json --output-format stream-json --verbose --replay-user-messages`, stdin kept open. Other calls run as before.
- Each message on stdin is a user message with a uuid of its own and no `priority`. Taken in: its replay or its `command_lifecycle` `started`. Answered: in a result's `user_message_uuids`, or `command_lifecycle` `completed`. stdin closes once every message written is answered.
- They meet in `X/eca/interject/`, made by the adapter when the turn starts. The agent offers `<id>.json` (`{"text", "from"}`); the adapter writes it to the CLI and writes `<id>.taken` when taken in; the agent then moves it into the round. Before closing stdin the adapter writes `closed` and looks once more. Files are renamed into place. The agent looks every 0.2 s and empties the folder before and after each call.
- Several results: the reply's text is theirs in order, joined by a blank line.

## The CLI adapter's limit

The default limit of one call to the CLI adapter is 10800 seconds (three hours); agent's own default is 300 seconds (see the `impl.md` of aos-spec/agent).

## usage.jsonl

For Claude Code, the response containing usage is the JSON returned by `claude -p --output-format json`, or each `result` event of a stream-json turn; its answer text is `"result"`. In a turn with several results, `usage` counts since the previous result, `total_cost_usd` and `modelUsage` since the start.

## usage returned by the adapter

Claude Code's `usage.iterations` contains only the last trip, so counting its entries does not give the number of round trips.

Over several results, every count is added up and `ctx` is the last result's.

## A new conversation every round

The standard adapter eca-llm is set to it with its own flag `--fresh`.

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

## Every start of the CLI

The guard (guard) on Claude Code: `eca-guard-hook X`, a `PreToolUse` hook with matcher `Bash`, its command `test -e X/eca/guard/mode && exec eca-guard-hook X || :` (no mode file: no program started).

- The screen: always in its settings file, after the steps' hook.
- A round off screen: only when the mode at that start says `log` or `block`. Carrying claude: in claude's settings file of that start, before claude's hooks. Not carrying claude: a settings file with the guard's hook alone, made for that start and removed after it. Mode `off` or no mode file, and not carrying claude: no `--settings` at all.
- Who is guarded: any agent running the CLI adapter on Claude Code with `AOS_AGENT_SELF`; the mode file is the switch, nothing else is asked.

## Each judged step is one line

- The files: `X/eca/guard/mode`, `X/eca/guard/conf.json` (`{"scratch": [...], "repos": [...]}`; unreadable: the defaults, with `conf_error` in the line), `X/eca/guard/log.jsonl` (past 8 MiB it becomes `log.1.jsonl`; the command kept to 512 characters, keys masked).
- The default scratch folders: `~/aos/scratch/`, `/tmp/`, `$TMPDIR/`; the default repos: under `~/repo/`. `~` is `$HOME`, else the home in the hook's `transcript_path`.
- The hook's own cap is 1.8 s; stdin over 8 MiB passes. A broken guard's line has verdict `error`.
- A deny is printed as Claude Code's JSON (`permissionDecision: deny` with the sentence for the model), exit 0.
