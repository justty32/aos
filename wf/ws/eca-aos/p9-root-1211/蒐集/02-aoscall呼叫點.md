蒐集員②（sonnet）：aoscall 的定義與本體／測試／腳本／文件各類呼叫點的檔:行，給匯總.md 當底稿（12-11，只讀蒐集）。

# 蒐集員② aoscall 定義與呼叫點（只蒐集事實；路徑相對 proto9/experiments/agent-1207/，除非另寫）

計數法：`git grep -c -w aoscall`（行數）、`grep -o … | wc -l`（次數）；`$C` 次數 = `grep -oE '\$\{?C\}?\b'`（次數，非行數）。數字標「約」者見註。

## 1. 定義

| 檔 | 行數 | 檔頭一句 | 主要函式（行號） |
|---|---|---|---|
| aoscall | 118 | 把基礎規範的呼叫規則帶到 shell：`aoscall ROOT [argv...]`，照第4條找、自己執行／.sock／.in-.out／印出普通檔；退出碼 = 對方的（trailer N），125 無 trailer、127 沒東西、126 連不上、2 用法；裸 aoscall 在終端起子 zsh | quiet_fail 9；add_from 29；attach_cut 53；主流程 65-117 |
| aoscallsh.py | 199 | 裸 aoscall 的互動端：enter() 起子 zsh（臨時 ZDOTDIR）、`words DIR` / `has DIR WORD` 給 Tab 與 command_not_found | _zshenv 22、_zshrc 37、enter 50、parse_usage 77、probe 99、_answers 112、fs_children 117、words 140、has 166、main 187 |
| aoscall-shell.zsh | 83 | 子 zsh 載入：提示字 `[aos <dir>]`、不認得的字送 `aoscall $PWD …`、Tab 補全；AOSCALL_PREFER=target | 無 python 函式（zsh 函式／hook） |
| aosfind.py | 136 | 呼叫規則2-5：長 socket 路徑、方法判定、第4條找法 | unix_addr 7、addr_once 18、is_sock 28、is_fifo 35、is_exe_file 42、method 46、is_plain_file 68、lookup_mode 73、_name_ok 84、_there 89、**resolve 94**、nothing_to_call 135 |
| aoscaller.py | 226 | 呼叫端一次呼叫：串流（call_stream）或一次收完（call_capture，含 timeout/cancel/「起不來」） | **call_stream 9**（內 14 呼 resolve）、killpg 98、cannot_start_why 105、**call_capture 117**（126 呼 resolve） |
| aostrail.py | 161 | 規則6 trailer `\0exit N\n` 呼叫端：做、剝、缺時的英文行、.in/.out 單次呼叫 | trailer 14、split_trailer 19、class Untrail 32、root_of 59、no_trailer_text 67、untrail_text 80、_read1 89、inout_call 93、_read_file 155 |
| aosargs.py | 129 | 呼叫的字：argparse、parse_words、規則3a 第一行（argv_line）、err_text、one_line、path_check | UsageError 8、AP 12、parse_words 24、LineError 36、_quoted 44、argv_line 52、read_argv_line 58、bad_line_text 99、err_text 106、one_line 113、path_check 119 |
| aosserve.py | 136 | .sock 伺服端：讀第一行、跑 handler、送 trailer；停聽與等收尾 | class Out 12、class Server 26、serve 36、stop_listening 93、stop_serving 108、stop_serving_all 112 |
| aoslib.py | 12 | 只轉出上面七個模組（aosargs/aoslog/aosfind/aostrail/aoscaller/aosserve/aosdata）的名字，`import aoslib as L` 照舊 | 無函式（from … import *） |

