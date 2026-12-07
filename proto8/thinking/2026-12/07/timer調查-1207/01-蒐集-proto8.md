這份檔是 proto8 在「定時／時鐘」這件事上的前例蒐集（aos-clock、aos-clock-register 與 clock_register 工具、on_clock hook、mail_notify、使用者原話與已知坑），給 proto9 擬 `timer` 時參考；只讀不改、沒有新設計。

路徑都相對 `/home/guanyu/repo/aos/proto8`；`py/` 是原始碼，裝好後同一份在 `lib/`（例：`py/aos/apps/clock/main.py` ＝ `lib/aos/apps/clock/main.py`）。

## 0. 一張總圖：proto8 其實有三層「定時」，互不相同

| 層 | 是什麼 | 靠什麼走 | 動作 | 位置 |
|---|---|---|---|---|
| 時鐘本體 `aos-clock` | 把一個檔裡的整數 +1，每次叫它一次＝走一格 | 根 daemon 表上一列普通 proc（`interval_ms` 1000） | 只改數字；順手讀登記表寄信 | `py/aos/apps/clock/main.py` |
| 登記表 `aos-clock-register`／工具 `clock_register` | 時鐘檔旁一張 JSON，每格「何時、寄什麼字、寄到哪個箱子」 | 每走一格被 `aos-clock` 讀一次 | **寄一封信**到 aos-post 箱子（通常是某 agent 的 `queue/`），不跑任意程式 | `py/aos/clock_register.py`、`py/aos/clock_when.py`、`py/aos/apps/clock_register/main.py` |
| `on_clock` hook | agent 自己的 hook 清單裡一種事件，由 agent 每格開頭自己看時鐘、到了才起 handler | agent 迴圈（fsm 每格、eca 每輪） | 起一支 handler 程式（不進對話；要叫腦得自己寄信到 queue） | `py/aos/agentlib/hook_clock.py` |

`mail_notify` 是掛在第三層上的一支出廠 handler（見 §4），不是第二層。

## 1. aos-clock：它是什麼、怎麼存、怎麼走

### 1.1 本體是命令，不是 daemon

- 檔頭（`py/aos/apps/clock/main.py:1-20`）：`aos-clock [旗標] FILE`，「時鐘往前走一格」。FILE 裡是回合數（十進位＋換行）：讀出 n、寫回 n+1、退 0；FILE 不在＝0（第一次寫 1）；`:5` 寫進 n+1＝第 n 回合結束、第 n+1 回合開始，**mtime＝這回合什麼時候開始**。stdout 不吐東西。
- 讀法與其他讀時鐘的人同一套（`main.py:3`）：去前後空白、空檔＝0、十進位、不超過 signed 64-bit（`main.py:57-60`）。這條來自 11-07 sol 審查 #9：原本空檔報 ClockBad，daemon 的 `_clock` 重起三次就停，時鐘卡在 0（`main.py:4`）。
- 寫法（`main.py:61-72`）：先寫同資料夾 `.名字.pid` 再 `os.replace` 蓋過去，讀的人不會讀到半份（N-05）；不 fsync；不替人建資料夾。
- **沒有常駐、沒有計時迴圈**：「節奏、停、只走 N 回合交給跑它的 loop（`max`、`interval_ms`、ctl 的 paused）」（`main.py:9`；`py/aos/apps/clock/README.md`）。每一次叫它走一格。
- 誰叫它：根 daemon 表上的 `_clock` 列（`templates/daemons/daemon-root/daemon.json:2`）：
  `"_clock": {"exec": {"argv": ["aos-clock", {"$env": "AOS_DAEMON", "$path": "clock"}]}, "interval_ms": 1000, "auto_restart": true, "stuck_after_ms": 10000}`；根定義的 `.env` 寫 `AOS_CLOCK=${AOS_STACK}/clock`（`py/docs/05-commands/02-aos-clock與已定值.md`，「通常是根 daemon 的鐘列在叫它」段）。daemon 程式不認 aos-clock，鐘只是範本裡一列普通 proc。**子 daemon 沒有 `_clock` 列**（`knowledge/aos/cli/clock.md` 第 1 段，範本 `daemon-sub`）。
