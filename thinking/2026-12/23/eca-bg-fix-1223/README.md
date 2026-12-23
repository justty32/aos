把他對 eca-bg-1223 的「三題都甲」做進程式與規範：先墊一層（看得到只剩背景工作、提醒、系統提示）、畫面忙時不算那 30 秒，再做「講完就交答案、插話留著、背景照跑」。

# eca-bg-fix-1223

← [12-23](../README.md)｜調查與裁定：[eca-bg-1223](../eca-bg-1223/README.md)「他裁的」

各段的 commit 雜湊用 `git log --grep eca-bg-fix-1223` 查。

## 第 1 段：小的

- **題三（忙的時候不算 30 秒）**：「忙」只看得到兩件事，都來自畫面裡 CLI 的 hook。一是有一輪在跑（`X/eca/busy`，超過 3 小時的不算）；二是在壓縮（新記號 `X/eca/a2a/compacting`，PreCompact 放、PostCompact 或下一個 hook 拿掉，超過 600 秒不算，因為壓縮失敗沒有 hook）。忙的時候暫停計時，不重算。
  - 順帶改一處：壓縮後 CLI 會再跑一次 SessionStart，原本會把「有一輪在跑」拿掉，剩下半輪看起來像閒著；現在這種不拿。
  - 看不到的：人打的 `/xxx` 指令（不是一輪、也不是壓縮）算閒著。
- **題二（先墊一層）**：`agent status` 多一行 `background: only background work left since <UTC>: <n> (…)`；看門狗過 5 分鐘寄一封信，不動任何東西（政策檔 `timing.background_sec`、`advice.background` 可改）；eca 的系統提示加一條「不要等不一定會發生的事，用 aos timer 然後結束這一輪」。
- **不用裁的**：`claude/keep.md` 那句更正；停下的原因最多留 800 字，太長就去掉中間，結尾的「該怎麼辦」留著。

自己定的：規範原地改字、不開新位址（他裁的就是改這幾句，沒有哪個現成的位址帶版號，也沒有物件記著自己合不合）。改到的頁，json 檢查改成可執行檔。

## 第 2 段：講完就交答案（題一）

設計 [design.md](design.md)、[design-detail.md](design-detail.md)（Fable），步驟、Argon 審查的採納表、他裁的「背景做完後講的話」都在 [plan.md](plan.md)。

- 第 1 步：沒有畫面的一輪改由一個小行程（keeper）抓著 CLI，行為不變。順帶好處：agent 被硬殺時 CLI 不再留成孤兒。
- 第 2 步：agent 看得到、收得掉留著的 CLI（`eca close`、停、重起、取消、逾時）；它還在時 `eca open`、`agent clear`、`agent compact` 會拒絕並說在跑什麼。這一步還沒有東西會留著。
- 第 3 步：講完就交答案，還有背景工作 CLI 就留著，下一輪直接進同一個 CLI；沒有就照舊結束。新規範頁 `proto9/spec/agent/eca/background.md`。背景做完後 CLI 自己講的話進歷史、發 `background_done`、X/log 留一行（他裁的：「甲 記進歷史＋發事件」）。
- 第 4 步：看門狗只在 agent 不是 `idle` 時才報 `background`；系統提示說明答案先交、之後講的話沒人收到，有人在等就寄信。

真的 haiku 跑了兩次：

- 直接對 CLI：背景清單在開工作時就報，早於答案；CLI 自己那一輪的結果不帶 `user_message_uuids`；那一輪中送進去的話會併進去，結果就帶著它。
- 經過 aos（暫存安裝）：背景 `sleep 40` 還在跑，3 秒交出答案；第二句不到 1 秒由同一個 CLI 答；`eca open` 與 `compact` 拒絕；做完後講的話進了歷史、事件一次，CLI 與夾都收掉；再問一句，新的 CLI 記得前面。

沒處理的：

- CLI 自己那一輪裡若正在前景 `sleep`，這時進去的話要等那一步（最久 600 秒）。
- `ctl cancel` 一個短的回合，也會停掉更早留下的背景工作。
- CLI 已經在收尾時來的下一輪，先等它最多 10 秒，再收掉它、另起一個。
- 開著 `AOS_ECA_STAY=0` 就回到舊行為。
