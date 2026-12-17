審閱用譯本，譯自 proto9/install/handbook/tool.md（未 commit 的工作樹，12-17），不是正本、不裝。

Tool：agent 的模型能叫的一支程式，參數以 JSON 從 stdin 給，它的 stdout 就是結果。工具是加到某一隻 agent X 上的，所以這幾行問的是 X 的 `agent`；工具 T 是完整路徑。

# what

## tool

一個用 tooldef 描述自己的檔或夾：名字、說明、參數的 JSON Schema。註冊一支工具就是給模型註冊一個函式。
Spec: `iface/llm/tooldef.md#/What the description holds`

## shipped

`$AOS_HOME/tool/base/` 有十支工具：`now`、`json_get`、`json_ls`、`index_view`、`read_file`、`list_dir`、`write_file`、`mail_ls`、`mail_send`、`mail_show`。`$AOS_HOME/tool/demo/` 放範例。
Spec: `iface/base/home/main.md#/The toolkit is called tool`

## tooldef

夾型的工具把它放在 `T/tooldef.json`，而且本身要能跑；檔型的工具用 `tooldef` 這個字跑時印出它。
Spec: `iface/llm/tooldef.md#/Description`

## AOS_AGENT_SELF

工具拿到的環境變數名：叫它的那隻 agent 的根。工具在那隻 agent 的 cwd 跑。
Spec: `iface/agent/main/llm.md#/Calling a tool`

## aos-mcp

agent 的一個擴充：用 MCP 把 X 的工具提供給外面的 CLI，eca 就是這樣。它也需要 `tools-call`。
Spec: `iface/agent/aos-mcp/readme.md`

# req

## tools ls

- See the tools X's model may call:（看 X 的模型能叫哪些工具）
  `aos req X agent tools ls`
- See them as the model gets them:（照模型拿到的樣子看）
  `aos req X agent tools ls -j`
- See the tooldef of one:（看某一支的 tooldef）
  `aos req X agent tools get read_file`

Spec: `iface/agent/main/llm.md#/tools`

## tools add

- Give X a shipped tool:（給 X 一支出廠的工具）
  `aos req X agent tools add '$AOS_HOME/tool/base/now'`
- Give it under another name:（用另一個名字給）
  `aos req X agent tools add --name clock -- '$AOS_HOME/tool/base/now'`
- Give it with your own description for the model:（附上你自己寫給模型的說明）
  `aos req X agent tools add --desc 'the time now' -- '$AOS_HOME/tool/base/now'`

Mind: T 是完整路徑，或像 `$AOS_HOME/...` 這樣加引號的字，照寫的原樣記；記的是位置，不會複製。`iface/agent/main/detail.md#/tools`
Spec: `iface/agent/main/llm.md#/tools`

## tools rm

- Take tool now away from X:（把工具 now 從 X 拿掉）
  `aos req X agent tools rm now`

Spec: `iface/agent/main/llm.md#/tools`

## tools call

- Run X's tool now as its model would:（照 X 的模型那樣跑 X 的工具 now）
  `echo '{"local": true}' | aos req X agent tools call now`

Mind: X 要帶 `tools-call`；`aos req X agent ext ls` 會說。`iface/agent/tools-call/main.md#/Adding and removing tools-call`
Mind: 退 4 表示工具跑了但失敗，可能已經做了一部分。`iface/agent/tools-call/main.md#/Exit codes of tools call`
Spec: `iface/agent/tools-call/main.md#/tools call`

## hook before_tool

- Run a program before each tool call, able to block it or change its arguments:（每次叫工具前跑一支程式，可以擋下或改參數）
  `aos req X agent hook before_tool add -b -- <program> [argv...]`

Spec: `iface/agent/hook-tool.md#/A before_tool -b hook can change arguments`

# exec

## T

- Run a tool yourself, its arguments on stdin:（自己跑一支工具，參數從 stdin 給）
  `echo '{}' | aos exec $AOS_HOME/tool/base/now`
- Without a shell:（沒有殼的話）
  如果它是你的工具之一，直接叫

Spec: `iface/llm/tooldef.md#/Calling`

# works

## call

一次工具呼叫怎麼走，不管是模型叫的還是 `tools call`：

1. 用 `tools ls` 印的名字找到工具。`iface/agent/tools-call/main.md#/tools call`
2. 參數對它的 inputSchema 檢查；沒過的話，檢查結果就當成回傳。`iface/agent/main/llm.md#/Calling a tool`
3. 跑 `before_tool` 的 hook，`-b` 的可以擋下或改參數。`iface/agent/hook-tool.md#/A before_tool -b hook can change arguments`
4. 工具在 X 的 cwd 跑一次，設好 `AOS_AGENT_SELF`，參數從 stdin 給。`iface/agent/main/llm.md#/Calling a tool`
5. 它的 stdout 就是結果，失敗時也是；stderr 從不送到模型。`iface/llm/tooldef.md#/Only stdout is the result`
6. 發出 `tool` 事件。`iface/agent/tools-call/main.md#/Events and ids of outside calls`
