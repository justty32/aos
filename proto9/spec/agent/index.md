This file lists the contents of the agent spec folder.

# agent: contents

← [agent](readme.md)

| Group | Name | What it is |
|---|---|---|
| Main | [main/main.md](main/main.md) | Conversation (`say`, `ask`, `listen`, `chat`) and success and failure (exit codes, exit code 3) |
| Main | [main/ctl.md](main/ctl.md) | `agent ctl` (pause, resume, cancel, retry), `status`, `history`, `clear`, `system` |
| Main | [main/llm.md](main/llm.md) | `llm` (set, call, failed llm call, no automatic retry), `tools`, cwd and `AOS_AGENT_SELF` |
| Main | [main/restart.md](main/restart.md) | Starting again after a stop (carrying on from the instance, following the source with `src diff` and `src merge`, being cut off, starting other procs), callers still waiting at stop |
| Details | [main/detail.md](main/detail.md) | Edge cases of some rules in main: splitting messages from flags, example explanations in English, cases using exit code 3, `history ls`, ranges |
| Branch | [hook.md](hook.md) | Hooks and events: built-in events, `before_`, blocking, `emit`, `started` |
| Branch | [hook-tool.md](hook-tool.md) | Split from hooks and events: `before_tool` argument changes, command-running tools, `before_tool` and `tool` event JSON; details at the end |
| Branch | [park.md](park.md) | Parking and rerunning: `"round"`, parking when the llm returns 3, parked rounds |
| Branch | [from.md](from.md) | Speaker `--from` |
| Branch | [tokens.md](tokens.md) | Usage: usage, `agent tokens`, the `llm` event; details at the end |
| Branch | [timeout.md](timeout.md) | The llm time limit: maximum model call duration, killing on timeout, reminders when sent again; details at the end |
| Branch | [ext.md](ext.md) | Hooking up ext: two levels of `ext`, which domains can be removed |
| Branch | [source.md](source.md) | Source: starting as an agent, read-only defaults, `S/agent/` layout, one-shot `agent ask`; details at the end |
| Branch | [fork.md](fork.md) | `aos-fork`: preview or copy an agent's saved state to a new proc, also by the agent itself during its round |
| Subdomain | [image/](image/readme.md) | The image extension: take images only when carried; `--image`, `"media"`, storage and deletion, llms that take no images, images returned by the model |
| Subdomain | [goal/](goal/readme.md) | The goal extension: give the agent a goal and remind it when it stops |
| Subdomain | [compact/](compact/readme.md) | The compact extension: replace a large earlier part of a long conversation with one summary |
| Subdomain | [tools-call/](tools-call/readme.md) | The tools-call extension: call a tool from outside through the agent |
| Subdomain | [llm-self/](llm-self/readme.md) | The llm-self extension: include `AOS_AGENT_SELF` and `AOS_KERNEL` in env when calling the llm |
| Subdomain | [aos-mcp/](aos-mcp/readme.md) | The aos-mcp extension: an MCP server for outside CLIs to call the agent's tools |
| Subdomain | [timer/](timer/readme.md) | timer: run a program for the agent when due |
| Subdomain | [mail/](mail/readme.md) | mail: put a letter in another agent's mailbox |
| Subdomain | [eca/](eca/readme.md) | eca: an agent with a screen, using the CLI in that screen as its llm |
| Subdomain | [wca/](wca/readme.md) | wca: an agent whose brain is on a web chat page, using one conversation on a webchat proc as its llm |
| Subdomain | [attention/](attention/readme.md) | attention: one queue in front of the user for what agents want the user to read or answer, carried by the node the user sits behind |
| Declaration | [decl/](decl/main.json) | Read-only requires of a running agent, one file per page (`main`, `ctl`, `llm`, `detail`, `ext`, `hook`, `from`, `timeout`, `tokens`, `source`; none for restart, park, hook-tool): the probe `agent status`, refused calls that change nothing, `history ls`, `tools ls` and `status` forms, no stderr, `X/agent` as a hook endpoint, and the source S read through `src`; each `_note` names the heading of every require |
| Test | [test/](test/main.json) | Fake-only `--test` checks: conversation, ctl, llm, detail, from, tokens, hooks, tool hooks, parked rounds, deadlines, and extensions; each `_note` names its checks |
| Implementation | [impl.md](impl.md) | Not required by the spec: the standard agent's default time limits (one model call, `ask`), the lines after the first in status, calling a tool (its limit, stderr, the schema keywords), saving for being cut off, inherited env dropped |

Runnable files: the scripts of `test/` (run only with `--test`). The implementation is outside this folder: the agent in `proto9/lib/agent`.
