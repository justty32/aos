unfix-tail-1223：「不要訂死」留下的四處字收掉了：新名字他看得到的才問、llm kernel 的先來先送改稱預設、成本型別不用說好壞方向、attention 的順序改稱預設；只改字，程式沒動。

# unfix-tail-1223

← [12-23](../README.md)｜依據：[aos-teams/11](../../../../wf/workflows/dispatch/aos-teams/11-問他之前.md)、[agreed](../unfix-1223/agreed.md)、[他的裁決](../direction-1223/rulings.md)｜上一條：[unfix-do-1223](../unfix-do-1223/README.md)

| 項 | 現在怎麼寫 | 在哪 |
|---|---|---|
| 1 | 他會看到的新名字，審過之後先問他才用；他看不到的（內部識別字、線夾裡的檔名、測試名）不問 | [aos-teams/07/01](../../../../wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm/01-正統規劃流程.md)，指到 user.md |
| 2 | 送的順序由 kernel 選，先來先送是我們的預設，現在不改程式還不能換；不管什麼順序都答應的：還連著的呼叫者一定拿到回覆，或非 0 返回碼加原因；不答應多久之內輪到 | `proto9/spec/llm/kernel/main.md` 的 Queue |
| 3 | 頂上加一段 12-23 的註：型別只說兩個值哪個大，要壓低還是拉高由做決定的一方說；原文沒動 | [types.md](../../22/resource-futures-1222/types.md) |
| 4 | 順序是預設、還不能設；`wait` 當成 `refuse` 是 attention 自己現在的選擇；有哪幾條規則這一版固定，寬度、檔案大小、語言規則由節點自己的 `standard.json` 設 | `proto9/spec/agent/attention/standard.md` |

第 3 項找過 `proto9/spec/cost` 與 `wf/`：沒有哪頁重複「要說方向」；`cost/type` 本來就只答 `smaller`、`equal`、`bigger`、`incomparable`，不用改。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、在哪改 |
|---|---|---|---|
| llm kernel 送的順序 | 先來先送，`move_to` 可以搬一個等著的 | 還不能設（要改程式） | `llm queue` 看得到；規範 llm/kernel/main 的 Queue |
| 「還不能設」寫在規範頁還是實作頁 | 寫在規範頁那一條，實作頁 `impl/main.md` 沒動 | 窗口 | 同上 |
| 換了順序還算不算答應過的事 | 只答應「還連著就有回覆或原因」；不答應多久之內送出，頁上寫明 | 窗口 | 同上 |
| attention 的順序 | 照舊那六層 | 還不能設（要改程式） | 只有 `next` 給的那批看得到，`ls` 不照這個順序；standard.md 的 The order |
| attention 的規則能不能換 | 不能增減；選項 2 到 4 個、步驟 1 到 5 個也還不能設 | 規則還不能設；寬度、檔案大小、語言規則由節點自己的 `standard.json` | standard.md 的 Rejected: bad format |
| types.md 裡「better／worse」的舊字 | 不改原文，只在註裡說不算數了 | 窗口 | types.md 頂上 |

怎麼驗的：規範檢查器 `proto9/spec/spec/.exec proto9/spec` 過；`wf/tools/end-check` 只報 types.md 超過 8 KB（加註之前就超過，舊文件不拆）；另一隻沒參與的 opus 冷讀，找到七點，改了五點，兩點列在下面。

## 檢查還釘著舊順序（沒改，照規矩回報）

這幾支測試把預設當成每個實作都要守的；以後有人做別的順序，要先改它們：

- `proto9/spec/llm/kernel/test/queue.sh:37`：等著的呼叫不是先來先送就不過（`held queue is not FIFO`）。`test/queue.json` 把它列為 optional。`decl/` 的檢查沒有釘順序。
- `proto9/spec/agent/attention/test/standard.sh`：釘著 The order 的層次，也釘著 `then: wait` 要當成 `refuse`；不是 optional。

## 留給後面的

- 還有兩頁寫「fixed order」，跟新的說法對不上，不在這條線的範圍，沒動：`proto9/spec/agent/attention/readme.md:7`、`proto9/install/handbook/attention.md:7`。
- aos-teams/07/01 的 ① 還寫「新名字或新位置」要先審；新位置要不要也先問他，user.md 沒寫，沒動。
- 中文鏡像過時、沒重產：重產要叫模型（`wf/tools/spec-zh sync`，他要看時自己跑）。這兩條線碰過的：`spec/structure-impl.md`、`impl/std/limit/{main,ways,readme}.md`、`llm/kernel/main.md`、`agent/attention/standard.md`；全部的清單跑 `wf/tools/spec-zh status`（不叫模型）。
- attention 的題目規則（為什麼不能不訂死、一個選項一句後果）還沒寫進 `standard.md`，是後面那件大的。
- `aos-teams/11-問他之前.md` 在工作樹裡不見了（HEAD 還有，沒有人 claim，這條線開工前就這樣）；沒動它，窗口看要不要還原。
