# agent-first-1204：第一版 agent 介面，能讓你摸到三個大題的小原型

**結論：照 [agent介面規劃-1204](../../../proto8/thinking/2026-12/04/agent介面規劃-1204.md) 第 4 節的「第一版對外六樣」做出來了**（入口 `.aos/.meta/call`、`say`、`ask`、`state`、`.aos/proc`、一份宣告檔），主迴圈照你 11-06 的 `func agent(llm, prompts, tools)` 一行一行對得上。三個還沒裁的大題，每題的做法都是開關，`demo-q1.sh`～`demo-q3.sh` 把兩（三）種並排跑給你看。接得上 [kernel-first-1204](../kernel-first-1204/README.md)：`K/exec alice` 出現在 `K/procs/alice`，`K/procs_ctl kill alice` 回 0 時那格已經不見。`aos-here` 依 cwd 找直接 call 起的 agent。`python3 tests/run.py` 76 項全過（約 30 秒），跑完不留行程、cgroup、暫存夾、`__pycache__`。

**開關的預設都是規劃推薦的那個（甲＝a）。這份不替你定方向**，只讓兩種做法都摸得到。模型是假的（`lib/fake_llm.py`，照腳本回、不連網）；換成真的只要把 `alice/llm` 這個連結換掉。

12-04 下午照第 21～23 段收斂：`procs_ctl` 改成 call 的寫法；「依 cwd 找」收成最單純的一種（不另外記帳，掃 `P/.aos/proc/cwd`），原本的 `lib/cwdreg.py`、`cwd/` 那棵樹、三個開關、`--up`、`-l` 與邊緣測試都拿掉了。

## 兩分鐘試一遍

照抄就能跑（bash）。直接 call 起來的 agent **不在你的 cwd 留任何東西**；`P`、log、kernel 都放在暫存夾，最後整個刪掉：

```sh
cd proto9/experiments/agent-first-1204
T=$(mktemp -d); export AOS_AGENT_RUN=$T/run               # 0. P 放這裡（不設就是 $XDG_RUNTIME_DIR/aos/proc/<PID>）
../kernel-first-1204/aos-call ./alice 2>$T/agent.log &    # 1. 起一隻＝call 它的原始碼夾
A=$!; P=$AOS_AGENT_RUN/$A; sleep 0.5; ls -A $P            #    $! 就是 agent 的 PID → .agent.sock .aos ask llm prompts say state tools
cat $P/state                                              # 2. aos_name: alice / aos_pid / stage: idle / queue: 0 / switches
$P/say hello                                              # 3. say：收下就回，印這句的編號
$P/ask "use echo abc"                                     # 4. ask：等這一輪的回答 → answer to: use echo abc ; tools said: abc
./aos-here                                                # 5. 依 cwd 找：印 $P
./aos-here ask hi                                         #    剛好一隻，直接問它 → answer to: hi
kill $A; ls -A .                                          # 6. 停（SIGTERM：自己收好、P 拿掉）；cwd 跟起之前一樣
R=$T/R; ../kernel-first-1204/aos-kernel $R 2>$T/kernel.log & K=$!   # 7. 經 kernel 起
sleep 0.5; $R/exec $PWD/alice 2>>$T/agent.log &
sleep 0.5; ls $R/procs; $R/procs/alice/ask "via the kernel"   #    alice / answer to: via the kernel
$R/procs_ctl kill alice; echo $?; ls $R/procs             # 8. kill：0，那格已經不見（背景那次 exec 拿到 137）
kill $K; rm -rf $T; unset AOS_AGENT_RUN                   # 9. 收：停 kernel（它刪掉自己的夾）、刪暫存
```

三題各跑一支（各幾秒）：`./demo-q1.sh`、`./demo-q2.sh`、`./demo-q3.sh`。

## 介面與行為

**介面**（`S`＝原始碼夾，例 `alice/`；`P`＝跑起來那隻的夾）：

