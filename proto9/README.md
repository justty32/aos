proto9＝照 `spec/` 規範做的 aos 第九版：規範、照規範的原型與安裝程式、工具包。

# proto9

← [AGENTS.md](../AGENTS.md)｜上一版：[proto8](../proto8/README.md)

## 現在有什麼

| 東西 | 是什麼 |
|---|---|
| [spec/](spec/readme.md) | 現行規範（英文正本，12-16 由 spec-new 改名、換掉舊夾）；中文版在 [spec-zh/](spec-zh/readme.md)。使用者對規範說的原話在 [thinking/quotes/](../thinking/quotes/aos-原話/README.md) |
| [lib/](lib/README.md) | 照規範做的程式（12-17 起原型與 aos 指令都搬進這裡）：夾照規範的領域擺，`spec/<路徑>` 的程式在 `lib/<同一個路徑>`（base、proc、llm、webchat、agent） |
| [src/](src/) | 出廠的原始碼夾：kernel、human、llm（llm kernel）、eca-claude、fsm-text、fsm-image；安裝整夾複製，eca-claude 與兩個 fsm 的 `agent/system.md` 由安裝從 `install/` 寫進去。eca-claude 與 fsm 帶十支基本工具與新信通知 hook；human 沒有工具、也不掛新信通知 hook（人用 `lib/llm/hu` 自己看信） |
| [example/](example/) | 不出廠的範例原始碼夾（alice、wca、agy、fsm）與範例工具（`tool/`，安裝成 `tool/demo`） |
| [experiments/maigpt-1209/](experiments/maigpt-1209/README.md) | webchat proc 的頁面那半：MaiGPT 分頁上的 Tampermonkey 腳本（`maigpt.user.js`）與測它的假聊天網頁（webchat proc 本身在 `lib/webchat`，wca 在 `lib/agent/wca`） |
| [install/](install/README.md) | 安裝程式：把 `lib/`、`src/`、工具包照 `spec/base/home/` 抄成一棵 `$AOS_HOME` |
| [tool/](tool/README.md) | 最小工具包：十支工具（12-10 加讀文字檔、列夾、寫檔），照 tooldef 包好 |
| [早期原稿與原話](../thinking/quotes/user-advice/README.md) | 原 `proto9/user-advice/`，12-16 併入 quotes；保留親筆草稿與口述選錄，完整原檔在 git 歷史 |

討論紀錄在 repo 頂層的 [thinking/](../thinking/README.md)。

## 為什麼開這一版

使用者 11-25 說「我們直接起proto9」：proto8 照常跑，新的 aos 在 proto9 從頭做。最早的談話紀錄在 [9P proc 談話紀錄](../thinking/2026-11/25/9p-proc-1125.md)；12-09 起現行規範是 `spec/`。
