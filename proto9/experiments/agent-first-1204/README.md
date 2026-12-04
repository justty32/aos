# agent-first-1204：第一版 agent 介面，能讓你摸到三個大題的小原型

**結論：照 [agent介面規劃-1204](../../../proto8/thinking/2026-12/04/agent介面規劃-1204.md) 第 4 節的「第一版對外六樣」做出來了**（入口 `.aos/.meta/call`、`say`、`ask`、`state`、`.aos/proc`、一份宣告檔），主迴圈照你 11-06 的 `func agent(llm, prompts, tools)` 一行一行對得上。三個還沒裁的大題，每題的做法都是開關，`demo-q1.sh`／`demo-q2.sh`／`demo-q3.sh` 把兩（三）種並排跑給你看。接得上今天的 [kernel-first-1204](../kernel-first-1204/README.md)：`aos-call alice` 起得來、`K/exec alice` 會出現在 `K/procs/alice`、`procs_ctl kill` 之後那格當場不見。`python3 tests/run.py` 106 項全過（12-04 下午加了「依 cwd 找」47 項之後連跑三次；之前是 59 項），跑完不留行程、不留暫存夾、不留 `__pycache__`。

**開關的預設都是規劃推薦的那個（甲＝a）。這份不替你定方向**，只讓兩種做法都摸得到。

模型是假的（`lib/fake_llm.py`，照腳本回、決定性、不連網、不用金鑰）；換成真的只要把 `alice/llm` 這個連結換掉。

## 兩分鐘試一遍

照抄就能跑（bash 或 zsh）。直接 call 起來的 agent **不在你的 cwd 留任何東西**，所以在實驗夾裡跑就好；`P`、log、kernel 都放在一個暫存夾，最後整個刪掉，repo 裡不會多東西：

```sh
cd proto9/experiments/agent-first-1204
T=$(mktemp -d); export AOS_AGENT_RUN=$T/run               # 0. P 放這裡（不設就是 $XDG_RUNTIME_DIR/aos/proc/<PID>）
../kernel-first-1204/aos-call ./alice 2>$T/agent.log &    # 1. 起一隻＝call 它的原始碼夾（直接 call，自己擺夾）
A=$!; P=$AOS_AGENT_RUN/$A; sleep 0.5; ls -A $P            #    $! 就是 agent 的 PID → .agent.sock .aos ask llm prompts say state tools
cat $P/state                                              # 2. aos_name: alice / aos_pid / stage: idle / queue: 0 / switches
$P/say hello                                              # 3. say：收下就回，印這句的編號
$P/ask "use echo abc"                                     # 4. ask：等這一輪最後的回答 → answer to: use echo abc ; tools said: abc
$P/prompts                                                # 5. 看對話（題 2 甲：在記憶體裡，執行才印）
../kernel-first-1204/aos-call $P "hi"                     # 6. call 活著的夾＝ask（題 3 甲）
kill $A; ls -A .                                          # 7. 停（SIGTERM：自己收好、P 拿掉）；cwd 跟起之前一樣
R=$T/R; ../kernel-first-1204/aos-kernel $R 2>$T/kernel.log & K=$!   # 8. 經 kernel 起
sleep 0.5; $R/exec $PWD/alice 2>>$T/agent.log &
sleep 0.5; ls $R/procs; $R/procs/alice/ask "via the kernel"   #    alice / answer to: via the kernel
echo "kill alice" > $R/procs_ctl; sleep 0.1; ls $R/procs  # 9. kill：那格當場不見（背景那次 exec 拿到 137）
kill $K; rm -rf $T; unset AOS_AGENT_RUN                   # 10. 收：停 kernel、刪暫存
```

