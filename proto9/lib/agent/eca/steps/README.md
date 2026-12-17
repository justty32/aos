eca 畫面的「步」：Claude Code 每叫一次工具記一行，再翻成「這一步讀了、寫了、跑了、問了什麼」。只看、不擋，只有 Claude Code。

# lib/agent/eca/steps

← [lib](../../../README.md)｜規範：還沒有規範（eca 畫面掛的 hook 與看它的程式）

## 入口

- `eca-steps-hook`：`eca-steps-hook X`，hook 的 JSON 在 stdin（PreToolUse、PostToolUse、PostToolUseFailure）。由 `ecaa2a.steps_hooks` 掛進畫面的兩種 settings 檔（`matcher "*"`），不是人打的。什麼壞了都安靜退 0（退 2 會擋下那一步）。
- `eca-steps-view`：`eca-steps-view X`（或事件檔的路徑），把事件翻成 `X/eca/steps/view.jsonl`；`--stdout` 印出來不寫檔。同樣的事件翻出一樣的位元組，隨時可以再跑。退 0、2（用法錯或沒東西讀）。

## 模組

- `ecasteps.py`：`eca-steps-view` 的主體：把一步的前後兩行（照 session 與 `tool_use_id` 配對）翻成一行；檔案工具照表，Bash 交給下面幾支；讀不懂的那一步寫 unknown 與原因。
- `ecastepsrun.py`：一條 Bash 指令整條讀：切開、跟著 `cd` 走、逐個程式問 `ecastepsbash.py`，讀不完的標 partial。
- `ecastepsprep.py`：先準備：`{a,b}` 展開（一個字最多 64 個）、`xargs -I` 的字、`&` 送走的那段自成一層。
- `ecastepsbash.py`、`ecastepstable.py`、`ecastepsgit.py`、`ecastepsinterp.py`：一個程式讀寫什麼：一般程式照表，git 與 aos、直譯器（python、node、sh…）各一支。
- `ecashell.py`、`ecashellparse.py`、`ecashellword.py`：讀 bash 指令列（不是完整的 bash 解析器），分出「被當程式跑的字」與「資料」。
- `ecastepsmask.py`：記之前先遮像金鑰的字（見下面「遮金鑰」）。`guard/` 也用。

## 這夾自己的做法

- **檔**：都在 `X/eca/steps/`（0700，檔 0600）：`events.jsonl`（過 4 MiB 改名 `events.1.jsonl`、蓋掉舊的）、`.lock`（只鎖不寫，等 2 秒拿不到照寫、`seq` 為 null）、`view.jsonl` 與 `view.1.jsonl`（各 16 MiB，更舊的不翻）。有 `X/eca/steps/off` 就什麼都不記。
- **一行記什麼**：`seq`（從檔尾讀上一個加 1）、`at`、`hook`、session、`cwd`、工具名與 `tool_use_id`、遮過的 `tool_input`（JSON 超過 4 KiB 就截，記 `cut`、原長與 sha256）；工具後那行只說結束哪一步與 done／interrupted。從不記工具回的東西與環境變數。一行最多 8 KiB；stdin 讀到 32 MiB。
- **翻得快**：Bash 指令長過 64 Ki 字不翻；切出超過 256 個簡單指令的不逐個翻（partial）。
- 設定是開畫面時寫的：換版後要重開畫面才開始記。

## 遮金鑰

`ecastepsmask.MASKS` 照順序對 `tool_input` 每個字串做，寧可多遮；名字像金鑰的鍵整個值換 `***`。值自己的引號與 `=` 留著（`"x"` → `"***"`），翻出來的指令結構不變。只認得下面這些樣子（白名單），自由文字裡的金鑰遮不到：

- PEM 私鑰；網址裡的 `user:密碼@` 與單獨的 `token@`；查詢字串的 `key=`、`sig=`、`token=` 之類。
- 標頭 `Authorization:`、`Cookie:`、`*-Token:`、`*-Key:`；`Bearer`／`Basic` 後的字；不帶 Bearer 的 JWT。
- `NAME=value`（`*_TOKEN`、`*_KEY`、`*_SECRET`、`*PASSWORD*`…）整個值；`set NAME value`；JSON／YAML 的 `"token": …`。
- `.netrc` 與一行的 `password X`；`--password`、`--token`、`--cookie` 之類的選項；`curl -u` 冒號後、`-d`／`-F` 裡像金鑰的欄位。
- `mysql -p`、`docker login -p`、`zip -P`、`redis-cli -a`、`ssh-keygen -N`、`curl -b`；已知樣子 `sk-`、`ghp_`、`github_pat_`、`xoxb-`、`AKIA`、`AIza`、`glpat-`。
