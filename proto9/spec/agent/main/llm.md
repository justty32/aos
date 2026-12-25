This file contains main of the agent spec (llm, tools, cwd): how its model is set and called, what happens when an llm call fails, the tools it can use, and the cwd in which it runs programs.

# agent: main (llm, tools, cwd)

← [agent](../readme.md)

llm's "stdin", "stdout", "Exit code", and "The reply may carry other keys": see aos-spec/llm. llm kernel: see aos-spec/llm/kernel. exec and "File names and lookup": see aos-spec/base. "Programs to run later", "Words with $", and "A registered program is always run": see aos-spec/base/req. cwd and "How absolute paths are recognized": see aos-spec/proc. tooldef: see the branch tooldef in aos-spec/llm. Round, exit code 3, ask, chat, listen: see [main.md](main.md). ctl retry, status: see [ctl.md](ctl.md). Below, X is the endpoint of a running agent.

## The model

### llm

`X agent llm`: the model it uses, per aos-spec/llm.

- `X agent llm`: print the current llm (path and arguments). The eca's CLI adapter has the env values among them printed as `***`.
- `X agent llm set <path> [arguments and modifiers...]`: switch to another llm. Record the arguments too and pass them on every call. Changing model or effort means using the same path with different arguments.

`<path> [arguments and modifiers...]` is the program to run and the arguments passed on every call, written per "Programs to run later" in aos-spec/base/req. Each model call runs `<path> [arguments...]` once (exec).

- `set` has no flags of its own: everything after `<path>` is arguments, and no `--` is needed. A `--` written before `<path>` is accepted too.
- To send requests to an llm that accepts them (for example the llm kernel), register a program that sends requests (for an example, see details).
- `<path>` accepts only an absolute path (recognized per "How absolute paths are recognized" in aos-spec/proc), or a replaced word per "Words with $".

### Calling the llm

stdin, stdout, and the exit code of an llm call follow "stdin", "stdout", and "Exit code" in aos-spec/llm.

- stdin also carries `"agent"`: this agent's endpoint, as `"agent"` in the event JSON (see aos-spec/agent/hook). Omit it when the agent has no endpoint. A called llm such as the llm kernel then knows who calls without `--from` in the line (see "llm call --from" in aos-spec/llm/kernel).

### Failed llm call

An llm call fails when it gets no usable reply. For example, the llm returns a non-zero exit code, the reply cannot be read, or the llm cannot be run.

- The round stops, and the agent returns to idle. The messages that triggered the round stay in history and are sent along the next time someone speaks.
- `listen` on those messages keeps waiting until they are answered.

### ask on a failed llm call

ask does not just wait when this round's llm call fails. It ends immediately with exit code 3 (accepted; do not send again). stdout explains the reason in English and says that the message is kept, will be answered with the next round, and can be fetched later with `listen <id>`. The last line is the message's id (see details). `listen` still waits as before.

With `-k` (`--keep-waiting`), ask does not end immediately: it waits until the message is answered or the `-t` timeout expires.

### chat on a failed llm call

chat does not just wait either. When this round's llm call fails, chat prints one line `(llm failed: <reason>)` and reads the next message. When the next message is sent, the stopped message goes along with it, and they share one answer.

With `-k` (`--keep-waiting`), chat keeps waiting, as with ask.

### Extra keys in the llm reply

The llm reply may carry other keys (see "The reply may carry other keys" in aos-spec/llm). The agent ignores any key it does not know; this is not an error.

### No automatic retry

The agent does not retry model calls on its own. A failed call follows "Failed llm call": the round stops and is sent again with the next message or when someone calls `ctl retry`. The one exception is eca's: a round stopped by a used-up usage limit goes on once after the reset (see "Go on by itself once" in aos-spec/agent/eca).

The agent itself does not distinguish between non-zero llm exit codes (for example 1 and 5 from the llm kernel). The round stops per "Failed llm call" and is sent again with the next message as usual.

## Tools

### tools

`X agent tools`: the tools it can use. A tool is a function; registering a tool means registering a function.

- `add [--] <target> [argv...]`: add a tool. Use the name from its tooldef; a name clash causes failure. Use `--name N` for another name. Record the target's path without copying it. `<target> [argv...]` is written per "Programs to run later" in aos-spec/base/req; to pass argv, write `--` before target.
- `rm <name>`: remove it.
- `ls`: one tool per line (name TAB description).
- `get <name>`: print its tooldef, with `"argv"`, the words after target it was added with, when there are any.

For the conditions of `add` and `--desc`, see details.

### Calling a tool

Calling a tool runs `<target> [argv...]` once (exec). For a tool that sends requests, register a program that sends them, for example `aos req` (see "A registered program is always run" in aos-spec/base/req).

- Before the call, check the arguments against inputSchema. If the check fails, return the error to the model as this call's result and do not run the tool.
- When calling a tool, env has one extra variable, `AOS_AGENT_SELF`, whose value is this agent's endpoint (an absolute path). A tool uses it to find the agent. The agent spec adds this variable; it is not exec's default.
- When calling the llm, the tools on stdin are each tool's tooldef.

### tools ls -j

`tools ls -j`: one tooldef JSON per line, exactly as sent to the model: name is the registered name, and description includes any `--desc` override. Omit a tool that cannot be read and put a warning in status.

## cwd

### agent has no cwd of its own

agent has no cwd of its own. `X cwd` and `X cwd set <absolute path>` are the cwd commands of aos-spec/proc: proc subcommands, not part of the agent subdomain. An agent is a proc, so it accepts them.

- Initial cwd: if kernel exec was given `--cwd`, use it; otherwise, use the instance folder (see "exec --cwd" in aos-spec/proc/kernel). The agent sets no cwd of its own and does not look at the source.
- The tools, hooks, and llm that the agent runs (exec) all run in this proc's cwd.

### The agent itself is found by AOS_AGENT_SELF

Find the agent itself (its instance) through `AOS_AGENT_SELF` (see "Calling a tool"), not cwd. Tools run in the proc's cwd; the agent itself is at `AOS_AGENT_SELF`.