- CLI 形狀：唯一位置參數 FILE（必給、只一個）；旗標表是空的（`FLAGS = {}`，`main.py:25`）；`aos-clock register …` ＝ `aos-clock-register …`（`main.py:27-33`，使用者 11-10 深夜「7.不衝突，要用的人要自己分辨…」，見 `thinking/2026-11/10/clock-letters/README.md` 結論段）；真有時鐘檔叫 register 的寫 `./register`。
- 錯誤（`main.py:10-12`）：自己的錯退 1、stderr 一行 `aos-clock: error: 代號 原因`、FILE 不動。代號：`ArgumentsBad`、`FlagUnknown`、`ClockBad`、`WriteFailed`、`LaunchFailed`。`--help` 退 0、Ctrl-C 退 130。
- 並行：「同一個 FILE 同時有兩個人在推進時鐘不管（同一個 loop 的每一次本來就不重疊）」（`main.py:13`）。

### 1.2 時鐘的精度與「cycle」的意義

- 一格＝daemon 表列的 `interval_ms`（範本 1000）。這是 daemon 排程的間隔，不是 aos-clock 自己量的：aos-clock 不看牆鐘、不補算漏掉的格。
- 時鐘 paused／整棵樹睡著（ctl sleep）＝沒有人叫 aos-clock＝cycle 不走。`knowledge/aos/clock.md` Timing 段：「`after` counts cycles: while the tree sleeps or the clock is paused, no cycles pass and the wait does not run out」。
- 工具 `peek_clock`（`py/docs/02-索引-base與索引-aos.md:38`）：讀 `$AOS_CLOCK`，回 `{"cycle": 42, "interval_ms": 1000}`；`AOS_CLOCK` 沒設或缺檔＝`ClockMissing`（不當 0），壞檔＝`ClockBad`。`interval_ms` 其實來自環境變數 `AOS_CLOCK_INTERVAL`（預設 1000；`py/aos/agentlib/hook_clock.py:77-79`）。
- 其他靠時鐘計時的東西：fork／subagent 的 `ask`／`listen` 的 `timeout_cycles`、`aos-daemon-ctl` 的 `timeout_cycles`：有 `AOS_CLOCK` 時「時鐘停就不過期」，沒時鐘時 1 cycle 換成 `AOS_CLOCK_INTERVAL` 毫秒（`py/docs/03-索引-agent等.md:48`、`py/docs/04-共用模組.md:29`）。

## 2. clock_register：登記表（寄信，不跑函數）

### 2.1 緣起

使用者 11-10 晚（`thinking/2026-11/10/clock-letters/README.md` 原話段）：
- 「對了，hook那塊，假如我想實現clock每隔10個cycle就觸發，我可以怎麼做」
- 「感覺這個hook應該放在clock那邊www。clock那邊看看能不能加上一個hook，有需要的人可以去註冊」
- 「時鐘這塊幫我改成寄信好了，不要用跑任意aos函數。」
- 「指令是aos-clock-register嗎？」

原先頂層擬的是「每格＋跑哪個 aos 函數」，被使用者改成寄信。

### 2.2 檔案與格式

- 登記表路徑＝時鐘檔同資料夾的 `<時鐘檔名>_register.json`（`py/aos/clock_register.py:23,39-42`；根鐘 `<根 stack>/clock` → `<根 stack>/clock_register.json`）。
- 形狀（`py/aos/apps/clock_register/README.md`「細節」段；`clock_register.py:1-11`）：
  `{"description": …, "check_every": 100（可省）, "letters": {NAME: {排法, "box": 路徑或指示詞物件, "text": 非空字串, "by": 登記者}}}`。名字當 key；名字不可空、不含 `/` 與控制字元、不以 `.` 開頭（`:31,45-48`）。
- **排法四選一**（`clock_register.py:27`、`entry_problem` `:51-75`；11-13 線鐘 wake-timer 加三種）：

| 鍵 | 意思 | 何時到期 | 寄完 |
|---|---|---|---|
| `every: N` | 每 N cycle | `cycle % N == 0`（對齊整數倍，不是從登記那刻起算） | 留著 |
| `at_cycle: N` | 一次，cycle 計數 | `cycle >= N`（`--after N` 存成現在+N） | 拿掉 |
| `at_time: ISO` | 一次，牆鐘 | `now >= t` | 拿掉 |
| `cron: 五欄` + `next: ISO` | 牆鐘重複 | `now >= next` | 留著、`next` 往後推 |

- 一格裡排法鍵只能有一個（`:56-57`）。
- 時間寫法（`py/aos/clock_when.py`）：
  - `--at`：`HH:MM`（今天，已過＝明天）、`YYYY-MM-DD HH:MM[:SS]`、`+N` 加 `s/m/h/d`；已過的絕對時刻報錯，不當「馬上寄」（`clock_when.py:36-59`）。
  - cron：只收數字五欄：`*`、`N`、`A-B`、`*/S`、`A-B/S`、逗號；週 0–7；日與週都限定時任一符合（Vixie 語意）；**沒有英文名、`@daily`、秒欄、`L/W/#`**（`:62-104`；wake-timer 代定 3）。五年內排不到＝ValueError（`SEARCH_DAYS`，`:10`）。
  - 時區：本機時區、到秒；存檔用帶時區 ISO（`now()`/`fmt()` `:13-19`）。
