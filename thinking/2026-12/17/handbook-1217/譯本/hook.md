審閱用譯本，譯自 proto9/install/handbook/hook.md（未 commit 的工作樹，12-17），不是正本、不裝。

Hook：事件發生時 agent X 跑一支程式，事件以 JSON 從 stdin 給它。你問的是 X 的根；對自己就是 `$AOS_AGENT_SELF`。程式寫完整路徑；要送請求，就註冊 `$AOS_HOME/bin/aos req ...`。

# what

## hook

事件發生時 X 跑的一支程式。通知型的 hook 只是聽到這件事；擋得下的 hook（`-b`）先跑，可以把動作擋掉。
Spec: `iface/proc/hook/main.md#/What a hook is`

## events

內建的有：`received`、`done`、`tool`、`llm`、`llm_failed`、`parked`、`status`、`cancelled`、`started`，和三個 `before_`。
Spec: `iface/agent/hook.md#/Built-in events`
Spec: `iface/agent/tokens.md#/The llm event`
Spec: `iface/agent/park.md#/Park when the llm returns 3`

## emit

發出一個你自己取名的事件，內容從 stdin 給。它只會通知；`before_` 開頭的名字和內建的名字不能 emit。
Spec: `iface/agent/hook.md#/emit`

# req

## hook ls

- See each event and how many hooks it has:（看每個事件各有幾個 hook）
  `aos req X agent hook ls`
- See every hook:（看全部 hook）
  `aos req X agent hook ls -a`
- See the hooks of one event:（看一個事件的 hook）
  `aos req X agent hook done ls`

Spec: `iface/proc/hook/main.md#/List the events`

## hook add

- Run a program after each answered round:（每答完一輪就跑一支程式）
  `aos req X agent hook done add <program>`
- Give it a name and arguments:（給它名字和參數）
  `aos req X agent hook done add --name note -- <program> [argv...]`
- Check each tool call first, and stop it on a non-zero exit:（每次叫工具前先檢查，退出碼不是 0 就擋掉）
  `aos req X agent hook before_tool add -b <program>`
- Retry when a model call fails:（模型呼叫失敗時重試）
  `aos req X agent hook llm_failed add <program>`

Mind: `-b` 只能掛在 `before_` 開頭的事件上。`iface/proc/hook/main.md#/Blocking hooks`
Mind: hook 沒有 `AOS_AGENT_SELF`；從事件 JSON 裡拿 `"agent"`。`iface/agent/from.md#/No --from, no from`
Spec: `iface/proc/hook/main.md#/Register: add`
Spec: `iface/agent/hook.md#/llm_failed`

## hook rm

- Take the hook named note off `done`:（把叫 note 的 hook 從 `done` 拿掉）
  `aos req X agent hook done rm note`
- Stop the `[mail]` lines:（不要再出現 `[mail]` 那行）
  `aos req X agent hook new_mail rm mail_notify`

Spec: `iface/proc/hook/main.md#/Remove: rm`

## emit

- Fire an event of your own:（發出一個自己的事件）
  `echo '{"build": "green"}' | aos req X agent emit build_done`

Spec: `iface/agent/hook.md#/emit`

## more

- Change a tool call's arguments in a before_tool hook:（在 before_tool hook 裡改工具呼叫的參數）
  見 `iface/agent/hook-tool.md#/A before_tool -b hook can change arguments`
- Run something on every start:（每次起來都跑某個東西）
  見 `iface/agent/hook.md#/started`
- Hooks a new agent gets from its source:（新 agent 從原始碼夾拿到的 hook）
  見頁 `doc/handbook/source.md`

Spec: `iface/agent/hook.md`

# works

## hook

事件發出時會怎樣，照發生的順序：

1. X 組出事件 JSON，裡面一定有 `"agent"`，也就是 X 的根。`iface/agent/hook.md#/Hooks are registered under agent`
2. 擋得下的 hook 一支接一支跑；第一個退出碼非 0、當掉或逾時的就擋下動作，它的 stdout 就是理由。`iface/proc/hook/main.md#/Several blocking hooks on one event`
3. 完全跑不起來的 hook 會讓動作通過。`iface/proc/hook/main.md#/A hook cannot be called`
4. 被擋的工具呼叫把理由回給模型；被擋的模型呼叫會停下這一輪。`iface/agent/hook.md#/When blocked`
5. 通知型 hook 照事件順序排隊、一次跑一支；X 不等它們。`iface/proc/hook/main-detail.md#/Notify-only hooks`

我們自己的做法，不是規範的：`iface/proc/hook/impl.md`