| 成員 | 用法 | 回什麼 |
|---|---|---|
| 入口 `S/.aos/.meta/call` | `aos-call S [--q1=a\|b] [--q2=a\|b] [--q3=a\|b\|c] [--use-link]`：起一隻（直接 call，自己擺 `P`）；`K/exec S [開關]`：經 kernel 起，`P`＝`K/procs/alice` | 跑到被停；SIGTERM＝143；被 `procs_ctl kill`＝137 |
| `P/say 一句話` | 交一句話；沒給就讀 stdin | 0 收下了（不是做完了）、2 用法錯、3 沒在跑 |
| `P/ask 一句話` | 交一句話、等這句落進去的那一輪的最後回答 | 0 有回答、1 這一輪沒回答（模型失敗）、3 沒在跑、4 回答前它就結束了 |
| `P/state` | `cat` 看：`aos_name`、`aos_pid`、`stage`（idle／thinking／工具名）、`queue`、`switches` | — |
| `P/.aos/proc -> /proc/<PID>` | 算不算數＝走得進去、不是殭屍；`P/.aos/proc/cwd` 就是它現在的 cwd | — |
| 宣告檔 `S/.aos/decl` | `decl/` 三種候選寫法（JSON、LuaLS、一行一個簽章），內容相同；原型不讀它 | — |
| `aos-here [say\|ask 一句話]` | 依 cwd 找直接 call 起的 agent（見下節） | 0 有、1 沒有；say／ask：那支的、3 沒有、5 不只一隻 |

`P` 裡另外還有 `prompts`（題 2）、`llm`、`tools`（連到 `S` 的），`P/.aos/.meta/call -> ../../ask`（題 3 a、b）。agent 自己的 log 寫在 stderr：`agent[PID] <CLOCK_MONOTONIC 秒> <事件>`。

**行為**（在實驗夾裡、設好 `AOS_AGENT_RUN=$T/run`；`C=../kernel-first-1204/aos-call`）：

| 行為 | 指令 | 會看到 |
|---|---|---|
| 起 | `$C ./alice & A=$!; P=$AOS_AGENT_RUN/$A` | 約 0.1 秒後 `P/say` 出現（`say` 最後擺：在＝準備好）；cwd 裡什麼都沒多 |
| say | `$P/say hello` | 馬上回，印這句的編號 |
| ask | `$P/ask "use echo abc"` | `answer to: use echo abc ; tools said: abc`；`$C $P hi` 也是 ask（題 3 a） |
| 看 state | `cat $P/state` | `stage: idle`；做工具時 `stage: slow`，`queue` 是還沒輪到的句數 |
| 依 cwd 找 | `./aos-here`；`./aos-here ask hi` | 印 `$P`；剛好一隻就直接問。兩隻：退 5、列出兩個 `P/ask`、什麼都沒送；沒有：退 3 |
| 被 kernel 起 | `$R/exec $PWD/alice &` | `$R/procs/alice/` 出現，它就是 `P`（`AOS_SELF`）；`aos-here` 不列它 |
| 被 kill | `$R/procs_ctl kill alice; echo $?` | `0`，那格已經不見；起它的那次 exec 拿到 137；它手上的工具或模型那支一起收（kernel 用 cgroup 圈） |
| 停 | `kill $A` | 退 143，殺掉手上的工具、`P` 整個拿掉。`kill -9 $A`：`P` 留著、`.aos/proc` 斷了；`aos-here` 跳過它、不刪 |

## 依 cwd 找（`aos-here`）

不另外記帳：每隻自己擺夾的 agent 的 `P` 裡本來就有 `.aos/proc -> /proc/<PID>`，所以 `P/.aos/proc/cwd` 就是它現在的 cwd。`aos-here` 掃 `$AOS_AGENT_RUN/*/`（沒設＝`$XDG_RUNTIME_DIR/aos/proc/*/`，跟 agent 擺 `P` 的地方同一處），留下 `.aos/proc` 算數（走得進去、不是殭屍）而且 cwd 等於現在這個夾（兩邊都解開連結再比）的，一行印一個 `P`。`aos-here say|ask 一句話`：剛好一隻才送。