**怎麼找到直接 call 起的那隻的 `P`**：用它的 PID。`aos-call` 是把自己 exec 成 agent（PID 不變），所以 `$!` 就是 agent 的 PID，`P` 就是 `$AOS_AGENT_RUN/<PID>`（沒設就 `$XDG_RUNTIME_DIR/aos/proc/<PID>`，再沒有就 `/tmp/aos-<UID>/proc/<PID>`）。`P/state` 的 `aos_pid` 也是同一個數。

**舊的找法還叫得回來**：起的時候加參數 `--use-link`（或環境變數 `AOS_AGENT_USE_LINK=1`；兩個都給時聽參數的，`--use-link=0` 可以把環境變數的關掉），就照 12-02 的樣子在 cwd 留 `.aos/agent/use -> P`，客氣地停時連結和它自己建的空夾都拿掉。預設關。`state` 的 `switches` 那行會寫 `use_link=0` 或 `1`。

## 依 cwd 找（12-04 下午加的，全部【擬】）

你 12-04 說「乙方，就學claude code cli，相關資訊就留在aos那邊，ql3的時候依據cwd」。這裡做了最小的一塊：**agent 起來時在 aos 那邊（不是 cwd）記一筆「這個 cwd 現在有我」，客氣地停時拿掉；一支 `aos-here` 依 cwd 查**。只記活著的（跟今天的名冊一樣），沒做「停掉的下次接著跑」。要你挑的題目在 `~/.aos/scratch/ideas-1204/cwd/options.md`。

記在哪（`lib/cwdreg.py` 檔頭有全文）：

```
$AOS_AGENT_RUN 旁邊的 cwd/              （沒設＝$XDG_RUNTIME_DIR/aos/cwd/，記憶體檔案系統，登出、重開就沒了）
└── %2Fhome%2Fme%2Fproj/                 cwd 編成一個檔名（預設百分比編碼；另有 dash＝Claude Code 式、hash）
    ├── .path                            原路徑（純文字；hash 時只能靠它看出是哪個夾）
    ├── 4242@683072 -> P                 一隻一筆：<PID>@<起動時間>，起動時間＝/proc/PID/stat 第 22 欄
    └── 4250@683190 -> P                 （同一個 cwd 第二隻）
```

- 認活的：`/proc/PID` 在、不是殭屍、起動時間對得上、`P/.aos/proc` 指著 `/proc/PID`。三樣都對才算。起動時間是學 Claude Code 的 `procStart`（它的值就是 `/proc/PID/stat` 第 22 欄，這台對過），防 PID 被別的行程重用時把舊紀錄當成活的。
- 死掉留下的（`kill -9`、被 kernel kill）：誰查到誰清。
- 開關（起的時候給；經 `K/exec` 只能用參數）：`--cwd-rec=self|all|off`（預設 self＝只有直接 call、自己擺夾的才記；all＝經 kernel 起的也記）、`--cwd-key=pct|dash|hash`、`--cwd-path=real|logical`（預設 real＝把連結解開的路徑）。也可以用環境變數 `AOS_AGENT_CWD_REC`／`_KEY`／`_PATH`；`AOS_AGENT_CWD_DIR` 可以直接指定那棵樹放哪。查的那邊的 key、path 要跟起的時候一樣。
- 記的時機：`say` 擺好之後（查得到＝講得上話）。記的那幾行擋住 SIGTERM，因為測試抓到「剛起來就被停」會留下半筆。

`aos-here` 的用法：

| 怎麼叫 | 做什麼 | 退出碼 |
|---|---|---|
| `aos-here [-C 夾] [-l]` | 印這個夾（預設 cwd）活著的 agent 的 `P`，一行一個，先起的在前；`-l` 多印 PID、名字、stage、它現在的 cwd | 0 有、1 沒有 |
| `aos-here --up` | 這個夾沒有就往上一層找，找到就停（stderr 印在哪一層找到） | 同上 |
| `aos-here say` 或 `ask` 加一句話 | 這個夾**剛好一隻**時，直接對它 `say`／`ask` | 那支的退出碼；3 一隻都沒有；5 不只一隻（stderr 列出各自的 `P/ask`，什麼都沒說出去） |

