這是 aos 儲存庫的首頁，介紹 aos 是什麼、它的三個部分、如何安裝與啟動，以及去哪裡找各項內容。

# aos

[English](README.md) | 繁體中文

## aos 是什麼

aos 是一套承襲 Plan 9 精神的 agent 系統：kernel、agent 和工具都在同一棵檔案樹裡，靠讀取、寫入和執行來操作。它由三個部分組成：概念、介面與規範，以及一套基礎實作。這是一套工具包，讓你自己組 agent 框架。遵循相同介面的元件可以互換，規範沒寫的就是允許。安裝程式會在 `$AOS_HOME` 建立一棵檔案樹，裡面有指令、程式、現成的原始碼資料夾（`eca-claude`、`fsm-text`、`human`、`kernel` 和 `llm`）、給 agent 的手冊，以及規範。

## 三個部分

- **概念：** 先讀基礎規範裡的[物件、領域與介面](proto9/spec/base/main.md)（英文）；另有中文的[簡短概述](spec/concept.md)。
- **介面與規範：** [英文正本規範](proto9/spec/readme.md)的「How to read」一節會告訴你從哪裡開始，[手冊](proto9/install/handbook/readme.md)則用一頁短文說明每一項（寫給 agent，人也讀得懂）。
- **一套基礎實作：** 可以用[程式](proto9/lib/README.md)、[基礎工具包](proto9/tool/README.md)、[現成的原始碼資料夾](proto9/src/)和[安裝程式](proto9/install/README.md)作為起點。

## 安裝與啟動

在複製下來的儲存庫中執行以下指令；`~/aos/home` 必須是空的，或尚未建立：

```sh
proto9/install/install ~/aos/home
export AOS_HOME=~/aos/home PATH=~/aos/home/bin:$PATH
aos-boot ~/aos/run/root
mkdir -p ~/aos/work
aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/aos/work "$AOS_HOME/src/eca-claude"
aos req ~/aos/run/root/kernel/procs/eca-claude agent ask -t 120 "Say OK in one word."
aos-shutdown ~/aos/run/root
```

附的 `llm` 是假的，只會把輸入原樣回傳。要用 `eca-claude`，請先安裝 Claude Code 並登入。如果你有相容於 OpenAI 的端點，可以改為[啟動 `fsm-text` 並接上該端點](proto9/install/docs/02-model.md)。

[完整安裝步驟](proto9/install/README.zh-TW.md)

## 儲存庫一覽

| 路徑 | 內容 |
| --- | --- |
| `proto9/` | 目前開發的版本：`spec/`、`lib/`、`src/`、`tool/`、`install/`、`test/`、`example/` 和 `blueprints/`。 |
| `proto9/tool/blueprint/` | `aos-blueprint`：把一整棵樹寫成一支 Python 短腳本，再看、建、拿掉。不安裝，從 repo 跑（`proto9/tool/blueprint/aos-blueprint --help`）。 |
| `spec/` | 不屬於任何一版原型的概念。 |
| `proto8/` | 上一版原型，已停止更新。 |
| `thinking/` | 中文討論紀錄。 |
| `AGENTS.md`、`CLAUDE.md`、`AGENTS/` | 給開發 aos 的 AI agent 使用的工作流程；使用 aos 不需要讀。 |

## 授權

這個儲存庫的程式碼和其他內容都採用 MIT 授權（[LICENSE](LICENSE)）。原本放在 `docs/` 的 GitHub Pages 網站採用 CC BY 4.0 授權（[LICENSE-docs](LICENSE-docs)）；網站已刪除，但 Git 歷史裡的版本仍適用該授權。

## 開發史

`proto9` 是第九版原型。上一版原型在 `proto8/`，有 C/C++ 基礎層和 Python 工具；程式碼從 12 月 4 日起就沒再改過。8、9 月的單一執行檔版 `aos-v1` 已不在目前的檔案樹裡，但 Git 歷史裡還找得到。

[完整紀錄：AGENTS/notes/history/readme.md](AGENTS/notes/history/readme.md)