- 從連結走進來的 cwd 查得到（兩邊都比解開後的路徑）；子夾查不到上層的；cwd 跑到一半被改名，用新名字查得到（讀的是它「現在」的 cwd，沒有舊紀錄要對）。
- 掃到 `.aos/proc` 走不進去的 `P`（被 `kill -9` 留下的）只跳過、不刪：`aos-here` 是查詢工具，而它掃的 `$XDG_RUNTIME_DIR/aos/proc` 是所有自己擺夾的 proc 共用的地方（12-04 晚改；原本會順手刪）。
- 經 kernel 起的不在這裡找，從那個 kernel 的 `procs/` 找【擬】。
- 選項與 12-04 下午那一版的實測在 [依cwd找-1204](../../../proto8/thinking/2026-12/04/依cwd找-1204.md)（頂端的註說明為什麼收成這樣）。

## 三題各自怎麼試

開關：起的時候給環境變數 `AOS_AGENT_Q1=a|b`、`AOS_AGENT_Q2=a|b`、`AOS_AGENT_Q3=a|b|c`，或參數 `--q1=b` 等（參數優先；經 `K/exec` 起時只能用參數，見規格問題第 2 條）。現在用的是哪個，`state` 的 `switches` 那一行看得到。

### 題 1：做到一半有人插話（`./demo-q1.sh`，約 8 秒）

A 在 0 秒 `ask "use slow 2"`，B 在 0.5 秒 `ask "and one more thing"`。

- **a（照你 pseudo code 的順序）**：B 的話在收件匣等，工具做完、下一次問模型之前加進去；模型只再被問一次，同一個回答給 A 和 B（`answer to: use slow 2 | and one more thing ; tools said: slept 2`）。
- **b（排隊）**：A 那一輪整個做完、A 拿到只關於 A 的回答，B 的話才進去、再問一次，B 拿到只關於 B 的回答。

兩者在程式裡只差一個條件（`lib/agent.py` 的 has_prompt 那行多 `or not batch`），就是 pseudo 4.7 說的「第 14 行多一個條件」。

### 題 2：`prompts` 跑起來之後怎麼露（`./demo-q2.sh`，約 3 秒）

- **a（記憶體＋一個讀的入口）**：`P/prompts` 是一支程式，執行才印出對話；`P` 底下唯一的普通檔是 `state`。
- **b（真的檔）**：`P/prompts/` 是夾，一則一檔（`0001-user`、`0004-assistant`…）。`cat` 看得到；`rm` 一則之後，下一次問模型就看不到那則了。

### 題 3：call 一個 agent 的夾是什麼意思（`./demo-q3.sh`，約 4 秒）

- **a（推薦）**：call 原始碼夾＝起一隻；call 活著的夾＝`ask`。另一隻 agent 把它當工具只要一個連結：`bob/tools/alice -> alice 的 P`。call 原始碼夾帶話＝拒絕（退 1）。
- **b**：跟 a 一樣，再加上 call 原始碼夾**帶話**＝起來、做一輪、印回答、結束（每次都是新的一隻，沒有記憶）。
- **c**：活著的夾不給 call（`aos-call` 回 126）；只能用它的 `say`／`ask`。

## 佈局

