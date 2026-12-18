這夾是 aos 手冊（proto9/install/handbook/，12-17 未 commit 的工作樹）的中文審閱譯本，一檔對一檔、同檔名，給使用者審用；不是正本、不裝，英文改了不跟著更新。 只有手冊入口 readme.md 的譯本改名叫 `手冊入口-readme.md`：跟本夾的 README.md 只差大小寫，Windows 上會撞名（12-18）。

# 手冊審閱譯本（12-17）

← [handbook-1217](../README.md)

只翻句子；指令、指標、標題、旗標、`Mind:`／`Spec:` 開頭照原文。「- 做某事：」那句是工具取用的鍵，照留英文，中文放在後面括號裡。

| 檔 | 一句話 |
|---|---|
| [readme.md](readme.md) | 入口：怎麼查、四種部分、讀答案時記得的、十三個對象 |
| [agent.md](agent.md) | 一隻跑著的 agent：說話、操控、歷史、模型、工具、壓縮、goal；一輪怎麼跑、重起留什麼 |
| [mail.md](mail.md) | agent 之間的信：寄、列、讀、刪、通知；信怎麼送到、重起時怎樣 |
| [timer.md](timer.md) | 到時間替 agent 跑程式：加、列、刪；錯過了怎麼辦、怎麼跑 |
| [hook.md](hook.md) | 事件發生時跑程式：有哪些事件、掛上、拿掉、emit；擋與通知怎麼跑 |
| [eca.md](eca.md) | 有 CLI 畫面的 agent：開、關、看畫面；CLI 與 aos 各做什麼 |
| [wca.md](wca.md) | 模型是網頁聊天的 agent：對話怎麼對上、太長怎麼辦 |
| [kernel.md](kernel.md) | 起、殺、列、睡、醒 proc；自己當 kernel；怎麼起、怎麼跟著重起 |
| [kernel-agent.md](kernel-agent.md) | 做法檔：在自己底下起一隻 agent、給工作、停掉 |
| [proc.md](proc.md) | 任何跑著的東西：停、狀態、log、cwd、看得到什麼、要多少錢、退出碼；請求怎麼送到 |
| [llm.md](llm.md) | llm kernel：模型、預設組、叫一次、用量、排隊、hook；一次呼叫怎麼走 |
| [webchat.md](webchat.md) | 包成 proc 的網頁聊天頁：送、對話、上限、保留或刪除 |
| [source.md](source.md) | 原始碼夾：看預設值、做一個自己的、kernel 起它時怎樣 |
| [tool.md](tool.md) | agent 的工具：出廠的有哪些、加、拿掉、叫；一次工具呼叫怎麼走 |
| [home.md](home.md) | 裝好的樹與 `aos` 指令：環境變數、退出碼、哪一版；裝與 `aos req` 怎麼運作 |
