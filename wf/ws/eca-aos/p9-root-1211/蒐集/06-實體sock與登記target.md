蒐集員⑥（sonnet）：各本體實際開的 sock、各領域「切法」哪些有實體 sock 哪些只靠往下找、測試裡登記成 target 的 sock 與 proc 根、可讀檔測試，給實作計劃.md 當底稿（12-11，只讀蒐集）。

# fill-2：E 各本體實際開的 sock／.in／.out，與拿掉「往下找」後的缺口（只蒐集事實）

E = proto9/experiments/agent-1207/（下面檔名都相對 E，除非寫 spec/）

## 0. 現況的「往下找」在哪
- aosfind.py:94-132 `resolve`：深找（預設）沿 argv 往下走過普通名字，再從最深處往回退，第一個「可叫」的（自執行／.exec／.sock／.in/.out）收下剩下的 argv；N 本身最後；都不行才看普通檔（印出）。淺找（N/.aosm 寫 shallow）：N 可叫就整串給 N，否則往下。
- aosfind.py:89-91 `_there`：N/a.sock 或 N/a.in+N/a.out 也算 N/a「在」。aosfind.py:48-60 `method`：自執行 > .sock > .in/.out；N.sock == N/.sock。
- defs 下 .aosm：defs/kernel `{"lookup":"shallow"}`、defs/alice 等 `{"lookup":"shallow","meta":"meta.json"}`（源碼夾 S 本身不開 sock，S/.exec 自執行）。

## 1. 常駐行程實開的 sock（表）
所有 `.sock` 都由 aosserve.py:36-46 `serve(path, handler, name)` 開（socket.bind 在 aosserve.py:43-44）。程式都經 aoslib.py:10 的 `L.serve`。