```
agent-first-1204/
├── alice/                         一隻 agent 的原始碼夾 S
│   ├── .aos/.meta/call -> ../../../lib/agent.py    入口：主迴圈
│   ├── .aos/decl -> ../../decl/alice.json           宣告檔
│   ├── llm -> ../lib/fake_llm.py    prompts/0000-system    tools/（echo slow upper .aos/decl）
├── lib/
│   ├── agent.py      主迴圈（對到 pseudo code）與起動
│   ├── place.py      自己的夾 P：在哪、擺什麼、state、收尾；開關
│   ├── inbox.py      收話的口：P/.agent.sock 加一個記憶體裡的收件匣
│   ├── msgs.py       prompts 的兩種放法（題 2）
│   ├── client.py     say／ask／prompts（同一支，看被叫的名字）
│   ├── here.py       aos-here 本體
│   └── fake_llm.py   假模型（檔頭有它的腳本：use 工具 參數、what tools、how many、LLMFAIL）
├── decl/  alice.json  alice.lua  alice.txt          宣告檔三種候選寫法
├── demo-q1.sh  demo-q2.sh  demo-q3.sh  demo/        三題的並排 demo
├── aos-here -> lib/here.py
└── tests/  run.py  t_basic.py  t_questions.py  t_cwd.py  lib.py
```

跑起來的 `P`：`.aos/proc`、`.aos/decl -> S/.aos/decl`、`.aos/.meta/call -> ../../ask`（題 3 a、b）、`state`、`say`、`ask`、`prompts`、`llm`、`tools`、`.agent.sock`（say／ask 跟主迴圈講話用，實作不是介面）。開了 `--use-link` 才在 cwd 留 `.aos/agent/use -> P`。

## 主迴圈怎麼對到 pseudo code

`lib/agent.py` 的 `Agent.agent()`，註解標了兩種號碼：`11-06:` 引你原文那一行；`L<n>` 是 [agent介面pseudo-1204](../../../proto8/thinking/2026-12/04/agent介面pseudo-1204.md) 第 3 節那段的行號。

| 你的 11-06 | pseudo 第 3 節 | 這裡 |
|---|---|---|
| `func agent(llm, prompts, tools):` | L1 | `def agent(self, llm, prompts, tools)` |
| `while 1:` | L6 | `while not self.done:`（只有題 3 b 那一輪做完才會 done） |
| `if has_tool_call:` / `do_tool & break` | L8～L13 | 一次做一個工具，結果寫回 prompts，回到迴圈頂 |
| `elif has_prompt:` / `add_prompt & break` | L14～L18 | 收一句話進 prompts、記下誰在等；q1=b 多一個條件 |
| （fable 補的）問模型 | L19～L28 | 沒有要叫的工具＝最後的回答，交給這一輪的每個人 |
| （沒事） | L30～L32 | 寫 state 成 idle，睡到有人說話 |

叫模型與叫工具都經 `../kernel-first-1204/aos-call`，所以工具也可以是資料夾——另一隻 agent 的活夾就是這樣被當工具的。

## 我自己挑的【擬】

1. 收話的口是一個 unix socket（`P/.agent.sock`）加記憶體裡的收件匣，不是一句一檔的夾（12-02「預設什麼檔都不寫」；迴圈卡在等模型時也收得下）。
2. `state` 的 `queue` 由收話那條線當場更新，`stage` 由主迴圈寫；多一欄 `switches`。
3. `llm` 的呼叫慣例：`llm PROMPTS TOOLS`，PROMPTS 是夾的路徑或 `-`（JSON 走 stdin）；回一行 JSON `{"text", "calls": [{"name", "args"}]}`。工具的參數整串當一個 argv 傳。
4. q2=b 的檔名 `NNNN-角色`；夾是唯一的真相。q2=a 的 `P/prompts` 只能讀。
5. 直接 call 起時 `P` 在 `$AOS_AGENT_RUN/<PID>`，否則 `$XDG_RUNTIME_DIR/aos/proc/<PID>`，再否則 `/tmp/aos-<UID>/proc/<PID>`；cwd 裡什麼都不留（你 12-04 說舊的 `use` 連結「不應該這樣吧，不對吧」）；舊行為在 `--use-link`／`AOS_AGENT_USE_LINK=1` 後面，預設關。
6. 客氣地停（SIGTERM）：殺掉手上的小孩、整個 `P` 拿掉。被 kill 就什麼都來不及。
7. 題 3 a、c 帶了話就拒絕（退 1），不默默忽略；b、c 也都做了。
8. 依 cwd 找：經 kernel 起的不在這裡找（上一節）。

