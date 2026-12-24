This file covers the branch "Source" of the agent spec: starting an agent definition (the copy not yet running), read-only defaults, folder layout, one-shot agent ask, and extensions; details are at the end.

# agent: source

← [agent](readme.md)

exec, "File names and lookup", "Objects have domains": see aos-spec/base. "Written in a file" and "Words with $": see aos-spec/base/req. The meta of the source folder, the list in the instance: see aos-spec/base/ext. "Unknown calls", `src`, cwd: see aos-spec/proc. kernel exec, `AOS_PROC_SELF`, `exec --cwd`: see aos-spec/proc/kernel. tooldef: see the branch tooldef in aos-spec/llm. llm, system, tools, ask: see main; hooks: see the branch [hook.md](hook.md). Below, S is an agent's source, and X is the endpoint of the agent started from it.

## Starting as an agent

S must support starting an agent with `kernel exec <S>`. The resulting agent follows main of this spec, and its `src` points back to S.

## Unknown calls to the source

For unknown calls, return a non-zero exit code, explain in English on stdout, and do nothing, as in "Unknown calls" in aos-spec/proc.

The same applies with no argv and no `AOS_PROC_SELF` in the environment (not started by kernel exec): S does not become an agent. When started by kernel exec (with `AOS_PROC_SELF`), it becomes an agent per "Starting as an agent".

## Read-only defaults

Use the same names as the running agent to read this definition's defaults: how it looks immediately after starting.

- `S agent llm`: the default llm (path and arguments).
- `S agent system`: the default system prompt text.
- `S agent tools ls`, `S agent tools ls -j`, `S agent tools get <name>`: the default tools.
- `S agent hook ls [-a|-l]`, `S agent hook <event> ls [-l]`: the hooks registered by default.

All of these run S (exec), passing the following words as argv: `S agent llm` runs S with argv `agent llm`. They only read; there is no set, add, or rm. Missing items print nothing. The source's internal layout is not specified. S answers `help` the same way: `S help` and `S agent help` print what that level accepts (see "help" in aos-spec/base). Words after `help` should look deeper, as on the running agent (see "help followed by words" in aos-spec/base).

## Folder layout

When S is a folder, defaults can also be placed directly under `S/agent/`, visible on opening; `S/agent/system` is a file read directly.

- `S/agent/llm`: one line containing the path and arguments, as printed by `S agent llm`; read per "Written in a file" in aos-spec/base/req.
- `S/agent/system`: the system prompt text.
- `S/agent/llm-timeout`: one line containing seconds, the limit for one model call (see the branch [timeout.md](timeout.md)); without this file, use the default.
- `S/agent/tools/`: one entry per tool (a file, folder, or link that follows the tooldef interface).
- `S/agent/hooks/<event>/notify/`, `S/agent/hooks/<event>/blockable/`: one entry per hook; its folder determines its kind. Time limit 60 seconds and no argv, unless a file next to it says otherwise (see details).
- `S/agent/timer/timers.json`: the timers the agent sets up at each start; see "Timers from the source" in the subdomain [timer](timer/main.md).

For file lookup, see details.

## The source has no cwd

There is no `S agent cwd`. Do not read `S/agent/cwd`; a file there does not count as a default.

The agent has no cwd of its own; only kernel and proc have cwd (kernel's `exec --cwd`, proc's `cwd` and `cwd set`). For the initial cwd, see "agent has no cwd of its own" in main.

## One-shot agent ask

`S agent ask`: start a temporary agent, give it this message, wait for the answer, print it on stdout, then stop the agent. Optional. This makes a definition itself a tool.

This also runs S (exec), with argv `agent ask` and the words after it.

## Which extensions the source carries

Write what the agent started from this definition carries in S's meta, one per level, per "What to write in the source folder" in aos-spec/base/ext:

- The top-level meta (`S/meta.json` by default) lists this level's domains, such as agent and kernel: what to carry at start.
- The agent-level meta (`S/agent/meta.json` by default) lists the agent's extensions.

S has both metas. The top-level one lists agent; an agent-level one with no extensions is `{"ext": []}`. The checklist of what S must hold is [decl/source.json](decl/source.json) (installed as `$AOS_HOME/spec/agent/decl/source.json`).

Only what is listed is carried. S's list is "what to carry at start"; the running instance's list is a record. The list decides whether a domain's words (for example `X eca …`) are accepted. Whether the agent really has the domain still depends on its actual behavior (see "Objects have domains" in aos-spec/base).

## Details

### Folder layout

File lookup: `system` is the first file to use this rule; every name under `S/agent/` that holds one content (a single-file setting, such as `llm` or `llm-timeout`) follows it too; a folder holding several (such as `tools/` or `hooks/`) does not.

- A name N can have any extension. If several files exist, choose only one, in this order: `N > N.json > N.md > N.txt > others (in the default sort of letters and digits)`.
- Detect `.json` automatically: if its content matches one `{"role": ..., "text": ...}` message (or a list of them), read it as messages; otherwise, read it as plain text.

The line in `S/agent/llm`:

- The path may be relative, counted from the folder holding that file.
- A replaced word per "Words with $" is kept as written and not joined to that folder; the agent started from S replaces it at each model call.
- Example: `$AOS_HOME/bin/aos req $AOS_LLM_KERNEL llm call --model smart-good`. This definition does not fix which llm kernel: give it when starting the agent with `exec --env AOS_LLM_KERNEL=<endpoint>` (see "llm call asks the model once" in the details of aos-spec/llm/kernel).
- If the line cannot be called when the agent starts (see "Cannot be called, and ran and failed" in aos-spec/base/req; this includes a line that cannot be split into words, for example an unclosed quote), still start the agent and write one warning line to status, stating why in English.
- Each later model call then fails with that same reason, not with "no llm set". Once fixed (the missing env given at a new start, or another line set with `llm set`), calls proceed as usual.

Each entry in `S/agent/tools/` and `S/agent/hooks/` is one target, without argv.

Next to a hook `<name>`, an optional file `<name>.json` is `{"timeout": <seconds>, "argv": [<word>, ...]}`, each key optional: that hook's time limit (above 0) and its arguments (read per "Words with $"). It is not a hook. A file that is not that (another key, a wrong value, a word that cannot be replaced) is not used: one warning, and the hook keeps the defaults. `src diff` and `src merge` compare a hook's time limit and argv too.
