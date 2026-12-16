This file is the implementation file of the eca spec, the standard eca's own choices: the screen is a tmux session, the default time limits, what it reads from Claude Code's replies, and the `--fresh` flag; a section that fills in a rule has that rule's heading.

# eca: implementation

← [eca](readme.md)

Nothing in this file is required by the spec: another eca may keep its screen another way and choose other numbers.

## open

- The screen is a tmux session on its own tmux server, named after the screen, not the user's usual server. The standard eca therefore runs only where tmux runs: on unix, and on Windows inside WSL.
- To attach by hand: `tmux -L xxx attach -t xxx`, where xxx is the name open prints. `open -a` attaches even if the person is already in tmux.

## No open while running outside the screen

`--wait` without seconds waits at most 600 seconds.

## close

close kills the screen's entire tmux server. Stopping does the same (see "When eca is stopped").

## When the screen is gone

The screen is also gone when something else closed its tmux server.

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
