# dev-env — 開發環境、指令、外部工具

← [skills](../../skills/index.md)

這台機器上要能開發需要什麼、怎麼裝、跑什麼指令；外部工具與 env var 也收在這裡。現在跑的是 proto9：不用建，`proto9/install/install` 裝到 `~/aos/home`、活樹起在 `~/aos/run`（放哪都可以；兩台都是，公司那台 12-16 起），見下面「proto9」。proto8 要建的只有 `proto8/cpp/`（C／C++，在 proto8 跑 `python3 install.py`）；各專案的細節在 [proto8/cpp/README](../../../proto8/cpp/README.md)，本檔是 agent 照著做的清單。

**何時用**：fresh clone、換機器、裝不起來、忘了指令、要加一個外部工具或環境變數。
**何時不用**：驗證／測試怎麼跑 → [testing](../../skills/testing/SKILL.md)；程式碼慣例 → [common/conventions](../dev/conventions.md)。

## 分檔目錄

> 超過 8 KB，按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

<!-- wf-nav -->
| 分檔 | 涵蓋的段 |
|---|---|
| [01-跨機與外部工具](machines.md) | 跨機 / 離線差異；外部工具與 env var |
| [02-模型端點](model-endpoints.md) | 模型端點 |
| [03-換機](../../skills/setup-machine/SKILL.md) | 每台怎麼設：跑起來的東西不跟著 git 搬、Claude 第二個帳號、`.zshrc`／`.bashrc` 怎麼寫、WSL 的 `WSL_INTEROP`、proto8 的常見錯誤與權限站 |
| [04-DoneWhen與proto9](../aos/install.md) | Done when ／ proto9：裝、起停、換版（現在跑的） |
| [05-流程proto8與指令表](proto8-commands.md) | 流程（proto8，fresh clone 後） ／ 指令表 |
| [06-git佈局與跨機及交接](../dev/git-layout.md) | git 佈局：aos 是獨立 repo；只有一個 `main`、不開 worktree 分支 ／ 跨機、外部工具、模型端點 ／ 交接 |
| [07-換版](../../skills/upgrade-install/SKILL.md) | 換版前後的關卡：準備、在 scratch 驗、換、換完看、收尾 |
| [08-看門狗](watchdog.md) | 看門狗（公司 WSL 的 `aos-watch`）：看誰、停、加、`gave_up` |
| [09-整理活樹](../../skills/reorganize-live-tree/SKILL.md) | 在活樹上搬、改名、收攏 proc：`aos-mv`、`aos-refs`、固定連結 `aos-link` 與手做的步驟、復原 |
| [10-alt-backup](alt-backup.md) | alt 的備援：平時睡著，收「alt 出事」的信；能做什麼、怎麼叫它頂上、看不到什麼 |
| [11-wf-switch](wf-switch.md) | 公司機把 `wf/` 換成 `AGENTS/` 的步驟；一次性，換完就刪 |

<a id="proto9裝起停換版現在跑的"></a>