- 名字與 id：名字是使用者自取的 key，沒有自動 id；同名 add＝`EntryExists`（`--replace` 換掉）；`rm` 沒有＝`EntryMissing`（README 細節段末）。使用者 11-11 曾說「登記表那個確實要加鎖。但登記名字要全樹唯一，這就是要自己承擔的風險」（`thinking/2026-11/11/clock-hook/README.md` 第 11 點；該做法後來被改向取代，沒做）。

### 2.3 CLI 與工具

- CLI（README 開頭）：`aos-clock-register [-c CLOCK | -d D] add (--every N | --after N | --at WHEN | --cron EXPR) --box BOX [--by WHO] [--replace] NAME TEXT...|-`、`rm NAME`、`ls [-j]`。時鐘檔來源優先序：`-c` ＞ `-d D`（`D/clock`）＞ `$AOS_CLOCK`；都沒有＝`ClockMissing`。
- 給腦的工具 `clock_register`（`py/tools/agent/clock_register/`，純包裝；`box` 不給＝叫它的那隻自己的 `queue`；`by` 填 agent 名）。op：`add/rm/ls`；參數 `every/after/at/cron`。包在 `events` 包（`lib/packs/events.json`＝`clock_register`＋`self_hook`）。
- **目前出廠範本沒有 `clock_register`**：`knowledge/aos/clock.md` 第 1 段「No stock template has clock_register (agent-fsm or eca): add it first with self_tools…」。（11-10 當時是範本預設登記；到現在的知識庫已寫成需自己加，沒查出哪次改的。）

### 2.4 怎麼觸發、寄什麼

- 觸發點只有一個：`aos-clock` 寫好 n+1 之後（`main.py:73`、`letters()` `:77-87`）。有登記表才讀；沒有＝行為與以前完全一樣、不多做事不多印。
- `clock_register.fire(clock, cycle)`（`:216-256`）：逐格（按名字排序）判斷到期 → `resolve_box` → `send`（`aos-post send BOX`，**每封最多等 5 秒**，`SEND_TIMEOUT_S = 5` `:29`；`:193-203`）。
- 信的 body（`body()` `:173-186`）：`{"role": "user", "content": "[aos] clock: cycle N. TEXT", "from": "clock", "status": "PROGRESS", "title": "clock cycle N: NAME", "what": TEXT, "cycle": N, "register": NAME}`；牆鐘排法多 `due` 鍵，且 content 寫 `cycle N, due 2026-11-13 21:30 (late by 2h 5m)`（晚不到一分鐘不印）。fsm 的 idle 格與 `aos-eca-turn` 只看 `role`＋`content`，當一則 user 訊息進 history；`aos-mailbox` 讀 `from/status/title/what`。信封是 aos-post 的（`sender`、`sent_at`、有 `AOS_CLOCK` 時 `sent_at_cycles`）。

### 2.5 錯過、補、漂移、並行、失敗

