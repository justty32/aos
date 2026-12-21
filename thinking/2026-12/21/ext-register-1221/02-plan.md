這份是剩下幾批的提案：照 12-17 已裁的做法（PLUG 加掛點），把 12-21 量到的新情況放進各批，排出先後；agent-clear、image-gen 兩條線正在改同一批檔，每一批都撞，先停在提案。

# 02 提案：剩下幾批

← [README](README.md)｜事實 [01](01-facts.md)｜做法原檔 [ext-register-1217/03](../../17/ext-register-1217/03-推薦的做法.md)

## 不變的（12-17 已裁）

- 擴充在自己模組寫常數 `PLUG`（純資料）；本體只在掛點照 `Agent.PLUGS` 叫，不寫死擴充的名字；順序一律「排在誰後面」，掛點先後照 `agent.py` 的 `PLUGGED`。
- `run()`、`ask_once()` 留在頂，照舊直接叫各擴充。
- 圖（`agentmedia`）是本體下層；`mail_gate` 的 `screen_open` 由入口傳下去；`wca`→`compact` 留著。
- 新模組只有已裁的四支：`agent_state.py`、`agent_plug.py`（第 1 批已開）、`eca_ext.py`、`eca_claude_compact.py`（後兩支還沒開）。**這次不要新名字。**

## 新情況怎麼放（照同一套，不另起設計）

| 新的 | 放哪批 | 做法 |
|---|---|---|
| `agentext`→`agentclaude`（本體的父類別在 eca 夾） | 4b | `ClaudeLineMixin` 不再是 `ExtMixin` 的父類別，改列進 eca 的 `PLUG` mixins；本體要的 `llm_run_argv` 拆成「本體 `llm_run` ＋ 掛點 `llm_argv`」（12-17 表上本來就有這個點），`claude_on` 在 help、calls 的用處隨第 2 批的登記消失。`agentclaude.py` 檔名不動 |
| `agenttools.llm_selfless`→`ecalib`、`ecaguardstart` | 4b | 掛點 `llm_selfless`，eca 在 `eca_ext.py` 登記；本體取第一個不空的理由，沒人登記＝空（現在非 eca-llm 也是空） |
| `agenthelpagent`→`timerusage` | 2 | timer 的 `PLUG['help']` 帶那兩組列；「timer 那級在不在」由 timer 登記 |
| `agentext.PLUGS`（attention、llm 用名字拼方法） | 4b | 併進 `PLUG` 已有的 `'ext'` 鍵，寫在 X 那一級（take_on、take_off、open、serve 四個方法名），不另開鍵；`agentext` 改讀 `Agent.PLUGS`，`TOP` 的順序照舊 |
| `agentextllm`→`mailgatefree.screen_busy` | 5 | `screen_busy(agent, screen_open)` 多一個參數；`mail_gate` 入口給它原樣搬來的那支；`agentextllm` 給掛點 `screen_open`（eca 在 `agentscreen` 登記，內容同原函式：延後 import、出錯當還在）。`agentextllm` 往 `mailgatefree` 旁指這件不在使用者的八處裡，留著、記下 |
| agent-clear 的 `h_clear`→`eca_forget`、`wca_forget` | 3 | 掛點 `clear`，eca、wca 各自登記；先後照 `PLUGGED` |
| `agentask`→eca 的 `interject_offered` 欄位 | 3 | 掛點 `init` 由 eca 開這個欄位；`agentask` 改問掛點（施工時看現碼定最小寫法，計畫沒寫到的停下回報） |
| `agentsrc`→`agentext.read_levels` | **4a（現在做）** | 見下 |

`agent_plug.py` 在第 2 批加照掛點叫的兩個小函式（全叫一遍、取第一個不空的）與 `Agent.__init__` 的名字檢查（12-17 的 08「名字對不到時」）。

## 先後與撞檔

agent-clear-1221 正在施工，沒交的檔有 `agentcalls`、`agenthist`、`agenthelpagent`、`agenteca`、`agentwca`、`agentbase`、`agentbasecheck`、`README.md`、`docs/modules.md`。commit-request 交檔是整檔交，**碰這些檔就會把它沒交的字一起交出去**，所以：

