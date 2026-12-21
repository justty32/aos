agent-clear-1221：他 12-21 要 `agent clear`、`history rm --all`、範圍寫法（含負數）寫進說明、`agent listen` 不給 id；走正規流程（蒐集、fable 設計、Argon 審、施工）。

# agent-clear-1221

← [日索引](../README.md)

## 他的原話（12-21）

- 「然後我發現竟然沒有aos agent clear，然後aos agent history rm，竟然沒有rm --all。派正規流程去做」
- 「rm的操作說明也沒有說可以用x-y的方式。也沒說可以用負數」
- 「agent listen這塊，如果後面沒接東西，那就是默認從最早的回覆開始」

## 檔

| 檔 | 是什麼 |
|---|---|
| [01-facts.md](01-facts.md) | 給 fable 的匯總一：history、回合、eca |
| [02-facts-range-listen.md](02-facts-range-listen.md) | 給 fable 的匯總二：範圍寫法、listen |
| [03-design.md](03-design.md) | fable 的設計（濃縮） |
| [04-plan.md](04-plan.md) | 實作計畫 |
| [04-plan-reviews.md](04-plan-reviews.md) | 計畫照 fable 兩輪審改的部分 |
| [05-adoption.md](05-adoption.md) | Argon 的審與採納表 |
| [06-argon.md](06-argon.md) | Argon 的原文 |
| [07-listen-待裁.md](07-listen-待裁.md) | listen 不給 id：三個選項，等他選 |

他同日另說：「summarize這塊地操作方式，他的說明麻煩寫清楚一點」「不用這麼詳細。把range的格式講清楚就好」「然後他的一些基礎作用簡單一句話講好」「stdin給，要說當我沒給的時候，他會不會卡住」。

## 進度

- sonnet 蒐集 → opus 匯總 → fable 設計 → opus 計畫（fable 審兩輪）→ Argon 審（`agent ask`，全採納）→ sonnet 施工。
- listen 不給 id 有三種讀法，等他選（07）；其餘照做。
- 驗：scratch（git archive 加疊自己的檔）上新測試 history-clear 108 過、eca-clear 30 過；全套 2374 過 57 不過，57 全在 fit：56 格是 decl 檢查 2000 ms 逾時（機器負載 35～47，別的線在跑），1 格是 port-badkept 的 timer 夾具；新加的 decl 檢查在各格都沒失敗；HEAD 原樣的複本也同樣逾時（測試 sonnet 對照過）。新 decl 檢查在負載 34 下各約 1～1.3 秒。
- 沒做：listen 不給 id（等他選）；`proto9/test/README.md` 的 history-clear 那列（交件時被 audit-tails2-1221 claim 著，記進進度）。