- **錯過的處理（補一次）**：牆鐘排法只在「時鐘走一格」時看；樹睡著期間錯過的，醒來第一格補**一次**，cron 錯過多次也只一次，之後 `next` 從 now 往後算（`clock_register.py:3-5`；`write_back` `:258-278`；`knowledge/aos/clock.md` Timing 段）。測試 `test_cron_missed_many_sent_once`、`test_at_once_and_late`（`py/tests/apps/clock_register/test_clock_once_cron.py:79,97`）。
- **every／at_cycle 是 cycle 計數**：樹睡著／paused 時 cycle 不走、也就不補不寄；`ctl wake` 後積壓的信一次收進 history、答一次，接著照常（`thinking/2026-11/10/clock-letters/01-施工結果.md:22` 的實跑紀錄：睡著期間 queue/new 積了 cycle 60、70、80 三封）。
- **誤差**：牆鐘排法最多晚一格（範本 1 秒）；wake-timer §七 表（`thinking/2026-11/13/wake-timer.md` §七）：A（登記表）誤差一格；agent 自己的 on_clock hook 誤差＝agent 每一步開頭才看＋進位成整格（daily 範例一分鐘看一次＝最多晚 1 分鐘多）；時鐘 paused 時 A 不寄。
- **drift／補算**：`every` 用 `cycle % N`，天然對齊、不累積漂移；cron 的 `next` 由牆鐘算，不依賴 cycle，不漂移。
- **到期後失敗＝用掉**：「到期的格不論寄得到寄不到都算用掉」（`clock_register.py:5`、`:239` 註解）。一次性照拿掉、cron 照推、every 照下一格；**不重試**（wake-timer 代定 1）。測試 `test_failed_send_still_used`（`test_clock_once_cron.py:111`）。
- **失敗不拖垮時鐘**：寄不到、表壞、某格形狀不對＝`aos-clock: warning: …` 一行（壞格跳過、其他格照寄），時鐘照走、退 0（`clock_register.py:8` `fire` 不丟例外；`main.py:15-16`）。測試 `test_failures_only_warn`（`test_clock_register.py:83`）。
- **寫回的併發**：寫回前重讀一次，只動內容與寄時一樣的格（別人剛 `add --replace` 的不動；`write_back` `:258-278`；測試 `test_replaced_entry_not_removed` `test_clock_once_cron.py:118`）。`save` 也是先寫 `.名.pid` 再改名（`:102-121`）。「同時兩個人改表不管（後寫的整份蓋過）」（README 細節段）。
- **重疊**：aos-clock 一次一個行程、同格內逐封同步寄；沒有「上一次還沒跑完」的概念（寄信不等收信方）。「寄信本來就不等收信的人」（clock-letters README 代定 1）。
- **自我檢查**：`cycle % check_every == 0`（頂層鍵，預設 100，`CHECK_EVERY` `:30`）時，把「箱子資料夾已不在」的格拿掉並一格一行 warning；暫時寄不到但資料夾還在的、指示詞解不開的，不動（`self_check` `:281` 起）。使用者 11-10 深夜「時鐘本身會每隔一定的cycle檢查自身。」；使用者 11-11 曾先要「hook 起來登記、結束拿掉、自檢是保底」（clock-hook README 第 3 點，後被改向取代）。
- **日誌**：aos-clock 自己沒有 log 檔；只有 stderr 的 warning 行，進 `_clock` 那列 proc 的 stderr（會被 `aos-sweeper` 封存，`py/docs/05-commands/02-…` sweeper 段）。登記表裡沒有「上次何時寄」的欄位；寄過的一次性格直接消失，沒有歷史。
- 「登記的人走了」：不自動清；寄不到＝每到那格 warning 一次；`ls` 看得到、誰都能 `rm`（clock-letters 代定 3）。權限：寫得到登記表就能 add／rm，不另外擋（代定 2）。

### 2.6 測試

- `py/tests/apps/clock_register/test_clock_register.py`：`test_every_aligned_and_rm`（every 對齊整數倍）、`test_no_register_is_silent`、`test_clock_register_word_goes_to_register`、`test_failures_only_warn`、`test_self_check_removes_gone_boxes`、`test_daemon_flag`、`test_errors`、`test_dot_and_dotdot`。
- `py/tests/apps/clock_register/test_clock_once_cron.py`（真 aos-post、無 daemon）：`test_after_once_then_gone`、`test_at_once_and_late`、`test_cron_missed_many_sent_once`、`test_failed_send_still_used`、`test_replaced_entry_not_removed`、`test_bad_hand_edited_entries_skipped`、`test_errors`。
- `py/tests/test_clock_when.py`（時間解析）；`py/tools/agent/clock_register/tests/`（工具）。

## 3. on_clock hook：agent 自己看時鐘

### 3.1 事件與條文

