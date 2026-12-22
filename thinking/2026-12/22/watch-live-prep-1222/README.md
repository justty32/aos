watch-live-prep-1222：準備把看門狗 aos-watch 放上公司活樹：現在裝的 6a1836288 還沒有它，要下次換版；寫好窗口照做的步驟（主機 crontab 每分鐘跑兩輪、政策檔、先試跑報告模式、怎麼停）、要顧的六個服務與不能自動重起的、風險與五題待他裁；沒裝、沒動活樹。

# watch-live-prep-1222

← [12-22](../README.md)

## 結論

- 現在裝的 `6a1836288` 沒有 aos-watch，也缺判斷服務為什麼停的資料。等下次換版，先試跑確認，不拿活樹上的服務試重起。
- aos-watch 不是 proc；由主機的 crontab 每分鐘跑兩輪，頂層 kernel 和 repo-aos 各一輪，只看各自直屬的服務。
- 顧六個：llm-proxy、llm-local、eca-kernel、peer-manjaro、user、chores。它們自己掛掉時可以重起；收到通知的是 alt。
- llm-local 和 eca-kernel 沒有 agent 狀態可判斷手上有沒有工作，llm-proxy 也看不到代轉的模型呼叫，所以這三個只要還沒掛掉、只是沒回應，就只寄信，不重起。
- 不自動重起 kernel、窗口、工作 agent、litellm 或同事的 qwen4；這台沒有 tg，mosquitto 不歸 aos 管，meweb 則跟著 user 起，不單獨顧。

## 要他裁的

- D1：不開、先跑一週只報告不寄信，或試跑確認後直接開 `--act`（推薦）。要顧的服務已經選過：掛掉才用重起處理；上面三個只是沒回應就只寄信，另三個才按有沒有一輪正在跑來判斷能不能重起。
- D2：政策、狀態和錯誤記錄都放 `~/aos/watch/`（推薦），或把政策放進 `~/repo/aos-comp-wsl/watch/`，狀態和錯誤記錄仍放 `~/aos/watch/`。兩種都要先准開 `~/aos/watch/`。
- D3：讓 user 自動重起（推薦），meweb 也會回來，但他的畫面會重起；不想自動重起就先不列 user。
- D4：照這六個（推薦），或指定要加、要拿掉哪個。
- D5：要不要另做「掛掉也只寄信，永不重起」？先不做（推薦）；現在不能讓列入的服務掛掉時只寄信。

## 他裁的（12-22 在 alt 畫面）

- D1：試跑沒問題就直接加 `--act`。
- D2：新開 `~/aos/watch/` 放政策檔與紀錄。
- D3：user 掛了要自動重起（連 meweb）。
- D4：就這六個。
- D5（另做「永不重起」）他沒選，照推薦先不做。
- 下次換版後由窗口照 plan.md 上線。

## 檔

[plan.md](plan.md)：給 alt 照做的換版檢查、兩份政策、試跑、排程、停用和風險。

## 他的話

- 12-22 在 alt 畫面選「看門狗上活樹前的準備」。
- agent-ops 的 U2：只顧共用服務（llm-proxy、llm-local、eca-kernel、peer、chores、user），不顧工作 agent。
