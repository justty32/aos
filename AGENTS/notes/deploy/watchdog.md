這份講公司 WSL 上看門狗 `aos-watch` 現在看什麼、壞了會怎樣、怎麼停與怎麼加（12-23 09:02 起在跑；家機沒有）。

← [入口](index.md)｜涵蓋：看門狗

- **是什麼**：跑一次就結束的指令；cron 每分鐘對每個 kernel 跑一遍，帶 `--act`（不帶就只回報）。它不是 proc，只看那個 kernel 的直接下層。
- **政策檔**在 `~/aos/watch/`。當初的計畫見 [plan.md](../../../thinking/2026-12/22/watch-live-prep-1222/plan.md)（政策清單已舊）。

| 檔 | kernel | 看誰 |
|---|---|---|
| `root.json` | root | user |
| `llms.json` | llms | api-proxy、api-local、eca-kernel（沒回應只通知） |
| `peer.json` | peer | manjaro |
| `repo-aos.json` | repo-aos | chores |

- **崩了**（自己停掉、退出碼非 0）：重起（政策寫 `"restart": "never"` 的只寄信，見「加一支」）。重起成功不寄信。被 kill 或正常結束的不動。
  - kernel 被硬殺再起時認回來的 proc，之後自己結束就讀不到退出碼：線 code-tails-1223（12-23）之後的版本當成崩了，照樣重起（他裁的）。用 `kernel kill`、`ctl stop` 停掉的不動（要在它的 kernel 活著時停；kernel 不在時停的，kernel 回來會照常起它）；沒有 `state` 檔的普通程式認不出是不是好好停的，一律當成崩了。
- **沒回應**（起來超過 60 秒、連三次探不到，每次至少隔 30 秒）：寄信，並 kill 再起；`agent/status` 顯示回合還沒過期限就不重起。
- **額度**：600 秒內最多起 3 次（間隔 0、30、120 秒），用完記 `gave_up`、寄信、不再起。
- **只剩背景工作**：agent 還沒回到 `idle`、只剩背景工作超過 5 分鐘（`timing.background_sec`，秒），寄一封 `background`，好了寄 `recovered`；不起、不停任何東西。這時答覆還沒送出。新版本講完就交答案、CLI 留著跑背景，status 是 `idle` 加一行 `background:`，那是正常的，不寄；所以這封信只在舊版本或出錯時才會來。信末那段話可用政策檔的 `advice.background` 換掉。
  - 只看政策檔裡列的 proc：幹活的 agent 現在沒列，要看它們由窗口加進去。
  - 要換到有線 eca-bg-fix-1223 改動的版本才有。
- **政策檔每支可另外寫**（都不寫就跟上面一樣；值寫錯整份不跑，退出碼 2；要換到有線 hr8-small-agent-1224 改動的版本）：
  - `"not_woken": "start"`：kernel 重起後叫不醒的，過寬限時間改成照崩了的額度起它（起成不寄信，額度用完寄 `gave_up`）。預設 `notify`（只寄信）。跟 `restart: never` 一起寫會被拒。起失敗時，kernel 回的原因寫在輸出那行和信裡。
  - `"level": "high|normal|low"`：走 attention 通知時這支的急迫度，預設 `high`。
  - `"run": ["/絕對路徑/程式", "參數"…]`：帶 `--act` 時，這支一出事就跑一次（含看門狗自己重起的），同一件事不重跑；不經 shell，env 有 `AOS_WATCH_KERNEL`、`AOS_WATCH_PROC`、`AOS_WATCH_WHAT`，最多 30 秒，退出碼和最後一行寫進 detail。
- **`kernel add` 收進來的 proc**：照樣用 `state` 探；連 3 次沒回應寄一封 `unresponsive`（說明 kernel 起不了它），好了寄 `recovered`；看門狗不 kill 也不起它，要它自己起來就寫 `run`。（這是預設行為的改變：以前一律不管。）
- **信**寄給 alt，標題 `aos-watch: <id> <狀況>`；好了再寄一封 `recovered`。換版後講 alt 自己的信改寄給 [alt-backup](alt-backup.md)（另一份政策檔 `alt.json`），講 alt-backup 的寄給 alt。proc 不見、回合逾期、`waiting:`、`parked:` 只寄信。
- **沒看的**：root 底下的 kernel 本身（llms、peer 等）、duet、webchat-maigpt、幹活的 agent 與窗口。
  - litellm :4000 也不看：它是 user unit `llm-proxy-4000.service`（api-proxy 管），失敗由 systemd 重起。
- **暫停**：`touch /mnt/c/code/aos/autostart/pause`（`aos-autostart` 也一起停）；只停看門狗就把 `crontab` 那幾行註解掉。
- **加一支**：在它直屬 kernel 的政策檔 `procs` 加一項；沒有政策檔的 kernel 要新寫一份並加一行 crontab。
  - 幹活的 agent 只要通知：`"<id>": {"restart": "never", "unresponsive": "notify"}`。崩了、沒回應都只寄信（被 kill、正常結束的不寄），不起也不 kill；崩了那封信裡有起它的指令。要換到有線 watch-agents-1223 改動的版本才能寫。
  - `never` 配 `"unresponsive": "restart"` 會被拒，而且**整份政策檔都不跑**（退出碼 2，錯誤在 `watch.log`），所以要先試跑。
  - 先不帶 `--act` 跑 `aos-watch <K> <政策檔>`，每支都要是 `ok`。改活樹上的政策是窗口的事。
- **`gave_up` 之後**：手動 `aos req <K> kernel start <id>`；它跑起來後，下一輪自己解掉記號。
- **kernel 重起後叫不醒**（檔不見、設定壞了，或舊行程還在）：過寬限時間（60 秒）寄一封 `not_woken`，預設不自己起（他 12-23 裁「甲：只寄信」；要起的寫 `"not_woken": "start"`）。修好後手動 `kernel start`。
- **狀態檔壞了**：搬成 `<狀態檔>.bad`、寄一封信、從空的重來（起過幾次、`gave_up` 都忘了）；`watch.log` 每輪說一行，刪掉 `.bad` 才停。
- **信寄不出去**：每輪寫一行 `! …` 到 stderr，也就是 `watch.log`。
  - 這三條都要換到 12-23 線 review-1223 之後的版本才有。
- **看狀態**：`aos-top <K> --watch <政策檔>.state.json`；換到 12-23 線 code-tails-1223 之後的版本，直接打 `aos-top` 就有 WATCH 欄（`~/aos/watch` 整夾一起看，換地方用 `--watch <夾>` 或 `$AOS_WATCH_DIR`）：`-` 沒在看、`1/3 tries` 用掉的次數、`gave_up` 鎖住了，括號是多久前看的；指令本身的錯誤在 `~/aos/watch/watch.log`。
