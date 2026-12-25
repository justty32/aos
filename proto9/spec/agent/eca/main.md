This file is the main block of the eca spec: eca's llm is a CLI adapter, and the screen runs the same CLI in the same conversation.

# eca: main

← [eca](readme.md)

"stdin", "stdout", and "Exit code" of an llm: see aos-spec/llm. `"media"` and "Do not drop images silently": see the branch media of aos-spec/llm. say, ask, history, status, `ctl cancel`, a failed llm call, `AOS_AGENT_SELF`, `X agent tools`, `before_tool`, `tool`: see aos-spec/agent. `X agent compact`: see aos-spec/agent/compact. llm-self: see aos-spec/agent/llm-self. `X agent tools call`: see aos-spec/agent/tools-call. aos-mcp: see aos-spec/agent/aos-mcp. The mailbox: see aos-spec/agent/mail. The screen, open, close, and "When the screen is gone": see [main-screen.md](main-screen.md). Which agent is an eca: see the branch [as-eca.md](as-eca.md). Below, X is the endpoint of an eca.

## CLI adapter

eca's llm (the one `X agent llm` prints) is a CLI adapter: called as aos-spec/llm says, it passes the call to the CLI (for example Claude Code) and replies when the CLI has answered every message of the call and runs no turn; the CLI may stay after that (see the branch [background.md](background.md)).

- The CLI calls tools itself, so the reply carries no calls; text is the CLI's final answer for this call.
- To use a tool from stdin's tools, the CLI calls it through aos-mcp, which calls it through `X agent tools call`.
- When the eca's llm line names an eca kernel, the adapter takes a slot of the eca kernel before each CLI it starts and holds it until that CLI ends: a round's turn, the compact call, a CLI started again within one call (see aos-spec/agent/eca/kernel). When no slot is given (refused, dropped, the eca kernel stopping or unreachable), no CLI starts: a failed llm call, with a non-zero exit code (not 3) and stdout saying `no eca slot:` and why. A line that names none asks nothing.
- An llm line may give the CLI env of its own, for each start of it; not for secrets.
- The CLI's `TMPDIR` is a folder of this eca alone, unless a person set one.

### Images to the CLI adapter

An eca agent gets images only if it carries the image extension (see aos-spec/agent/image). When this round's messages carry `"media"`, write each image's path after its message, one image per line (with its mime and original file name). The CLI reads the images with its own file-reading tool. A message with images but no text is still passed to the CLI. The line format and which CLIs accept images are up to the implementation.

- Before passing the messages to the CLI, check every image as media.md of aos-spec/llm says. If any cannot go, or this kind of CLI does not accept images, pass nothing per "Do not drop images silently" in aos-spec/llm: exit code 2, with stdout explaining in English which message, which image, and why.
- This check comes before checking whether the screen is open: it does not count as "Blocked while the screen is open", and "When the screen is gone" does not automatically rerun it. If the check passes, pass the messages as above when the screen is closed; when it is open, follow "Blocked while the screen is open".
- Pass only images carried by this round's messages, not earlier images in history (the CLI is in the same conversation). A rerun of the same round writes them again, so the CLI may read them twice.
- The adapter arranges permission for the CLI to read the image folder when it starts the CLI or opens the screen; how is up to the implementation. If the CLI gets the path but does not read the image, return a non-zero exit code (not 3) if the adapter can detect this; otherwise, leave it alone.

## Same conversation

The screen runs the same CLI, in the same conversation as calls through the llm. While the screen is closed, messages must still be answered (say and ask follow agent).

- How the conversation is shared and how the adapter matches history are up to the implementation.
- If open runs before there is a conversation, whether the screen's conversation counts as the same one is up to the implementation. The guarantee starts with the first round through the llm.

### Blocked while the screen is open

While the screen is open, calls through the llm are blocked immediately without starting another CLI: return a non-zero exit code (not 3; see "Exit code" in aos-spec/llm), with one English sentence on stdout saying the screen is open. To the agent, this is a failed llm call: the round stops and the messages stay. Letters still go into the mailbox.

- The screen is open if the screen xxx printed by open still exists. Whether anyone is attached does not matter.
- An eca extension may first put the messages into the open screen, per that extension's spec. Only if that fails does this rule block the call.

## Joining a running turn

While a round's call runs without the screen, a message said meanwhile may join that call: the adapter passes it to the CLI, which takes it into the same turn before its next model request. For "How many messages a round takes" in aos-spec/agent, the CLI's next model request is the next model call.

- Only a message said without `--queue`, without images, and not starting with `/` may join. In a round put back by `ctl retry`, none joins; nor does one said while a `ctl pause` is pending (one passed before it is still taken in as below).
- It counts as taken in when the CLI has taken it in, not when it was passed. From then on it belongs to the round as a message taken in between two model calls does: it shares the round's one answer, a cancel drops it with the round, and a failed llm call keeps it with the round.
- A message the CLI did not take in waits and goes with the next round. No message is answered twice.
- A message already passed to the CLI cannot be taken back, even before the CLI has taken it in. When the `-t` of `ask` runs out on it, it is not withdrawn: `ask` returns exit code 3, as for a message already taken in. `ctl cancel <id>` on it is refused too (a non-zero exit code, nothing changes) while that call runs.
- When the CLI answers a message in a turn of its own within the same call, the adapter still replies once: the answers in order, with their usage added up.
- `before_received` runs for it as always. `before_llm` is not asked again: no new model call is made.
- Which CLIs can do this, and how, is up to the implementation. With any other CLI, messages wait for the next round.

## Three things left alone

These three are left alone:

- What a person types on the screen: it is not a round, and status, history, and events do not reflect it. Except: when an extension has put a round's messages into the screen (see "Blocked while the screen is open"), a person stopping, in the screen, the CLI's turn that is answering that round ends the round, dropped as `ctl cancel` drops it.
- The CLI's own tools (for example Bash, Write): they do not go through the agent, arguments are not checked, and `before_tool` and `tool` do not fire. To block them, use the CLI's own hooks; eca's own guard stops three slips of Bash (guard).
- The CLI changing its own conversation (for example compacting itself, or a person typing `/clear` or `/compact`): history does not change with it.

## history rm, set and summarize are refused

The CLI keeps the eca's conversation, and aos does not change it. On an eca, `X agent history rm` (also `rm --all`), `set`, and `summarize` change nothing, whatever their arguments and stdin: return exit code 2, with one English line on stdout saying why, that nothing changed, and what to use instead (for emptying, `agent clear`). `ls` and `append` work as on any agent.

- This holds for every agent declared eca, whichever CLI its llm runs, also while its llm is not a CLI adapter. An agent that runs a CLI adapter without declaring eca is not an eca and is not refused.
- `X agent compact` and `ctl cancel` still change history as on any agent: compact replaces earlier entries with a summary, and `ctl cancel` drops a round not wanted.

## The adapter uses AOS_AGENT_SELF

The CLI adapter learns which agent it works for from `AOS_AGENT_SELF` in env (provided by the llm-self extension).
