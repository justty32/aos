Tool: a program an agent's model may call, with arguments as JSON on stdin and its stdout as the result. Tools are added to one agent X, so the lines ask X's `agent`; tool T is a full path.

# what

## tool

A file or folder that describes itself as a tooldef: a name, a description and a JSON Schema of its arguments. Registering a tool registers a function for the model.
Spec: `spec/llm/tooldef/readme.md#/What the description holds`

## shipped

`$AOS_HOME/tool/base/` holds, among others: `now`, `json_get`, `json_ls`, `index_view`, `read_file`, `list_dir`, `write_file`, `mail_ls`, `mail_send`, `mail_show`, and `shell` (one bash command line in X's cwd), which no source gives: it reaches everything this account can run, so give it only to an agent you trust or behind a `before_tool -b` whitelist (`doc/handbook/hook.md`); an X that is itself shut in (`exec --ns`) runs it in a box of its own: the cwd, the `ro` and `rw` folders of its list, a fresh `/tmp`; the network and aos requests only when the list says `"shell": {"net": "on", "sock": ["/abs/root/.sock"]}` (`spec/proc/ns/main-detail.md#/shell: the shell tool`). Words after the tool are its settings: `agent tools add -- $AOS_HOME/tool/base/shell GH_TOKEN` passes that variable on to commands; `agent tools add -- $AOS_HOME/tool/base/write_file /abs/folder` lets it write there too (a shut-in X: its list's `rw` folders without asking). `agent tools get` shows them. `$AOS_HOME/tool/demo/` holds examples.
Spec: `spec/base/home/main.md#/The toolkit is called tool`

## tooldef

A folder tool keeps it in `T/tooldef.json` and must be runnable; a file tool prints it when run with the word `tooldef`.
Spec: `spec/llm/tooldef/readme.md#/Description`

## AOS_AGENT_SELF

The env name a tool gets: the root of the agent that called it. A tool runs in that agent's cwd.
Spec: `spec/agent/main/llm.md#/Calling a tool`

## aos-mcp

An agent extension that serves X's tools to an outside CLI over MCP, as an eca's are. It needs `tools-call` too.
Spec: `spec/agent/aos-mcp/readme.md`

# req

## tools ls

- See the tools X's model may call:
  `aos req X agent tools ls`
- See them as the model gets them:
  `aos req X agent tools ls -j`
- See the tooldef of one:
  `aos req X agent tools get read_file`

Spec: `spec/agent/main/llm.md#/tools`

## tools add

- Give X a shipped tool:
  `aos req X agent tools add '$AOS_HOME/tool/base/now'`
- Give it under another name:
  `aos req X agent tools add --name clock -- '$AOS_HOME/tool/base/now'`
- Give it with your own description for the model:
  `aos req X agent tools add --desc 'the time now' -- '$AOS_HOME/tool/base/now'`

Mind: an open CLI (an eca's) is told of a tool added or removed within a few seconds. `spec/agent/aos-mcp/readme.md#/Notify when the list changes`
Mind: T is a full path, or a word like `$AOS_HOME/...` in quotes, kept as written; it is recorded, not copied. To give a tool, hook or timer the text `$NAME` as an argument, write `'$$NAME'`. `spec/agent/main/detail.md#/tools`
Spec: `spec/agent/main/llm.md#/tools`

## tools rm

- Take tool now away from X:
  `aos req X agent tools rm now`

Spec: `spec/agent/main/llm.md#/tools`

## tools call

- Run X's tool now as its model would:
  `echo '{"local": true}' | aos req X agent tools call now`

Mind: X must carry `tools-call`; `aos req X agent ext ls` says. `spec/agent/tools-call/main.md#/Adding and removing tools-call`
Mind: exit 4 means the tool ran and failed, maybe after doing some work. `spec/agent/tools-call/main.md#/Exit codes of tools call`
Spec: `spec/agent/tools-call/main.md#/tools call`

## hook before_tool

- Run a program before each tool call, able to block it or change its arguments:
  `aos req X agent hook before_tool add -b -- <program> [argv...]`

Spec: `spec/agent/hook-tool.md#/A before_tool -b hook can change arguments`

# exec

## T

- Run a tool yourself, its arguments on stdin:
  `echo '{}' | aos exec $AOS_HOME/tool/base/now`
- Without a shell:
  call it, if it is one of your tools

Spec: `spec/llm/tooldef/readme.md#/Calling`

# works

## call

How one tool call goes, from the model or from `tools call`:

1. The tool is found by the name `tools ls` prints. `spec/agent/tools-call/main.md#/tools call`
2. The arguments are checked against its inputSchema; a failed check goes back as the result. `spec/agent/main/llm.md#/Calling a tool`
3. `before_tool` hooks run, and a `-b` one may block it or change the arguments. `spec/agent/hook-tool.md#/A before_tool -b hook can change arguments`
4. The tool runs once in X's cwd, with `AOS_AGENT_SELF` set and the arguments on stdin. `spec/agent/main/llm.md#/Calling a tool`
5. Its stdout is the result, also on failure; stderr never reaches the model. `spec/llm/tooldef/readme.md#/Only stdout is the result`
6. The `tool` event fires. `spec/agent/tools-call/main.md#/Events and ids of outside calls`