兩分鐘試一遍（bash 或 zsh；都在暫存夾，最後刪掉）：

```sh
cd proto9/experiments/agent-first-1204
T=$(mktemp -d); export AOS_AGENT_RUN=$T/run; H=$PWD/aos-here; C=$PWD/../kernel-first-1204/aos-call; A=$PWD/alice
mkdir $T/w && cd $T/w
$C $A 2>/dev/null & a1=$!                 # 在 $T/w 起兩隻
$C $A 2>/dev/null & a2=$!
sleep 0.6; $H -l                          # 兩行：P、PID、alice、idle、$T/w
$H ask hi; echo $?                        # 「2 live agents … pick one」，5
kill $a2; sleep 0.3; $H ask hi            # 剩一隻 → answer to: hi
find $T/cwd                               # 那一筆：cwd/%2Ftmp%2F…%2Fw/<PID>@<起動時間>，加 .path
kill -9 $a1; sleep 0.1; $H; echo $?       # 什麼都不印，「# removed 1 dead record(s)」，1
ls -A $T/w                                # cwd 裡什麼都沒有
cd /; rm -rf $T; unset AOS_AGENT_RUN
```

邊緣狀況（`tests/t_cwd_edge.py` 實際跑的，結果整理在選項筆記第 2 節）：同一個 cwd 兩三隻、三種編名法（含撞名與超過 255 位元組）、連結走進來的 cwd、從子夾查、跑到一半 cwd 被改名或刪掉、PID 重用、花多少時間。量到的（三次的中位數）：記一筆 75～123 µs、查一次（函式本身）34～57 µs、拿掉 15～27 µs；`aos-here` 整支 55～71 ms，其中起 Python 就要 30～37 ms。

三題各跑一支（各幾秒）：`./demo-q1.sh`、`./demo-q2.sh`、`./demo-q3.sh`。

假模型的腳本（`lib/fake_llm.py` 檔頭有全文）：你說 `use 工具名 參數` 它就叫那支工具；說 `what tools` 它列出 `tools/.aos/decl` 裡的工具；說 `how many` 它數你總共說過幾句；說 `LLMFAIL` 它就失敗（退出碼 7）；其他就回 `answer to: 你這一輪說的 ; tools said: 工具的輸出`。`FAKE_LLM_DELAY`（秒，預設 0.2）可以讓它慢一點。工具有三支：`echo`、`upper`、`slow`（睡 2 秒，用來試插話）。

## 三題各自怎麼試

開關：起的時候給環境變數 `AOS_AGENT_Q1=a|b`、`AOS_AGENT_Q2=a|b`、`AOS_AGENT_Q3=a|b|c`（還有上面的 `AOS_AGENT_USE_LINK`），或參數 `--q1=b`、`--use-link` 等（參數優先；經 `K/exec` 起時只能用參數，見「規格問題」第 2 條）。現在用的是哪個，`state` 的 `switches` 那一行看得到。

### 題 1：做到一半有人插話（`./demo-q1.sh`，約 8 秒）

A 在 0 秒 `ask "use slow 2"`，B 在 0.5 秒 `ask "and one more thing"`；假模型每次 0.3 秒。

- **a（照你 pseudo code 的順序）**：B 的話在收件匣等，工具做完、下一次問模型之前加進去；模型只再被問一次，同一個回答給 A 和 B。
- **b（排隊，agent-sock-1202 現況）**：A 那一輪整個做完、A 拿到只關於 A 的回答，B 的話才進去，再問一次模型，B 拿到只關於 B 的回答。