- 事件名 `on_clock`，**不能擋、不能改**（`py/aos/agentlib/hooks.py:52`：`"on_clock": {"field": None, "block": False, "change": {}}`）；handler 失敗＝一行 warning（`hooks.py` POINTS；`apps/hook/docs/05-各家的點與規矩.md:17`）。
- 條件鍵（只有 on_clock 收，`hooks.py:54-55,67-75`）：`every_cycles`、`every_ms` **恰一個**、正整數；`clock`（可省）。`every_ms` 換算＝`max(1, ceil(every_ms / AOS_CLOCK_INTERVAL))` 格（`hook_clock.py:172`）。這是「cycle 計」的毫秒，不是牆鐘：`self_hook` 工具說明寫「the same in ms, counted in clock cycles (not the wall clock)」。
- `clock` 鍵（`hook_clock.py:33-62`）：省略＝`$AOS_CLOCK`；路徑（有 `/` 或以 `.` 開頭）＝檔或含 `clock` 的資料夾；名字＝經 `aos-agent ctl ls --json` 找那個 proc 的 stack 裡的 `clock`（只靠 kernel 查、記路徑、讀不到才重查一次、不直接讀 daemon 表：`py/tests/test_on_clock_kernel.py:1,19,72`）。
- payload（`py/aos/apps/agent_fsm/hooks.json:250-295`；`hook_clock.py:184-187`）：`event hook stack clock cycle interval_ms first last_cycle missed`，另有 `config`（entry 的 `config` 原樣給 handler；11-15 compact-1115 加，供 `context_wrap` 帶門檻）。
- 收的人：handler 程式（`aos-exec` 起）。stdin＝事件 JSON、`$AOS_STACK`＝這個 hook 自己的小格 `<agent stack>/hookeds/<名>/`。**它不進腦的對話**；要叫腦就自己往 `<stack>/queue` 寄信（clock-hook README「決定」段；`self_hook` 說明末句）。

### 3.2 怎麼「滴答」

- 沒有計時器行程。判斷在 agent 行程內：agent-fsm 每格開頭（`py/aos/apps/agent_fsm/wait.py:200`、`idle.py:363` 的 `H.clock_tick()`；idle 在建好 queue 之後、收信之前）；eca 每輪開頭（含冷卻、讓位的輪；`eca/hooks.json:158` 描述）。沒有 on_clock hook＝只讀清單、不起行程（`hook_clock.py:135-142` docstring）。「沒人掛約 36 毫秒；…要定時做事用 on_clock（在格程式裡判，沒到約 40 微秒）」（`apps/hook/docs/07-限制與還沒做的.md:9`）。
- `clock_tick(def_folder, stack, warn)`（`hook_clock.py:135-191`）：每個 on_clock hook 各讀各的 `hookeds/NAME/on_clock.json`（上次跑的 cycle、哪個 clock、哪次 loop run），算 `cycle - last >= every` 才跑。**各 hook 各除頻，一隻 agent 可掛多個**：使用者 11-11「我記得on_clock好像也可以設置多個間隔。就是說你知道板子上有除頻器…有所謂的基礎間隔，然後我們可以在基礎間隔之上，去設置其他」，頂層答「現在就是這樣——daemon 時鐘是基礎間隔，每個 on_clock hook 各自除頻」，測試 `test_two_intervals_on_one_agent`（`thinking/2026-11/11/mail-notify.md` 驗證段）。
- **不補跑**：「after a run the last cycle is this one (no catching up: what was missed only goes into missed)」（`:136-142`）；payload `missed = (cycle-last)//every - 1`（`:185`）。
- **first 規則**：沒有 state 檔、換了 clock、cycle 倒退（root 重建、換機器）、或不是同一次 loop run（以 `STACK/state.json` 的 `boot_id/pid/started_at_ticks` 認）＝`first: true`、立刻跑一次並記基準（`:169-171`）。使用者 11-11：「一起來立刻跑一次，之後照間隔。每次睡醒、重起也都會先跑一次。」（clock-hook README 第 22 點；`:140` 註解逐字引）。
- **先記再跑**：state 先寫再起 handler，handler 壞了不會每拍重跑；寫不了 state ＝warning 且這次不跑（`:178,180-183`）。找不到 clock ＝不跑，warning 只在原因變時印一次（`:163-167`）。
- 閘（idle-polling 第 2 刀，11-25）：`clock_tick` 另寫 `$AOS_STACK/on_clock_next.json`（`{"loop", "clocks":[{"clock","due"}], "lists":{…}}`），給 C++ `aos-idle` 閘判斷「這拍有沒有 on_clock 到期」，閘不自己跑 hook（`hook_clock.py:15-20,118-131`）。背景：閒置輪詢每拍起 Python 要 120–200 ms，量測見 `thinking/2026-11/24/閒置輪詢C++重寫-1124/README.md` 一頁結論。12-02 的紀錄說走 A 的新 agent 用不到閘、第 3 刀擱著（`thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md:94`）。
- 掛法：hook 清單 `hookeds.json`（範本 `templates/agents/agent-fsm/hookeds.json`）、工具 `self_hook`（add/rm/ls/get/reset）、CLI `aos-agent hook … --every-cycles N | --every-ms N | --clock C | --config JSON`（`py/aos/apps/agent/hook.py:79-85`）。

### 3.3 出廠 on_clock 的格（`templates/agents/agent-fsm/hookeds.json`，eca-claude 同樣四格，eca-pi 只有 timer、mail_notify）