| 批 | 碰到的檔 | 撞不撞 | 什麼時候 |
|---|---|---|---|
| 4a：`read_levels` 搬進 `agentsrc` | `agentsrc`、`agentext`、`agent.py`、`agentfollow` | 撞（`agent.py` 被 image-gen 認領） | image-gen 交了先做這批 |
| 2：呼叫與 help | `agentcalls`、`agenthelp*`、`agenteca`、`agentwca`、`maildoor`、`agentgoal`、`agentcompact`、`agenttimer`、`agentextkern`、`agent_plug` | 撞 | agent-clear 交了再做 |
| 3：一輪、停、存、clear | `agentround`、`agentctl`、`agentsave`、`agent_state`、`agenthist`、`agentask`、eca、wca、mail、goal、compact、timer | 撞 | 同上 |
| 4b：ext 開關、`agentclaude`、`llm_selfless`、`DOMS` 由 `PLUG` 拼 | `agentext`、`agenttools`、`eca_ext.py`、`agent.py`、`agentfollow`、`agent-src`（改直接 import `agentsave.Unreadable`，08 說的）、`agenteca`、`agentwca`、`agentgoal`、`attention_plug`、`agentextllm`、`agentextkern` | 撞 | 同上 |
| 5：compact 與 claude、`mail_gate` | `agentcompact`、`eca_claude_compact.py`、`mail_gate`、`mailgatetell`、`mailgatefree`、`agentextllm`、`agentscreen`、`agenteca`（PLUG 那行） | 撞（`agenteca`） | 同上 |
| 6：文件 | `lib/agent/README.md`、`docs/`、`spec/impl/main.md` 一句 | 撞 | 最後 |

09:36 起 image-gen-1221 認領了 `agent.py`、`agentround`、`agentcompact`、`image/agentmedia`（4a、2、3、5 都碰到）。aosargs-1221 認領的是 `lib/base/aosargs.py`、`lib/llm/oaicli.py`、`lib/base/decl-check`，目前不撞。每批動手前再看一次 `git log` 與 `commit-request claims`。

## 4a 怎麼做（只搬、不改行為；兩線交了先做這批）

- `agentsrc.py`：拿掉 `from agentext import read_levels`；`read_levels` 原樣搬進來，多一個參數 `doms`（有哪幾級，照它的順序）；`load_source(S, doms)` 把它傳下去。`read_ext` 改從 `extdom` import。
- `agentext.py`：拿掉 `read_levels`；`DOMS` 照舊在這（第 4b 批才改成由 `PLUG` 拼）；`read_ext` 沒別處用了，從 import 拿掉。
- `agent.py`：`from agentsrc import load_source` 改成 `import agentsrc`（不然名字撞）；頂層自己一個 `load_source(S)` ＝ `agentsrc.load_source(S, agentext.DOMS)`；`run`、`ask_once` 與 `agent-src` 的 `A.load_source` 照舊叫它（12-17 03「`DOMS` 與 `read_levels`」：綁了 `DOMS` 的是頂層自己的函式，不算轉手）。`agent-src` 不用改。
- `agentfollow.py`：`load_source(self.src)` 改成 `load_source(self.src, DOMS)`（它已經 import `DOMS`）；拿掉沒用到的 `read_levels`。
- 檔頭一句照實改（`agentsrc` 的 `load_source` docstring 裡的 `agentext.read_levels`）。

## 驗法

- 起樹只用 `--overlay` 點名疊那四支（`agentsrc`、`agentext`、`agent.py`、`agentfollow`），**不用 `--overlay-changed`**（會把 agent-clear 沒交的檔疊進去）；另一套 `--commit HEAD` 當基準。
- 程序裡直接比：每個 `src/*`、`example/*` 原始碼夾，加兩個做壞的（某級 `meta.json` 壞掉、`.aosm` 的 meta 指到別處），HEAD 的 `agentsrc.load_source(S)` 與改後的 `agent.load_source(S)`、`agentsrc.load_source(S, DOMS)` 整份 dict 比（含 `warnings` 順序），要一樣。
- 一次性路徑（`agent-src` 的 `A.load_source`，check8 與 walk.sh 都沒走到）：兩套各跑 `S/.exec agent llm`、`agent tools ls -j`、`agent hook ls -a`，與假模型上的一次性 `agent ask -t`，輸出比。
- `X src diff`（`agentfollow`）由 `proto9/test/run` 的 updatable 那支涵蓋。兩套各跑全部 `proto9/test/run`，要全綠、過的項一樣；再各跑 `walk.sh` 的 65 個呼叫，`diff` 只准差暫存夾名、時間戳、pid。
- 靜態：`agentsrc` 不再 import `agentext`；改到的檔 `py_compile` 過；`Agent` 的方法表前後一樣。
- 收：`scratch down --rm`，前後 pgrep 對得上。

## 不做的

- 不開新檔、不改名；不碰 agent-clear 沒交的檔；不碰活樹與安裝。
- 第 0 批的 `static.py`、`checkplugs.sh` 留到第 2 批前寫（4a 用不到）。
