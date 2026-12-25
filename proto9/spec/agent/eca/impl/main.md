This file is the main part of the eca spec's implementation file: `aos-eca-run` in front of each CLI, the screen as a tmux session and its slot, closing it and noticing it gone, peek's lines, how a message joins a running turn, the default time limits, what it reads from Claude Code's replies, and the `--fresh` flag.

# eca: implementation (the CLI and the screen)

← [implementation](readme.md)

Nothing here is required by the spec: another eca may keep its screen another way and choose other numbers. Sections that fill in a rule have its heading. Below, X is the endpoint of an eca.

## CLI adapter

- The standard adapter takes the eca kernel as its own flag `--eca-kernel <K>` (K's root, an absolute path), set in the llm line: `aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel <K> --model sonnet --dangerously-skip-permissions`. The line replaces the whole llm line, so keep the flags the eca had (the shipped one has `--dangerously-skip-permissions`); eca-llm's own flags such as `--eca-kernel` come before the CLI's. With it, eca-llm starts each CLI as `aos-eca-run --eca-kernel <K> <cli> -- <argv>`, agy's `agy acp` too (see "eca-run" in aos-spec/agent/eca/kernel/impl). Without the flag: `aos-eca-run <cli> -- <argv>`, for the memory limit only (branch mem there).
- eca-run refused, and the CLI never started, when it exits 75 or 125 and its stderr is one non-empty line starting `eca-run: `. A CLI that exits 75 or 125 itself is never taken for it. eca-llm then exits 1 with `error: eca-llm: no eca slot: <that line without "eca-run: ">`, and tries nothing again.
- A turn that takes messages in midway, or gives several results, is one process and holds one slot.
- `--env`, `--merge-settings`: [line.md](line.md).

## open

- The screen is a tmux session on its own tmux server, named after the screen, not the user's usual server. The standard eca therefore runs only where tmux runs: on unix, and on Windows inside WSL.
- Of the CLIs the standard eca runs (Claude Code, Codex, pi, and agy, the Antigravity CLI), agy has no screen: its interactive mode cannot take the aos tools, so open refuses it.
- To attach, `open` prints and `peek` shows `aos call X eca open -a` (see [screen-relay.md](screen-relay.md)).
- The name is `aos-eca-` and the first 10 hex digits of the sha1 of X's endpoint.
- On that server the prefix is the leave key (Ctrl-]), not Ctrl-b; the status line says `detach: Ctrl-] d`.
- tmux gives the screen its server's env, not the agent's. So open passes the agent's own `AOS_HOME`, `PATH`, `CLAUDE_CONFIG_DIR`, and `CODEX_HOME` (unsetting those the agent lacks), `AOS_AGENT_SELF`, the `AOS_KERNEL` its tools get, and the line's `--env` ([line.md](line.md)). Screens opened by kernels of two accounts each reach their own account's conversations.
- Every call the standard eca makes on its screen (start it, set its keys, ask whether it is still there, read its text, send keys, close it, attach) is in one module, `lib/agent/eca/ecascreen.py`; nothing else runs tmux. A port to a system without tmux replaces that module alone (see "One module holds what differs" in aos-spec/impl/py/os).

## No open while running outside the screen

`--wait` without seconds waits at most 600 seconds.

## The screen's slot

- open asks the eca kernel `take <cli> --how screen` itself, with `--from X` on the same terms as eca-run, and `--nowait` unless `--wait` is given; an unreachable eca kernel is not tried again. A refusal quotes the eca kernel's own line and names at most three holders, from `eca-kernel queue`.
- The pane's command is then `aos-eca-run --eca-kernel <K> --adopt <number> <key> --how screen <cli> -- <the CLI>`, with K read from X's llm line (nothing is handed in the env). The agent keeps its own `take` open until the eca kernel ends it with 0 (adopted), at most 10 seconds; else it closes it, so the slot comes back, closes the screen, and returns 1.
- A slot taken and not handed over (a refusal after the take, tmux not starting) is returned at once.