| 名 | every_ms | handler | 做什麼 |
|---|---|---|---|
| `timer` | 300000（5 分） | `hook_noop` | 什麼都不做，只是「掛東西的位置」（clock-hook 02-施工結果第 8 點） |
| `mail_notify` | 60000（1 分） | `tools/agent/mail_notify` | 見 §4 |
| `context_wrap` | 5000 | `tools/agent/context_wrap` | 用量到 35% 發 /compact；`config: {percent:35, wrap:false}` |
| `brain_notify`（brain_failed，非 on_clock） | — | — | — |

（清單出自 `apps/hook/docs/05-各家的點與規矩.md:65`；`kernel_gate/tick` 也是一支 on_clock handler，`py/tools/agent/kernel_gate/tick:2`。）

## 4. mail_notify：用 on_clock 輪詢信箱

- 檔：`py/tools/agent/mail_notify/_entry`（Python，標準庫＋`aos.tool_io`）。是 **on_clock hook 的 handler**，不是時鐘的一部分、不是「信到時喚醒」。
- 做法（`_entry:1-16,78-128`）：讀事件的 `stack` → `aos-mailbox --stack STACK peek -j` 列 `new/` 的信 → 跟 `$AOS_STACK/notified.json`（已通知過的信名）比 → 有新信就 `aos-post send --ordered STACK/queue`（queue 沒有先 `aos-post init`）寄一則 `{"role":"user","content":"[aos] new_mail: N new letters from A, B. Look with mailbox_peek, read with mailbox_read."}`；寄成了才記 notified。只帶封數與寄件人（最多 5 個，其餘 `and N more`），不帶標題與內文（`MAX_NAMES = 5` `:38`）。沒新信或沒信箱＝什麼都不印、不動 history。
- **這是輪詢，不是喚醒**：每 `every_ms`（現 60000）才看一次；最壞延遲＝間隔 + 一格。原因：「現在沒有『信箱有新信』這個時機」（頂層更正，`thinking/2026-11/11/mail-notify.md` 原話段）；使用者選「用on_clock」。
- 間隔：頂層代定 10 秒；使用者 11-11 翻案選「每 1 分鐘」（`mail-notify.md` 第 3 行；`backlog-rulings.md`）。出廠現值 60000（`hookeds.json`）。
- 睡醒（`first: true`）：使用者 11-11 先選「只提醒新到的」，再裁「睡著時新到的要提」（`backlog-rulings.md:59-66`）。規則：照 `notified.json` 比，睡前提醒過的不再提、睡著時到的醒來提一次；`notified.json` 不在時看 `history.jsonl`：有非空 history＝當睡醒、全提醒一次；空＝全新起來、只記不提醒（`_entry:9-14,109-112`）。每次跑都寫檔（含 `[]`），「檔在＝一直在看」（`:14,119-127`；測試 `test_first_letter_while_asleep_without_mailbox_before`，`py/tests/test_mail_notify.py:129`）。
- 失敗：stderr 一行 `mail_notify: error: 代號 原因`、退 1；代號 `ArgumentsBad`、`StackMissing`、`LaunchFailed`、`CommandFailed`（下層非 0 或逾時，`STEP_S = 8`）、`WriteFailed`；on_clock hook 壞了只是 agent 那邊一行 warning、不停 agent（`_entry:15-16`）。
- 關／改：`self_hook rm`（免打擾）或同名 `add` 加 `replace: true` 改間隔（`_entry:33`）。使用者原話：「agent自身也可以調整hook，類似免打擾」（`mail-notify.md`）。
- 與使用者原意的關係：使用者原想用 hook「當有新信來的時候執行一次 aos-say」（`mail-notify.md` 第 1 條原話），因沒有「新信」事件才落到 on_clock 輪詢。
- 測試：`py/tests/test_mail_notify.py`（`test_quiet_without_mailbox_or_news`、`test_one_line_per_batch_and_no_repeats`、`test_first_only_marks_waiting_letters`、`test_first_without_record_but_with_history_tells_waiting`、`test_first_without_record_and_empty_history_only_marks`、`test_wake_tells_letters_that_came_while_asleep`、`test_first_letter_while_asleep_without_mailbox_before`、`test_many_senders_are_cut`、`test_errors`）；真 daemon 版 `templates/tests/agent-fsm/test_mail_notify_daemon.py`。

## 5. 使用者原話與決定（照時間）

