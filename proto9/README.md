proto9＝照 `spec/aos/` 規範做的 aos 第九版：規範、照規範的原型與安裝程式、工具包、介面檢查器；舊的實驗與實作在 `archive/`。

# proto9

← [AGENTS.md](../AGENTS.md)｜上一版：[proto8](../proto8/README.md)

## 現在有什麼

| 東西 | 是什麼 |
|---|---|
| [spec/](spec/README.md) | 規範入口：現行規範全文在 [spec/aos/](spec/aos/README.md)，使用者對規範說的原話在 [spec/aos-原話.md](spec/aos-原話.md)；舊的介面細則 `spec/iface.md` 12-10 進了 [archive/spec/](archive/spec/iface.md) |
| [experiments/agent-1207/](experiments/agent-1207/README.md) | 照規範 tag `spec-1209` 做的 agent 原型：kernel、agent、llm kernel、eca、aos mcp |
| [experiments/maigpt-1209/](experiments/maigpt-1209/README.md) | webchat proc 的頁面那半：MaiGPT 分頁上的 Tampermonkey 腳本（`maigpt.user.js`）與測它的假聊天網頁（webchat proc 本身與 wca 在 agent-1207） |
| [install/](install/README.md) | 安裝程式：把 agent-1207、檢查器、工具包、介面照 `spec/aos/home.md` 抄成一棵 `$AOS_HOME` |
| [tool/](tool/README.md) | 最小工具包：十支工具（12-10 加讀文字檔、列夾、寫檔），照 tooldef 包好 |
| [py/](py/README.md) | 介面檢查程式 `iface-check`（12-10 照現行規範 iface-check 0.2.1 重做，含 kind；舊的附屬工具進了 archive） |
| [iface/](iface/README.md) | aos 自己的介面（`tooldef`、`tools`），安裝時整夾抄進 `$AOS_HOME/iface/` |
| [user-advice/](user-advice/) | 使用者的規範原稿與口述稿（他的地盤，一字不動） |
| [archive/](archive/README.md) | 舊的實驗、實作與舊規範，照原相對路徑擺，不再維護；索引在它的 README |

討論紀錄在 repo 頂層的 [thinking/](../thinking/README.md)。

## 為什麼開這一版

使用者 11-25 說「我們直接起proto9」：proto8 照常跑，新的 aos 在 proto9 從頭做。最早的談話紀錄在 [9P proc 談話紀錄](../thinking/2026-11/25/9p-proc-1125.md)；12-09 起現行規範是 `spec/aos/`，照它之外的東西都進了 `archive/`（使用者 12-09 第 276 段「除去符合規範的實作外，全都可以丟進archive」）。
