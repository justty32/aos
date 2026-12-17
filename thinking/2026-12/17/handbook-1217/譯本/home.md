審閱用譯本，譯自 proto9/install/handbook/home.md（未 commit 的工作樹，12-17），不是正本、不裝。

Home：裝在 `$AOS_HOME` 的東西，和你打的 `aos` 指令。`aos` 的那幾行放在 `exec` 底下，因為是你自己跑的；`aos` 後面的字就是標題。

# what

## home

裝好的那棵樹：指令、程式、出廠的原始碼夾、工具包、規範、文件。aos 從不往裡面寫，跑著的東西也不放那裡。
Spec: `iface/base/home/main.md#/What each folder holds`
Spec，`aos` 指令：`iface/base/cmd/readme.md`

## AOS_HOME

值是裝好那棵樹的環境變數名；每個行程都從跑它的那個拿到。
Spec: `iface/base/main-metatable.md#/AOS_HOME`

## AOS_KERNEL

kernel 給它起的每個 proc 的環境變數名：那個 kernel 的根，拿來起別的東西或管你自己。
Spec: `iface/proc/kernel/main.md#/AOS_KERNEL`

## AOS_AGENT_SELF

agent 自己的根的環境變數名，給它的工具也給你。要找自己用它，不要用 cwd。
Spec: `iface/agent/main/llm.md#/The agent itself is found by AOS_AGENT_SELF`

## exit codes

所有呼叫共用的退出碼；請求送不出去或沒回來時，`aos` 自己會加上 125、126、127。
Spec: `iface/base/call.md#/Common exit codes`
Spec: `iface/base/cmd/main.md#/Its own output and exit code`

## code and specs

要寫 aos 的程式，讀實作規範；要寫規範，讀講規範的那份規範。
Spec: `iface/impl/main.md`
Spec: `iface/spec/main.md`

# exec

## help

- See what X takes, both by request and by running:（看 X 收什麼，請求和直接跑兩邊都看）
  `aos help X`
- See the flags of some words:（看某幾個字的旗標）
  `aos help X agent mail send`
- See the subcommands of `aos` itself:（看 `aos` 自己有哪些子指令）
  `aos help`

Mind: help 只會說；它什麼都不起、什麼都不改。`iface/base/cmd/help.md#/aos help starts nothing`
Spec: `iface/base/cmd/help.md#/aos help`

## req

- Ask a running thing X, stdin going along:（請跑著的東西 X 做事，stdin 一起送）
  `echo 'the input' | aos req X <words...>`

Mind: 127 表示 X 不收請求，126 表示連不上，125 表示回覆中途斷掉。`iface/base/cmd/req.md#/When aos req fails`
Spec: `iface/base/cmd/req.md#/aos req`

## exec

- Run a program or a runnable folder X yourself:（自己跑一支程式或一個能跑的夾 X）
  `aos exec X <words...>`

Spec: `iface/base/cmd/main.md#/aos exec`

## call

- Let `aos` look once and then ask or run:（讓 `aos` 先看一眼，再決定送請求還是直接跑）
  `aos call X <words...>`

Spec: `iface/base/cmd/req.md#/aos call`

## cost

- See what X says a request costs, calling nothing:（看 X 說一個請求要多少錢，不叫任何東西）
  `aos cost X req agent say hello`

Mind: 那是 X 自己的說法，X 也可能什麼都沒宣告。`iface/base/cmd/cost.md#/aos cost calls nothing`
Spec: `iface/base/cmd/cost.md#/aos cost`

## which

- See which program would run, running nothing:（看會跑哪支程式，什麼都不跑）
  `aos which exec X`
- See every place it looked:（看它找過的每個地方）
  `aos which -a exec X`

Spec: `iface/base/cmd/which.md#/aos which`

## ls

- See what is in X, through its metatable if it has one:（看 X 裡有什麼，有 metatable 就透過它）
  `aos ls X`
- Read a file in X:（讀 X 裡的一個檔）
  `aos read X/state`

Spec: `iface/base/cmd/main.md#/Subcommands`

## cat

- See which commit was installed:（看裝的是哪個 commit）
  `cat $AOS_HOME/doc/installed-from`
- Without a shell:（沒有殼的話）
  對 `$AOS_HOME/doc/installed-from` 用工具 `read_file`

Spec: `iface/base/home/main.md#/What each folder holds`

# works

## install

裝好的樹怎麼維持，照發生的順序：

1. 只裝進全新或空的夾；其他的會被拒絕。`iface/base/home/main.md#/Install`
2. aos 的程式從不往裡面寫。`iface/base/home/main.md#/Programs do not write into it`
3. 金鑰、這台機器的設定、跑著的東西都放在外面。`iface/base/home/main.md#/No keys or machine settings`
4. 跑著的樹記著指進來的完整路徑，所以新版要裝回同一個路徑。`iface/base/home/main.md#/Paths pointing in are an interface`
5. 換版就把整棵刪掉再裝一次。`iface/base/home/main.md#/Install`

## aos req

`aos req X` 做了什麼，照發生的順序：

1. 找出 X 在哪收請求，多半是 `X/.sock`。`iface/base/cmd/req.md#/Find where requests are accepted`
2. 送出字和 stdin，你的其他東西都不會跟著送。`iface/base/req/main.md#/Only argv and stdin go with a request`
3. 回覆一框一框送到 stdout 和 stderr，最後一框的數字就是退出碼。`iface/base/cmd/req.md#/Send and receive`
4. 它從不退回去改成直接跑 X。`iface/base/cmd/req.md#/No switching to run`
