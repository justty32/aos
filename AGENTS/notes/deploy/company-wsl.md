# 公司那台（WSL）特有的：帳號與監看門檻

← [入口](../../skills/dispatch/team-card.md)

隊形與權限邊界是跨機通用的，在[入口](../../skills/dispatch/team-card.md)；這裡只記公司這台特有的。活樹現況與任務書必貼的硬規則在 [06](../../skills/dispatch/hard-rules.md)。

## WSL 的 claude：另一個帳號

`~/.local/bin/claude`（Claude Code 2.1.318）登入的是**另一個帳號**（公司帳號），跟頂層不同額度。`claude -p --model claude-opus-5-5 '…' </dev/null` 實測可用；權限用 `--permission-mode acceptEdits`＋`--allowedTools` 列需要的工具，不加全繞過權限的旗標（[入口](../../skills/dispatch/team-card.md)「權限邊界」）。現在的隊形裡它不是常設隊員，只在下一節那種情況用。

坑：`claude -p` 的 `--allowedTools` 會吃掉後面所有參數：提示要放在 `-p` 後第一個，工具清單用逗號串成一個參數。

## fable 走 WSL claude：使用者說了才走

使用者 11-06：「喔不，呃，不要"一律"，就，依據實際情況吧，我說走wsl claude 才走。因為wsl claude是公司帳號的。」同場：「這只是在公司這邊才這樣做。」談額度：「額度消耗的有一點快，我稍微有點憂心...不過重點在於只要不開fable，只靠opus那其實還是很充裕」

所以：**預設開 Claude Code 自家的 fable subagent**（盡量少開，fable 吃額度快、opus 很充裕）；**使用者明說「走 wsl claude」那次才改走 WSL**——WSL 的 claude 是公司帳號。走法：`claude -p '<提示>' --model claude-fable-5-1 --permission-mode acceptEdits --allowedTools '<工具,逗號連>' </dev/null`（實測可用），提示裡照樣要它先讀知識庫入口與 AGENTS/ 規矩（入口「讀規矩」）；規劃用的材料只用 opus 備好的匯總、不廣讀 repo；超過 10 分鐘的在 WSL 內 `setsid nohup … > log 2>&1 &` 脫離、等 log。

## 監看門檻

每 30 秒看一次，超門檻才通知；程序數依下段情境判定。load 指 `/proc/loadavg` 第一欄（1 分鐘平均），記憶體同看 WSL `MemAvailable` 與 Windows `Available MBytes`。WSL 取法：

```
cat /proc/loadavg; grep MemAvailable /proc/meminfo; pgrep -fc '(^|/)claude -p'
```

`pgrep -f` 仍可能算到帶相同字串的 wrapper；數字異常時核對實際程序，不直接按計數砍程序。只算 agent 的 CLI，不動使用者自己的程序。各線的 eca（畫面裡的 claude）不是用 `-p` 起的，上面那條數不到，另用 `pgrep -u "$USER" -af claude` 列出來對。

## 效能上限（11-06 實測）

**授權**（使用者 11-06 早）：「效能監看這塊我們今天測一整天看看狀況，然後訂下一個標準，設定在公司這邊能最多開幾個。」閒著上限已裁，其餘代定。

使用者原話（11-06；上午一句一併保留，提醒公司工作優先）：

> 13:40：「分不乾淨沒關係，我在公司就是一邊做我的事情，你這邊就是附帶」
>
> 14:30：「我現在沒在處理別的事。都用cli吧」
>
> 15:55：「沒關係的，可以加開，我現在沒在幹嘛。」
>
> 上午：「那幾個高loading是我在處理公司的事情，很重要，別動。」

**以下是全機 agent CLI 程序合計，不是每條線的額度。**會佔 CLI 程序的是各線的 eca 與另開的 `claude -p`；claude 長時間大量並開沒驗證過。sol 的 agent-fsm 身不是 CLI 程序（家機實測很小，見 [sol-crew「rlimit 實測與腦額度」](../team/sol-crew.md)），在這台還沒量過。

- **使用者在做事：最多 3 個；不確定有沒有在忙，也用 3 個。**3 是保守暫定，不能把公司工作的高載怪給 agent。
- **使用者明說閒著：最多 8 個（11-07 使用者裁定 sol 審查 #32）；超過 8 個不訂上限：資料不足。**每 CLI 約 300 MiB 是粗估，不能據此推上限。
- **有 C++ 建置：CLI 暫定最多 2 個，建置一次一個、`-j2`。**用 `flock /tmp/aos-build.lock nice -n 15 python3 install.py -j 2`（只重編一支：`flock /tmp/aos-build.lock nice -n 15 make -C <proto8>/cpp -j2 BINDIR=<proto8>/bin aos-exec`）。2 個加建置的餘裕未獨立驗證。在哪裡編照 [06](../../skills/dispatch/hard-rules.md) 硬規則第 5 條（不在 repo 裡 build）。
- **`git gc`、全庫大正則搜尋也當重操作：`nice -n 15`、一次一個，與建置共用同一把鎖，不能重疊；搜尋先限路徑、範圍。**重操作併發資料不足，暫定 1。

**警報與處理（保守暫定，不是實測失速點）：**

- **load：做事／狀態未知時＞6.5，閒著時＞8，就停止加開、延後 agent 重操作。**這台 WSL 8 核。高 load 可能是公司工作，**不動使用者程序**。
- **記憶體：WSL 或 Windows 任一可用＜3 GiB 就警報、停止加開。**Windows 換算為＜3072 MiB；不能只看 WSL（11-06 Windows 曾到 1.24 GiB）。兩邊的 3 GiB 都是保守暫定。
- **Windows CPU＞95% 連續 3 筆也停止加開；CLI 超過當時 3／8（建置時 2）的上限就收斂。**回到門檻內再逐個開；不自動砍程序。

資料：`/mnt/c/Users/WG-Guanyu/aos-perf/{wsl,win}-2026-11-06.csv`。CPU 看 Windows 整機值；WSL 的 CLI CPU 是生命週期平均加總，不能當瞬時 CPU。

**保險絲：之後跑高佔用工作時再做。**使用者 11-06 原話「除此之外你看看要不要設立一個保險絲，在佔用達到95%的時候砍掉東西。現在先不用，因為老實說單跑agent做文字處理，不太可能達到這種狀況。等之後我們有要跑高占用的東西的時候再來做」。
