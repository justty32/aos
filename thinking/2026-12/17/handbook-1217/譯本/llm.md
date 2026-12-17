審閱用譯本，譯自 proto9/install/handbook/llm.md（未 commit 的工作樹，12-17），不是正本、不裝。

llm：llm kernel L 擋在真正的模型前面，替呼叫排隊、保管金鑰。你問的是 L；L 是完整路徑，常常是 `$AOS_LLM_KERNEL`，P 是一個預設組（preset）。agent 自己的模型那行在 agent 頁。

# what

## llm kernel

一個收 `llm call`、把它轉給自己登記過的模型的跑著的東西，一次送幾個。它不是管 proc 的 kernel：它什麼都不起。
Spec: `iface/llm/kernel/readme.md`

## llm

任何從 stdin 收一段 JSON 對話、印出一則回覆的東西。L 的 `llm call` 是一種；agent 模型那行裡的程式也是。
Spec: `iface/llm/readme.md`

## model name

L 自己給模型取的名字，例如 `smart-good`，可以只說它能做什麼。上游的真名留在 L 裡面。
Spec: `iface/llm/kernel/main.md#/Model names`

## preset

一組配好的模型加旗標，用名字叫。
Spec: `iface/llm/kernel/main.md#/preset`

## AOS_LLM_KERNEL

模型那行用來說要叫哪個 L 的環境變數名，所以同一行在哪棵樹都能用。起那個東西的時候給。
Spec: `iface/llm/kernel/main-detail.md#/llm call asks the model once`

## files

`L/llm/` 放讀得到的檔 `models`、`presets`、`status`，和按日記的呼叫帳本。
Spec: `iface/llm/kernel/main.md#/llm status`
Spec，帳本：`iface/llm/kernel/tokens.md#/Ledger`

# req

## llm models

- See the models you may call:（看你可以叫哪些模型）
  `aos req L llm models`
- See them as JSON, with what each takes and gives back:（用 JSON 看，附上每個收什麼、回什麼）
  `aos req L llm models -j`

Spec: `iface/llm/kernel/main.md#/llm models`

## llm presets

- See the presets:（看有哪些預設組）
  `aos req L llm presets`

Spec: `iface/llm/kernel/main.md#/llm presets`

## llm call

- Ask a model once:（問模型一次）
  `echo '{"system": "be short", "history": [{"role": "user", "text": "hello"}]}' | aos req L llm call --model smart-good --from me`
- Ask through a preset:（透過預設組問）
  `echo '{"history": [{"role": "user", "text": "hello"}]}' | aos req L llm call P --from me`

Mind: 退 1 之後再試可能就好，退 2 表示要改這個呼叫。`iface/llm/kernel/main.md#/llm call exit codes`
Mind: 退 5 表示被擋，重試沒用：被 hook 擋，或被我們自己的上限擋。`iface/llm/kernel/hook.md#/Blocked` `iface/llm/kernel/impl.md#/When the llm kernel judges`
Spec: `iface/llm/kernel/main.md#/llm call asks the model once`
Spec，stdin 上的對話：`iface/llm/main.md#/stdin`

## AOS_LLM_KERNEL

- Start an fsm whose model line calls L:（起一隻模型那行叫 L 的 fsm）
  `aos req "$AOS_KERNEL" kernel exec --env AOS_LLM_KERNEL=L --cwd "$PWD" $AOS_HOME/src/fsm-text`

Spec: `iface/llm/kernel/main-detail.md#/llm call asks the model once`

## llm tokens

- See today's use, per model and caller name:（看今天的用量，按模型和呼叫者名字分）
  `aos req L llm tokens`
- See another day's use:（看別天的用量）
  `aos req L llm tokens --day 2026-12-01`

Mind: 用量只記錄、不限制；呼叫者名字就是 `--from` 給的那個。`iface/llm/kernel/tokens.md#/Usage is recorded, not enforced`
Spec: `iface/llm/kernel/tokens.md#/llm tokens`

## llm queue

- See the calls being sent and waiting:（看正在送和在排隊的呼叫）
  `aos req L llm queue`

Spec: `iface/llm/kernel/main.md#/llm queue`

## llm status

- See whether L is idle, busy or stopping:（看 L 是閒著、忙著還是正在停）
  `aos req L llm status`

Spec: `iface/llm/kernel/main.md#/llm status`

## llm hook

- Run a program before each call, able to block it:（每次呼叫前跑一支程式，可以擋下）
  `aos req L llm hook before_call add -b -- <program> [argv...]`
- See the hooks:（看有哪些 hook）
  `aos req L llm hook ls -a`

Mind: hook 擋得下呼叫，但改不了它。`iface/llm/kernel/hook.md#/Hooks block but do not change`
Spec: `iface/llm/kernel/hook.md#/Hooks are under L's llm`

# works

## llm call

一次呼叫怎麼經過 L，照發生的順序：

1. 叫的模型不認得，或給了那個模型不收的旗標，當場退 2 拒絕。`iface/llm/kernel/main.md#/Which model llm call uses`
2. 跑 `before_call` 的 hook，擋得下的那種可以用 5 停掉這次呼叫。`iface/llm/kernel/hook.md#/before_call`
3. 呼叫在先來先送的佇列裡等空位。`iface/llm/kernel/main.md#/Queue`
4. L 用它自己這邊保管的金鑰送出去。`iface/llm/kernel/key.md#/Keys stay on L's side`
5. 回來一則回覆，失敗了 L 不重試。`iface/llm/kernel/main.md#/L does not retry`
6. 帳本記一行。`iface/llm/kernel/tokens.md#/Ledger`

我們自己的做法，不是規範的：模型清單、金鑰、上限在 `iface/llm/kernel/impl.md#/Model list`

## names

agent 最後怎麼接到真的模型：

1. 出廠的 fsm 原始碼夾只寫一個能力名和 `$AOS_LLM_KERNEL`。`iface/llm/kernel/impl.md#/Model names`
2. agent 起的時候把那個環境變數設成某個 L。`iface/llm/kernel/main-detail.md#/llm call asks the model once`
3. 那個 L 登記了這個名字背後是哪個真的模型。`iface/llm/kernel/main.md#/Model list`