## close

close kills the screen's entire tmux server. Stopping does the same (see "When eca is stopped"). close then waits for the CLI to end: 5 seconds, then SIGTERM and 3 seconds, then SIGKILL.

## When eca is stopped

Stopping also kills the server, then waits for the CLI: 1.5 seconds, then SIGTERM and 1.5 seconds, then SIGKILL and 0.5 seconds; all within the kernel's 5 seconds before it kills the agent.

## When the screen is gone

The screen is also gone when something else closed its tmux server. While a round stopped by the screen waits, the agent looks once a second whether the screen is still there; with no such round it does not look.
## peek

`peek status` prints, after the first line, `cli: <the CLI and its flags>`, `session: <the conversation id, or none yet>`, `screen: …`, for Claude Code `a2a: on, wait T s` or `a2a: off (<why>)`, [line.md](line.md)'s lines, and last, with an eca kernel in the llm line, `slot: …`.

The `slot:` line reads `X/eca/slot` (see "X/eca/slot" in aos-spec/agent/eca/kernel/impl); a file whose eca-run is gone counts as `none`. open's own wait for the screen's slot is not in it.

## Blocked while the screen is open

The screen xxx still exists when the tmux server named xxx contains xxx.

## Joining a running turn

- Claude Code: only with `AOS_AGENT_SELF`, only a round whose prompt does not start with `/`:
  `claude -p --input-format stream-json --output-format stream-json --verbose --replay-user-messages`, stdin kept open. Other calls run as before.
- Each message on stdin is a user message with a uuid of its own and no `priority`. Taken in: its replay or its `command_lifecycle` `started`.
  Answered: in a result's `user_message_uuids`, or `command_lifecycle` `completed`. When stdin closes: see [background.md](background.md).
- Several results: the reply's text is theirs in order, joined by a blank line.
- agy (ACP): only with `AOS_AGENT_SELF`, only a round whose prompt does not start with `/`.
  Send each offered sentence as one more `session/prompt` on the same session while the turn runs.
  agy answers the preceding prompt at once (`stopReason` `end_turn`) and goes on answering both in the same run.
- Taken in: when agy answers the preceding prompt, or when the sentence's own answer comes first. Only one sentence may be sent and not yet taken in. Answered: its own prompt's answer.
  Done when every prompt sent is answered; write `closed` and look once more, as for Claude Code.
- The reply is all the agent's text of the run in order. Add up every prompt's usage.
  The call succeeds when the last prompt ends with `end_turn`. An error on any prompt: send `session/cancel` and fail the call.
- Both CLIs use `X/eca/interject/`, made when the CLI starts. The agent offers `<id>.json` (`{"text", "from"}`).
  The adapter sends it to the CLI and writes `<id>.taken` when taken in; the agent then moves it into the round.
  Before closing stdin (Claude Code) or ending the run (agy), the adapter writes `closed` and looks once more.
  Files are renamed into place. The agent looks every 0.2 s and removes its offers and the marks before and after each call.

## The CLI adapter's limit

The default limit of one call to the CLI adapter is 10800 seconds (three hours); agent's own default is 300 seconds (see the `impl.md` of aos-spec/agent).

## usage.jsonl

For Claude Code, the response containing usage is the JSON returned by `claude -p --output-format json`, or each `result` event of a stream-json turn; its answer text is `"result"`. In a turn with several results, `usage` counts since the previous result, `total_cost_usd` and `modelUsage` since the start.

For agy, the response containing usage is each `session/prompt` answer of the call; a joined turn may give several (see ledger.md). The usage returned with the reply is their sum.

## usage returned by the adapter

Claude Code's `usage.iterations` contains only the last trip, so counting its entries does not give the number of round trips.

Over several results, every count is added up and `ctx` is the last result's.

## A new conversation every round

The standard adapter eca-llm is set to it with its own flag `--fresh`.
