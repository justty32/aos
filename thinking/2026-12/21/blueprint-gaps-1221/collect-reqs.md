這檔收集 aos 現在有哪些請求能拆 proc 樹、寄信、設鐘、給 agent 目標（只記事實，給 blueprint destroy／接線的設計者用）。
<!-- 前綴：K=proto9/spec/proc/kernel/，KL=proto9/lib/proc/kernel/，A=proto9/spec/agent/。請求都是 aos req <端點> ... -->

## A. kernel：停、移、刪
`aos req <kernel 端點> kernel <字> ...`（X/kernel/<字> 同義）。用法表 KL/kerncalls.py:14-34。沒有 del/stop/remove，只有下列字。
- `kill <id>`（K/main.md）：先讓它自己停（SIGTERM 給整組，等 5 s，再 SIGKILL；自己帶 kernel 的等 20 s，kernlib.py:20-21,266）。成功無輸出；記 stopped，**實例夾與清單都留著**。已 stopped 的 id 失敗；sleeping 的只改記 stopped；add 進來的：送 `ctl stop` 等 10 s、不強殺、不記狀態（K/main-detail.md 表；kerncalls.py:192）。
- `rm <id>`：exec 起的一律被拒；add 的只拔 link。
- `rm --kill <id>`：running 先照 kill 停，再**整個刪實例夾（含底下各 proc 的根夾，rmtree）**；stopped/sleeping 只刪夾；add 的先拔 link、移出清單，再送 `ctl stop`（10 s）；無此 id 失敗（kerncalls.py:210）。「停＋移清單＋刪根夾」一步到位的唯一請求。
- `sleep <id>`（記 sleeping，kernel 重起會喚醒）、`start`/`wake <id>`、`rename <id> <new>`（只 stopped/sleeping）：K/main-restart.md、K/rename.md。start/sleep/wake 對 add 的失敗。
- 停一隻帶 kernel 的 proc：它先把底下還在跑的逐一停掉（各 5 s，記 sleeping，巢狀各層自己處理）再結束（K/main-detail.md「kill lets it stop itself first」、K/as-kernel.md：agent 先停 timer 再停它起的 proc）。故 `rm --kill` 頂層一隻就拆整棵；底下 add 的只是 link，被刪的是 link、本體沒停。
- agent 停時自己善後：先回完手上呼叫（ask 回 3、listen 回 1，A/main/restart.md「Callers still waiting at stop」），存未答訊息與進行中的輪；eca 關畫面、留對話（A/eca/as-eca.md:30）。
- `ls -j`（K/ls.md；kerncalls.py:44）一列一個 JSON，必有 `id`、`kind`(exec|add)、`status`(running|stopped|sleeping；add 的是 `added`)、`target`；有才有 `cwd`、`log`、`env`(只有名字，排序)；實作多給 `ns`。**沒有 added 時間欄**。`-l`：id TAB 狀態 TAB target。`-c N -p P` 依 id 排序分頁。add 的真實狀態 kernel 不記，要自己讀 `P/state`。
- exec 與 add 的分別：`kind`；exec 的實例是 `X/kernel/procs/<id>` 真夾，add 的是 symlink。
- `exec [--cwd <絕對>] [--name <id>] [--env N=V]... [--log <檔名>] [--ns <list 檔>]... <目標>`（K/exec.md、K/log.md）：目標＝絕對路徑的程式，或帶 exec metatable 的夾（agent 原始碼夾）；名字只能字母數字 _ - .，≤64，不能 - . 開頭、不能是 help，撞名失敗；1 秒內回，最後一行是 id。
- `aos-shutdown <root>`（KL/aos-shutdown，不在 spec）：`aos req <root> ctl stop`（叫不到才 SIGTERM）→ 等 kernel 的 pid 鎖放掉（≤30 s）→ 掃 root 底下還活著的行程，**不殺**，剩的列出、結束碼 1。kernel 收到 stop：對所有 running 的 exec proc 同時各開一條執行緒 terminate、全記 sleeping（kernlib.py:123），沒有逐層順序。

