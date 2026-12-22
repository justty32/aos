rf-s4-1222：資源框架 rf-plan-1222 第 4 步。先把宣稱的規範從 cost/claim/ 整夾搬成頂層 spec/claim/（排在 cost 後），再加函數、關係、風險三頁與變數怎麼寫的一頁；只加新頁，現有行為不動。

# rf-s4-1222

← [12-22](../README.md)｜計畫 [rf-plan-1222/plan.md](../rf-plan-1222/plan.md) S4｜談話 [rf-talk-1222](../rf-talk-1222/README.md)｜進度條目 `resource-framework`

## 第 1 個 commit：搬家

- `proto9/spec/cost/claim/readme.md` 原封搬到 `proto9/spec/claim/readme.md`，只改往上的連結（指 spec），並把 cost readme 裡講評估的那句「預測與量測分開記」搬來當 claim 的 `## Why`。
- cost readme 只剩型別與 stat：標題、第一句、兩個問題、拿掉 claim 那列。
- 頂層 `spec/readme.md`：順序加 claim（cost 之後）、加一列；為了守 4 KB，第一句兩處縮短。
- 照前例不留舊路徑（今天才交、grep 沒人引用 `aos-spec/cost/claim`）；`cost.json`、`.F.cost.json`、`measure`、lib `aos_stat_claim.py` 都沒動。

## 他的話

12-22 約 13:50 在 alt 畫面裁「開新的頂層 spec/claim/」「照這份（推薦）」，並選「資源框架第 4 步」；同時、收拾、出錯、流程四題他跟 rf-talk 談時說「可以」。
