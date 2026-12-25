---
name: reorganize-live-tree
description: 在活樹上搬、改名、收攏 proc
walked: 2026-12-23 git log 31e385925
---

# 09-整理活樹：搬、改名、收攏 proc

← [dev-env](../../notes/deploy/index.md)

這頁是窗口在活樹上搬 proc、改名、把幾個 proc 收進一個 kernel 時照做的清單。計畫與試驗紀錄在 [tree-tidy-1223](../../../thinking/2026-12/23/tree-tidy-1223/03-plan.md)。下面 KO、KN 是舊的與新的 kernel，OLD 是 `KO/kernel/procs/a`，NEW 是 `KN/kernel/procs/b`。

## 有工具時

先跑 `AGENTS/tools/tidy/aos-mv --dry --stop OLD NEW` 看它要做什麼，沒問題再拿掉 `--dry` 跑一次。之後照下面第 8 到 11 步做工具不代做的事。

agent 一直有信、等不到空檔時，`aos req OLD agent ctl pause -t 600` 先讓它不再開新的一輪（信照收），再搬；搬完起來就不是暫停的。`agent status` 還有 `round:` 那行，表示停在一輪中間，搬了那一輪會停下，到新位置用 `agent ctl retry` 接著跑。決定不搬就 `agent ctl resume`。

只想知道有誰寫著某個位置：`AGENTS/tools/tidy/aos-refs OLD`（只讀）。每行是類別、`do`、proc 根、檔與鍵、說明；`do` 是 `yes` 的 `--do` 會改（只有 llm 行與連結），`no` 的要手改，`none` 的不用管。

## 固定連結（`kernel/srv/`）

很多 agent 與工具會叫的 proc（`eca-kernel`、`api-proxy`、`api-local`），在根的 `kernel/srv/<名字>` 有一條符號連結，寫位置的人都寫這條。搬 proc 時 llm 行不動，只改連結。

- 編 `<根>/kernel/links.json`：一個 JSON 物件，每項是 `"<放連結的地方>": "<指到哪>"`，都相對於那個 kernel 或寫絕對路徑。例：`{"kernel/srv/api-proxy": "kernel/procs/llms/kernel/procs/api-proxy"}`。
- 跑 `aos-link <根>`：照檔案建或改指，每個變動印一行。`aos-link --check <根>` 不改東西，列出每條連結與那頭的回應。`aos-boot` 每次起樹會跑一次。
- 子樹在自己的 kernel 放自己的 `links.json`。`aos-link` 不刪東西：不要的連結，從檔案拿掉那一項，再手刪連結。
- 改指之後，新的呼叫馬上走新的；已經拿著 eca 名額的，等舊的停了會自己到新的那邊重拿。**還在排隊等名額的不會跟過去**，所以搬 eca-kernel 要等 `waiting 0`。
- 關在沙盒裡的 proc（`--ns`）：清單要寫連結底下的 `.sock`；連結改指後要重起它。
- 把 llm 行改寫成連結：`AGENTS/tools/tidy/aos-refs <proc 的位置> --to <根>/kernel/srv/<名字> --do`；兩個位置對調就是退回。
- 第一次改 llm 行的整套指令（公司、家機）：[tree-links-1223/runbook](../../../thinking/2026-12/23/tree-links-1223/runbook.md)。

## 手做

```sh
aos=~/aos/home/bin/aos; KO=...; a=...; KN=...; b=...; OLD=$KO/kernel/procs/$a; NEW=$KN/kernel/procs/$b
```

1. 你自己不能是 `a`，也不能在它底下。要開新的群組：`$aos req <上層> kernel exec --name <群組> ~/aos/home/src/kernel`。
2. 查誰寫著它：`AGENTS/tools/tidy/aos-refs $OLD`。它看樹裡、crontab、`~/aos/watch`、`~/aos/peer`、幾個 repo 與正在跑的行程。沒有工具時：`grep -rlF "$OLD" <根> --include={save,registry,list,window,conf}.json`、`crontab -l`、`ls -l ~/aos/peer`。
3. 確認它閒著：`$aos req $OLD agent status`。停掉它會關掉它開著的畫面，先問誰在用。eca-kernel 要等 `$aos req $OLD eca-kernel queue` 顯示 `waiting 0`。port 要先看 `$aos exec $OLD/peer status`，沒有同步在跑。
4. 記下啟動的條件：`$KO/kernel/registry.json` 裡 `a` 那一項的 target、cwd、env、log、nsopt（秘密值不要貼進 log）。比對兩個 kernel 的 `kernel/ns.json`。
5. 搬。下面每一行都要前一行成功才做：
   ```sh
   $aos req $KO kernel ls -l      # `a` running: the next line; stopped already: skip it
   $aos req $KO kernel kill $a    # an error: stop here, something is still alive
   T=$KN/kernel/procs/$b.mv; I=$(stat -c %i $OLD)
   $aos req $KN kernel exec --stopped --staging --name $b.mv [--cwd D] [--log log] [--env N=V]... [--ns F]... <target>
   python3 -c 'import os,sys; os.rename(*sys.argv[1:])' $OLD $T    # never cp or mv: they may copy, and a stopped copy still takes letters
   [ ! -e $OLD ] && [ ! -L $OLD ] && [ "$(stat -c %i $T)" = "$I" ] && $aos req $KO kernel rm --kill $a    # the entry only
   $aos req $KN kernel rename $b.mv $b
   ln -sfn <new> <each link to it>      # hand-made links only; the ones links.json names: step 6
   $aos req $KN kernel start $b
   ```
   `rm --kill` 會把那個名字的資料夾連裡面全部刪掉。中途斷掉或出錯時，**先不要清**：用 `ls -A $OLD $T` 看內容在哪邊，再從第一個沒做完的那行接著做。只有改名失敗、`$OLD` 還在而 `$T` 是空的時候，才可以 `$aos req $KN kernel rm --kill $b.mv`，再把 `a` 啟動。
6. 改指向（`links.json` 有寫到它的，先改那個檔、跑 `aos-link <根>`，寫著連結的就都好了）：`AGENTS/tools/tidy/aos-refs $OLD --to $NEW` 先看，再 `AGENTS/tools/tidy/aos-refs $OLD --to $NEW --do`。停著的 agent 它會列出名字，啟動後再跑一次。其餘 `do` 是 `no` 的照每行說明手改。
7. 要改某個 proc 的 env 值：照第 5 步先搬到暫時的名字（帶新的 `--env`），再搬回來。
8. 看門狗：改政策檔（用 proc 名當鍵）與 crontab，不然它會報 `missing`。見 [08-看門狗](../../notes/deploy/watchdog.md)。
9. 通知會寫信給它的 agent。舊信裡的位置不會被改寫。
10. 檢查：`$aos req $NEW state` 有回應，寄一封信能收到。還開著的畫面仍寫著舊的 eca-kernel，要重開。
11. 刪掉空了的 kernel 或舊的 proc（`rm --kill`）：先問使用者。

## 復原

用工具搬的：`AGENTS/tools/tidy/aos-mv $NEW $OLD`。只要把指向改回去：`AGENTS/tools/tidy/aos-refs $NEW --to $OLD --do`。手搬的就照第 5 步反方向做一次，再跑後面這一行。