aoscall 寫死的領域特例（皆在 aoscall 本身）：
- `add_from` aoscall:29-50（呼叫處 65）：`X agent say|ask|chat`（含 `X/agent say`、`X/agent/say` 三種切法，31-46）在環境有 `$AOS_AGENT_SELF`（須以 `/` 開頭，33-34）且 argv 的 `--` 之前沒有 `--from` 時補 `--from $AOS_AGENT_SELF`（agent 規則36、洞179）。
- `attach_cut` aoscall:53-62（呼叫處 66-83）：`X eca open -a|--attach`（三種切法）切掉旗標；stdin、stdout 都是終端才在本端先 call_capture 叫 `eca open`（70），取最後一行畫面名（77）、要 `aos-eca-` 開頭（81）、再 `ecalib.attach(name)`（84）；非終端照原樣送、由 eca 端回「不能 attach」（agenteca.py:93-94）。
- 另：quiet_fail 9-18（失敗一行英文、不印 traceback，使用者 12-09 第297段）；裸 aoscall 進 shell 19-24；`exec` 型自己 execv 且 `dup2(1,2)`（92-100，126 = 起不來）；寫出遇 BrokenPipe 靜默丟棄（105-115）；`os._exit(rc)`（118）。
- 這兩個特例在別處沒有對應實作：直接用 call_capture／call_stream 的程式（agent 內部、timerproc、kerncalls 等）不經 add_from／attach_cut。

## 2. 呼叫點

### 2a 本體（程式）把 aoscall 當子程式起（共 10 處檔，約 13 處呼叫）
- aos-mcp:14（AOSCALL=…/aoscall）、:42-43 `subprocess.Popen([AOSCALL, root]+argv)`——每次工具呼叫一個行程；:151 註解。
- timerproc:10（AOSCALL）、:123 `L.call_capture(AOSCALL, [t['target']]+argv, …)`——不是 Popen，而是把 aoscall 檔當 root 交給 call_capture 自己執行（把 timer 的 target 當 aoscall 的第一個字）。
- builtin/compact_auto:18 `exec "$(dirname…)/aoscall" "$1" agent compact`
- builtin/goal_done:13 `subprocess.run([here/aoscall, me,'agent','goal','done'])`（:16 註解）
- builtin/goal_remind:10 `exec …/aoscall "$1" agent goal remind --tools N`
- builtin/mail_notify:17 `… | exec …/aoscall "$agent" agent say --from "$agent"`
- hu:22、32、38、41、45（PATH 上的 `aoscall`；hu:8 為註解）：status、mail ls、ctl retry、ctl cancel、llm set
- tests/fixtures.sh:48（"$ME/aoscall" 寫進測試用工具）；tests/18-round14.sh:13-14；tests/19-aos-mcp.sh:85
- 另有不在 agent-1207 的：tool/p9ft/p9ft:30-31、tool/p9ft/tree.py:12（只在說明字；見 2c）
- wf/tools/compact_reload.sh:90-93、98 區（`command -v aoscall` 或 `$AOS_HOME/bin/aoscall`，`timeout -k 1 5 "$call9" "$agent9" src`；共 6 行提到）
- 安裝腳本：見 2e。

### 2b 用找法函式庫 resolve／call_capture／call_stream（叫的目標）
| 檔:行 | 函式 | 目標 |
|---|---|---|
| aoscall:70 / 86 / 117 | call_capture / resolve / call_stream | 使用者給的任意 root（70 為 eca open 切口） |
| aoscallsh.py:135、171 | resolve | 補全/has 判斷 DIR 下某字是否是 aos 條目 |
| agentcalls.py:167 | resolve(path,[]) | `agent llm set` 驗 llm 路徑可叫 |
| agentcompact.py:72 | call_capture | llm（`llm[0], llm[1:]`，送 request JSON）— compact 用 |
| agentround.py:127 | call_capture | llm（同上，一般回合） |
| agenthook.py:59 | call_capture | hook target（`h['target']`，事件 JSON，帶 procs/env） |
| agenthook.py:161 | resolve | 驗 hook target 可叫 |
| prochook.py:68 | resolve | proc 端驗 hook target |
| prochook.py:97 | call_capture | proc 端 hook target |
| agenttools.py:99、149 | call_capture | 工具 path（`[]` argv，args JSON） |
| agentmail.py:260 | call_capture | 寄信：`to` + `['agent','mail','put']` |
| aosdata.py:128 | call_capture | tooldef：`target ['tooldef']` |
| llmksend.py:34 | call_capture | llm kernel 轉送給 `m['llm'][0]` |
| kernlib.py:235 | call_capture | kernel 停 proc：`e['target'] ['ctl','stop']` |
| kerncalls.py:102 | call_stream | kernel procs 轉發：`pdir/<id>` + rest（註 101 說明） |
| mail-exec:34 | call_stream | 轉給 agent 的 .sock：`ASOCK ['mail']+argv` |
| wcllmcall.py:24 | call_capture | webchat 端叫 llm（w, argv） |
| timerproc:123 | call_capture | 見 2a（root=aoscall 檔） |
合計：resolve 6 處（aoscall、aoscallsh×2、agentcalls、agenthook、prochook）；call_capture 13 處（含 aoscall:70、timerproc）；call_stream 3 處（aoscall、kerncalls、mail-exec）。內部：aosfind→aoscaller 內 resolve 2 處（aoscaller:14,126）；aosdata、wcllmcall 直接 `from aoscaller import call_capture`（aosdata.py:4、wcllmcall.py:5）；aosserve 只 import unix_addr（:5）。
- kernel、llm-kernel、eca-llm、webchat、agent.py 等入口檔 git grep 無 aoscall。

