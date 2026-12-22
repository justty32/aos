aos 是基於unix哲學的，AI agent時代的奇異作業系統框架；proto9＝照 `spec/` 規範做的第九版：規範、照規範的原型與安裝程式、工具包。

# proto9

← [AGENTS.md](../AGENTS.md)｜上一版：[proto8](../proto8/README.md)

## 現在有什麼

| 東西 | 是什麼 |
|---|---|
| [spec/](spec/readme.md) | 現行規範（英文正本，12-16 由 spec-new 改名、換掉舊夾）；中文版不在 repo，要時跑 `wf/tools/spec-zh sync` 產生與同步到 `proto9/spec-zh/`。使用者對規範說的原話在 [thinking/quotes/](../thinking/quotes/aos-原話/README.md) |
| [lib/](lib/README.md) | 照規範做的程式（12-17 起原型與 aos 指令都搬進這裡）：夾照規範的領域擺，`spec/<路徑>` 的程式在 `lib/<同一個路徑>`（base、proc、llm、webchat、agent） |
| [src/](src/) | 出廠的原始碼夾：kernel、human、llm（llm kernel）、eca-kernel（eca kernel：一台電腦同時跑幾個寫程式的 CLI，規範 [spec/agent/eca/kernel](spec/agent/eca/kernel/readme.md)，起法見 [install/docs/05](install/docs/05-eca-kernel.md)）、eca-claude、eca-butler、eca-translator、fsm-text、fsm-image、fsm-image-gen；安裝整夾複製，eca-claude 與兩個 fsm 的 `agent/system.md` 由安裝從 `install/` 寫進去。eca-claude 與 fsm 帶十支基本工具與新信通知 hook；human 沒有工具、也不掛新信通知 hook（人用 `lib/llm/hu` 自己看信） |
| [example/](example/) | 不出廠的範例原始碼夾（alice、wca、agy、fsm）與範例工具（`tool/`，安裝成 `tool/demo`） |
| webchat 的頁面那半（不在這個 repo） | MaiGPT 分頁上的 Tampermonkey 腳本（`maigpt.user.js`）12-17 搬到 aos-comp-wsl 那個 repo 的 `maigpt-page/`（原本在這裡的 `experiments/maigpt-1209`，`experiments/` 整夾已刪）；這裡留的是腳本跟 webchat proc 之間的協定，在 [lib/webchat/wcpage.py](lib/webchat/wcpage.py)（webchat proc 本身在 [lib/webchat](lib/webchat/README.md)，wca 在 `lib/agent/wca`） |
| [install/](install/README.md) | 安裝程式：把 `lib/`、`src/`、工具包照 `spec/base/home/` 抄成一棵 `$AOS_HOME` |
| [test/](test/README.md) | 回歸測試與內部 decl 檢查器，不裝；`test/run <home>` 跑 |
| [blueprints/](blueprints/README.md) | 藍圖：把一棵樹寫成一支 Python 短腳本；這一夾只放藍圖，出廠三份在 `example/`；看（show）、建（build，只補缺的）、拿掉（destroy，只拿空的、是藍圖的）、讀回（read）的工具 `aos-blueprint` 在 [tool/blueprint/](tool/blueprint/README.md)（12-17 從這一夾搬過去）；不裝 |
| [tool/](tool/README.md) | 最小工具包：十支工具（12-10 加讀文字檔、列夾、寫檔），照 tooldef 包好；另有給人與腳本用的 quotes、p9ft、lualib、藍圖工具 blueprint |
| [早期原稿與原話](../thinking/quotes/user-advice/README.md) | 原 `proto9/user-advice/`，12-16 併入 quotes；保留親筆草稿與口述選錄，完整原檔在 git 歷史 |

## 第一次用：先準備一個真模型

照 [install/README.md](install/README.md) 裝好、起好以後，出廠的 llm（[src/llm/llm/conf.json](src/llm/llm/conf.json)）是 **fake**：只會回 `echo: <你說的話>`，不是真的回答。要真的用，**至少準備一項**：

- 能打通的 OpenAI 相容 API 端點：起 `src/fsm-text`，把它的 llm（[src/fsm-text/agent/llm](src/fsm-text/agent/llm)）換成 `lib/llm/openai-text --url <端點> --model <上游的真名> --key-file <金鑰檔>`；
- eca 支援的 CLI 之一（Claude Code、codex、pi、agy；程式在 [lib/agent/eca](lib/agent/eca/README.md)）：有 Claude Code 就直接起 `src/eca-claude`（[agent/llm](src/eca-claude/agent/llm)）。

指令一行一行寫在 install/README.md 的「[先接一個模型](install/README.md#先接一個模型出廠的-llm-是假的)」。

討論紀錄在 repo 頂層的 [thinking/](../thinking/README.md)。

## 為什麼開這一版

使用者 11-25 說「我們直接起proto9」：proto8 照常跑，新的 aos 在 proto9 從頭做。最早的談話紀錄在 [9P proc 談話紀錄](../thinking/2026-11/25/9p-proc-1125.md)；12-09 起現行規範是 `spec/`。