照規劃第 8 節做的小【擬】：1～8、10～13（只做 kill 與 SIGTERM）、15～18。沒做：9（call 時換參數）、14（取消）、19。

## 做的時候發現的規格／規劃問題（沒改規格，等你）

1. **`state` 由迴圈寫，迴圈卡住時就不會更新**：`queue` 會是舊的。這裡讓收話那條線寫，所以「`state` 是 agent 每一步自己寫下的字」不完全成立。
2. **經 `K/exec` 起時，呼叫者的環境變數傳不進去**（kernel 用自己的環境），開關只能靠參數。
3. **題 3 b 跟簽章 A1 撞位置**：簽章寫 `call S (llm?, prompts?, tools?)`，題 3 b 要 `call S (一句話)`，都用位置參數就分不出來。
4. **另一隻 agent 當工具時，它的宣告不會自己進到 `tools/.aos/decl`**（demo 裡是手寫的）。
5. **工作區被寫**（已改，等你定去留）：舊的 `W/.aos/agent/use` 找法現在在 `--use-link` 後面；`aos-here` 不靠它。
6. ~~被 SIGKILL 時手上的工具還活著~~：經 kernel 起的已解（kernel 用 cgroup 圈，`procs_ctl kill` 一起收）；直接 call 起的被 `kill -9` 時照舊會留下（沒有人圈它）。
7. ~~`aos-call` 的錯誤訊息是中文~~：已改成英文（kernel-first-1204 那邊）。

## 已知的洞（這版不防）

- **PID 被重用**：一隻被 `kill -9` 後，它的 `P/.aos/proc` 指到的 PID 若被別的行程拿走，`aos-here` 會把那個 `P` 當活的（cwd 剛好一樣時還會列出來）。
- 直接 call 起的 agent 沒被圈：被 `kill -9` 時它手上的工具或模型那支會留著。
- 被 `kill -9` 的留下的 `P` 現在沒有人清（`aos-here` 不再刪；它在 tmpfs 上，關機才沒）。

## 沒做的

- `ctl`（含 `stop`、`cancel`）、`listen`、壓縮、取消、工具的期限、鎖、存檔、暫停；call 時換 `llm`／`prompts`／`tools`；真的模型；q2=b 在「迴圈等模型時外面改檔」；宣告檔的檢查工具。

## 量到的數字

`python3 tests/run.py` 最後一段量的（12-04 公司這台 WSL2，負載高，只看數量級）：起一隻（直接 call，到 `P/say` 出現）約 90 ms；經 `K/exec` 約 173 ms（kernel 多搬一次 cgroup）；`K/procs_ctl kill alice` 整次 call 約 43 ms；`ask` 來回（假模型延遲 0）約 125 ms，扣掉假模型自己約 49 ms；`aos-call true` 約 34 ms。幾乎全是起 Python 的錢。

## 測試

`python3 tests/run.py`（約 30 秒，要 kernel-first-1204 能用的 cgroup）：在 `mktemp` 開的暫存夾裡當工作區、起 agent、起 kernel，76 項：第一版六樣、預設不在工作區留東西與 `--use-link`、工具與模型失敗、狀態、SIGTERM 與 SIGKILL、三題的每個開關、依 cwd 找（同一個 cwd 兩隻、`kill -9` 後查不到且殘留不被刪、連結走進來的 cwd、子夾、cwd 改名、經 kernel 起的不列）、接 kernel、量數字。收尾照記號殺光行程、確認沒有留下的 cgroup、刪暫存夾、確認沒有 `__pycache__`。

家機重跑（12-04 晚，Manjaro，在自己的 `systemd-run --user --scope` 裡）：76 項全過（`aos-here` 改成不刪之後）。直接 call 起一隻約 29 ms、經 `K/exec` 約 60 ms、`procs_ctl kill` 約 10 ms、`ask` 來回約 36 ms、`aos-call true` 約 11 ms。
