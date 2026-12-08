照規範 tag `spec-1208`（[`proto9/spec/aos/`](../../spec/aos/README.md)）做的一個能跑的 agent 原型，Python 標準庫、自成一套（不靠 proto8／proto9 的 py）；目的是用實作把規範的洞逼出來。這份是入口，只寫現在的樣子；各輪做了什麼、自己定的、舊的洞在 [`docs/`](#檔案一覽)。

# agent-1207：照 spec-1208 的 agent 原型

← [proto9](../../README.md)｜規範：[proto9/spec/aos/](../../spec/aos/README.md)（tag `spec-1208`）｜洞：[洞115起-第十二輪](../../../proto8/thinking/2026-12/08/洞115起-第十二輪.md)、[洞100起-第十一輪](../../../proto8/thinking/2026-12/08/洞100起-第十一輪.md)、[洞1到99](docs/洞1到99.md)｜歷史：[各輪紀錄](docs/各輪紀錄.md)

## 現在的樣子

**結論（12-08，第十二輪做完、之後拆檔）：base、kernel、proc、hook（agent 這邊）、llm、agent-src、tooldef、agent、timer、mail 與擴充 goal、tools-call、compact 都做了；`./run.sh` 1103 項 PASS、0 FAIL（約 460 秒，不連網），`./real.sh` 用 `chatgpt-gpt-6-sol` 31 項 PASS、0 FAIL（約 50 秒）。** 12-08 第十二輪之後把 `agent.py`、`run.sh`、README 照職責拆開（只改結構、行為不變；測項的名字與數量不變），報告在 [原型拆檔-1208](../../../proto8/thinking/2026-12/08/原型拆檔-1208.md)。

照的規範：tag `spec-1208` 的各檔，加上 tag 之後改過的三份——kernel 0.3.0（第 27、29 條補的句子）、agent・執行中的本體 0.2.1（第 26、32、34 條補的句子）、mail 0.2.1（第 9、11 條拿掉直接寫檔的字）。這幾句原型在第十一、十二輪就是這樣做，對過、沒改。之後（12-08 14:42）規範又改了 timer 0.2.1、mail 0.2.2、agent・執行中的本體 0.2.2、擴充 compact 0.1.1（補第十二輪的洞 116～133 裡的 11 個，多半是把原型取的做法寫進條文），**原型還沒逐條對過這四份**，下面表裡寫的是原型照的版號。

## 怎麼跑

- **`./run.sh > out.txt 2>&1`**：一鍵驗收（假模型 `fake-llm`，不連網）。一定要在這個夾裡用 `./run.sh` 跑（它會 `exec timeout … "$0"` 給自己整支 600 秒上限）；每個指令 20 秒上限；暫存在 `~/.aos/scratch/agent-1207/run-<時間>-XXXX/`（不刪）；開頭 unset 所有 `AOS_*`；結尾殺掉 kernel、確認沒留下行程、所有 log 沒有 `BUG`／`Traceback`，最後一行 `TOTAL: N PASS, M FAIL`。`run.sh` 本身只剩開頭的準備與結尾的 `TOTAL`：共用函式在 `tests/lib.sh`、測試用的 hook／工具／伺服器與 kernel 在 `tests/fixtures.sh`、每一節一個 `tests/<節號>-<名>.sh`，照原本的順序 source（1～12、14、15、16，最後 13）。節與節共用前面起的 kernel、agent 與變數，**不能只跑某一節**。跑的時候不要改 `run.sh` 與 `tests/` 底下的檔。
- **`./real.sh > real-out.txt 2>&1`**：接本機 LiteLLM proxy（`localhost:4000`）的真模型跑幾題（可帶一個參數換模型，例如 `./real.sh chatgpt-gpt-6-luna`；只准 gpt／chatgpt 系）；proxy 沒開就印 `SKIP`、退 0。整支 300 秒上限。
- 期待值的寫法（`t` 的第二個參數）：`0`＝成功（返回 0、第一行不是 `error: `）、`E`＝失敗（返回非 0 且不是 3、第一行 `error: `〔我們的習慣〕）、`E<n>`＝返回 n 的失敗、`T`＝收下了還沒做完（返回 3）、純數字＝只看返回碼。
- 拆檔前 README 寫的細節（各節起了哪些測試伺服器、real.sh 每一步問什麼）照原字在 [docs/拆檔前的檔案表與跑法.md](docs/拆檔前的檔案表與跑法.md)，現在仍然對。

自己接真模型：`./aoscall X agent llm set $(realpath llm/litellm) --model chatgpt-gpt-6-sol`（`llm set` 後面的參數原樣帶給它：`--model`、`--url`〔預設 `http://localhost:4000/v1/chat/completions`〕、`--effort`〔送成 `reasoning_effort`〕、`--temperature`、`--max-tokens`、`--timeout`〔預設 120 秒〕）。

自己玩：

```sh
./kernel /tmp/K &                                   # 起一個 kernel
./aoscall /tmp/K kernel exec "$(realpath defs/alice)" # 印 alice（只收絕對路徑；--cwd <絕對路徑> 可選）
./aoscall /tmp/K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'
./aoscall /tmp/K/kernel/procs/alice/agent/status     # 可讀檔：印出 agent 的狀態
./aoscall /tmp/K kernel ls -l                       # alice TAB running TAB …/defs/alice
./aoscall /tmp/K kernel kill alice; ./aoscall /tmp/K kernel start alice   # 停了留著、再起接著原 history
./layout-check /tmp/K                               # ok
./aoscall defs/alice agent ask hi       # 一次性
```

## 檔案一覽

給人叫的（入口沒變）：

| 檔 | 做什麼 |
|---|---|
| `kernel` | kernel 常駐：`kernel K` 開 `K/.sock`、`K/kernel/.sock` 與 `K/kernel/<子指令>.sock`，事情交給 `kernlib.Kernel` |
| `aoscall` | 給殼用的呼叫：`aoscall ROOT [argv...]`，stdin 照轉，返回碼是對方的（走 `.sock`／`.in/.out` 的是收尾的 N，沒收尾 125） |
| `agent-src` | 原始碼夾的 `.exec`（`defs/alice/.exec` 連到它）：不帶 argv、有 `AOS_PROC_SELF` 就起成一隻跑著的 agent（叫 `agent.run`）；`agent ask` 一次性；`agent llm|system|tools|hook` 唯讀 |
| `timerproc` | timer 0.2.0 的 timer proc（agent 起、不登記在 kernel；stdin 結束就停） |
| `mail-exec` | `X/agent/mail/.exec` 連到它：X 跑著就轉給 `X/agent/.sock`，停著時 put 放進 `X/agent/mail/spool/` |
| `layout-check` | 根基佈局的檢查：`layout-check ROOT...` 印違規、返回 1，沒有就 `ok`、0；也查 kernel 留著的 proc 根基 |
| `fake-llm` | 假模型：最後幾句 user 寫 `use NAME {json}` 就回 call；`slow S`、`llmfail`、`badjson`、`park`、`usage A B`、`show …` 等 |
| `llm/litellm` | 真的 llm：llm 介面 ⇄ OpenAI chat completions，打本機 LiteLLM proxy；只准 `chatgpt-*`／`gpt-*`；不讀、不送、不印任何金鑰 |

程式庫（Python 模組，都在這一層；`agent.py` 的各部分是 `Agent` 類別的 mixin）：

| 檔 | 管什麼 |
|---|---|
| `aoslib.py` | 共用：呼叫規則（找法只往下、`.aosm` deep、自己執行／`.sock`／`.in/.out`、普通檔印出、收尾）、unix socket 小伺服器、長路徑、argparse、log 行、找檔規則、role JSON、JSON Schema 小子集、讀 tooldef |
| `kernlib.py` | kernel 本身：exec、kill、add、rm、ls、start、sleep、wake、procs、log；名冊；`kernel` 與 agent（agent 也是 kernel）共用 |
| `agent.py` | `Agent` 類別本身（狀態、status、警告、存檔與再起 `save.json`）、`run`（起成一隻跑著的 agent：開 sock、當 kernel、收 spool、發 started、開 timer、停）、`ask_once`（一次性 ask）；`agent-src` 只 import 它 |
| `agentbase.py` | 大家共用的常數（內建事件、env 名、返回碼、逾時、timer／mail／compact 的設定）、行程 log、事件 id 檢查、ask／停的英文、`reply` 等小工具 |
| `agentsrc.py` | 原始碼夾：`load_source` 讀預設（llm、system、tools/、hooks/），與 `hook ls`、`tools ls [-j]`、`tools get` 的列法 |
| `agenttalk.py` | 說話：say、listen、ask（`-t`、`-k`）、chat |
| `agentround.py` | 迴圈與一輪：收話、問 llm、跑工具呼叫、結束（答到、停下等下一句、擱著、cancel、agent 停） |
| `agenttools.py` | 工具：送給模型的 tooldef、跑模型的工具呼叫、擴充 tools-call（`agent tools call`）、`agent tools …` |
| `agenthook.py` | hook：notify 一列、能擋的 gate、before_tool 換參數、emit、`agent hook …`、停時讓 notify 跑完 |
| `agentusage.py` | 用量：讀回覆的 `usage`、`last`／`total`、`llm` 事件、`agent tokens` |
| `agentctl.py` | 停與 `agent ctl pause|resume|cancel|retry`、丟停下的輪 |
| `agentcompact.py` | 擴充 compact：`agent compact [-k K] [指示]` |
| `agentgoal.py` | 擴充 goal：`agent goal …`、提醒 |
| `agentcalls.py` | 收到的呼叫怎麼分：proc 自己的（`ctl stop`、`state`、`src`、`log`、`cwd`）、`kernel …` 交給 kernlib、`agent …` 分給各部分、`agent history …` |
| `agentmail.py` | mail 0.2.1：信的檢查、spool（`mail-exec` 也用）、`MailMixin`（put、send、ls、show、rm、new_mail） |
| `agenttimer.py` | agent 這邊的 timer：`TimerLink` 起 `./timerproc`、用 JSON 行講話、當掉再開、把 `agent timer …` 交給它 |

範例與出廠的：

| 檔 | 做什麼 |
|---|---|
| `defs/alice/` | 範例原始碼夾：`.exec`、`agent/llm`、`agent/system.md`、`agent/tools/{echo,add}`、`agent/hooks/before_tool/blockable/deny-danger`、`agent/hooks/new_mail/notify/mail_notify` |
| `tools/` | 範例工具：`echo`、`fail`、`notool`（檔案）、`add/`、`sleep/`（資料夾＋`tooldef.json`） |
| `builtin/` | 出廠附的：`goal_done`（工具）、`goal_remind`（done 的 notify hook）、`mail_notify`（new_mail 的 notify hook）、`compact_auto`（llm 的 notify hook，預設不掛） |

測試：

| 檔 | 做什麼 |
|---|---|
| `run.sh`、`out.txt` | 一鍵驗收與上一次的結果；`run.sh` 依序 source 下面的檔 |
| `tests/lib.sh` | 共用函式：`ok`、`no`、`x`、`t`、`xt`、`c`、`waitfor` 與幾個小查詢 |
| `tests/fixtures.sh` | 第 1 節之前的準備：測試用的 hook、工具、`.in/.out` 與 `.sock` 小伺服器、kernel `$K`、`newagent` |
| `tests/01-call-format.sh` … `tests/16-round12.sh`、`tests/13-end.sh` | 每一節一個檔（見下一節的表） |
| `real.sh`、`real-out.txt` | 真模型跑幾題與上一次的結果（proxy 沒開就 SKIP） |

舊紀錄（照原字從 README 搬來）：

| 檔 | 內容 |
|---|---|
| [docs/各輪紀錄.md](docs/各輪紀錄.md) | 第一～十二輪各做了什麼、各輪的結論與結果、「改掉的」 |
| [docs/自己定的.md](docs/自己定的.md) | 規範沒說或叫我們自己定、原型自己取的做法（成敗、收尾、找法、逾時、警告…） |
| [docs/洞1到99.md](docs/洞1到99.md) | 第一～十輪碰到的洞 1～99 與當時怎麼處理 |
| [docs/拆檔前的檔案表與跑法.md](docs/拆檔前的檔案表與跑法.md) | 拆檔前的「夾裡有什麼」「一鍵重現」 |

## 每份規範做到哪

條號照 `proto9/spec/aos/` 各檔的編號（版號是原型照的那一版）；「run.sh 節」是 `tests/` 的檔（舊節裡也有跟著改的項，細節在 [各輪紀錄](docs/各輪紀錄.md)）。

| 規範（版號） | 在哪做 | run.sh 節 | 沒做、沒測的 |
|---|---|---|---|
| [base](../../spec/aos/base.md) 0.1.0（呼叫規則、佈局） | `aoslib.py`、`aoscall`、`layout-check` | 1、14（14.8、14.12～14.14）、15.3 | |
| [kernel](../../spec/aos/kernel.md) 0.3.0 | `kernlib.py`、`kernel`；agent 也是 kernel：`agent.py` 的 `run`、`agentcalls.py` | 2、14、15.1 | |
| [proc](../../spec/aos/proc.md) 0.2.0 | `agent.py`（state、status）、`agentcalls.py`（ctl stop、state、src、log、cwd、未知呼叫回 2） | 3、14.5、15.2 | |
| [hook](../../spec/aos/hook.md) 0.1.0（agent 這邊） | `agenthook.py` | 10、15.4 | |
| [llm](../../spec/aos/llm.md) 0.1.0 | `agentround.py`（叫 llm、擱著）、`fake-llm`、`llm/litellm` | 8、8a、8c、8b、15.5；real.sh | |
| [agent-src](../../spec/aos/agent-src.md) 0.2.0 | `agent-src`、`agentsrc.py`、`agent.py` 的 `ask_once` | 4、15.7 | |
| [tooldef](../../spec/aos/tooldef.md) 0.2.0 | `aoslib.read_tooldef`、`agenttools.py`、`tools/` | 9 | |
| [agent](../../spec/aos/agent.md) 0.2.1 | `agent.py` 與各 mixin：說話 `agenttalk`、一輪 `agentround`、工具 `agenttools`、事件與 hook `agenthook`、ctl `agentctl`、history 與各呼叫 `agentcalls`、存檔與再起 `agent.py`、用量 `agentusage`、timer `agenttimer`、mail `agentmail` | 5、6、7、11、14、15.5、16.1 | 第 42 條（不記帳）沒東西做 |
| [timer](../../spec/aos/timer.md) 0.2.0（agent 第 51～55 條） | `timerproc`、`agenttimer.py` | 16.3 | 第 4 條「最多晚 1 秒」只測了每秒叫得到；第 5 條的休眠、時鐘往後調；第 9、10 條沒東西做 |
| [mail](../../spec/aos/mail.md) 0.2.1（agent 第 56～60 條） | `agentmail.py`、`mail-exec`、`builtin/mail_notify` | 16.4 | 第 10 條沒東西做；put 碰到「正在起、`.sock` 還沒開」那一瞬間 |
| [ext/goal](../../spec/aos/ext/goal.md) 0.1.0 | `agentgoal.py`、`builtin/goal_done`、`builtin/goal_remind` | 12 | |
| [ext/tools-call](../../spec/aos/ext/tools-call.md) 0.1.0 | `agenttools.py` 的 `tools_call` | 15.6；real.sh 4d | |
| [ext/compact](../../spec/aos/ext/compact.md) 0.1.0 | `agentcompact.py`、`builtin/compact_auto` | 16.2；real.sh 4e | 第 6 條的「沒設 llm」（llm 沒辦法取消設定）；第 10 條是提醒 |

每一條怎麼做、哪一項測的，第十一輪、第十二輪的逐條寫在 [各輪紀錄](docs/各輪紀錄.md) 的「第十一輪」「第十二輪」兩節；規範沒寫、原型自己取的，`tests/` 裡註「規範沒寫，原型取的（洞 N）」。

## 沒做的，留給哪一輪

- **第十三輪**：[llm kernel](../../spec/aos/llm-kernel.md)、[user](../../spec/aos/user.md)（使用者專區）。
- **第十四輪**：[eca](../../spec/aos/eca.md)、[ext/llm-self](../../spec/aos/ext/llm-self.md)、[home](../../spec/aos/home.md)（安裝佈局）、[iface](../../spec/aos/iface.md)、[iface-check](../../spec/aos/iface-check.md)、安裝。

新東西放哪：agent 的新部分照現在的樣子另開一個 `agent<名>.py` 的 mixin（共用常數放 `agentbase.py`），在 `agent.py` 的 `class Agent(...)` 加上它、在 `agentcalls.py` 的 `h_agent` 分過去；新的測試開新的一節 `tests/<節號>-<名>.sh`，在 `run.sh` 的 source 清單裡加在 `13-end.sh` 之前。

## 洞在哪

- 第十二輪（115 起）：[洞115起-第十二輪](../../../proto8/thinking/2026-12/08/洞115起-第十二輪.md)
- 第十一輪（100～114）與洞 83～99 後來的樣子：[洞100起-第十一輪](../../../proto8/thinking/2026-12/08/洞100起-第十一輪.md)
- 第一～十輪（1～99）：[docs/洞1到99.md](docs/洞1到99.md)

**留意**：`run.sh` 約 460 秒，離整支 600 秒的上限剩約 140 秒；機器忙時要留意，再加測項要看總時間。