```
q1=a
  t= 0.01s  A      asks 'use slow 2'
  t= 0.50s  B      asks 'and one more thing'
  t= 0.79s  agent  do_tool slow '2'
  t= 2.88s  agent  tool slow exited 0: 'slept 2'
  t= 2.88s  agent  add_prompt id=B: 'and one more thing' (round now has 2)
  t= 3.41s  agent  answer given to [A, B]
  t= 3.42s  A      GOT (exit 0): 'answer to: use slow 2 | and one more thing ; tools said: slept 2'
  t= 3.43s  B      GOT (exit 0): 'answer to: use slow 2 | and one more thing ; tools said: slept 2'
q1=b
  t= 2.90s  agent  tool slow exited 0: 'slept 2'
  t= 3.45s  agent  answer given to [A]
  t= 3.45s  agent  add_prompt id=B: 'and one more thing' (round now has 1)
  t= 3.48s  A      GOT (exit 0): 'answer to: use slow 2 ; tools said: slept 2'
  t= 3.96s  agent  answer given to [B]
  t= 3.99s  B      GOT (exit 0): 'answer to: and one more thing'
```

程式裡兩者只差一個條件（`lib/agent.py` 的 has_prompt 那行多 `or not batch`），就是 pseudo 4.7 說的「第 14 行多一個條件」。

### 題 2：`prompts` 跑起來之後怎麼露（`./demo-q2.sh`，約 3 秒）

同樣問三句，然後看 `P`：

- **a（記憶體＋一個讀的入口）**：`P/prompts` 是一支程式，執行才印出對話；`P` 底下唯一的普通檔是 `state`。`ls`、`cat`、`rm` 碰不到對話。
- **b（真的檔）**：`P/prompts/` 是夾，一則一檔（`0001-user`、`0004-assistant`…，助手要叫工具時檔裡是 `call upper hi`）。`cat` 看得到，`rm` 一則之後，下一次問模型就看不到那則了。

```
q2=a  $ P/prompts
        1 user: first
        4 assistant: call upper hi
      # plain files under P now: 1: state
q2=b  $ ls P/prompts      0000-system 0001-user 0002-assistant … 0006-assistant
      $ rm P/prompts/0001-user
      $ P/ask 'how many'  →  you have said 2 things so far     （a 是 3）
      # plain files under P now: 9: 0000-system 0002-assistant … 0008-assistant state
```

兩種在交給 `llm` 時也不同（小【擬】4）：a 傳 `-`、對話攤成 JSON 走 stdin；b 傳那個夾的路徑，`llm` 自己去讀。

### 題 3：call 一個 agent 的夾是什麼意思（`./demo-q3.sh`，約 4 秒）

規劃第 7 節有三個選項，三個都做了：

- **a（推薦）**：call 原始碼夾＝起一隻、跑到被 kill；call 活著的夾＝`ask`（`P/.aos/.meta/call -> ../../ask`）。另一隻 agent 把它當工具只要一個連結：`bob/tools/alice -> alice 的 P`。call 原始碼夾帶話＝拒絕（退出碼 1）。
- **b**：跟 a 一樣，再加上 call 原始碼夾**帶話**＝起來、做一輪、印回答、結束。每次都是新的一隻，沒有記憶。
- **c**：活著的夾不給 call（沒有 `.aos/.meta/call`，`aos-call` 回 126）；只能用它的 `say`／`ask`。

```
q3=a  $ aos-call $P 'hello live one'          answer to: hello live one          (exit 0)
      $ aos-call ./alice 'hello source'        agent: takes no words when q3=a …  (exit 1)
      $ bob/ask 'use alice what is up'         answer to: use alice what is up ; tools said: answer to: what is up
q3=b  $ aos-call ./alice --q3=b 'hello source' answer to: hello source            (exit 0, 約 290 ms)
      $ aos-call ./alice --q3=b 'how many'     you have said 1 things so far      （沒有記憶）
q3=c  $ aos-call $P 'hello live one'          aos-call: …沒有 .aos/.meta/call     (exit 126)
```

## 用法

