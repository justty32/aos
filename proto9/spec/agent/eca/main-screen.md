This file is the main block of the eca spec for the screen: opening, closing, watching, and getting a command's result immediately.

# eca: main (the screen)

← [eca](readme.md)

Requests and "The bundled program is a wrapper": see aos-spec/base/req. exec and metatable: see aos-spec/base. `X agent status`, `X agent tokens`, `X agent say`, `ctl retry`, parking, paused, `before_llm`, calls: see aos-spec/agent. The compact extension: see "Writing the summary" in aos-spec/agent/compact. The CLI adapter, "Same conversation", and "Blocked while the screen is open": see [main.md](main.md). Below, X is the endpoint of an eca.

## open

`X eca open`: open the screen; if it is already open, do not reopen it.

The last line of stdout is the screen's name xxx; to attach, use `open -a`. Without `-a`, open is a request to X.

If X's CLI has no screen (which CLIs have one is up to the implementation), open refuses: return a non-zero exit code, with one English sentence on stdout saying this agent's llm has no screen and to talk to it by mail. Do not open anything.

If the temp folder the screen needs cannot be written (X may be shut in with it read-only), open refuses with one sentence naming the folder.

### open -a

`-a` (`--attach`): after opening, attach the caller's terminal to the screen. The agent has no terminal, so `open -a` is run, not requested: `aos call X eca open -a` (`aos exec` does the same; see "Words that need the caller's side" in aos-spec/base).

- eca attaches the program `X/eca/.exec` (the exec metatable of `X/eca`). Running X with the words `eca open -a` routes to it on the caller's side, with argv `open -a`.
- If the caller's stdin and stdout are both terminals, the program sends X the request to open (a person's `open -a` without `--wait` may make what is running give way: see [yield.md](yield.md), and [impl/yield.md](impl/yield.md) for the word sent), and attaches the caller's terminal to the screen, through the relay of [screen-relay.md](screen-relay.md). If open fails, return open's exit code without attaching; after attaching, return the attach's exit code.
- If they are not both terminals, return a non-zero exit code, with one English sentence on stdout saying that attaching requires running on a terminal. Do not open the screen.
- Any other words (not `open` with `-a` or `--attach`) need nothing on the caller's side: the program puts `eca` in front, passes them on unchanged as a request to X ("The bundled program is a wrapper" in aos-spec/base/req), and gives back that reply's stdout and exit code.
- `help` is the exception: the program answers it itself and prints the one line for `open -a` (see "help of an attached program" in aos-spec/base). eca's other words are in the answer to the request `X eca help`.
- X shut in (see aos-spec/proc/ns) attaches like any other. If its agent does not relay yet (started by an older version), attach nothing, say in one line that it must be started again once, and return 1.
- A request with `-a` (`aos req X eca open -a`) returns exit code 2, with one English sentence on stdout saying to run `aos call X eca open -a` on a terminal. Do not open the screen.

### No open while running outside the screen

If the screen is closed and a model call is running outside it, open refuses: return a non-zero exit code, with one English sentence on stdout saying that a round is running outside the screen, when it started, and what to do (wait for its answer, then open, or use `--wait`). Do not open the screen or change anything (a person's `open -a` gives way instead: see [yield.md](yield.md)). The CLI in the screen and the outside call share a conversation; if both worked on it at once, they would do the same work twice.

- `--wait [seconds]`: wait for that model call to end, then open. Wait at most the given time, or a default time if omitted. If the call ends in time, open as usual, by X's llm as it is then (it may have changed while open waited); otherwise, return a non-zero exit code, with stdout saying it is still running, and do not open the screen. This can be combined with `-a`: `aos call X eca open -a --wait [seconds]`; the bundled program forwards it as `eca open --wait`.
- "Running outside the screen" means the agent has a model call that has not returned. Both a round's call and the compact extension's call to write a summary count (the CLI adapter starts a CLI for that too). The CLI calling its own tools within that call also counts.
- These do not count: queued messages with no round running yet; a round between model calls (a `before_llm` hook, paused, or the agent running calls returned by the llm). The next model call first checks the screen per "Blocked while the screen is open" and starts no CLI if the screen is open.
- A CLI that stays for its background work counts too (see [background.md](background.md)): open refuses and names `X eca close`; `--wait` waits for it within the same limit.
- A call that started while the screen was open and has not returned after the screen is gone also counts (rare; open is still blocked).
- While the screen is opening, new model calls wait until it is open. No call can start outside the screen between open's check and the screen opening.

### The screen's slot

When X's llm line names an eca kernel, the screen's CLI holds a slot of the eca kernel (see aos-spec/agent/eca/kernel). open takes it after its other refusals and before it opens anything. `open` reads it from that line. A line that names none asks nothing.

- No slot given (none free, or the eca kernel refuses or is stopping): open refuses with a non-zero exit code and one English sentence on stdout with the eca kernel's reason (which limit) and who holds the slots. Do not open anything.
- With `--wait [seconds]`, open waits in the eca kernel's line instead. One deadline covers this wait and the wait for a model call outside the screen; no slot by then, open refuses as above.
- The eca kernel cannot be reached: open refuses at once, also with `--wait`.
- Once the screen is open, the slot follows its CLI until that CLI ends: the screen is closed, the agent stops, or a person quits the CLI.

## close

`X eca close`: close the screen, with everything running in it; keep the conversation. With no screen, end a CLI that stays (see [background.md](background.md)) the same way. While it is answering, refuse to close and return a non-zero exit code.

### When the screen is gone

Once the screen is gone, automatically rerun rounds stopped by "Blocked while the screen is open", as with `X agent ctl retry`. Rounds that gave way run too ([yield.md](yield.md)). What the screen's CLI already answered is not asked again (see aos-spec/agent/eca/eca-a2a/interrupt). Leave other stopped and parked rounds alone. close does not wait for the rerun to finish; its exit code says only whether the screen closed.

The screen is gone when "the screen is open" no longer holds, whether close closed it or something else did (the terminal was closed or the CLI ended itself); how and how soon the latter is seen is up to the implementation.

## watch

`X eca watch`: follow what it is doing; end when this round is answered. You can leave at any time without affecting it.

## peek

`X eca peek <command>`: return that command's result immediately, without queueing or adding it to the conversation. A missing leading `/` is added: `peek status` is `peek /status`.

- Available commands: status and usage. The first line of status matches the first line of `X agent status`; the rest is up to the implementation. usage matches `X agent tokens`.
- When X's llm line names an eca kernel, status has one more line, `slot: none`, `slot: waiting <seconds> s (<cli>, <how>)`, or `slot: held <number> <seconds> s (<cli>, <how>)`: whether a CLI of X waits for a slot of the eca kernel or holds one, for how long, its kind, and `turn` or `screen`.
- Other commands cannot be peeked (context needs the live screen; compact and clear change the conversation). Return a non-zero exit code, with stdout asking the caller to use `X agent say /xxx` instead and listing the commands available through peek. Do not turn the command into a queued message.
