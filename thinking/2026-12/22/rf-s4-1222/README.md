rf-s4-1222：資源框架 rf-plan-1222 第 4 步。先把宣稱的規範從 cost/claim/ 整夾搬成頂層 spec/claim/（排在 cost 後），再加函數、關係、風險三頁與變數怎麼寫的一頁；只加新頁，現有行為不動。

# rf-s4-1222

← [12-22](../README.md)｜計畫 [rf-plan-1222/plan.md](../rf-plan-1222/plan.md) S4｜談話 [rf-talk-1222](../rf-talk-1222/README.md)｜進度條目 `resource-framework`

## 第 1 個 commit：搬家

- `proto9/spec/cost/claim/readme.md` 原封搬到 `proto9/spec/claim/readme.md`，只改往上的連結（指 spec），並把 cost readme 裡講評估的那句「預測與量測分開記」搬來當 claim 的 `## Why`。
- cost readme 只剩型別與 stat：標題、第一句、兩個問題、拿掉 claim 那列。
- 頂層 `spec/readme.md`：順序加 claim（cost 之後）、加一列；為了守 4 KB，第一句兩處縮短。
- 照前例不留舊路徑（今天才交、grep 沒人引用 `aos-spec/cost/claim`）；`cost.json`、`.F.cost.json`、`measure`、lib `aos_stat_claim.py` 都沒動。

## 第 2 個 commit：四頁

claim 的 readme 超過 4 KB 的路上，先把 Main 原字搬進 `main.md`（`Assessment` 加一句：評估是可附帶的物件，別人加的 key 寫 `<領域>.<key>`，目前沒有位置可寫長寫），readme 只留開頭、Why、目錄。新分支四頁（英文、給 agent 讀）：

| 頁 | 寫了什麼（都是選填的 key，沒有程式讀它們） |
|---|---|
| `function.md` | `takes`、`returns`：`{"fits":[規範位址]}` 或 `{"schema":JSON Schema}`；`touches`：`{"read":[…],"write":[…]}` 指名碰到的外部東西；不開 `holds`，佔著的就是 `cost.start`、`cost.run` 的 gauge 與 peak，跑完不論怎麼結束都放掉，留下的夾、log、結果不刪；再叫一次：做了一半或不知道的先查，只有 `traits.idempotent` 為 true 才直接再叫 |
| `relation.md` | `relations`：`{rel, to}` 的清單，`rel` 開放（`waits_for`、`shares`、`delegates`、`refers`），`to` 是真路徑；自己宣稱的與量到的分開記；不加進成本；流程只由 `waits_for` 與吃什麼、吐什麼排出，不另做語言；多步的跑把做完的每一步寫進自己夾裡的檔 |
| `risk.md` | `risks`：事件對 `{level, p, loss, detect, bearer, on}`（一種失敗一列）；`level` 是 `undo`、`redo`、`never`；`never` 是關卡不是價錢；承擔的、叫的、kernel 都能定接受多少，取最嚴，各自只能放寬自己定的 |
| `write.md` | 變數在自己的宣稱寫 `write_mode`：`owner`（沒寫就是它；借去寫有期限、每次寫帶版本，舊版本被擋）、`compare`（寫前比版本）、`merge`（各寫各的再合，合不了往上交給叫的人） |

每頁開頭一句講明沒定的（版本的樣子、借怎麼給與收、合的規則怎麼指名、條件與迴圈、等的種類、互等成圈怎麼查、進度的格式、接受的層級放哪、關卡怎麼讀、機率與損失怎麼合）。

照前例自己定的兩個名字，他可以改：
- 「講明可重跑」沿用宣稱範例裡已有的 `traits.idempotent`（HTTP 的 idempotent 就是「斷線後可以安全再送」），沒開新字。
- 變數的寫法叫 `write_mode`，不叫 `write`，免得跟 `touches.write` 撞名；頁名 `write.md`。

收拾那篇只寫進「佔著的一結束就放、留下的不刪」；「講明暫存的才刪」「沒人管的往上一層交」沒有地方可宣告，只在頁首寫沒定。

新測試 `proto9/test/misc/p-claim.sh`（audit-misc 自動跑）：帶上所有新 key 與一個 `x.note`，`aos_stat_claim.part` 的結果跟不帶時一樣；`claim_path` 不變；安裝後的 `spec/claim` 過規範檢查、`spec/cost/claim` 不在。

## 他的話

12-22 約 13:50 在 alt 畫面裁「開新的頂層 spec/claim/」「照這份（推薦）」，並選「資源框架第 4 步」；同時、收拾、出錯、流程四題他跟 rf-talk 談時說「可以」。