| 本體種類 | sock 路徑（相對本體根 X） | 收的字開頭 | 檔:行 |
|---|---|---|---|
| 頂層 kernel（`./kernel K`） | K/.sock | `kernel …`；`ext …`；`state`／`status`／`log`／`ctl stop`（其他 → 2） | kernel:72（serve）、kernel:43-61（top 分派） |
| 同上 | K/ext/.sock | `ext` 後面的（`ls`…）| kernel:71、extdom.py:199-203 |
| 同上 | K/kernel/.sock | 不含 "kernel" 的子指令（`kill 3`、`ls`、`procs`…）| kernel:70 → kernlib.py:111-114 |
| 同上 | K/kernel/exec.sock、kill.sock、add.sock、rm.sock、ls.sock、start.sock、sleep.sock、wake.sock | 該子指令後面的字（程式補回子指令名再交 cmd）| kernlib.py:11（SUBS）、kernlib.py:115-117 |
| 同上（沒 sock 的） | K/kernel/procs（是資料夾，不是 sock）、K/kernel/log（可讀檔）| — | kernlib.py:11 註解；kerncalls.py:96 有 `procs` 子指令但 SUBS 沒列 |
| agent（agent.py） | X/.sock | 全 argv：`ctl stop`、`cwd`、`ext …`、`kernel …`（有 kernel 才通）、`state`／`status`、`src`、`log`、`agent …`、`eca …`、`wca …` | agent.py:239,248；agentcalls.py:19-76（handle1 分派） |
| agent | X/agent/.sock | `agent` 後面的（`say`、`ask`、`status`、`timer …`、`mail …`、`ctl …`、`history …`、`llm …`、`tools …`、`hook …` 等）| agent.py:239,248、agentcalls.py:78-81,204（h_agent；`mail` 進 h_mail）|
| agent | X/ext/.sock | `ext` 後面的 | agentext.py:88-89、extdom.py:199-203 |
| agent 帶 kernel 擴充時 | X/kernel/.sock、X/kernel/<sub>.sock（同 K，八個子指令）| 同 K | agentext.py:155-166（kernel_serve）→ kernlib.py:111-117；agent.py:249 |
| llm kernel（`./llm-kernel`，L） | L/.sock | 全 argv：proc 的 `ctl stop`／`state`／`status`／`log`，或 `llm …`，其他 → 2 | proclib.py:119、64-90（handle）；llm-kernel:8,16（DOMAIN='llm'）|
| 同上 | L/llm/.sock | `llm` 後面的（`models`、`presets`、`status`、`call`、`queue`、`tokens`、`hook`）| proclib.py:120 |
| webchat（`./webchat`，W） | W/.sock | 全 argv：proc 的 `ctl stop`／`state`／`status`／`log`，或 `webchat …` | proclib.py:119、webchat:16-17 |
| 同上 | W/webchat/.sock | `webchat` 後面的（`new|send|ls|rm|forget|queue|limit|status|features|hook`）| proclib.py:120 |
| 同上 | W/webchat/port、limit、status、convs.json | 不是 sock，是可讀檔（HTTP 埠另開 127.0.0.1，非 .sock）| webchat:2 檔頭 |
| webchat-llm | 沒有（每次叫用起一個行程，stdin／stdout 當 llm；以 aoscaller 去叫 W：`webchat limit|send|rm`）| — | webchat-llm:2；wcllmcall.py:5,34,50,73；wcllmconv.py:166-167 |
| eca-llm | 沒有（一次性 llm；用 eca-a2a-hook 的另一個信箱 sock 是外部 CLI 的，不是 aos 的）| — | eca-llm:2（檔頭）；ecaa2a.py:138（只是去連）|
| timer 那隻 proc（timerproc） | 沒有 .sock／.in／.out；是 agent 的子行程，走 stdin／stdout 的 JSON 行；名單存 X/agent/timer/list.json | — | timerproc:2,161；agenttimer.py:1-9 |
| mail | 沒有自己的 sock。X/agent/mail/.exec（symlink 到 mail-exec，agent 啟動時放）；跑著時 mail-exec 連 X/agent/.sock 轉 `mail …` | — | mail-exec:2,11-26；agent.py:237（place_mail_exec）|
| iface-check | 找不到常駐程式／sock。E 裡只有 layout-check（一次性檢查）；iface-check 只在 README.md:237、docs/各輪紀錄.md 提到「還沒排」 | — | layout-check:2；README.md:237 |
| proclib 的 .in/.out | E 的常駐程式沒有開 FIFO（grep mkfifo 在 E 非測試處無）；.in/.out 只在 tests 的 fixtures 開（fixtures.sh:192-200：W/io/.in/.out、io2.in/out、io3/.in/.out）| — | fixtures.sh:200 |
| 出廠 defs | 都是源碼夾，不開 sock：defs/alice、eca、human、wca-fake 的 .exec → ../../agent-src；defs/kernel/.exec → ../../kernel；defs/webchat-fake/.exec → ../../webchat | — | defs/*/.exec |
| 收尾 | 本體結束時清自己的 .sock；kernel 另清「它起的 proc 留下的」X/.sock、X/.in、X/.out、X/<n>.sock|.in|.out、X/<n>/.sock|.in|.out 兩層 | — | kernlib.py:15-17；agent.py:272 |

## 2. 規範「切法」對照：有實體 sock，還是只靠往下找退回
判準：aoscall X/a/b … 先找 X/a/b；沒東西可叫就退到 X/a（argv 補 b…），再退到 X（補 a b…）。

有實體 sock（不用往下找也接得到）：
- `X kernel <sub>`（kernel.md:4）：K/.sock、agent 的 X/.sock 收 `kernel …`（kernel:43、agentcalls.py:57-60）。
- `X/kernel <sub>`：K/kernel/.sock（kernlib.py:113-114）；agent 帶 kernel 擴充時同（agentext.py:166）。
- `X/kernel/<sub>` 只對 exec、kill、add、rm、ls、start、sleep、wake 八個：有 <sub>.sock（kernlib.py:11,115-117）。
- `X agent <sub>`（agent 的 `X agent …`）、`X/agent <sub>`：X/.sock、X/agent/.sock（agent.py:248）。
- `X ext …`、`X/ext …`：X/ext/.sock（agentext.py:89）；K 同（kernel:71）。
- `L llm …`、`L/llm …`（llm-kernel/01:13）：L/.sock、L/llm/.sock（proclib.py:119-120）。
- `W webchat …`、`W/webchat …`（webchat.md:12）：W/.sock、W/webchat/.sock（proclib.py:119-120）。
- proc 自己的 `ctl stop`、`state`、`status`、`log`、`cwd`、`src`：X/.sock（agent）、L/.sock、W/.sock、K/.sock（部分）。
- mail 的 `X/agent/mail put`（mail.md:7 的另一條、agent 第56條）：有 X/agent/mail/.exec，走自執行（不是 sock）。

只靠往下找退回上一層才接得到（本體沒有對應實體 sock）：
- `X/kernel/procs`、`X/kernel/log`、`X/kernel/registry.json`：是資料夾／可讀檔，沒有 procs.sock；`X/kernel procs` 走 X/kernel/.sock 帶 `procs`（kerncalls.py:96）。
- `X/agent/<sub>`（agent.md 第一層子指令：say、ask、listen、chat、ctl、status、history、system、llm、tools、hook、emit、goal、tokens、compact、timer、mail、ext；agentcalls.py:80-81）：全部沒有 X/agent/<sub>.sock，都靠退回 X/agent/.sock 補 `<sub> …`（只有 X/agent/status、X/agent/history 等若剛好是可讀檔，會被「可讀檔最後」規則先印）。
- `X/agent/timer <sub>`、`X agent timer <sub>`（timer.md:5）：X/agent/timer/ 是資料夾（list.json），沒有 timer.sock，也沒有 X/agent/timer/.sock；`X/agent timer …` 退到 X/agent/.sock，`X/agent/timer add …` 退兩層到 X/agent/.sock。
- `X/agent/mail <sub>`（mail.md:7、agent 第56條）：X/agent/mail/.exec 存在（自執行）所以 `X/agent/mail …` 直接叫 .exec，由它連 X/agent/.sock 轉 `mail …`（mail-exec:11-26）；`X agent mail …` 走 X/agent/.sock。X/agent/mail 沒有 .sock。
- `X eca <sub>`（eca.md:5）、`X wca <sub>`（wca.md:5）：X/eca/、X/wca/ 是資料夾，沒有 sock；`X/eca …`、`X/wca …` 靠退回 X/.sock 補 `eca …`／`wca …`（agentcalls.py:73-76）。map/eca.md:34 記了這是「X eca 先往 X/eca/ 找、沒有叫得動的退回 X」。
- `X agent eca …`／`wca` 沒這樣的切法（程式不在 h_agent 分派裡）。
- `X <subdomain> ext …`（agentcalls.py:54-55）：沒有 X/<sub>/ext/.sock，只有 X/.sock 補。
- `L/llm/<sub>`（models、presets、status、call、queue、tokens、hook）：沒有 <sub>.sock，靠退回 L/llm/.sock。
- `W/webchat/<sub>`（new、send、ls、rm…）：沒有 <sub>.sock；`W/webchat/limit`、`status`、`port` 是可讀檔（印出內容，不是呼叫）；其餘靠退回 W/webchat/.sock。
- `C iface …`、`C/iface …`（iface-check/01:11）：E 沒有對應程式，沒有 sock。
- `X/kernel/<sub>` 對 procs（以及任何 SUBS 以外的名字）：見上。

另：E 的程式碼內部還有自己依賴「往下找」的叫法（aoscaller 用 aosfind.resolve）：
- wcllmcall.py:18-73／wcllmconv.py:166-167 叫 `W` 帶 argv `webchat …`：W 本身有 .sock，resolve 會先往下找 W/webchat（目錄在，且有 .sock），所以落在 W/webchat/.sock 收 `limit|send|rm`（有實體 sock，不靠退回）。
- agent 的 `llm set $L17 llm call quick …`（tests/17-round13.sh:207）：llm 註冊的是 L（proc 根）加 argv `llm call …`，叫的時候用 L 本身（L/.sock 收 `llm call …`）。

## 3. tests 裡把 sock／proc 根當「登記的 target」
（tests = E/tests/）

A. 登記的是 .sock 檔（測試用 sockserver，fixtures.sh:192-195）：
- tools add：09-tools.sh:72（W/sk/tool-ok.sock）、09-tools.sh:73（tool-fail／tool-errok／notrailer 的 .sock）
- hook add：10-hooks.sh:100（hook-deny.sock）、102（hook-pass.sock）、104（hook-crash.sock）；15-round11.sh:113-114（W/h/dead.sock，一個不存在的 sock，測啟動失敗）
- llm set：10-hooks.sh:107（llm-fail.sock）、10-hooks.sh:111（llm-ok.sock）
- llm kernel 的 conf.json 模型：17-round13.sh:33（`"llm": ["$W/sk/llm-ok.sock"]`，模型名 sock；17-round13.sh:89 測它）
- kernel add：登記的是「有 .sock 的資料夾根」：02-kernel.sh:50（W/sk/notr，裡面 notr/.sock）、14-round9.sh:65、15-round11.sh:30；22-round17.sh:60（R17/srv，srv/.sock 是 argvsrv.py 開的）、22-round17.sh:61（R17/ex）。

B. 登記的是 proc 根（有 sock 的本體）加後面的 argv：
- agent llm set $L17 llm call quick --from $P17：17-round13.sh:207；17-round13.sh:212（`llm call --model fast --from mallory`）
- agent llm set $LK llm call talk --from $PA：real.sh:149
- timer add 的 target 是 proc 根加 argv：16b-round12-timer-mail.sh:61（`-- "$PT" agent say …`）、:64（`-- "$PT" agent say while paused`）
- webchat-llm 登記為「程式加 W 根」：tests/40-wca.sh:11（`WLL="$ME/webchat-llm $W40"`）、40-wca.sh:74、:84（`webchat-llm $W40V`），agent/llm 檔放的是這種字串（defs 沒有；是測試現場寫的）。

C. 登記的是一般程式（多數）：
- `$ME/fake-llm …`、`$ME/eca-llm claude …`（19-aos-mcp.sh:127、20-round15.sh:107、21-round16.sh:205、22-round17.sh:145-176、eca.sh:50,87,90,123,168,173）、`$ME/llm/litellm`（08b-litellm.sh:13、real.sh:65,72）、`$W/…` 腳本（14-round9.sh:98,117,200；18-round14.sh:18-21；20-round15.sh:63；16-round12.sh:82；15b-round11-agent.sh:11,60,158；09-tools.sh 多處；10-hooks.sh 其餘 hook add）。
- 這些裡沒有 `.in`／`.out` 被登記為 target 的（grep 無）。有 .in/.out 的只在 04-agent-source.sh:58-62（system.in/.out 當 agent system 的內容來源，不是登記）和 fixtures.sh:200 的 io 伺服器（由 01-call-format.sh 叫，非登記）。

D. 出廠設定（defs／real.sh／run-webchat.sh／eca.sh）：
- defs/alice/agent/llm：`../../../fake-llm --model alice-1`（程式）
- defs/human/agent/llm：`../../../human-llm --mode ack`（程式）
- defs/eca/agent/llm：`../../../eca-llm claude --model haiku`（程式）
- defs/wca-fake/agent/ 與 defs/webchat-fake/webchat/conf.json：wca-fake 的 llm 由 tests/40-wca.sh 現場寫成 `webchat-llm <W>`（程式加 W 根）；webchat-fake 只有 conf.json（無 llm／tools／hook 登記）。
- defs/alice/agent/hooks/before_tool/blockable/deny-danger：shell 腳本（程式）。
- real.sh：`agent llm set $ME/llm/litellm …`（程式）real.sh:65,72；`agent llm set "$LK" llm call talk …`（proc 根）real.sh:149。
- run-webchat.sh：沒有 llm／tools／hook／timer 登記（只 kernel exec 源碼夾，行 29-31）。
- eca.sh：`agent tools add $TOOL`（eca.sh:47，腳本）、`agent llm set $ME/eca-llm …`（程式）、`$W/slowword`（eca.sh:122，腳本）。

## 4. 「可讀檔＝印出內容」的測試（粗列，對沒有 sock 的東西叫）
粗掃（`$C <路徑> state|log|status|agent system|cwd|src`，只算以 $C 起頭的簡單形）：
- `state`：03-proc.sh 1、14-round9.sh 1、15-round11.sh 1、17-round13.sh 3、20-round15.sh 4、26-revive.sh 2、28-kernkern.sh 4、29-pits.sh 5（共約 21）。其中印檔的：20-round15.sh:50（20.5 手動拿掉 .sock 後 X21 state 印檔，輸出 running）；很多是「停了之後 127」（20-round15.sh:19、28-kernkern.sh:36,49、29-pits.sh:9,16,21），那是 state 檔也一起被收走，沒得印。
- `log`：03-proc.sh 2、15-round11.sh 5、17-round13.sh 1、20-round15.sh 1（共約 9；大多對跑著的有 sock，是 proc rule 16 的 `X log` 由 sock 答；停了後才印檔，例如 15-round11.sh）。
- `status`：03-proc.sh 2、20-round15.sh 1。
- `agent system`（沒 sock 的源碼夾 S／F 夾，經 .exec 自執行或可讀檔）：04-agent-source.sh 11（行 16,23,40,42,44,46,48,52,54,58,62）、07-history-system.sh 3、14-round9.sh 2、15b-round11-agent.sh 1、40-wca.sh 1（共約 18）。其中 04-agent-source.sh:40-62 是「找 system 內容的副檔名規則」，04:58 明寫 plain system.sock 是內容、FIFO system.in/.out 不是內容。
- `cwd|src`：03-proc.sh 1、04-agent-source.sh 1、14-round9.sh 8、16b-round12-timer-mail.sh 1（約 11；多數對跑著的 agent）。
- `$C X agent (llm|tools|hook|history)` 這類總數很大（約 330 行 grep 到，分布 04 至 34 各檔；48 在 15b-round11-agent.sh、36 在 10-hooks.sh、31 在 09-tools.sh、26 在 12-goal.sh、24 在 07-history-system.sh），但絕大多數是對「跑著的 agent」叫，不是印檔。要精確分出「對沒 sock 的東西叫」只能逐行看 X 是不是停了的或源碼夾：確定的有 04-agent-source.sh（S 是源碼夾，自執行）。
- 另有：20-round15.sh:46（20.5：.sock 檔還在但沒人聽，X21 state → 126，「可叫的 .sock 在，所以不印 X21/state；普通檔最後」）= 可讀檔被 sock 擋住的案例。
- tests/shell.sh、aoscallsh.py:100-130（互動殼的補全）也依賴 aosfind 規則：aoscallsh.py:118-128 `N.sock` 當 N。