### 2c 只在註解／說明字
- agent-src:38（--from 註解）、agenteca.py:93-94（含給使用者的錯誤訊息字串 `"aoscall <root> eca open -a" run on …`——這是輸出文字，不只註解）、agenttools.py:72、aos-mcp:41、151、ecalib.py:105、mail-exec:35、aoscaller.py:1（檔頭）、aosfind.py:1 檔頭（from aoslib）、run.sh:2（檔頭長註解）、timerproc:2 前後、tool/p9ft/p9ft:30-31、tool/p9ft/tree.py:12、tool/lib/aostool/call.py:7、wf/tools/compact_reload.sh:9、11（註解）。
- 兩份自己寫的「往下找」：
  - proto9/tool/lib/aostool/call.py：192 行；函式 _kind 26、method 42、_plain 63、_shallow 67、**resolve 76**、_strip 101、_sock 109、_inout 132、argv_line 163、call 173。被 import：tool/lib/aostool/mail.py:12（`from aostool import call, toolio`）；tests/22-round17.sh:131、133、135（測 22.6）；tool/test.sh:219（測第15輪往下找）。
  - proto9/py/ifacecall.py：134 行；函式 _mode 12、_is 17、method 22、_there 37、_plain 40、_name_ok 43、shallow 46、**resolve 52**、argv_line 77、connect 84、untrail 91、call 100。被 import：py/ifacekind.py:15（`import ifacecall`）、:90 `ifacecall.call(target, c.split(" "), judge)`；安裝清單 install/install:60（複製 ifacecall.py）。
  - 所以「往下找」共五份實作：aosfind.resolve、aostool/call.resolve、py/ifacecall.resolve（三份有函式名 resolve）加 aoscall 的 add_from/attach_cut 特例；沒有 import 關係互通。aostool/call.py 檔頭也自承是「自己照條文寫一份」。