- 11-10 晚（`thinking/2026-11/10/clock-letters/README.md`）：見 §2.1 四句；決定＝時鐘不跑任意函數、改寄信、指令叫 `aos-clock-register`。
- 11-10 深夜：「時鐘本身會每隔一定的cycle檢查自身。」「7.不衝突，要用的人要自己分辨，這很容易分辨的。程式實作上也就自然而然。」（`apps/clock/main.py:15-20`）。
- 11-11（`thinking/2026-11/11/clock-hook/README.md`）：先想「hook 起來登記時鐘、結束拿掉」，再想「寄信到特別信箱＋有新信事件＋latest_only」，最後改向：「因為現在hook本來就綁在loop上，所以hook就可以添加一個類型…去看指定的clock proc…每隔十個cycle就幹嘛，或是透過cycle換算，若超過十秒就幹嘛」（第 18 點）。同時：舊的 clock_register 先選拿掉，隨即改口「啊，不要拿掉好了，先留著」「搞不好以後會用到」（第 20 點）。事件名選 `on_clock`（代定 `clock_due` 被翻，第 21 點）；範本預設掛 `timer`（第 23 點）；「純每拍前後事件：先不做」（第 24 點）。
- 11-11（`thinking/2026-11/11/mail-notify.md`、`backlog-rulings.md`）：見 §4。
- 11-13 晚（`thinking/2026-11/13/wake-timer.md` 開頭）：「loop fsm有叫醒自己的工具嗎，類似crontime這種，這也可以再派設計，做好了就直接上，小工具而已。」補充：「以後會很長出現這種"我xx點xx分去xx"這種指令，現在都是用cron time，aos這邊沒有工具。所以可能還要規劃看現在真實世界時間的工具，還有基於clock hook的，在指定真實世界時刻觸發的工具...或是不基於clock hook？我覺得都可以，基於clock hook的會比較不準，但比較方便，基於特定proc的會比較準，但比較麻煩，都可以做。」
  - 調度者分三件：(1) `peek_now_time` 加可省的 `{"local": true}`（印本機時間帶時區與星期）；(2) A 登記表加 after/at/cron（已做）；(3) B 專門 proc `aos-clock-alarm`（設計寫了、**未施工**：A 的誤差已降到一格，B 只在要秒以下準度或要「時鐘 paused 也照響」時才值得；`wake-timer.md` §七）。
  - 代定清單（`wake-timer.md` §五）：寄不到不重試、不另開工具名、cron 只收數字五欄、at 已過報錯、錯過只補一次、拿掉 events 包的 gpt 隊就沒有叫醒工具、`ls` 第二欄 EVERY 改 WHEN、看本機時間不開新工具、B 不施工、時鐘檔讀不懂 `--after` 報 `ClockBad`。
  - 已知缺口：拿掉 events 包的定義（線隊 gpt 隊 astra、sol）沒有任何叫醒自己的工具（`wake-timer.md` §一）。
- 11-24：「閒置輪詢這塊就是乖乖用C++重寫，並且考慮各種優化方向。」（`thinking/2026-11/24/閒置輪詢C++重寫-1124/README.md`）：on_clock 的每拍檢查是閒置成本之一，`on_clock_next.json` 為此而生。
- 12-07 搬 proto9 調查（`thinking/2026-12/07/proto8搬proto9調查-1207/03-fable方案.md:109,286-296`）：「proto8 的定時叫醒、on_clock、信到了通知都靠時鐘；proto9 完全沒有」；擬的選項甲「新領域 `timer`，一隻 proc，`timer add／rm／ls`，到點照呼叫格式叫一次」（I8）、乙「用系統 cron／systemd timer 叫 agent say／emit」、丙「做進 agent 的內建 `tick` 事件」；該檔推薦甲，並寫「on_clock＝timer＋`emit`＋hook」。同目錄 `01-蒐集-proto9原型.md:7`：「clock／計時器：沒查到有 proto9 版」。（那一題使用者拍板結果本檔沒查，請看該目錄後續。）

### 已知的坑／教訓（記在程式或文件裡的）

