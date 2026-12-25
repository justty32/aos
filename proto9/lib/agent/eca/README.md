eca 的程式：把一隻 agent 的 llm 換成一個 CLI（Claude Code、codex、pi、agy），與它的畫面（tmux）。

# lib/agent/eca

← [lib](../../README.md)｜規範：[spec/agent/eca](../../../spec/agent/eca/readme.md)（實作的選擇在 [impl/](../../../spec/agent/eca/impl/readme.md)）

子夾：[claude/](claude/README.md)、[eca-a2a/](eca-a2a/README.md)、[guard/](guard/README.md)、[kernel/](kernel/README.md)（eca kernel 與 `aos-eca-run`：一台電腦同時開幾個 CLI）、[steps/](steps/README.md)。

## 入口

- `eca-llm`：eca 的 llm，一個 CLI 轉接。寫在 agent 的 `agent/llm` 那行：`eca-llm claude|codex|pi|agy [--bin P] [--no-a2a] [--a2a-wait S] [--fresh] [CLI 的旗標]`，照 llm 介面讀 stdin、印一個回覆；退 0 答了、1 CLI 失敗、2 叫錯。裝好在 `bin/aos-eca-llm`。agent 叫它時還會在 CLI 名字後面加自己的旗標（不寫在用法那行）：`--a2a-unlisted`、`--claude-carried`（帶著 claude，`agentclaude.claude_on` 算的）、`--cli-compact`（這一通跑 `/compact`，`agent compact` 開頭定的）；eca-llm 不再自己讀清單判斷；llm 那行手寫的這幾個會被拿掉；沒有 `AOS_AGENT_SELF` 時不理 `--claude-carried`，給了 `--cli-compact` 就退 1、不起 CLI。
- `eca-attach`：每隻 eca 的 `X/eca/.exec`（`ecalib.eca_dir` 放 stub 加 meta 的 mapping），在呼叫端跑 `aos exec X eca …`：`open -a` 開畫面再把這個終端機接上去（經請求 `eca tty` 轉接，關起來的 agent 也行），其他字原樣轉成請求 `eca <字>`。
- `eca-sleep`（還沒有規範）：給 eca 裡的 CLI 用的 `sleep`，要以 `X/eca/bin/sleep` 這個路徑被叫才生效：30 秒內照真的 sleep，30～600 秒在這裡睡、`X/agent/status` 有 `pending:` 行就提早退 75，超過 600 秒不睡、退 75；其他情況原樣交給 `/usr/bin/sleep`。這棵樹裡沒有誰幫 agent 做這個連結。

- `ecallmkeep.py`：keeper，畫面外一輪 Claude Code 的行程持有者（`eca-llm` 自己起，不是指令）。
- `agentkept.py`：答完之後還留著的 CLI（紀錄在 `X/eca/interject/cli`），agent 怎麼看、寫進 status、收掉。
- `agentyield.py`：人在終端機開畫面時，跑到一半的那一輪讓位（停手、留著、agent 先不開新的一輪），離開畫面後接著做。
- `ecaquiet.py`：讓位後畫面安靜多久就放行：讀 `X/eca/conf.json` 的 `quiet_s`，與顯示用的字。
- `agentreset.py`：CLI 說額度用完時：寄一封信給等著的人、重置後自己接著做一次（`X/eca/conf.json` 的 `resume_at_reset`）；重置時間由 `ecareset.py` 從 CLI 的字裡讀。
- `ecaopts.py`：`eca-llm` 的旗標與 agent 的 llm 那行怎麼拆（`ecalib` 照舊轉出）。
- `ecatmp.py`：每隻 eca 給 CLI 的暫存夾（`TMPDIR`）：建、清舊的、停時拿走空的。
- `ecascreen.py`：畫面上的所有動作（tmux）都在這一檔，別處不直接叫 tmux（`ecalib` 照舊轉出）。
- `agentecatty.py`：請求 `eca tty`（agent 那邊）：自己開一個 pty 上的 tmux client，只有位元組經過請求。
- `ecatty.py`：轉接兩邊共用的紀錄格式、`clean()`、離開鍵（Ctrl-] d；人用 `AOS_ECA_LEAVE_KEY=C-x` 換第一下，只在呼叫端讀），與呼叫端的 `relay(X)`。
- `eca_ext.py`：帶 eca 對 agent 的 ext 清單、llm argv 與呼叫的影響（eca 的 `PLUG` 列出的 mixin，見 [docs/01-modules](docs/01-modules.md)）。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言與「入口」，其餘各段在 `docs/` 的分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-modules](docs/01-modules.md) | 模組：每支模組做哪件事 |
| [docs/02-choices](docs/02-choices.md) | 這夾自己的做法：對話 id、擋下的字、接 aos-mcp、不改歷史、用量、中途插話（`X/eca/interject/`；agy 那邊在 `ecaagyjoin.py`）、eca kernel 的名額 |
