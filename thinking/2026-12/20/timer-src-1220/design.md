The design of line timer-src-1220: where the timer file sits in a source folder, its keys, and how it meets the timers added by hand.

# 定了什麼（照前例，不是新方向）

← [timer-src-1220](README.md)

- 檔：`S/agent/timer/timers.json`（S＝`kernel exec <S>` 的那個 source folder）。前例：`S/eca/claude/hooks.json`（子領域自己的夾、複數名加 `.json`、每次起來讀）；實例那邊的清單本來就在 `X/agent/timer/list.json`。不放 `S/agent/timers`，免得撞上 `S/agent/` 單檔設定的 `N > N.json > N.md…` 找法。
- 格式：一個 JSON 物件，鍵＝timer 名（同 `add --name`），值＝物件。必要只有 `"run"`（目標與 argv，照 req「Written in a file」：一行字串或字串陣列，相對路徑從 `S/agent/timer/` 算）與排程 `"every"`／`"after"`／`"at"`（同 `add` 的旗標）；可選 `"missed"`、`"timeout"`、`"stdin"`；其他鍵隨便寫、不看。
- 何時生效：timer 每次起來（agent 每次 start、wake；timer proc 當掉重起也算），在 ready 之前照檔「按名字」套一次。前例 systemd：改了 unit 檔，下次 reload／重起才算；cron 是改檔就生效，但我們的 timer 已有「起來前先 ready」的關口，放在那最小。所以「改檔就改鐘」＝下次起來。
- 跟手加的怎麼共存：
  - 檔裡的名字、清單裡已有同名「來自檔」且定義一樣 → 原封不動（網格、補跑、上次返回碼都留著）。
  - 定義變了，或同名的是手加的 → 換成檔裡的（手加被換掉寫一行 log）。
  - 清單裡「來自檔」但檔裡沒了（或那條寫壞了）→ 移掉。
  - 其他手加的照留。執行中 `rm` 掉檔裡的鐘，只到下次起來。
  - 檔不在＝沒有來自檔的鐘；檔在但讀不成 JSON 物件 → 清單一個都不動，status 一行警告；某條加不進去 → 跳過、status 一行警告（檔、名、原因）。
- 這是 agent「Carry on from the instance」唯一的例外，規範兩頭都寫了。
- 看得出誰來自檔：`ls -j` 多一個 `"source": true|false`（文字版 `ls` 的六欄不變）；`list.json` 裡來自檔的那筆存它的定義在 `"source"`。

新的對外名字（照前例選的，列給窗口）：`S/agent/timer/timers.json`、其中的鍵 `"run"`（其餘鍵沿用 `add` 旗標與 `ls -j` 的名字：`every`、`after`、`at`、`missed`、`timeout`、`stdin`）、`ls -j` 的 `"source"`。
