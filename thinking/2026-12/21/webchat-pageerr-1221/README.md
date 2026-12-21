webchat-pageerr-1221：MaiGPT 跳「請求出錯，請稍後重試。」卻被報成「too long?」——頁面腳本改成看得到頁面提示（寄 comp-wsl 0.3.13）；W 不再把頁面拒收的訊息記成已送出；gap 改從上一件做完起算、MaiGPT 設 5 秒（他裁）。

# webchat-pageerr-1221

← [日索引](../README.md)｜alt 派，12-21

## 問題

wca `test` 經 webchat W 與 MaiGPT 頁面腳本（0.3.12）連續幾輪後（含一次 compact 把約 97k 字貼進 throwaway），頁面跳「請求出錯，請稍後重試。」，那一輪失敗：「…no new question showed up within 11 s after sending (4930 chars; too long for the page?)」；同天又一次（24177 字，17 s）。他猜是太頻繁被限流。

## 結論

- 是不是限流證明不了：活的 W 與 `test` 沒帶 `--log`，沒有時間紀錄。長度不是原因（頁面沒 maxlength，30 萬字送過）。
- 腳本沒在看頁面的提示框，「too long?」是猜的字。改法寄 comp-wsl（0.3.13，碼仍是 notsent＝1，不開新碼）。
- W 把拒收的新對話記成 `rm-by-hand` 並算進 `max_sessions`，拒收 8 次後新對話全回 5：已修。
- gap 從「交給分頁」起算，running 1 時等於沒作用：改成從上一件做完起算；他裁 5 秒（MaiGPT 的 conf 由 comp-wsl 改），不退避、不自動重試。

## 檔

| 檔 | 內容 |
|---|---|
| [01-plan.md](01-plan.md) | 事實匯總、四題的答、要做的、審查採納表、他裁的、之後再排的三項 |
| [02-letter.md](02-letter.md) | 寄給 comp-wsl 的信（n=283 問題與假頁測項；n=284 gap 5） |
| [03-letter-code.md](03-letter-code.md) | n=283 裡 0.3.13 的改法原文 |

## 經過

- 兩隻 sonnet 收料（頁面側；W 側與活的狀態，唯讀）；opus 匯總、寫計畫與信；不請 fable（偵測是機械修補，節奏是方向題、交他裁）；沒參與的 opus 審計畫與信，九條全採納（表在 01）。
- 兩隻 sonnet 施工：W 的帳（`wcsession.py`）、spec 碼 1／7 的原因、gap 從做完起算（`wcpage.py`、`wcsend.py`、`wcconf.py` 檔頭、`main-queue.md`），`p-webchat.sh` 加 6 項。
- comp-wsl 已交：`d090642`（maigpt.user.js 0.3.13，假頁 11 情境全過，真頁面沒跑）、`c9c5bd7`（conf gap 2→5）；另見它的 `445bdee`（wca-maigpt system.md 補了頁面沙盒與掛載入口兩句，涵蓋「之後再排」的 2、4 一部分，不是本線派的）。
- aos 交件 `345ddf95c`。
- 驗：暫存安裝 `~/aos/scratch/webchat-pageerr-1221/home4` 上 `p-webchat.sh` 21 過 0 不過（修前新項不過）；`test/run --only audit-misc webchat-http check` 過。
