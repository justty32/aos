proto9＝照 `iface/` 規範做的 aos 第九版：規範、照規範的原型與安裝程式、工具包；舊的實驗與實作在 `archive/`。

# proto9

← [AGENTS.md](../AGENTS.md)｜上一版：[proto8](../proto8/README.md)

## 現在有什麼

| 東西 | 是什麼 |
|---|---|
| [iface/](iface/README.md) | 現行規範全文：一個介面一夾，第一層是節點會符合的介面，其餘在 `other/`；裝好的樹裡是 `$AOS_HOME/iface/` |
| [spec/](spec/readme.md) | 現行規範（英文正本，12-16 由 spec-new 改名、換掉舊夾）；中文版在 [spec-zh/](spec-zh/readme.md)。使用者對規範說的原話在 [thinking/quotes/](../thinking/quotes/aos-原話/README.md) |
| [experiments/agent-1207/](experiments/agent-1207/README.md) | 照規範 tag `spec-1209` 做的 agent 原型：kernel、agent、llm kernel、eca、aos mcp |
| [experiments/maigpt-1209/](experiments/maigpt-1209/README.md) | webchat proc 的頁面那半：MaiGPT 分頁上的 Tampermonkey 腳本（`maigpt.user.js`）與測它的假聊天網頁（webchat proc 本身與 wca 在 agent-1207） |
| [install/](install/README.md) | 安裝程式：把 agent-1207、工具包照 `iface/other/home/` 抄成一棵 `$AOS_HOME` |
| [tool/](tool/README.md) | 最小工具包：十支工具（12-10 加讀文字檔、列夾、寫檔），照 tooldef 包好 |
| [早期原稿與原話](../thinking/quotes/user-advice/README.md) | 原 `proto9/user-advice/`，12-16 併入 quotes；保留親筆草稿與口述選錄，完整原檔在 git 歷史 |
| [archive/](archive/README.md) | 舊的實驗、實作與舊規範，照原相對路徑擺，不再維護；索引在它的 README |

討論紀錄在 repo 頂層的 [thinking/](../thinking/README.md)。

## 為什麼開這一版

使用者 11-25 說「我們直接起proto9」：proto8 照常跑，新的 aos 在 proto9 從頭做。最早的談話紀錄在 [9P proc 談話紀錄](../thinking/2026-11/25/9p-proc-1125.md)；12-09 起現行規範是 `spec/aos/`，照它之外的東西都進了 `archive/`（使用者 12-09 第 276 段「除去符合規範的實作外，全都可以丟進archive」）。