### 2d 測試（`$C` = run.sh:11 `C=$ME/aoscall`；real.sh:7、eca.sh:8、run-webchat.sh:10 也各自定義 `C=$ME/aoscall`）
**tests/*.sh 的 `$C` 次數（-o 計）總計 1809**（含 lib.sh 2、fixtures.sh 1）；另 `"$ME/aoscall"` 字面 7 處、shell.sh 的 `$P/aoscall` 2 處。每支（次數）：
15b 136；16b 131；17 111；14 101；16 84；12 81；10 77；36 70；21 70；20 63；09 61；37 56；01 51；22 47；04 46；35 42；30 41；02 41；15 38；40 37；06 37；08 36；05 35；31 34；08a 30；07 31；28 22；34 20；11 20；08c 20；03 20；25 18；32 17；29 15；33 13；26 12；19 12；18 9；24 6；23 6；08b 6；lib.sh 2；39 2；fixtures.sh 1；13-end 1。
**沒用 `$C` 的**：shell.sh（用 `$P/aoscall`，aoscall 字樣 11 行）、nocli.sh、27-nocli.sh、38-webchat-llm-once.sh（0 處；38 經 webchat 的 helper 不碰 aoscall）；shell_pty.py（不是 $C，直接起 `proto/aoscall`，:28、30）。
**跑法腳本**：run.sh（0 次 $C，只定義 C 與逐支 source tests/*.sh；檔頭 2 行提 aoscall）、real.sh 43、eca.sh 40、run-webchat.sh 5。
**其他測試**：
- install/test.sh：aoscall 43 行／50 次；其中以 PATH 上 `aoscall "…` 呼叫約 40；另 :49 檢連結、:96-97（2.27 檢 aoscallsh.py／aoscall-shell.zsh 在 lib/agent-1207）。
- install/test-human.sh：28 行／29 次，bare `aoscall "…` 約 28。
- install/test-down.sh：2 行／3 次（:20 造假的 `$H/bin/aoscall`（`exit 1`），:17 註解）。
- tool/test.sh：3 行；`$C` 12 次（:26 `C=$PROTO/aoscall`；:4、17 列為必要檔）。
- tool/p9ft/test.sh：6 行／9 次（:30 PATH、:55 `X() { T aoscall … }`、:89-92 四個 `aoscall .` 案例，4 處 `T aoscall`）。tool/p9ft/test-more.sh、tool/test-files.sh、maigpt-1209/test-page.sh：0。
- maigpt-1209/test.sh：1 行（:41 `C=$PROTO/aoscall`），`$C` 18 次。
- wf/tools/tests/test_compact_reload.sh：12 行／14 次（:165-185 做假 aoscall、:185 把 PATH 裡的真 aoscall 拿掉、:196、:244、:246-249 「proto9 without aoscall」）。wf/tools/tests/ 其餘 20 支 0。
**`$C` 後接目標變數前 25（抽樣＝全 tests/*.sh 以 `"$C" "$VAR"` 形式出現者；字面路徑、`$P` 等未計）**：
$K 186、$WC 167、$L17 99、$P7 94、$X30 93、$PT 91、$PG 80、$PH 73、$P5 72、$P9 47、$W 43、$X21E 40、$MB 39、$PR 35、$PK2 32、$S 27、$PC 26、$PU 24、$A20 23、$X22 22、$PX 20、$PS 20、$PM 19、$PK 19、$MA 19。
（`$C` 後以非 `$` 字元開頭者約 38 處，如 `"$ME/…"`、字面路徑。）
各變數是什麼（看 fixtures.sh:224 `newagent() { x "$C" "$K" kernel exec "${1:-$S}"; … P=$K/kernel/procs/$ID; }` 與各處定義）：
- $K＝kernel 根（run.sh:17 `K=$W/K`）；$WC＝webchat 根（各測試設 WC=$W40 等）。
- $P5/$P7/$P9/$PT/$PG/$PH/$PR/$PK/$PK2/$PU/$PX/$PS/$PM/$MA/$MB/$A20/$X30＝`newagent` 起的 agent proc 根（kernel/procs/ID）；$L17/$X21E/$X22/$PC（14-round9:95）＝`kernel exec` 後的 proc 根。
- **原始碼夾**：只有 $S（run.sh:11 `S=$ME/defs/alice`，$C 後 27 次；另 `$SK`＝`$ME/defs/kernel` 28-kernkern:4）；測試內造的來源夾如 `$SF`、`$SN`、`$F`、`$F2`、`$SD`、`$SC`、`$SSTT`、`$SX`、`$SST`、`$SH`、`$SO`（04、08、09、10、14、15b、16b 中 `mkdir … ln -s $ME/agent-src $X/.exec`）不在前 25 內。注意 `shell.sh:85` 另把 `S` 定義為 `$P/aoscallsh.py`（變數名撞，但只在那支腳本）。$W＝scratch 夾（普通目錄，作為不存在或普通檔的目標）。
**專門測「往下找」或 aoscall 殼的**：
- 往下找（呼叫規則4 / 深優先）：tests/20-round15.sh（檔頭自述 round15、第4條深優先；`deep/rule 4` 字樣 6 行）、tests/01-call-format.sh（1.x 呼叫格式、127 nothing to call:79；6 行）、tests/22-round17.sh（規則3a，且 22.6 測 aostool.call）、tests/28-kernkern.sh（kernel 下的 kernel）、tool/test.sh:217-（aostool.call 往下找）、tests/29-pits.sh:42-44（29.6 文字檔有 x 位元 → 126）、py/ 的 iface-check 測試（另一線）。
- aoscall 殼：tests/shell.sh（以 pty 驅動，aoscall 11 行）、shell_pty.py、tests/23-catchup.sh:32（呼叫 shell.sh）、tests/24-attach.sh（`eca open -a` 附著，7 行）、install/test.sh:96-97（2.27）。
- 測 add_from（agent 規則36）：15b、18、20:87、21（21.11），out.txt:889-890、1321、1399、1501-1503。

### 2e 腳本與安裝
- install/aos9-up：:25 `CALL=$AOS_HOME/bin/aoscall`；`$CALL` 用在 :30（up，state 探測）、:36（kcall，30 秒上限，exit 126 重試至 10 秒）、:89（`kernel ls -l`）；:33 註解、:79 印給使用者的提示字 `aoscall $K/kernel/procs/$id eca open -a`。
- install/aos9-down：:19 CALL；:23（up）、:53（`$K ctl stop`）。
- install/install:181 `for c in kernel aoscall layout-check llm-kernel aos-mcp eca-llm webchat webchat-llm; do ln -s … bin/$c`（連結清單那行；iface-check 在下一行另連）。install/install:60 另複製 ifacecall.py。
- hu：5 處呼叫 + 1 處註解（見 2a）。
- builtin/*：4 支皆呼叫（見 2a）。
- install/agent.md：給 agent 讀的使用說明 16 行／15 行含（:6、10-12 起）。

### 2f 文件（行／次）
agent-1207/README.md 16／25；docs/各輪紀錄.md 10／12；docs/拆檔前的檔案表與跑法.md 9／11；docs/洞1到99.md 2／4；docs/自己定的.md 14／16；maigpt-1209/README.md 4／7；tool/README.md 9／12；tool/p9ft/README.md 3／3；py/README.md 0；install/README.md 23／28；install/agent.md 15／16；install/guide/aos9-使用指南.html 125／143。

## 3. git 追蹤的跑出來的輸出檔
- agent-1207/out.txt：13 行提到（:40、45、59、65、368、754、756、889、890、1321、1399、1501、1503；皆 PASS 行的測項名，其中 1.6/1.6b/14.12/15.5/18.2/20.8/21.11 與 add_from 有關）。
- agent-1207/eca-out.txt、real-out.txt：0。tracked 的 *.log：無。

## 4. 順手看到的（一條一行）
1. aostool/call.py:7 寫「完整的找法在原型的 aoscall／aoslib.py」——aoslib.py 只剩 12 行轉出，真身在 aosfind.py:94 resolve。
2. aoscaller.py:1 檔頭寫「streaming both ways (call_stream, aoscall)」，現在 aoscall 以外 kerncalls、mail-exec 也用 call_stream。
3. aoscall 檔頭提「base 0.3.0／0.4.0」，不含現行 spec 版本字樣；aoscallsh.py:2 寫「tool pack, user 12-09 para 282-283」過時稱呼（無此 tool pack 檔）。
4. aoscallsh.py 檔頭說 `words/has` 「without calling anything but an argv-less usage probe」，但 :135、171 其實直接用 resolve 再 probe（未驗行為，僅字面對照）。
5. timerproc:123 把 aoscall 檔當 root 傳給 call_capture（self-exec），與 aos-mcp 的 Popen 兩種起法並存；timer 的 target 因此也吃到 add_from。
6. agent-1207/README.md、docs 仍把 aoscall 當 base 規範的「呼叫工具」（見 install/agent.md:6 `Talk to any aos thing with aoscall`）。
8. aos9-up:33 註解說「since base spec 0.3.0 … (round 15)」已是舊 round 稱呼；:79 提示字給使用者 `aoscall …`——移除 aoscall 時是使用者看得到的文字。
9. agenteca.py:93-94 的錯誤文字含 `aoscall <root> eca open -a`，是 agent 回給呼叫端的輸出，測試（24、21 系列）可能逐字比。
10. tests/shell.sh:85 變數 `S` 與 run.sh 的 `S`（來源夾）同名不同意義。
11. 測試 `$C` 在 real.sh、eca.sh、run-webchat.sh、tool/test.sh、maigpt test.sh 各自重定義，共 5 處＋ run.sh，拿掉時要同步改 6 處定義。
12. tests/shell.sh 與 20-round15 的行數、23-catchup 的細節未逐行讀；「專門測」的歸類依檔頭與關鍵字 grep，非全文閱讀。