1. 空的時鐘檔曾被當壞檔：daemon 的 `_clock` 列重起三次就停，時鐘卡在 0（11-07 sol 審查 #9；`aos-clock` 現在空檔＝0）。
2. 時鐘依賴 daemon 排程：aos-clock 是被叫一次走一格；**沒有補跑**，樹睡著／paused 期間 cycle 不前進。要補的是「牆鐘排法」，做法是醒來第一格補一次（不是按次數補）。
3. `at_cycle`／`every` 在樹睡著時不會到期：「`after` counts cycles」（`knowledge/aos/clock.md`）；使用者 11-13 的「我xx點xx分去xx」需求才催生牆鐘排法。
4. 活樹是複本：`py/`、`cmd/` 存檔即生效，`lib/`、`knowledge` 在活樹是複本、要重抄才有 after/at/cron 參數（wake-timer §八）。（proto8 當時的部署問題，非時鐘本身。）
5. 登記表只有「整份覆寫、後寫贏」的併發保護（寫回前重讀只動未被換的格）；使用者 11-11 說過要加鎖，但那條路線被改向取代而沒做。
6. 11-13 以前的 `from` 欄位等是自報不驗（信封 `sender` 由寄的人填）；信的來源是 `from: "clock"`，收的人無法驗證是誰登記的（只有 `by` 欄，給人看）。

## 6. 哪些會沿用、哪些 proto9 的模型不同（只列事實差異）

| 項目 | proto8 | proto9 已知形狀（見 `03-fable方案.md` I8；本檔不展開） |
|---|---|---|
| 計時誰擁有 | **全域**：一個根 daemon 的 `_clock` 列＋一張登記表（`<根 stack>/clock_register.json`）；agent 的 on_clock 則是各自 hook 清單 | 每隻 agent 一個 proc（擬） |
| 單位 | cycle（daemon `interval_ms` 排出來的整數），牆鐘排法只是疊在「每格看一次」上 | 擬「到點照呼叫格式叫一次」，未定單位 |
| 動作 | 寄 aos-post 信到 box（箱子路徑）；on_clock 起 handler 程式 | 呼叫格式的「叫一次」（呼叫對象不限 agent） |
| 精度 | 最多晚一格（1 秒）；paused／樹睡著則不走 | — |
| 錯過 | 牆鐘排法補一次、cron 錯過多次也一次；every／at_cycle 不補；on_clock 不補（只記 `missed`） | — |
| 持久化 | 登記表是檔（json，帶 `by`）；on_clock 的上次 cycle 在 `hookeds/NAME/on_clock.json`；一次性的寄完就刪、沒有歷史 | — |
| 通知到達 | mail_notify＝每分鐘輪詢信箱；沒有「新信」事件 | proto9 有 `.sock`／事件／hook 的說法（見該方案 on_clock＝timer＋`emit`＋hook） |
| 並行/重疊 | 時鐘一次一個行程；每封信同步等 aos-post ≤5 秒；同格內逐封寄 | — |
| 失敗 | 只 warning、不重試；到期的格算用掉 | — |
| 授權 | 寫得到登記表就能 add／rm，不另擋；`by` 自報 | — |
| 名稱空間 | 登記表名字全樹唯一、重名 `EntryExists` | — |

proto8 已有、可直接當前例的點：四種排法（every/at_cycle/at_time/cron）、`+10m`／`HH:MM` 寫法、`[aos] clock: …` 的信文與 `due`／`late by`、補一次的規則、寄不到不重試、`first`／`missed` 欄位、一格一個狀態檔的「先記再跑」。

## 7. 要找的原始檔清單（相對 `proto8/`）

- `py/aos/apps/clock/main.py`、`README.md`；`py/docs/05-commands/02-aos-clock與已定值.md`；`knowledge/aos/clock.md`、`knowledge/aos/cli/clock.md`
- `py/aos/clock_register.py`、`py/aos/clock_when.py`、`py/aos/apps/clock_register/main.py`、`README.md`；`py/tools/agent/clock_register/`
- `py/aos/agentlib/hook_clock.py`、`py/aos/agentlib/hooks.py:45-75`、`py/aos/apps/agent_fsm/hooks.json:250-295`、`py/aos/apps/agent_fsm/wait.py:200`、`idle.py:363`、`py/aos/apps/agent/hook.py`
- `py/tools/agent/mail_notify/_entry`、`py/tools/agent/kernel_gate/tick`、`templates/agents/agent-fsm/hookeds.json`、`templates/daemons/daemon-root/daemon.json`
- 測試：`py/tests/apps/clock_register/*`、`py/tests/test_clock_when.py`、`py/tests/test_on_clock_kernel.py`、`py/tests/test_mail_notify.py`、`templates/tests/agent-fsm/test_mail_notify_daemon.py`
- thinking：`2026-11/10/clock-letters/`、`2026-11/11/clock-hook/`、`2026-11/11/mail-notify.md`、`2026-11/11/backlog-rulings.md`、`2026-11/13/wake-timer.md`、`2026-11/24/閒置輪詢C++重寫-1124/`、`2026-12/07/proto8搬proto9調查-1207/03-fable方案.md`