| 東西 | 怎麼用 | 退出碼 |
|---|---|---|
| `aos-call alice [--q1=…] [--q2=…] [--q3=…] [--use-link]` | 起一隻（直接 call；算呼叫者的一部分，自己擺夾；`P`＝`$AOS_AGENT_RUN/<PID>`，cwd 不留東西） | 跑到被停；SIGTERM＝143 |
| `K/exec alice [開關]` | 經 kernel 起；kernel 開格 `K/procs/alice`，agent 用那格（`AOS_SELF`） | 同上；被 `procs_ctl kill`＝137 |
| `aos-call alice --q3=b 一句話` | 題 3 乙：做一輪、印回答、結束 | 0 有回答、1 這一輪沒有回答 |
| `P/say 一句話` | 交一句話；沒給就讀 stdin | 0 收下了（不是做完了）、2 用法錯、3 沒在跑 |
| `P/ask 一句話`、`aos-call P 一句話` | 交一句話、等這句落進去的那一輪的最後回答 | 0 有回答、1 這一輪沒有回答（模型失敗）、3 沒在跑、4 還沒回答它就結束了 |
| `cat P/state` | `aos_name`、`aos_pid`、`stage`（idle／thinking／tool 名字）、`queue`、`switches`（`q1=a q2=a q3=a use_link=0`） | — |
| `P/prompts`（q2=a）／`ls P/prompts`（q2=b） | 看對話 | — |
| `aos-here [-C 夾] [--up] [-l] [say\|ask 一句話]` | 依 cwd 查活著的 agent，見「依 cwd 找」 | 0／1；say、ask 時 3 沒有、5 不只一隻 |
| `python3 tests/run.py` | 全部測試加量數字，約 40 秒 | 0＝全過 |

agent 自己的 log 寫在 stderr：`agent[PID] <CLOCK_MONOTONIC 秒> <事件>`（demo 就是讀它排時間線）。

## 佈局

```
agent-first-1204/
├── alice/                         一隻 agent 的原始碼夾 S（「一坨定義好的資料夾」）
│   ├── .aos/.meta/call -> ../../../lib/agent.py    入口：主迴圈
│   ├── .aos/decl -> ../../decl/alice.json           宣告檔（連到 JSON 那份，只為方便；見下）
│   ├── llm -> ../lib/fake_llm.py                    第一個參數的預設：假模型
│   ├── prompts/0000-system                          第二個參數的初值
│   └── tools/  echo  slow  upper  .aos/decl         第三個參數的預設；decl 也是交給模型的工具清單
├── lib/
│   ├── agent.py      主迴圈（對到 pseudo code）與起動
│   ├── place.py      自己的夾 P：在哪、擺什麼、state、收尾；開關
│   ├── inbox.py      收話的口：P/.agent.sock 加一個記憶體裡的收件匣
│   ├── msgs.py       prompts 的兩種放法（題 2）
│   ├── client.py     say／ask／prompts（同一支，看被叫的名字）
│   ├── cwdreg.py     依 cwd 記在 aos 那邊：記一筆、認活的、查、拿掉
│   ├── here.py       aos-here 本體
│   └── fake_llm.py   假模型
├── decl/  alice.json  alice.lua  alice.txt          宣告檔三種候選寫法，內容相同
├── demo-q1.sh  demo-q2.sh  demo-q3.sh  demo/        三題的並排 demo
├── aos-here -> lib/here.py                       依 cwd 查
└── tests/  run.py  t_basic.py  t_questions.py  t_cwd.py  t_cwd_edge.py  lib.py
```

