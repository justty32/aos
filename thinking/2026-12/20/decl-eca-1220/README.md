線 decl-eca-1220（decl-all 第 1 波第三批）把 agent/eca、eca-a2a、claude、eca kernel 四夾的唯讀 decl 寫在散文旁（34 條 require），fixture 加四檔 tree-eca*（假 claude，不碰真 CLI）；實作不合 1 處（aos-eca-usage 錯誤訊息兩行）、散文沒說清的幾處留給窗口。

# decl-eca-1220

← [12-20](../README.md)｜任務書 [wave1.md §7](../decl-fit0-1220/wave1.md)｜eca kernel 寫在 llm 那行 [eca-slot-1220](../eca-slot-1220/README.md)

依據：他 12-20「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」。opus 帶隊，四隻 sonnet 各一夾；散文一字不動，只在各夾 readme（頂層是 index.md）加 decl 一列。

## 做了什麼

| spec | 檔 | require | 探針 | 合的物件 |
|---|---|---|---|---|
| agent/eca | `decl/main.json`、`ledger.json`、`events.json` | 10＋1＋1 | `X eca help`（eca 是一層，靠 base call-help） | eca、eca-noa2a、eca-codex、eca-claude-mem |
| agent/eca/eca-a2a | `decl.json` | 5 | `eca help` 且 `eca ext ls` 有 eca-a2a | eca、eca-codex、eca-claude-mem |
| agent/eca/claude | `decl.json` | 7 | `eca ext ls` 有 claude 且 `eca claude ext ls` 得 0 | eca、eca-noa2a、eca-claude-mem |
| agent/eca/kernel | `decl.json` | 10 | `K eca-kernel status` | eca-kernel、eca-kernel-held |

fixture：`tree-eca.sh`（eca 的 llm 那行指向兩行的 eca-llm 包裝，假 `claude` 在 PATH 最前，帶 `--eca-kernel K`）、`tree-eca-a2a.sh`（eca-noa2a，那行沒 K）、`tree-eca-claude.sh`（eca-codex；eca-claude-mem 的 source 帶 memory、skill、hooks.json，當正對照）、`tree-eca-kernel.sh`（eca-kernel-held，背景 `take` 佔一格）。eca 們也合 proc、base、base/req、base/ext、agent、goal、mail、timer，列在 kinds 表。

opus 審時改的：kernel 的 `take` 全包 `timeout 1`，補 eca-kernel-held 當隊列行格式的正對照；拿掉 eca-a2a「預設開」那條（`a2a:` 行只在 impl/main.md 定，CLI 沒 inbox 時本來就算關）；llm 那行 eca-llm 自己的旗標要放 CLI 旗標前（照 ecaopts.py）。

## 驗了什麼

- 暫存複本（HEAD＋本線檔）`proto9/test/run`：1306 過 0 不過（fit 1027、fit-test 152；HEAD a82e32913）。fit 全表 21 spec × 37 物件 44 s（之前 28 s，多的大半是四隻 eca 各過 agent 40 條）。
- 交叉表：root、kernel、proc、agent、stopped、folder 都不合四夾；eca-kernel 不合 eca 三夾，eca 們不合 kernel。拿掉探針重跑過，反向的幾條靠探針擋住。
- 沒叫真模型、沒開畫面、沒 `agent say`。

## 實作不合（沒寫成 require）

- eca-usage.md:64：失敗時 stderr 要一行 `error: `。`aos-eca-usage -t abc X` 與不給 X 時印 argparse 的 usage（兩行）；碼 2 是對的。

## 散文沒說清、照前例定了的

- readme.md:7「words starting with `eca`」：`X eca-kernel status` 在 eca 上由 proc 層答未知字（2）。照 base/req 的前例，domain 是第一個整字，`eca-kernel`、`eca-a2a`、`eca-usage` 都不是 eca 的字；建議散文改「the first word `eca`」。
- 沒寫：`X eca`、`eca zz`、`eca claude bogus` 的碼（實作 2，散文沒定）；`eca claude ext add/rm` 不認得的名字（實作 1）；timeout.md「much longer」沒數字；kernel help 的確切文字。
- eca-usage.md:26「帶 eca-a2a 時 `X/eca/busy` 不存在」與 eca-a2a/events.md 叫人讀 `X/eca/busy` 互相矛盾。
- `usage.jsonl`、`steps/events.jsonl`、`a2a/events.jsonl` 是選配項，要真 CLI 才有，沒有正對照；等第 3 波 haiku 的 tree-real-eca.sh。

## 留給窗口

- decl-agentext-1220 的 `kinds-agentext-eca.tsv` 已列本線四隻 eca（compact、tools-call、llm-self、aos-mcp、image 都合，交叉表實測相符）；它若先交，HEAD 會缺物件，要本線先交或一起。
- `tree-eca-*.sh` 排在 `tree-eca.sh` 前，變體各自起。
- fit/README.md 檔表沒列各線的 tree-*、kinds-*（同前幾條線）。

## 檔

| 檔 | 是什麼 |
|---|---|
| [README.md](README.md) | 本檔 |
