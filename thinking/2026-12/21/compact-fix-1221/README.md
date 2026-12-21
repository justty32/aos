compact-fix-1221：他 12-21 說「派，照正規流程修 compact」；修 compact 的六件（總時限、自己叫自己卡死、compact 中 ctl resume 破獨佔、呼叫端逾時不是取消、wca 強制 compact 警告分三種、status 說到哪一段）＋ cut 改線性。

# compact-fix-1221

← [日索引](../README.md)

## 檔

| 檔 | 內容 |
|---|---|
| [01-核對.md](01-核對.md) | 逐條核對 wca 的調查。 |
| [02-給fable的匯總.md](02-給fable的匯總.md) | 給 fable 的問題與核對結果。 |
| [03-fable設計.md](03-fable設計.md) | fable 第一版設計：時限、自呼叫、獨佔與呼叫端逾時。 |
| [03b-fable設計續.md](03b-fable設計續.md) | 設計後半：status、wca 警告、規範與測試。 |
| [04-計畫.md](04-計畫.md) | 實作計畫前半：決定、規範與程式。 |
| [04b-計畫修訂.md](04b-計畫修訂.md) | 測試、施工順序、沒做的事與 v2、v3 修訂。 |
| [05-採納表.md](05-採納表.md) | Argon 審查意見的採納結果。 |
| [05a-argon原文.txt](05a-argon原文.txt) | Argon 審查原文。 |

## 做了什麼

- compact 用自己的 `self.compacting` 攔住 agent，不借 `ctl pause`；`ctl resume` 和 `ctl pause` 只改原本的暫停狀態，不動 compact 的獨佔。
- 接下請求就定好模型前的預算：`min(llm 時限, 300 s)`。用完還沒叫到模型就失敗，歷史不動，解除 compact 的攔阻，不改原本的暫停狀態。
- 從自己這一輪的工具、擋人的 hook 或 llm 呼叫來的請求，用 `SO_PEERCRED` 取得對端 PID，查它是否屬於這一輪的子行程（`RoundProcs`），是就立刻拒絕。
- 第二個 compact 會收到「已經在跑 N 秒」的回覆。
- 呼叫端走掉不會取消 compact；結果照樣送出事件，並在 `X/log` 記一行。
- status 多一行 `compacting: <段> since …`，說明現在到哪一段、從何時開始。
- wca 強制 compact 的警告分三種：已 compact、沒東西可 compact、失敗（附原因）；agent 正在停時不發警告。
- `wcllmtext.cut` 改用後綴和，把平方時間降成線性時間。

## 測試

- 新測試 `proto9/test/base/compact-hold.sh`：修後 89 過、0 不過；修前 39 過、36 不過。
- `audit-tails` 22 過、0 不過；`hook-robust` 23 過、0 不過；`agent-cli` 14 過、0 不過。
- 全套（HEAD 6b232a8b5 加上這次的檔）：2835 過、24 不過（負載約 10），不過的全是 fit 宣告探測的 2000 ms 逾時；負載約 1 時重跑 fit，1611 過、1 不過（2016 ms），跟 compact 無關。

## wca 報告核對

- 成立：1、2、3、4、5、5b、6、6b、7、7b、W。第 6 項的 600 s 是 `compact_idle`，不是 `compact_auto`。
- 部分成立、不做：8。不成立：2b。

## 還沒

- 等換版：活樹裝的還是舊的 compact。
- 中文規範（proto9/spec-zh，不進 git）用 `wf/tools/spec-zh` 另外補。
- 寫程式的 sonnet 除錯時用過一次 `pkill -f`（只碰到它自己暫存夾的測試行程），違反規矩，記在這裡。