跑起來的 `P`（直接 call 時在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`；經 kernel 時就是 `K/procs/alice/`）：

```
P/
├── .aos/proc -> /proc/<PID>     活著的記號（經 kernel 的是 kernel 擺的）
├── .aos/decl -> S/.aos/decl
├── .aos/.meta/call -> ../../ask  題 3 a、b 才有
├── state                         一行一個「名稱: 值」
├── say  ask                      -> lib/client.py（say 最後擺：say 在＝準備好）
├── prompts                       q2=a：-> lib/client.py（執行才印）；q2=b：夾
├── llm -> S/llm   tools -> S/tools
└── .agent.sock                   say/ask 跟主迴圈講話用（實作，不是介面）
W/.aos/agent/use -> P             預設不留；直接 call 又開了 --use-link 才留（工作區＝cwd）
```

**宣告檔**：`decl/` 三份（JSON、LuaLS `---@meta`、一行一個簽章）寫的是同一組簽章，內容照這個原型實際有的成員。原型**不讀** `alice/.aos/decl`（只是連到 JSON 那份，讓 `P/.aos/decl` 有東西可看）；唯一被程式讀的宣告是 `tools/.aos/decl`（JSON），因為假模型要列工具——這是原型方便，不是挑了 JSON。

## 主迴圈怎麼對到 pseudo code

`lib/agent.py` 的 `Agent.agent()`，註解標了兩種號碼：`11-06:` 引你原文那一行；`L<n>` 是 [agent介面pseudo-1204](../../../proto8/thinking/2026-12/04/agent介面pseudo-1204.md) 第 3 節那段的行號。

| 你的 11-06 | pseudo 第 3 節 | 這裡 |
|---|---|---|
| `func agent(llm, prompts, tools):` | L1 | `def agent(self, llm, prompts, tools)`；`llm`＝`P/llm` 的路徑、`prompts`＝題 2 的兩種之一、`tools`＝`P/tools` 的路徑 |
| `while 1:` | L6 | `while not self.done:`（只有題 3 b 那一輪做完才會 done） |
| `if has_tool_call:` / `do_tool & break` | L8～L13 | 一次做一個工具，結果寫回 prompts，回到迴圈頂 |
| `elif has_prompt:` / `add_prompt & break` | L14～L18 | 收一句話進 prompts、記下誰在等；q1=b 多一個條件 |
| （你沒寫，fable 補的）問模型 | L19～L28 | 有沒看過的就問；沒有要叫的工具＝最後的回答（10-27 `return result.final_msg`），交給這一輪的每個人 |
| （沒事） | L30～L32 | 寫 state 成 idle，睡到有人說話 |

叫模型與叫工具都經 `../kernel-first-1204/aos-call`（就是今天的「call」：在自己的環境裡起另一支，算自己的一部分），所以工具也可以是資料夾——另一隻 agent 的活夾就是這樣被當工具的。

## 量到的數字

`python3 tests/run.py` 最後一段量的，12-04 公司這台（WSL2），連跑三次各自的中位數：

| 量什麼 | 怎麼量 | 三次的中位數 |
|---|---|---|
| 起一隻（直接 call） | `aos-call alice` 到 `P/say` 出現，8 次 | 93～134 ms |
| 起一隻（經 kernel） | `K/exec alice` 到 `K/procs/alice/say` 出現，8 次 | 125～203 ms |
| kill 到格不見 | 寫 `kill alice` 到 `procs_ctl`，到 `K/procs/alice` 不見，8 次 | 2.4～4.2 ms（單次最小 1.1、最大 8.5） |
| `ask` 來回（假模型延遲 0） | `P/ask` 15 次 | 132～194 ms |
| 假模型自己一次 | `aos-call alice/llm -` 15 次 | 85～106 ms |
| **`ask` 扣掉假模型** | 上兩列相減 | **44～89 ms** |
| 參考：`aos-call true` | 15 次 | 41～49 ms |

同一台機器另有別的實驗在跑基準測試時（第四次），每一列都慢了 2～3 倍（例：`ask` 扣掉假模型 146 ms），所以這些數字只看數量級。

讀法：幾乎全是起 Python 的錢。`ask` 本身是一支 Python（約 30～40 ms），扣掉後剩下的就是 socket 來回與主迴圈，個位數 ms；一次問模型要多起兩支 Python（`aos-call`、假模型）。一輪有工具時再多兩支（`aos-call`、工具）。換成 C 或 sh 就會小一個數量級（kernel-first-1204 README 有同樣的觀察）。

## 我自己挑的【擬】（規劃沒寫到、又不得不定）

1. **收話的口是一個 unix socket（`P/.agent.sock`）加記憶體裡的收件匣**，不是一句一檔的夾。理由：12-02「預設什麼檔都不寫」，而且迴圈卡在等模型時也收得下（有一條專門收話的線）。所以小【擬】16「先後照檔名排」改成「先後照到達 socket 的順序」；編號仍是說話的人自己取（時間加 PID）。
2. **`state` 的 `queue` 由收話那條線當場更新**；`stage` 由主迴圈寫。不這樣的話，迴圈卡在工具裡時 `queue` 一直是舊的（測試一開始就是這樣失敗的，見規格問題第 1 條）。
3. `state` 多一欄 `switches: q1=a q2=a q3=a use_link=0`，給你看現在是哪種做法。
4. **`llm` 的呼叫慣例**：`llm PROMPTS TOOLS`，PROMPTS 是夾的路徑或 `-`（JSON 走 stdin）；回一行 JSON `{"text", "calls": [{"name", "args"}]}`；退出碼非 0＝沒問成、stderr 是原因。
5. **工具的參數整串當一個 argv 傳**（`use echo a b` → `echo 'a b'`），不切。
6. **q2=b 的檔名** `NNNN-角色`，內容是那一則的字；助手要叫工具時，檔尾多幾行 `call 名字 參數`。夾是唯一的真相：主迴圈不另存一份，外面 `rm` 了就真的沒了。
7. **q2=a 的 `P/prompts` 只能讀**（執行就印），沒做加、刪、換。
8. **直接 call 起來時，`P` 放在 `$AOS_AGENT_RUN`，否則 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`，再否則 `/tmp/aos-<UID>/proc/<PID>/`**（12-03 規劃的預設）。同一個 PID 的舊夾直接清掉。
9. **客氣地停（SIGTERM）時**：殺掉手上的小孩（工具或模型那支）、自己擺的整個 `P` 拿掉（開了 `--use-link` 的話連同 `use` 連結）。被 kill（SIGKILL）就什麼都來不及：自己擺的 `P` 留著、`.aos/proc` 走不進去，以它為準。
10. **直接 call 起時預設不在 cwd 留任何東西**，找它靠 PID（`$!`，見「兩分鐘試一遍」）。原本照 12-02、12-03 留 `W/.aos/agent/use -> P`，你 12-04 看了說「不應該這樣吧，不對吧」，所以改成預設不留；舊行為放在 `--use-link`／`AOS_AGENT_USE_LINK=1` 後面（預設關），等你決定這條找法要不要留。經 kernel 起時本來就不留（找它走 `K/procs/alice`）；`aos_name` 用 kernel 給的 `AOS_NAME`。
11. **開關**：環境變數 `AOS_AGENT_Q1/Q2/Q3`、`AOS_AGENT_USE_LINK` 或參數 `--q1=b`、`--use-link`；參數優先。題 3 a、c 帶了話就拒絕（退出碼 1），不默默忽略。
12. **題 3 的「另一個選項」三個都做了**（b、c）；b 與 a 對活著的夾行為相同，只差原始碼夾帶話這件事。
13. 跟今天 kernel 原型一樣，`K/exec` 起的 agent 環境變數是 kernel 的（不是呼叫者的）；測試裡假模型的延遲是在起 kernel 時給的。

