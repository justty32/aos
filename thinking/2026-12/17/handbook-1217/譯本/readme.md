審閱用譯本，譯自 proto9/install/handbook/readme.md（未 commit 的工作樹，12-17），不是正本、不裝。

aos 手冊：一種東西一短頁，照 tldr 的樣子。寫它是啥、拿它做事的幾行、它怎麼運作；每個答案最後都落在背後那條規範上。

# how

- See what X is:（看 X 是什麼）
  `aos help X`
- See the parts of a page:（看一頁分哪幾部分）
  `json_ls $AOS_HOME/doc/handbook/mail.md`
- See every task of a part, with depth 2:（看一個部分底下所有能做的事，depth 給 2）
  `json_ls $AOS_HOME/doc/handbook/mail.md#/req`
- Get one answer:（拿一條答案）
  `json_get $AOS_HOME/doc/handbook/mail.md#/req/mail send`
- Search all pages, with a shell:（有殼的話，搜全部頁）
  `grep -rni timer $AOS_HOME/doc/handbook`

`aos help X` 在 `# aos req X` 底下列成領域的字（`agent`、`kernel`、`llm`、`webchat`…），這裡就有那一頁。只印 `# aos exec X` 表示 X 是原始碼夾或工具。每一頁都可以整份讀。

# parts

- what: 這東西是啥，一兩句。
- req: 請一個跑著的東西做事的幾行（`aos req`）。標題就是你要打的字。
- exec: 你自己跑的幾行，對一個夾跑，或要用到你自己的終端機（`aos exec`）。
- works: 它裡面怎麼運作，照發生的順序幾步。

`req` 和 `exec` 就是 `aos help X` 印的那兩組。起一個東西是對 kernel 送請求，只是那個字剛好叫 `exec`：在 kernel 那頁的 `req` 部分。

# read

- paths: 指標從 `$AOS_HOME` 起算。`iface/...md#/<heading>` 是一條規範，`json_get` 原樣就收。規範怎麼擺在 `iface/readme.md#/How to read`
- X: 你要對付的那個東西的根。你自己是 `$AOS_AGENT_SELF`。你上面那個 kernel 是 `$AOS_KERNEL`。其他大寫字母（K、S、R、L、W…）在各自那頁第一行說明。
- flags: 一行只是一種行得通的寫法。要全部旗標，就把 `req` 或 `exec` 換成 `help`。`help` 回 `unknown call` 的話，X 跑的是舊程式，用法在錯誤訊息裡。`iface/base/call-help.md#/help`
- no shell: `what` 和 `works` 你都能用。`req` 或 `exec` 的那一行你送不出去，就寄信給有殼的 agent 代送。
- the spec wins: 規範才是規則。這裡寫的跟規範不一樣時，規範對。

# things

- agent: 一隻跑著的 agent，你自己或別隻。跟它說話、暫停與取消、壓縮、goal、它的模型和工具。`doc/handbook/agent.md`
- mail: agent 之間的信。寄、讀、回；各個 status 是什麼意思。`doc/handbook/mail.md`
- timer: 晚點、或一再地替 agent 跑一支程式。`doc/handbook/timer.md`
- hook: 事情發生時跑一支程式；有哪些事件。`doc/handbook/hook.md`
- eca: 有 CLI 畫面的 agent。開、關、看；哪些是 CLI 自己做的。`doc/handbook/eca.md`
- wca: 模型是網頁聊天的 agent。`doc/handbook/wca.md`
- kernel: 起東西、顧東西的。起、殺、列、睡、醒；在你底下起一隻 agent。`doc/handbook/kernel.md`
- proc: 任何跑著的東西。停、狀態、log、它看得到什麼、叫一次多少錢。`doc/handbook/proc.md`
- llm: llm kernel。它的模型、叫一次、用量、排隊。`doc/handbook/llm.md`
- webchat: 包成跑著的東西的網頁聊天頁。送、對話、上限。`doc/handbook/webchat.md`
- source: kernel 拿來起東西的夾。看它的預設值、做一個自己的。`doc/handbook/source.md`
- tool: agent 能叫的工具。它收什麼、出廠的在哪、給 agent 加一支。`doc/handbook/tool.md`
- home: 裝好的東西。`aos` 指令、各個夾、三個環境變數名、哪一版。`doc/handbook/home.md`
