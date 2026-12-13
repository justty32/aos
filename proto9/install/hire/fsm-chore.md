怎麼起一隻 luna 雜活工（fsm 型的普通 agent，接本機 LiteLLM 代理的 chatgpt-gpt-luna）：起、交活、看做完沒、看用量、收掉，各一兩行。

# 起一隻 luna 雜活工

← [hire/README](README.md)｜職務範本：[job-chore.md](job-chore.md)｜12-13 線 main-fsm-1213（董事長第 568 段：先補齊 fsm，再用免費的 luna 做重複的雜活、量用量）

luna 很弱（董事長：比 haiku 還弱一些），只給**非常簡單、結果核得出對錯**的活：數、分類、挑出清單、檢查欄位。它沒有殼，只有出廠十支工具（讀檔、列夾、寫檔〔只准寫在自己的工位〕、信件、JSON、時間）。

下面的 `H`、`M` 照自己的樹改：

```sh
H=~/aos9/home/bin/aos9-hire; AOS=~/aos9/home/bin/aos
M=$HOME/aos9/run/main/kernel/procs/repo-aos          # 掛在哪個 kernel 底下（main/main 的那個）
B=$M/kernel/procs/main                                # 它的上層：回信寄給誰
```

## 0. 先確認代理在、luna 在

```sh
~/aos9/home/lib/agent-1207/llm/litellm --models | grep luna    # 要看到 chatgpt-gpt-luna<TAB>allowed
```

連不上（`cannot reach http://localhost:4000/...`）就是代理沒開，先別起。

## 1. 起（一行）

```sh
$H new --kind fsm --kernel main --under $M --dept chores --name luna --model chatgpt-gpt-luna --fresh-each \
   --job ~/aos9/home/lib/aos9/hire/job-chore.md --boss $B --go
```

印出 `chores-luna` 與它的根 `R=$M/kernel/procs/chores-luna`；工位（它的 cwd）是 `~/aos9/run/main/desks/chores/luna/`。`--fresh-each`：每封信一段新對話（模型只看到這一輪，不會越做越大；筆記靠工位裡的 notes.md）。不帶 `--model`／`--llm` 會被拒絕（以前會一聲不吭接上假模型）。

## 2. 交一件活（寄信）

先把要它讀的檔**複製進它的工位**（它只讀得到你給的；寫也只寫得了工位）：

```sh
D=~/aos9/run/main/desks/chores/luna; R=$M/kernel/procs/chores-luna
mkdir -p $D/in && cp 某個檔 $D/in/log.txt
printf 'task: count the commits by the word before the first colon; write JSON {"word": count}\ninput: in/log.txt\noutput: out/log-count.json\n' \
  | $AOS req $B agent mail send --to $R --status REQUEST "count commit kinds"
```

信的 text 三行：`task:`（要做什麼，一兩句英文）、`input:`、`output:`（都是工位裡的相對路徑）。窗口（Claude Code）裡用 `mcp__aos__mail_send` 寄，`to` 填 `R`、`text` 填這三行。

## 3. 看做完沒

```sh
$AOS req $B agent mail ls --new          # 回信：DONE "done: out/log-count.json"，或 BLOCKED "cannot: ..." / "letter lacks: ..."
$AOS req $R agent status | head -1      # idle = 手上沒活；busy = 還在做
cat $D/out/log-count.json; tail -3 $D/notes.md
$AOS req $R agent history ls | tail      # 它叫了哪些工具（--fresh-each 時 history 仍然全留）
```

它分不出來的會寫在結果的 `unclear` 底下，或整件回 BLOCKED——**不會**（也不准）猜。結果對不對要你自己核：它會數錯。

## 4. 看用了多少 token

```sh
$AOS req $R agent tokens          # last <in> <out> ...（最後一次叫模型）；total <叫了幾次> <in> <out>
$AOS req $R agent tokens -j       # 同樣的數字，JSON
```

一件活用多少：交活前後各看一次 `total`，相減。

## 5. 收掉

```sh
$H fire $R --no-notes             # 停掉；工位、範本留著（同名 new --go 會把同一隻請回來）
```

不帶 `--no-notes` 時會先叫它整理筆記（多叫一次模型）。雜活工每件活都寫了 notes.md，所以用 `--no-notes` 就好。

## 注意

- 代理要開著；luna 是訂閱登入那條（免費），用量看 `agent tokens`，不是帳單。
- 一輪沒有步數上限：它要是繞圈會一直叫模型，看到 `busy` 很久不動就 `$AOS req $R agent ctl cancel`（丟掉手上那一輪；或 fire）。
- 換模型：`--model` 換成代理上有、白名單收的名字（預設 `chatgpt-`、`gpt-`、`deepseek-` 開頭）。