照規劃第 8 節做的小【擬】：1、2、3、4、5、6、7、8、10、11、12、13（只做 kill 與 SIGTERM，沒做 `ctl stop`）、15、16（改法見上面第 1 條）、17、18。沒做的：9（call 時換參數）、14（取消）、19。

## 做的時候發現的規格／規劃問題（沒改規格，等你）

1. **`state` 由迴圈寫，迴圈卡住時就不會更新。** pseudo 4.6 說「卡著的期間照樣讀得到 `state`（上一次寫的還在）」——讀得到，但 `queue` 是舊的。要 `queue` 準，就得有迴圈以外的人寫 `state`（這裡是收話那條線）。也就是「`state` 是 agent 每一步自己寫下的字」這句不完全成立。
2. **經 `K/exec` 起時，呼叫者的環境變數傳不進去**（kernel 用自己的環境）。12-04 第 10 段說 call「用呼叫者頭上的 kernel 與環境」；`K/exec` 是「在 K 的環境裡 call」。所以開關只能靠參數，kernel-first-1204 README 規格問題第 5 條在這裡實際碰到了。
3. **題 3 b 跟簽章 A1 撞位置**：簽章寫 `call S (llm?, prompts?, tools?)`，題 3 b 要 `call S (一句話)`。兩者都用位置參數就分不出來。這裡沒做「call 時換三個參數」（小【擬】9 本來也沒擬寫法），所以沒撞到，但兩者要一起定。
4. **另一隻 agent 當工具時，它的宣告不會自己進到 `tools/.aos/decl`**：bob 的 `tools/alice` 是一個連結，但 bob 的模型看的工具清單得有人手寫一段（demo 裡是手寫的）。簽章第 7 節「單支工具是資料夾時可以有自己的 `.aos/decl`，兩處都有時聽誰的」沒擬，這裡碰到了。
5. **工作區被寫**（已改，等你定去留）：原本直接 call 起來時會在 cwd 留 `.aos/agent/use`（12-02、12-03 定的），在 repo 根目錄起一隻就會在 repo 裡留 `.aos/`。你 12-04 說「不應該這樣吧，不對吧」，現在預設不留，起的人用 PID 找 `P`；舊行為在 `--use-link` 開關後面。要定的是：12-02 那條「`W/.aos/agent/use` 找得到」的找法拿掉，還是留著當選項。
6. **被 SIGKILL 時手上的工具還活著**（pseudo 4.2 已寫，這裡照樣；測試裡是在 agent 閒著時 kill 的，沒有留孤兒）。
7. 小的：`aos-call` 的錯誤訊息是中文（kernel-first-1204 的），會原樣出現在模型看到的工具錯誤與 demo 裡；這邊沒改它。

