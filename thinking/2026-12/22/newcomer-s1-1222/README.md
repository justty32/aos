新人第 1 站重跑新根 README（釘 `5770aa8e0`、一隻 haiku）：半過——講出規範與一套基礎實作，沒把「概念」當一樣組成講出來；看到中文連結但沒點。

# newcomer-s1-1222：新人第 1 站，新根 README

← 前一輪 [newcomer-r4-1221](../../21/newcomer-r4-1221/README.md)｜交辦 [readme-zh-check-1221](../../21/readme-zh-check-1221/README.md) 第 2 件｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)

依據：他的原話（12-22「兩件都派出去」）；線 newcomer-s1-1222。

## 怎麼跑的

- `git archive` HEAD（`5770aa8e0`）解到 `~/aos/scratch/newcomer-s1-1222/repo/`，當新人唯一的東西；不起 aos、不碰活樹。
- 新人是一隻 haiku 子 agent（Agent 工具），只准讀那個夾。題目：從 `README.md` 開始，像好奇的新人點幾個連結，用自己的話三句說 aos 是什麼、由什麼組成、裝了得到什麼；另答開了哪些檔、有沒有看到別的語言版。過關條件不給。
- 10 秒、2 次讀檔、約 3.4 萬 token（haiku，遠低於 1 美元）。
- 子 agent 的 HOME 沒法真的換掉，靠題目限定讀檔範圍；它只開了兩個檔，都在夾裡。
- 前後 `pgrep`：差別都是別條線（pointer-sock-1222）的測試和一次 eca-llm 呼叫；活樹沒少、沒留下自己的行程。

## 新人原話

> aos is an agent system in the spirit of Plan 9. Kernels, agents and tools live in one file tree, and you drive them with read, write and exec, so it is a toolkit for building your own agent framework. It is made of English specs (base, proc, llm, webchat, agent, other, impl), a base implementation of programs and a base tool pack, ready-made source folders, and an installer, with Chinese discussion notes and the frozen proto8 prototype alongside. Installing it creates one tree at `$AOS_HOME` with commands, programs, source folders (...), the agents' handbook and the specs; the shipped `llm` is only an echo stub, so you need Claude Code installed and logged in (or an OpenAI-compatible endpoint through fsm-text) before an agent answers anything real.

開的檔：`README.md`、`proto9/spec/readme.md`。中文連結：看到第 5 行的 `[繁體中文](README.zh-TW.md)`，沒開——英文的夠用，而且 spec 說英文是主本。

## 打分：半過

| 三樣 | 有沒有講出來 |
|---|---|
| 概念 | 沒當組成講。第一句講的是 aos 的想法（Plan 9、一棵樹、read/write/exec），但沒說「概念」是三樣之一，也沒點概念的連結。 |
| 界面與規範 | 講了 specs，還列出各部；「interfaces」這個字沒出現。 |
| 一套基礎實作 | 講出來了，幾乎原字：「a base implementation of programs and a base tool pack, ... and an installer」。 |

比第四輪（K2 時根 README 還是開發史，三樣一樣沒講）進一步：組成那句換成照 README 的「Three parts」在講。

## 缺什麼（只寫發現，不改 README）

1. 「Three parts」的「Concepts」一條第一個連結是 `spec/concept.md`，寫明是中文；英文新人自然跳過，於是概念那樣沒有落腳點，組成只剩規範和實作。
2. 「What it is」那段沒先說「aos 由三樣組成：概念、界面與規範、一套基礎實作」；三樣只出現在下一節的小標題，新人把「組成」讀成目錄裡有什麼（還把 thinking、proto8 也算進去）。
3. 「Interfaces and specs」那條的連結字只寫「master specs」「handbook」，新人照抄成 specs，「界面」沒進它的話裡。

可能的修法（另裁）：What it is 第一句或第二句直接講三樣；概念的第一個連結改成英文的（或英文的排前面）。