## B. 信（A/mail/）
- 寄：`aos req <寄件 agent X> agent mail send --to <R 絕對路徑> [--re N] [--topic T] [--keep] [-j] [標題]`（A/mail/main/send.md）。stdin：第一行標題、其後本文；或標題在 argv、stdin 全是本文；`-j`：stdin 是 JSON（title、text、任意 key；不能給 id/from/at）。成功最後一行是信號碼；R 停著也收（進 spool），信不喚醒它。
- 寄件人永遠是 X 的端點，send 不收 --from；**非 agent（腳本、kernel）自己不能當寄件人**，得借某隻 agent 的 send（A/mail/main/main.md「Sender and recipient」）。信不驗寄件人。
- 另一條：`$AOS_HOME/lib/agent/mail/mail-put <R>`（stdin 一封完整 JSON，必有 id/from/to/title，from 隨便寫；給測試與腳本）。**沒進 bin/**（install-bin 清單無它），要用 lib 路徑。直接放進 `R/agent/mail/door/`；R 沒有 door（舊 agent）失敗。
- 讀：`aos req <X> agent mail ls [--new|--in|--out|--topic T|-a|-n K|-j]`（欄：號 TAB in|out TAB new|seen|- TAB 對方 TAB at TAB 標題）、`show [--keep] <N>`（讀完即刪）、`rm N...`。ls 不算讀。
- 回報：`send --re N` 預設寄到那封的 `reply_to`，沒有就寄 `from`；即寄件 agent 的端點，或信裡指定的端點。樹外腳本沒有信箱，要收就得指一隻 agent 當收信人。使用者那端有 `aos-me mail send`（lib/agent/attention/me）。

## C. 鐘（A/timer/）
- 不是 ext、不是 kernel 的 proc：是 agent 自己的一部分（實作是 agent 起的子行程 timerproc，不在 kernel ls；impl.md）。agent 停著 timer 也停，**叫不醒它**（要在管它的 agent 上設鐘去 `kernel wake`）。
- 設：`aos req <X> agent timer add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <目標> [argv...]`；stdin 存下、每次原樣給目標；印名字（預設 t1、t2…，撞名失敗）。D＝秒或 s/m/h/d；T＝`09:00` 或 ISO 8601；**沒有 cron**。目標是「跑一個程式」：絕對路徑或 `$AOS_*` 開頭的字（每次到點才換值），不是送請求；要送請求寫 `-- $AOS_HOME/bin/aos req <X> agent say ...`。在 agent 的 cwd 跑，env 加 AOS_AGENT_SELF、AOS_TIMER；只看結束碼，失敗發 `timer_failed` 事件；-t 預設 60 s。
- 列：`agent timer ls [-j]`（欄 name、next、schedule、missed、last、target；-j 另有 argv、timeout、cannot_call、source）；刪：`agent timer rm <name>`（不殺正在跑的）。
- 存放：執行時 `X/agent/timer/list.json`。**宣告式另一條**：原始碼夾 `S/agent/timer/timers.json`，key＝名字，值 `{run, every|after|at, missed, timeout, stdin}`；每次 agent 起來都套用，檔裡拿掉的就移除，同名的 `add` 被蓋，`ls -j` 的 `source:true`（A/timer/main-detail.md「Timers from the source」）。

## D. 目標
- goal 是 agent 層 ext：先 `aos req <X> agent ext add goal`（或原始碼夾 agent 層 meta 的 `ext` 列 goal），才有 `agent goal`：`goal set [-n N] [-m M] <內容>`（stdin 或 argv）、`goal`（印現況）、`goal done|clear|remind`（A/goal/main.md）。goal_set（lib/agent/goal/agentgoal.py:33）看起來本身不送訊息，只在一輪結束（done 事件）時提醒；要立刻動得再 `say`（沒實跑，不確定）。
- 給一隻 agent 一件事：`agent say [--queue] [--from <端點>] <字>`（收下即回，最後一行訊息 id）；`agent ask [-t S]`＝say 加等答案（逾時：沒收進就撤回，已收進回 3＋id）；`agent listen <id>`（A/main/main.md；--from：A/from.md）。
- `S agent ask`（A/source.md）：對原始碼夾 S 起暫時 agent、問完、印答案、停掉。
- kernel exec 的 target＝原始碼夾／程式，與 goal 無關。

## E. 宣告位置與穩定度
- spec/readme.md：全 spec 一個版本 0.1.0；上列範圍 grep 不到 draft／deprecated／experimental。
- 規則寫在上面標的 .md；decl.json 只是**唯讀檢查**不是請求表：kernel `K/decl.json`（只查 ls、procs、被拒的 exec/add；**exec/kill/rm 沒有 decl 檢查**）；信 `A/mail/decl/{main,send,event,detail}.json`；鐘 `A/timer/decl.json`＋`A/timer/test/`；goal `A/goal/decl.json`；say/ask `A/decl/main.json`。實際用法字串以 `aos req <X> kernel help`、`agent timer help` 印的為準。
- 工作樹有未提交改動碰 A/mail/decl/*.json、A/mail/readme.md、A/main/ctl.md、A/main/detail.md、A/decl/{ctl,detail}.json；kernel、timer、goal 的 spec 與程式沒被動。
