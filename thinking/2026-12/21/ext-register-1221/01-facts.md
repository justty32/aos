這份是 12-21 在 HEAD d319899c3 重量的事實：12-17 計畫列的往上 import 現在還剩哪些、多了哪些、本體直接叫的擴充方法與欄位、第 1 批的做法。

# 01 事實（12-21，HEAD d319899c3）

← [README](README.md)｜計畫原檔 [ext-register-1217](../../17/ext-register-1217/README.md)

sonnet 唯讀量的（AST 掃 `git show HEAD:`）。工作樹另有 agent-clear-1221 沒交的改動，在 `agentcalls`、`agenthist`、`agenthelpagent`、`agenteca`、`agentwca`、`agentbase`、`agentbasecheck`、`README.md`、`docs/modules.md`。

## 使用者那八處，現在

| 往上 import | 現在 | 跟 12-17 比 |
|---|---|---|
| `agent.py` 拼擴充 | 第 1 批做完：`CORE` 加 `PLUGGED`（8 個 plug 模組）拼 `Agent`；頂層 import 擴充是對的 | 多了 `attention_plug`、`agentextllm` 兩個 plug |
| `agentcalls`→`ecaclaude` | 還在，`agentcalls.py:86` 函式內 `import ecaclaude, ecalib`（`X eca claude` 那段） | 多 `ecalib` |
| `agentext`→`ecalib` | 還在，`agentext.py:14`：`eca_dir`（99、242）、`tmux_argv`（164）、`UNLISTED_WHY`（270） | 少 `split_llm` |
| `agenthelp`→`mailspool` | **已不在**（mail-v2 拿掉 status） | 作廢 |
| `agenthist`、`agenttalk`→`agentmedia` | 還在；12-17 已裁圖是本體下層，這兩處算往下 | 不用改 |
| `agentcompact`→eca | 模組層 `from agentclaude import CLI_COMPACT`（13）；函式內 `ecaclaude`（81）、`ecalib`（82、88、100）、`ecaclaudellm`（101、155） | 多模組層的 `agentclaude` |
| `mailgatefree`→`ecalib` | 還在，`screen_open`（47-52），`screen_busy`（167）叫它 | 同 |

## 12-17 之後新出現的

| import | 在哪 | 是什麼 |
|---|---|---|
| `agentext`→`agentclaude` | `agentext.py:15`，`class ExtMixin(ClaudeLineMixin)` | 本體的父類別來自 eca 夾：`llm_seen`、`claude_default`、`claude_on`、`llm_run_argv`（4c47e67e1） |
| `agenthelpagent`→`timerusage` | `agenthelpagent.py:5`，`TIMER_ROW`、`TIMER_ROWS` | timer 的 help 列 |
| `agentextllm`→`mailgatefree` | `agentextllm.py:13`，`screen_busy` | llm plug 往 mail 夾旁指 |
| `agenttools`→eca | `agenttools.py:89、96`，`llm_selfless` 裡 `ecalib.split_llm`、`ecaguardstart.selfless` | 本體 |
| `agentsrc`→`agentext.read_levels` | `agentsrc.py:8`、37 | 12-17 必改 1，沒變；`agentfollow.py:8` 也 import `read_levels`，沒用到 |

## 本體直接碰擴充

- self 呼叫：33 個名字、41 處（扣掉圖 `media_*`、`image_*` 剩 23 個；再扣 `ClaudeLineMixin` 的三個剩 20 個）。大宗：`agentround`（`llm_begin`、`llm_end`、`screen_after`、`wca_over`、`wca_warnings`、`screen_watch`）、`agentcalls`（`h_eca`、`h_wca`、`h_attention`、`h_llm`、`h_goal`、`compact`、`h_mail`）、`agentext`（`wca_warn_compact`、`eca_cli`、`screen_up`、`attention_*`、`llm_open`）、`agenthelp`（`claude_on`、`attention_on`、`llm_on`）、`agentctl`（`screen_stop_start`）、`agent_state`（`mail_new`）。
- agent-clear 沒交的 `h_clear` 還會多兩個：`eca_forget`、`wca_forget`。
- 欄位：`compacting`、`compact_ev`、`timer`（`agent_state`、`agentctl`、`agentcalls`、`agenthelp`）；`agentask.py:60` 讀 eca 的 `interject_offered`；`agentsave.SAVED` 寫死 `goal`、`mail`。
- attention 與 llm 走第三種接法：`agentext.PLUGS = ('attention', 'llm')`，用名字拼 `<n>_take_on／_take_off／_open／_serve` 去 getattr。
- 擴充之間：`agentcompact` 叫 eca 的 `screen_up`、`llm_begin`、`llm_end`；`agentwca` 叫 `compact`（12-17 已裁留著）。

## 第 1 批的做法

- `agent_plug.py` 9 行，只有 `mixins(plugs)`；還沒有照掛點叫的函式、沒有名字檢查。
- `PLUG` 八個，都只有 `name`、`mixins`：compact、goal、mail（`maildoor`）、eca（7 個 mixin）、wca、timer（空）、attention、llm。

## 量尺

- `static.py`、`checkplugs.sh` 沒寫過（第 0 批沒做）。
- 65 個呼叫的 `walk.sh`、`snap.sh`、`check3/5/6/7/8/10b.sh`、`mailcheck.sh`、`methods.py` 在 `~/aos/scratch/ext-register-b1/`。
- `proto9/test/` 沒有專測 `mail_gate` 的；ext 開關、compact、goal、timer、mail、eca 都有 `fit/tree-*`。
- 檔都在 900 行、24 KB 內；最大 `mail/agentmail.py` 299 行。
