這份列出 lib/agent 本體現在往上、往旁邊認得各擴充的每一處：import 的那一行、真正用到哪些名字，以及不走 import、直接叫 self 方法的那一批。

# 01 現在為什麼要 import

← [README](README.md)

「本體」指 `lib/agent/` 頂層那些 `agent*.py`（kernel 那塊 `agentextkern` 也在這層）。「擴充」指底下各夾：mail、timer、goal、compact、image、eca（含 claude）、wca。照 [spec/impl/main.md](../../../../proto9/spec/impl/main.md)「Dependencies point one way」，擴充用本體，本體不該回頭用擴充。

## 一、import 的那幾行（12-17 HEAD 3748e492c 量的）

| 誰 | import 誰 | 真正用到的 | 為什麼要 |
|---|---|---|---|
| `agent.py` 第 16～22 行 | `agentmail`、`maildoor`、`agentcompact`、`agentgoal`、`agentmedia`、`agenteca`、`agentscreen`、`agentwca`、`agenttimer` | 九個的 mixin 類別拼成 `Agent`；`maildoor.place_door`、`agenttimer.TimerLink` 在 `run()` 裡直接叫 | `Agent` 這個類別就是在這支拼的，`run()` 照順序叫各塊的起停 |
| `agentcalls.py` 第 82 行（函式裡才 import） | `ecaclaude` | `carried()`、`ext_call()` | `X eca claude ext …` 這個呼叫在本體的分派裡處理 |
| `agentext.py` 第 13 行 | `ecalib` | `eca_dir()`（ext add eca 與起來時做 `X/eca/.exec`）、`tmux_argv()`（ext rm eca 的提示）、`split_llm()`（llm 是不是 eca-llm，要不要加 `--a2a-unlisted`）、`UNLISTED_WHY`（字樣） | eca 這一級的開關寫在本體的 ext 那支 |
| `agenthelp.py` 第 7 行 | `mailspool` | `STATUSES`（六個信的狀態） | `agent mail send` 的 help 那列要列出 `--status` 能填什麼 |
| `agenthist.py` 第 6 行 | `agentmedia` | `media_mark()`、`to_marks()` | `history ls` 印圖的記號、`history set` 時把圖換成記號 |
| `agenttalk.py` 第 6 行 | `agentmedia` | `to_marks()` | 沒帶 image 時，話裡的圖換成記號 |
| `compact/agentcompact.py` 第 65、73～74、86 行（都在函式裡） | `ecaclaude`、`ecaclaudellm`、`ecalib` | `ecaclaude.carried()`、`items()`；`ecalib.read_session()`、`claude_saved()`、`a2a_of()`；`ecaclaudellm.SCREEN_COMPACT`（字樣） | eca 跑 Claude Code 又帶 claude 的 compact 項時，compact 改交給 CLI 自己做；eca-llm `--fresh` 時說沒東西可壓 |
| `mail/mailgatefree.py` 第 51 行（函式裡） | `ecalib` | `screen_open()`（tmux 還有沒有那個畫面） | mail_gate 判斷 agent 空不空，要看 eca 畫面裡 CLI 是不是還在跑 |

promote-1217 第 04 份還列了兩處，已經不在：`aoslib`、`aosserve`→`aoslog`（10b 把 `aoslog.py` 搬到 `base/`）；`kernmailguard`→`maildoor`（現在只剩路徑字串 `agent/mail/door`，沒有 import）。

## 二、沒 import、但直接叫擴充的方法

Python 的 mixin 拼在一起後，本體可以 `self.xxx()` 叫擴充的方法，不用 import。這也是「本體認得擴充」，只是看不出來。用 AST 掃出來的（`self.` 後面的名字對到各擴充 mixin 定義的方法）：

| 本體的檔 | 叫了哪些擴充方法 |
|---|---|
| `agent.py`（`__init__`、`run`、`ask_once`） | mail：`mail_new`、`mail_unread`、`mail_take_spool`、`mail_event`、`door_serve`；image：`media_gc`、`image_start_warn`、`media_take`、`media_cleanup`；eca：`screen_after_start`、`screen_stop_wait`；wca：`wca_after_start`；timer：`TimerLink`、`timer.start/stop/join` |
| `agentcalls.py` | `h_goal`、`compact`、`h_mail`、`h_eca`、`h_wca`、`media_take`、`timer.call`、`timer.set_cwd` |
| `agentctl.py` | `ctl stop` 有三方、有先後（第 15～31 行）：鎖內 `compact_ev.set()`（compact）→ 鎖外關 sock → `screen_stop_start()`（eca）→ `timer.stop()`（timer） |
| `agentext.py` | `eca_cli`、`screen_up`、`goal_take_off`、`media_strip`、`media_left`、`image_unwarn`、`wca_warn_compact` |
| `agentround.py` | `llm_begin`、`llm_end`、`screen_watch`（eca）；`wca_over`、`wca_warnings`（wca） |
| `agentsave.py` | `media_gc`；`SAVED` 裡的 `goal`、`mail` 兩個鍵 |
| `agenttalk.py`、`agenthist.py` | `media_left`、`media_release`、`media_take`、`image_missing` |
| `agenthelp.py` | 不叫方法，但 help 的列與 `level_here`、`word_here` 寫死 goal、compact、timer、mail、eca、wca、kernel；另外 `word_here` 的 tools-call（第 152 行）、`row_here` 的 image（第 162 行）是本體這層的 ext，不算往上 |

另外 `Agent.__init__` 替擴充開欄位：`mail`、`media_pending`、`media_tmp`、`goal`、`compacting`、`compact_ev`、`timer`、`kernel`。本體不只開，還直接碰其中幾個：

| 欄位 | 本體哪裡碰 |
|---|---|
| `compacting` | `agent.py` 第 110 行：status 第二行印 `compacting` |
| `compact_ev` | `agentctl.py` 第 22 行：ctl stop 時叫停做到一半的 compact |
| `timer` | `agentctl.py` 第 29 行（停）、`agentcalls.py` 第 54 行（`cwd set` 時 `set_cwd`）與第 226 行（`agent timer`）、`agenthelp.py` 第 134、148 行（有沒有 timer 這一級） |

## 三、幾個量過的事實

- 21 個 mixin、153 個方法，**沒有兩個 mixin 定義同一個名字**。所以拼的順序不影響哪個方法被叫到，換拼法不會換掉行為。
- 擴充之間也有往旁邊的：compact→eca/claude（上表的 import）；compact→eca 的 self 呼叫 `eca_cli`、`screen_up`、`llm_begin`、`llm_end`（`agentcompact.py` 第 66、78、121、128 行）；wca→compact（`self.compact`）；eca→`h_agent`（本體，方向對）。
- `agentsrc`（03 原本畫在本體下層）其實往上 import `agentext.read_levels`（`agentsrc.py` 第 8、21 行），而 `read_levels` 直接讀模組常數 `DOMS`。`agent-src` 的唯讀指令與一次性 `S agent ask` 都走這條。
- 擴充往下用本體（`self.emit`、`self.save`、`self.llm_argv`…）是對的方向，不用動。
- `agent-src`（入口）從 `agent` 模組讀 `run`、`ask_once`、`load_source`、`tool_lines` 等十一個名字；其中九個是 `agent.py` 從 `agentsrc`、`agentbase` 轉手出去的。
