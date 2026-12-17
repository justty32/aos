審閱用譯本，譯自 proto9/install/handbook/eca.md（未 commit 的工作樹，12-17），不是正本、不裝。

Eca：模型是一支 CLI（例如 Claude Code）的 agent，那支 CLI 跑在人可以打開的畫面裡。agent 那頁的東西它都能用；這一頁講畫面和 CLI。X 是這隻 eca 的根。

# what

## eca

一隻 agent，它的 llm 把每次呼叫交給一支 CLI，CLI 跑在人可以接上去的畫面裡。它的對話、信、timer、hook 跟一般 agent 一樣。
Spec: `iface/agent/eca/readme.md`

## screen

CLI 跑在一直開著的終端機裡，跟 agent 的每一輪是同一段對話。畫面開著時，走 llm 的一輪會失敗，等畫面不在了再跑一次。
Spec: `iface/agent/eca/main.md#/Same conversation`

## duties

在帶 claude 的 eca 上，哪些事 CLI 自己做、哪些 aos 做：筆記、指示、工具、hook、壓縮、計時。
Spec: `iface/agent/eca/claude/main.md#/The duty table`
Spec: `iface/agent/eca/claude/main.md#/Which duty is done by whom`

## eca-a2a

eca 的一個擴充：把訊息投進開著的畫面，而不是讓那一輪失敗。信不管怎樣都照樣進信箱。
Spec: `iface/agent/eca/eca-a2a/readme.md`

## left alone

人在畫面裡打的字、CLI 自己的工具、CLI 自己改它的對話，agent 都看不到。
Spec: `iface/agent/eca/main.md#/Three things left alone`

## compact

帶 claude 的 `compact` 項時，`agent compact` 是請 CLI 壓縮，畫面開著時會失敗。沒帶的話，壓縮跟一般 agent 一樣。
Spec: `iface/agent/eca/claude/compact.md#/The compact item`

## files

`X/eca/usage.jsonl` 記模型的用量，`X/eca/steps/` 記 hook 寫的東西。帶 claude 時，`X/eca/claude/` 放交給 Claude Code 的東西。
Spec: `iface/agent/eca/as-eca.md#/Where eca's things are`
Spec: `iface/agent/eca/claude/main.md#/Where claude's things are`

# req

## open

- Open the screen and print its name:（打開畫面並印出它的名字）
  `aos req X eca open`
- Wait up to a minute for a round outside the screen, then open:（等畫面外正在跑的那一輪最多一分鐘，再打開）
  `aos req X eca open --wait 60`

Mind: 畫面開著時，走 llm 的輪會失敗；關掉後再跑一次。`iface/agent/eca/main.md#/Blocked while the screen is open`
Spec: `iface/agent/eca/main-screen.md#/open`
Spec: `iface/agent/eca/main-screen.md#/No open while running outside the screen`

## close

- Close the screen, keeping the conversation:（關掉畫面，對話留著）
  `aos req X eca close`

Mind: CLI 正在回答時會被拒絕。
Spec: `iface/agent/eca/main-screen.md#/close`
Spec，關掉之後再跑什麼：`iface/agent/eca/main-screen.md#/When the screen is gone`

## watch

- Follow what it does until this round is answered:（跟著看它做什麼，直到這一輪答完）
  `aos req X eca watch`

Spec: `iface/agent/eca/main-screen.md#/watch`

## peek

- See its state at once, without waiting in line:（不排隊，馬上看它的狀態）
  `aos req X eca peek status`
- See its use at once:（馬上看它的用量）
  `aos req X eca peek usage`

Mind: 只有這兩個。其他 CLI 指令要當成訊息排隊送，`aos req X agent say /context`。
Spec: `iface/agent/eca/main-screen.md#/peek`

## ext ls

- See the eca extensions X carries:（看 X 帶了哪些 eca 擴充）
  `aos req X eca ext ls`
- Take on claude, from the next CLI start:（帶上 claude，下次 CLI 起來時生效）
  `aos req X eca ext add claude`
- Let Claude Code do the compacting:（讓 Claude Code 來壓縮）
  `aos req X eca claude ext add compact`

Spec: `iface/agent/eca/as-eca.md#/Which eca extensions it carries`
Spec: `iface/agent/eca/claude/main.md#/Items at the claude level`

## ext add eca

- Make a running agent an eca:（讓一隻跑著的 agent 變成 eca）
  `aos req X ext add eca`

Mind: 它的 llm 必須是 CLI 轉接程式；沒人檢查。`iface/agent/eca/main.md#/CLI adapter`
Spec: `iface/agent/eca/as-eca.md#/Which agent is an eca`

# exec

## open -a

- Open the screen and put your own terminal on it:（打開畫面，把你自己的終端機接上去）
  `aos exec X eca open -a`
- Wait first for a round outside the screen:（先等畫面外那一輪跑完）
  `aos exec X eca open -a --wait 60`

Mind: 只能在終端機上用，所以是自己跑，不是請它做。不加 `-a` 就是請求，`aos req X eca open`。
Spec: `iface/agent/eca/main-screen.md#/open -a`

## eca-usage

- See the Claude Code account's use, on a spare eca:（在一隻閒置的 eca 上看 Claude Code 帳號的用量）
  `eca-usage X`

Mind: 這是普通指令，不是 `aos exec`；只能用在閒著、開著、沒人在打字的畫面上。
Spec: `iface/agent/eca/eca-usage.md#/Calling eca-usage`

# works

## round

一輪怎麼經過 CLI，照發生的順序：

1. agent 叫它的 llm，在 eca 上那是 CLI 轉接程式。`iface/agent/eca/main.md#/CLI adapter`
2. 畫面開著的話，呼叫當場失敗，這一輪停下。`iface/agent/eca/main.md#/Blocked while the screen is open`
3. 不然轉接程式把它交給 CLI，在同一段對話裡。`iface/agent/eca/main.md#/Same conversation`
4. CLI 自己叫工具，agent 的工具則透過 aos-mcp 叫。`iface/agent/eca/main.md#/CLI adapter`
5. CLI 做完時轉接程式回答，在它自己的時限內。`iface/agent/eca/timeout.md#/The CLI adapter's limit`
6. CLI 回報的用量記下來。`iface/agent/eca/ledger.md#/usage.jsonl`

我們自己的做法，不是規範的：`iface/agent/eca/impl.md`

## screen

畫面前後會發生什麼：

1. 畫面外有模型呼叫在跑時，`open` 會拒絕。`iface/agent/eca/main-screen.md#/No open while running outside the screen`
2. `open` 印出畫面的名字，`open -a` 把你的終端機接上去。`iface/agent/eca/main-screen.md#/open -a`
3. 畫面開著時，走 llm 的輪會停下。`iface/agent/eca/main.md#/Blocked while the screen is open`
4. 畫面不在了，被它停下的輪再跑一次。`iface/agent/eca/main-screen.md#/When the screen is gone`
5. eca 停下時，它的畫面關掉，對話留著。`iface/agent/eca/as-eca.md#/When eca is stopped`
