This file is the implementation file of the eca spec, the standard eca's own choices: the screen is a tmux session (its name, keys, and env), closing and noticing it gone, peek's lines, the default time limits, what it reads from Claude Code's replies, the `--fresh` flag, and `eca-usage`; a section that fills in a rule has that rule's heading.

# eca: implementation

← [eca](readme.md)

Nothing in this file is required by the spec: another eca may keep its screen another way and choose other numbers.

## open

- The screen is a tmux session on its own tmux server, named after the screen, not the user's usual server. The standard eca therefore runs only where tmux runs: on unix, and on Windows inside WSL.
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

## The CLI adapter's limit

The default limit of one call to the CLI adapter is 10800 seconds (three hours); agent's own default is 300 seconds (see the `impl.md` of aos-spec/agent).

## usage.jsonl

For Claude Code, the response containing usage is the JSON returned by `claude -p --output-format json`, and its answer text is `"result"`.

## usage returned by the adapter

Claude Code's `usage.iterations` contains only the last trip, so counting its entries does not give the number of round trips.

## A new conversation every round

The standard adapter eca-llm is set to it with its own flag `--fresh`.

## eca-usage

No spec covers this yet. `eca-usage [-t S] X` reads how much of the Claude account's quota is used, from Claude Code's `/usage` panel. It calls no model.

- X is an eca on Claude Code whose screen is open and idle; best a spare eca that does nothing else. It refuses (exit 1, no key typed) unless `X eca peek status` says claude, idle, and screen open; and, with eca-a2a on, no turn is running in the screen; and the screen shows no `esc to interrupt` and an empty input box.
- It types `/usage`, checks that the input box holds just that, then presses Enter; otherwise it erases what it typed and returns 1. It reads the screen every 0.5 seconds until two reads match or `-t` seconds pass (15 by default), then presses Escape.
- stdout is one JSON line, `{"at": <unix seconds>, "windows": [{"title", "used_pct", "resets"}]}`. A window is a line with `N% used`; its title is the nearest non-empty line above; `resets` comes from a `Resets …` line below, or null.
- Exit codes: 0 read; 1 refused; 2 wrong usage; 4 `/usage` was sent but no window could be read. An error is one `error: ` line on stderr.
- The numbers are for the whole account, wherever else it is used. The marks it looks for (the panel's lines, `esc to interrupt`, the input box) are those Claude Code shows now; if they change, eca-usage refuses or returns 4 rather than typing at random.
