線 p9-split-1209 回報：DONE。拆檔做完，已經 commit `32ac3485f`，行為不變；沒有封存任何檔。

# 線 p9-split-1209 回報

← 派工：頂層（使用者 12-09 第 316 段「舊的程式要拆...沒在用的話直接封存」）

## 結論

- 範圍內（`proto9/experiments/agent-1207/`、`proto9/install/`）每個程式檔（測試也算）現在都 ≤300 行；commit `32ac3485f`（走 commit-request，沒 push）。
- 任務書列了四個超長檔，**另外掃出兩個漏掉的**：`llm-kernel` 710 行、`timerproc` 361 行（沒有 `.py` 副檔名），也一起拆了。
- 三套測試的總數跟拆之前一樣，只有計時數字不同。

## 拆成哪些檔（行數）

| 原檔（行） | 拆成 |
|---|---|
| `aoslib.py`（974） | `aoslib.py` 12（只把名字轉出去，`import aoslib as L` 照用，其他 20 幾個檔不用改）、`aosargs.py` 129（argparse、話跟旗標、第3條a 的第一行、err_text、path_check）、`aoslog.py` 79（proc 的 log）、`aosfind.py` 127（unix_addr、method、resolve）、`aostrail.py` 161（收尾、`.in/.out`）、`aoscaller.py` 226（call_stream、call_capture）、`aosserve.py` 136（`.sock` 收的那邊）、`aosdata.py` 145（找檔、role JSON、JSON Schema、read_tooldef） |
| `llm-kernel`（710） | `llm-kernel` 235、`llmkbase.py` 26（共用常數、Bad、utc_day）、`llmkconf.py` 191（模型、preset、讀 argv）、`llmksend.py` 145（送給模型、帳本）、`llmkhook.py` 147（hook）；後三個是 `LLMKernel` 的 mixin |
| `timerproc`（361） | `timerproc` 206、`timercmds.py` 165（add／rm／ls 與讀時間，`Timers` 的 mixin） |
| `agentmail.py`（336） | `agentmail.py` 275（MailMixin）、`mailspool.py` 61（信的檢查、spool；`mail-exec` 改成 import 它） |
| `tests/15-round11.sh`（351） | 前半 118（15.1～15.4）＋`tests/15b-round11-agent.sh` 233（15.5 起） |
| `tests/16-round12.sh`（375） | 前半 162（16.1～16.2）＋`tests/16b-round12-timer-mail.sh` 213（16.3 起） |

`run.sh` 在前半後面緊接著 source 後半。程式碼按行段整段搬過去、內容一字沒改，每個新檔只多了檔頭那句與 import。拆檔前後 `aoslib` 底下的名字完全一樣，每個名字在轉出時指的都是同一個物件。用一支小工具查過，沒有找不到定義的名字。

## 封存

**沒有搬任何檔。** 慣例找到了，在 `proto9/archive/README.md`：照原相對路徑擺，索引表只往下加。但範圍內查不到沒在用的程式檔：

- `kernold.py`：`kernlib.py` 第 5 行 `import kernold`，再起時用 `kernold.still_there`，還在用。
- 其他 `.py` 都有人 import，`agentbase`、`agenttimer` 由 `agent.py` 等檔 import，`kerncalls` 由 `kernlib` import。
- 可以執行的檔（`mail-exec`、`timerproc`、`hu`、`human-llm`、`eca-a2a-hook`、`layout-check`、`aoscall-shell.zsh`）都有別的檔或測試在用。`tests/` 底下每個檔都被 `run.sh` 或別的測試 source 或執行；`tools/`、`builtin/`、`llm/` 都有人指到。
- `install/` 底下的檔都在用：`test-human.sh` 由 `test.sh` 第 7 節跑，`guide/` 是使用指南。

## 測試（乾淨複本 `~/.aos/scratch/p9sp/`，PATH 已拿掉真的 CLI，三套依序跑，跑前清掉 `AOS_*`）

| | 拆前（HEAD `3bb726339`） | 拆後 |
|---|---|---|
| `run.sh` | 1776 PASS／0 FAIL（257 秒） | 1776／0（295 秒） |
| `install/test.sh` | 136／0 | 136／0 |
| `tool/test.sh` | 113／0 | 113／0 |

每一項的名稱前後逐行對過，只有 2.1、4.1 括號裡的毫秒數不同。

## 替使用者定的事

- 新檔名：`aos*.py` 七個；`llmk*.py` 四個（llmk＝llm kernel）；`timercmds.py`；`mailspool.py`；兩個測試後半在節號後面加 `b`，照 `08a`／`08b` 的前例。
- `aoslib.py` 留著當總名、只把名字轉出去，其他檔的 import 一律不改。
- `mail-exec` 改成直接 import `mailspool`。它只用到信的檢查與 spool，不用載入整個 mixin。
- `out.txt`（上一次的結果）沒有更新。
- 文件：README 的檔案表加了新檔，「現在的樣子」加一段；`docs/自己定的.md` 有兩處寫函式在哪個檔，已經跟上。`install` 是抄整夾、只排除不要的，新的 `*.py` 自動帶走，不用改。
- commit 訊息最後一行寫的是 `Co-Authored-By: Claude Opus 5.5`，不是任務書寫的 Fable 5.2：這次實際跑的是 Opus 5.5，系統給的署名也是這一行。

## 沒做的

- 貼著上限的 `agent.py`（299）、`agenteca.py`（300）、`agentcalls.py`（295）照任務書沒動。
- 範圍外的 `proto9/tool/`、`proto9/py/` 沒掃、沒拆。
- 這份回報沒有一起 commit（`wf/ws/eca-aos/p9-split-1209/` 目前沒有被 git 追蹤）。
- scratch 留在 `~/.aos/scratch/p9sp/`：`base/`、`new/` 兩份複本，`out-base/`、`out-new/` 兩份測試結果，`work/` 是拆檔用的腳本。