## 沒做的

- `ctl`（含 `stop`、`cancel`）、`listen`、壓縮、取消、工具的期限、鎖、存檔、暫停：規劃第 4 節列為不做，或第一版靠 kill 就夠。
- call 時換 `llm`／`prompts`／`tools`（小【擬】9）。
- 真的模型。假模型的回覆格式（一段字加工具呼叫）只是夠用，真的模型要帶工具呼叫的編號回去，這層沒試。
- q2=b 在「迴圈等模型的時候外面改檔」：沒試（pseudo 4.3 說會接不上）。
- 開了 `--use-link` 時同一個工作區第二隻：`use` 會被後來的蓋掉，照規劃不處理。
- 宣告檔三種寫法只是放著對照，沒有任何一種的檢查工具。

## 測試

`python3 tests/run.py`（約 40 秒）：在 `mktemp` 開的暫存夾裡當工作區、起 agent、起 kernel，106 項：第一版六樣、預設不在工作區留東西與 `--use-link` 開關、工具與模型失敗、狀態、SIGTERM 與 SIGKILL、三題的每個開關、依 cwd 記與查（含邊緣狀況）、接 kernel、量數字。每支起的行程都帶一個環境變數記號，收尾時照記號殺光（正常只剩 kernel 一支）、確認一支都不剩、刪掉暫存夾、確認實驗夾裡沒有 `__pycache__`。
