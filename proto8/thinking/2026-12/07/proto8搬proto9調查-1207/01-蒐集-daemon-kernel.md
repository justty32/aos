# 01 蒐集：proto8 daemon／kernel／proc／底層

蒐集範圍：proto8/cpp、kernels、templates/kernels 與 daemons、底層 bin、py/aos 底層模組、相關知識庫與概念文件。只讀，沒改任何既有檔。

## 結論

- 這一塊約 45 項功能，分 12 個子領域。核心是 aos-daemon（proc 表、起停睡醒、窗、信箱、份額）、aos-exec（資料夾程式、`.env`、環境變數）、aos-loop、aos-post（信箱）、aos-lock、aos-directive（`$ref`／`$env`）。
- proto8 的 daemon 沒有任何 socket 協定（只有 subuid 握手用一個 socketpair，`cpp/aos-daemon/src/child/child.cpp:148`）。所有對外介面都是檔案佈局：窗檔（`ctl.json`、`state.json`、`procs_state.json`……）、aos-post 信箱（`new/ cur/ tmp/`）、環境變數（`AOS_*`）、結束碼。proto9 要對的就是這些。
- 「kernel」在 proto8 有兩個不相干的意思，要分開看：(a) 請求站（框架站、llm kernel，是 Python 程式，收 aos-post 信、轉寄或排隊）；(b) `proto8/kernels/aos/*.json` 是給 proto9/mini-sandbox 讀的沙箱分層設定（cgroup、mask、net、uid、llm），proto8 自己的程式不讀它。
- 沙箱／權限／配額有三條並存的路：aos-sandbox（s6＋bwrap）、daemon 的 `limits`（rlimit、可選 cgroup、`sub:N`）、proto9 mini-sandbox 用的 `kernels/aos/*.json`。

## 1. 功能清單

### 1.1 daemon

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| aos-daemon 本體 | 照 `procs` 名單起、看、停、收 proc；本身是開了窗的 aos-loop | 所有 start 範本（daemon-root／sub）、agent 掛載、人 | `aos-daemon [--max --interval-ms --ctl --state --state-flux --enable-logs --enable-counters] daemon.json [-- ARGS]`；要 `$AOS_STACK` | cpp/aos-daemon/README.md；docs/01-用法.md |
| daemon.json | 定義 daemon：`exec`（自己的身體）、`procs`、窗名、`limits`、`limits_max`、`cgroup`、`group`、`adopt` | 人寫、aos-grow | JSON，是 loop.json 的超集 | cpp/aos-daemon/docs/01-用法.md |
| proc 兩種起法 | 字串／陣列／只有 `exec` 的物件＝exec 型（`aos-exec` 跑一次）；其他物件＝loop 型（寫 `loop.json`，起子 aos-loop） | agent、工具 | 看寫法決定，沒有 `kind` 欄 | docs/02-看寫法決定怎麼起.md |
| 子項環境 | 子項拿 `AOS_STACK`、`AOS_DAEMON`、可選 `AOS_WS`；stdout 接 /dev/null、stderr 附加到 `stderr.txt`、setsid | 所有 proc | 環境變數＋proc 小格 `procs/<名>/` | docs/02、docs/05-信箱.md |
| 起停睡醒 | stop（寫公開 ctl、等自行退）、sleep（SIGTERM，10 秒後 SIGKILL，列留 `sleeping`）、wake、start、rm、pause、resume | aos-daemon-ctl、aos-agent ctl | `procs_stopped／started／slept／woken／added／removed` | docs/03-起-停-暫停.md |
| 收工與開門（adopt） | daemon 死掉或收工後，重開時依 `procs_state.json` 接回還活著的（pid＋starttime 對得上）、`sleeping` 的自動 wake | 人（Ctrl-C 收工） | `procs_state.json`，壞檔改名 `.bad-<UTC毫秒>` | docs/08-當機復原與已知限制.md |
| auto_restart | 退了就重起，越重起等越久，3 次 3 秒內退就停住留 reason | _clock、_sweeper、llm、agent | proc 列 `auto_restart: true` | docs/03-起-停-暫停.md |
| 判卡住 stuck | ctl 沒被回應超過期限就標 `stuck`，可選 `restart_on_stuck` 重起 | 跑鐘那列、eca | 列的 `stuck_after_cycles`／`stuck_after_ms`；子的 `state_flux.responded_at` | docs/04-兩個手把-兩扇狀態窗.md |
| stop_cause.json | 送 SIGTERM 前寫停止原因（stop／sleep／remove／shutdown／stuck），給子 loop 的 after_stop hook | agent 的 after_stop | `procs/<名>/stop_cause.json` | docs/03-起-停-暫停.md |
| 窗：ctl／state／state_flux | daemon 自己的手把與狀態窗（同 aos-loop） | aos-daemon-ctl、aos-agent、aos-sweeper、aos-idle | 見第 2 節 | docs/04 |
| 窗：procs_ctl／procs_state | 名單手把（宣告式，可只寫變動）與名單狀態窗，有變才寫，列多時分檔 `procs_state_procs/` | aos-agent、aos-daemon-ctl ls、daemon_table.py | 見第 2 節 | docs/04 |
| 信箱 procs_requests | 用 aos-post 投信改名單，可 `reply_to` 回信；信的 key：`procs_added…`、`ping`、`procs_state_path` | aos-daemon-ctl、aos-agent、kernel 框架站 | 見第 2 節 | docs/05-信箱.md |
| poke 門鈴 | 先寫檔，再送 SIGRTMIN+n 叫 daemon 立刻看一次 | aos-daemon-ctl poke | state 窗 `poke` 欄（本機 `{ctl:35, mail:36, all:37}`）；pidfd＋boot_id 護欄 | docs/04（poke 段）；py/aos/daemon_ctl/poke.py |
| log | `--enable-logs` 才印，stdout 一行一個 JSON：`{at,name,phase,pid,code,signal,ws?}` | 人 | stdout JSON lines | docs/03（log 段） |
| 根 daemon | 根＝頭上沒 daemon（`AOS_DAEMON` 沒設）的普通 daemon，持續運行交給使用者（systemd／s6 範例只是選用） | 人 | state 的 `daemon: null` | docs/10-根daemon.md；examples/root/ |
| daemon-root／daemon-sub 範本 | 根帶 `_clock`＋`_sweeper`；子 daemon 只帶 `_sweeper` | 起手範本 | 定義資料夾：`_entry`＋`daemon.json`＋`.env` | templates/daemons/ |

### 1.2 kernel（請求站）

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| kernel 概念 | 「請求寄到哪，那裡對寄件人就是 kernel」，可串鏈；`AOS_KERNEL`（掛 proc）與 `AOS_LLM_KERNEL`（問腦）兩個變數 | agent、aos-agent ctl | 環境變數＋aos-post 信 | docs/CONCEPTS/04-kernel/01-C-47.md；knowledge/aos/kernel.md |
| 框架站（通用 kernel） | 一輪：收信、判斷（白名單、`max_running`、期限）、轉寄／拒信／排隊／代回 | agent（經 `AOS_KERNEL`）、kernel_gate | `$STACK/requests/` 信箱＋`kernel.json` | py/tools/aos/kernel/README.md；templates/kernels/README.md |
| kernel 三個 hook 時機 | `before_verdict`、`after_verdict`、`before_reply`；退 10 攔、可改判 pass／refuse／hold／指定下一站 | 框架站、kernel_gate | `kernel_hookeds.json`；事件 JSON 從 stdin 給 handler | py/tools/aos/kernel/hooks.py；kernel_hooks.json |
| kernel_gate | 讓一隻 agent 當 kernel 的門：先留著請求、通知自己、`pass`／`refuse` 表態 | 想把關的 agent | 工具＋`decisions/<信名>.json`、`hold.json` | py/tools/agent/kernel_gate/ |
| 狀態查詢信 | `{"procs_state_path": true}`，答 `{"applied":true,"procs_state_path":"/abs"}`；aos-agent 設了 `AOS_KERNEL` 就先問再讀 | aos-agent ctl、on_clock、eca watch | 信 body | knowledge/aos/kernel.md；py/aos/daemon_ctl/state_path.py |
| 拒信格式 | `{"applied":false,"error":{"code","msg"}}`；常見碼 `BodyBad`、`HookRejected`、`SlotMissing`、`BudgetMissing`、`KernelFailed` | agent | 回信 body | py/tools/aos/kernel/README.md（錯誤碼表） |
| kernel 範本 | daemon-kernel、procs-kernel、llm-kernel、llm-team、kernel-python | 人抄去改 | 定義資料夾：`_entry`、`kernel.json`、`interfaces.json` | templates/kernels/ |
| kernel.py 編譯 | `from aos.py.kernel import defs`，編出 kernel 定義夾 | 寫 kernel 的人 | `python3 kernel.py --compile／--dry-run` | py/aos/kernel_spec.py；templates/kernels/kernel-python/ |
| 沙箱分層 kernel 設定 | `--kernels aos/base-low,aos/llm/fake` 這類名字對到 `$AOS_HOME/kernels/<名>.json` 或 `_chain.json` 夾 | proto9/mini-sandbox（不是 proto8 程式） | JSON：`{description, program, config}`；宣告夾 `$AOS_ENV/.aos/…` | kernels/README.md；kernels/aos/ |

### 1.3 proc／行程管理

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| aos-daemon-ctl | 掛 proc 到 daemon、起停睡醒暫停、ls、ping、poke、shutdown、prune、leftovers、sweep | 人、教學、測試；aos-agent 另有自己的 ctl | `aos-daemon-ctl [-d D] add／rm／stop／start／sleep／wake／pause／resume／ls／where／ping／poke／shutdown／prune／leftovers／sweep`；永遠直寄 daemon，不看 `AOS_KERNEL` | py/aos/apps/daemon_ctl/README.md；py/docs/05-commands/03、04 |
| daemon_ctl 套件 | 找 daemon（`--daemon` ＞ `$AOS_DAEMON` ＞ `./.stack`）、寄信回信、讀表、自檢 | aos-agent、aos-gdb、tools | Python API | py/aos/daemon_ctl/ |
| daemon_table.py | 只靠檔案讀 `procs_state.json`，不寄信 | agent 工具、promote | Python 函數 | py/aos/daemon_table.py |
| aos-exec | 在工作區跑一個資料夾程式：定 ws／stack、cd、讀 `.env`、挑入口（`_entry`、檔、`檔#/指標`）、設環境變數、開跑 | 所有東西（loop／fsm／daemon 每次都經它） | `aos-exec [--ws --stack --stack-lazy --dotenv-override] XXX [ARGS]`；環境 `AOS_ENTRY／WS／STACK／CF／CD／CO` | cpp/aos-exec/README.md；docs/01、03 |
| inst 單子 | 內嵌 17 個 key 的起程式單子：`argv cwd envs stdin/stdout/stderr timeout_ms timeout_cycles grace_ms envs_clear …`，逾時 SIGTERM 整群再 SIGKILL | exec 的內嵌物件、loop、fsm、daemon 列 | JSON 單子 | cpp/aos-exec/docs/03-環境變數.md；cpp/aos-inst/ |
| aos-inst（C 庫） | 起程式、等它、回結果，給 FFI | aos-exec | `aos_inst_exec`（C） | cpp/aos-inst/include/aos/ |
| aos-loop | 一次次跑 `exec`：0＝下一次、10＝正常停、其他＝失敗；`max`、`interval_ms`、`on_start`／`on_stop`、`on_before_run`／`on_after_run`、`gate` | 每隻 agent 的 loop.json、daemon 的 loop 型 proc | `aos-loop [旗標] loop.json [-- ARGS]`；窗見第 2 節 | cpp/aos-loop/README.md；docs/01、02 |
| aos-fsm | 一次跑一格：讀 `stage.txt`，跑那格，依 `next` 換格 | agent-fsm 的 `fsm.json`（`_entry: ["aos-fsm", $AOS_CF]`） | `aos-fsm CONFIG.json`；`$AOS_STACK/stage.txt` | cpp/aos-fsm/README.md；templates/agents/agent-fsm/fsm.json |
| process_group.py | 收自己起的整群子行程（TERM、等、KILL），外來 TERM 轉例外 | aos-mcp、測試 | Python 函數 | py/aos/process_group.py |

### 1.4 clock／排程

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| aos-clock | 時鐘檔數字加 1（普通 loop 型列，daemon 不認它）；走完看旁邊的登記表寄信 | 根 daemon 的 `_clock` 列 | `aos-clock FILE`；檔內十進位整數＋換行；`AOS_CLOCK`、`AOS_CLOCK_INTERVAL` | py/aos/apps/clock/README.md；py/docs/05-commands/02 |
| aos-clock-register | 登記表 `<時鐘檔>_register.json`：`--every／--after／--at／--cron`，往某信箱寄一句 | agent（clock_register 工具）、人 | `aos-clock-register [-c CLOCK \| -d D] add／rm／ls …` | py/aos/apps/clock_register/README.md；py/aos/clock_register.py、clock_when.py |
| 兩鐘規則 | 期限用「格」算（有 `AOS_CLOCK`），沒時鐘用毫秒換算；時鐘停了就不到期 | daemon（stuck）、kernel（aging）、lock（租約）、inst（`timeout_cycles`） | 環境變數 `AOS_CLOCK` | cpp/aos-util/include/aos/util/clock.hpp；knowledge/aos/clock.md |
| peek_clock 工具 | 讀 `$AOS_CLOCK` 回 cycle | agent | 工具 | py/tools/base/peek_clock/ |
| aos-idle | loop 的閘：閒著的拍不起 Python；0＝跑、10＝跳過、1＝自己壞了（loop 照跑） | 設計給 agent-fsm／eca 的 loop.json 的 `gate` | `aos-idle eca／fsm [--max-skip-ms --explain]`；寫 `$AOS_STACK/idle_gate.json` | cpp/aos-idle/README.md |

### 1.5 sandbox／權限／配額／uid

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| 份額 `limits` | 每個 proc 列的 rlimit：`mem_mb cpu_s procs file_mb files`＋`user`；`limits_max` 天花板；超額／缺鍵該列 `LimitBad` 留 stopped | daemon 表、aos-agent ctl add、kernel limits_rule | proc 列的 `limits` 物件；`procs_state` 每列回報生效值、`limit_hit`、`limit_suspect` | cpp/aos-daemon/docs/09-份額.md |
| 可選 cgroup v2 | `cgroup: off／auto／on`；`mem_total_mb`→memory.max、`procs_total`→pids.max，整格清理 | 想限整樹的 daemon | daemon.json 欄位 | docs/09；cpp/aos-daemon/src/child/cgroup.cpp |
| subuid（`user:"sub:N"`） | 免 root 把 proc 換成 subuid（user namespace＋newuidmap，socketpair 握手） | daemon、aos-sandbox | `limits.user`、daemon.json `group` | docs/09；cpp/aos-daemon/src/child/subuid.cpp |
| aos-asuser | 免 root 以 subuid 跑程式，或 `--fix` 把檔救回自己名下 | aos-sandbox、人 | `aos-asuser [--group --env-all --git-safe DIR] sub:N -- PROG`；`--fix PATH` | py/aos/apps/asuser/README.md |
| aos-sandbox | 照 JSON 設定把 prog 關進沙箱：s6-setuidgid＋s6-softlimit＋bwrap；白名單路徑、`net`、`env`；設定壞了＝不套沙箱照跑 | 工具的 `_entry`（`_metainfo.json#/sandbox`）、start-api／eca 教學、guard | `aos-sandbox [--dry-run] CONFIG prog …`；鍵 `user base commands ro rw net env mem_mb…` | py/aos/apps/sandbox/README.md |
| kernel 權限件 | 准不准開 proc、同時幾個、上限夾、`users`→`sub:N`；「規矩不是牆，牆是換 Linux 帳號」 | 框架站 | `kernel.json`：`allowed max_running count_daemon queue` | templates/kernels/README.md；py/tools/aos/kernel/limits_rule.py |
| mini-sandbox kernel 層 | CPU／記憶體／行程上限、檔案遮蔽、網路白名單、uid 1、llm 預算 | proto9/mini-sandbox | `kernels/aos/` 下 base、base-low／high、llm、mask、net、uid 的 JSON | kernels/README.md |

### 1.6 llm kernel

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| llm kernel（kernel_llm） | 收問腦請求信，排隊、格數、能力包、額度、帳本，請 daemon 掛 endpoint 函數 proc 跑，寄回信 | agent-fsm、agent-python、judge-llm | `$AOS_LLM_KERNEL/requests/` 信箱；`kernel.json` | py/tools/aos/kernel_llm/README.md；docs/01-用法.md |
| 請求信 body | `{"endpoint"?: 代號, "request": {messages, tools…}, "priority"?, "reasoning_effort"?}`；回信 `{"message":…}` 或 `{"error":{code,msg}}` | agent | aos-post 信 | cpp/aos-llm/docs/01-用法等.md |
| aos-llm | `send／recv／ask／regret／ls`：寄信、收回信、同步問、撤回、列能力包 | agent、人 | `aos-llm send --reply-to BOX < body.json`；`recv` 沒到退 10 | cpp/aos-llm/README.md |
| 能力包 endpoints | 代號→設定：`url model exec fixed slots budget speed cost context api session_key reasoning_efforts` | llm-kernel 範本 | `kernel.json#/endpoints` | templates/kernels/docs/01-llm-kernel.md |
| endpoint 函數 | `llm_http`（OpenAI 相容）、`llm_fake`（劇本腦）、`llm_forward`（轉給下層 kernel）；金鑰由小 proc 讀環境 | kernel_llm | stdin／stdout 契約 | py/tools/base/llm_http、llm_fake；py/tools/aos/llm_forward |
| 額度與帳 | `budget`（總額、每包、每寄件人、窗）、`used.json`、`ledger.jsonl`、`slots.json`、`queue.json`（aging） | kernel_llm | stack 內檔案 | py/tools/aos/kernel_llm/docs/02；budget.py、ledger.py |
| llm-team | 能力包指下一層 stack＋代號，經 llm_forward 轉交（kernel 可巢狀） | 多層 kernel | `kernel.json` | templates/kernels/llm-team/ |

### 1.7 lock、post、directive、json

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| aos-lock | mkdir 掛 `.lock/`＋`holder.json` 名牌；flock 判持有者死活；租約按時鐘格算；收屍 | aos-json 並發寫、aos-post 有序投遞、sweeper | `aos-lock acquire／release／show [--wait-ms --lease-cycles --note] 目標`；退 10＝拿不到 | cpp/aos-lock/README.md |
| aos-post | 信箱：`send／take／take-all／see／done／regret／init`；有序（12 位序號）／無序；`reply_to`、`in_reply_to` | daemon 信箱、kernel、aos-llm、clock、agent queue 等全部 IPC | `aos-post 子命令 信箱 [信名]`；信夾 `letter.json` | cpp/aos-post/README.md；docs/01-用法與元素.md |
| 信封欄位 | `sender`（stack 路徑，自報不驗）、`sent_at`、`reply_to`（存相對）、`in_reply_to`、`body` | 全部 | `letter.json` | docs/01-用法與元素.md；cpp/aos-llm docs |
| aos-directive | 解 `{"$ref":"檔#/指標"}`、`{"$env":"名","$path","$prefix"}`，也讀 `.md` | 所有 aos 讀的 JSON | `aos-directive`（stdin 一份 JSON，不對外提供）；庫 `aos::resolve` | cpp/aos-directive/README.md |
| aos-json | `檔#/指標` 讀寫 JSON：`get／set／append／del／ls／where`、`--resolve`、`--follow` | json 工具族 | `aos-json get --resolve f#/p` | cpp/aos-json/README.md |
| aos-util | 共用庫：錯誤型別、三扇門、`parse_cli`、原子寫入、行程身分、時間與訊號 | 全家 | 錯誤行 `程式: error: Code reason`；碼 0／10／1 | cpp/aos-util/README.md；docs/03-錯誤.md |

### 1.8 sweeper／清理、gdb／除錯、hook、其他

| 名稱 | 做什麼 | 誰在用 | 對外介面 | 出處 |
|---|---|---|---|---|
| aos-sweeper | 一輪：stderr ≥1MiB gzip 封存再截 0、刪過期封存（預設 7 天）、收「表外確定是這台生的」子 loop、清 `.lock.releasing.*` 殘骸 | 每台 daemon 表上的 `_sweeper` 列（每 600000 ms）、`aos-daemon-ctl sweep` | `aos-sweeper [--daemon --report --retention-days --min-bytes --stop-grace-s --dry-run]`；`<stack>/stderr_archives/<UTC>.txt.gz` | py/aos/apps/sweeper/README.md；py/aos/sweep*.py |
| aos-daemon-ctl prune／leftovers | prune 預覽或下表久沒動的 stopped／sleeping 列；leftovers 列表外留下的 stack（只列不刪） | 人 | 子命令 `--older-than 7d --apply` | py/docs/05-commands/04 |
| aos-gdb | Python REPL 接上一隻 agent：`a.bp` 斷點（觸發器／觀察者）、`a.look` 讀 stack 檔、resume／step／pause | 人（開發 agent）；屬 agent 側 | `aos-gdb [NAME]`；`gdb/log.jsonl`、`trigger.json` | py/aos/apps/gdb/README.md；py/aos/gdb/ |
| aos-hook | `aos-hook fire`：照名字起掛在事件上的 handler，回各自退出碼與 stdout，攔不攔由發事件者決定 | loop.json 的 `on_start`／`on_stop`（agent-fsm、eca） | `aos-hook fire [-q --stop-on-nonzero --def DIR --list] 事件`；事件 JSON 走 stdin | py/aos/apps/hook/README.md；hook_run.py、hook_lists.py、hook_point.py（agent 側為主，此處只標出） |
| loop 的四個 hook 點 | `after_start`、`after_stop`、`before_run`、`after_run`；`AOS_LOOP_CODE／SIGNAL／CAUSE` | agent 範本 | `loop_hooks.json`（只當參考） | py/aos/apps/hook/loop_hooks.json；cpp/aos-loop/docs/01 |
| promote／rollback 換版 | 確認定義沒被用，換上候選版並保留前版 | 人（工具） | stdin JSON `{defs,target,from}` | py/aos/swap.py；py/tools/aos/promote／rollback |
| observed 帳 | 記公開 stack 觀察與量到的下游呼叫（`observed.jsonl`） | agent 工具；偏 agent 側 | stack 內檔 | py/aos/observed.py、observed_children.py |
| 持久檔清單 | 70 列：哪些檔持久、哪些暫時、誰寫誰讀；轉正式版後要加 `format` 標記 | 升級腳本（未做） | 表 | docs/NORMS/附錄4-持久檔.json／.md |

## 2. 這塊對外暴露的介面面（對 proto9 的重點）

1. **窗三件（loop 與 daemon 共用）**。`ctl.json`（誰都能寫）：`{cmd: pause／resume／stop, max, interval_ms, seq}`；手寫每次要換 `seq`。`state.json`（只有程式寫）：`phase max interval_ms paused code pid started_at_ticks boot_id updated_at`，daemon 多 `body_code`、`poke`。`state_flux.json`：`responded_at ctl_seq ctl_warning`，daemon 再加 `procs_ctl_seq／warning`、`mailbox_warning`、`adopt_warning`。身分判斷看 pid＋`started_at_ticks`＋`boot_id`。出處：cpp/aos-loop/docs/02-窗.md；cpp/aos-daemon/docs/04。
2. **名單窗**。`procs_ctl.json`：`procs`（整份）或 `procs_added／removed／stopped／started／slept／woken`＋`seq`。`procs_state.json`：頂層 `procs_loop procs_exec procs_stderr procs_requests daemon procs pid started_at_ticks boot_id updated_at`；每列 `pid started_at_ticks phase(running／stuck／stopping／stopped／sleeping) code signal stack ws exec limits reason auto_restart…`；路徑存相對 daemon stack。出處：cpp/aos-daemon/docs/04。
3. **procs_requests 信箱**。body 只認 `procs_added…woken`、`ping:true`、`procs_state_path:true`；有 `reply_to` 的回 `{"applied":true}` 或 `{"applied":false,"error":{"code":"BodyBad","msg"}}`；paused／stopping 那圈不認領＝不回，寄信者逾時就當失敗。出處：cpp/aos-daemon/docs/05-信箱.md。
4. **aos-post 信箱佈局與信封**。`tmp/ new/ cur/ [archive/]`；信夾 `<名>/letter.json`；認領是 rename；處理順序＝有序信（12 位序號）在前、無序信照名字；`sender.flock` 讓 kernel 認寄信者還在。出處：cpp/aos-post/docs/01；cpp/aos-llm/docs/01。
5. **aos-exec 入口規則與環境變數**。`AOS_ENTRY`（預設 `_entry`）、`AOS_WS`、`AOS_STACK`（預設 `$WS/.stack/`，自動建）、`AOS_CF／CD／CO`；`.env` 疊加規則；hub 型變數 `AOS_DAEMON`、`AOS_KERNEL`、`AOS_LLM_KERNEL`、`AOS_CLOCK`、`AOS_CLOCK_INTERVAL`（沒設＝`XxxMissing`）。出處：cpp/aos-exec/docs/03；docs/NORMS/10-…/07-hub-型環境變數與父子交代.md。
6. **結束碼約定**。0 成功、10＝沒東西／正常停、1＝錯、143＝被逾時收掉；錯誤行 `程式: error: Code reason`、警告 `程式: warning: …`；信號 128＋N。出處：docs/NORMS/01-總則/02-N-43.md；cpp/docs/03-錯誤.md。
7. **定義資料夾佈局**。`_entry`（argv 陣列、字串、單子或 JSON 指標）、`.env`、`daemon.json`／`loop.json`／`fsm.json`／`kernel.json`、`interfaces.json`、`hookeds.json`。出處：knowledge/aos/definition.md；docs/NORMS/10。
8. **proc 小格**。`<daemon stack>/procs/<名>/`：`loop.json`、`exec.json`、`state.json`、`stderr.txt`、`stop_cause.json`、`stderr_archives/`。出處：cpp/aos-daemon/docs/02、03。
9. **時鐘檔與登記表**。`$AOS_CLOCK`＝數字檔；`<檔>_register.json` 每格 `every／after／at／cron`＋`box`＋`text`；寄出的信文字形如 `[aos] clock: cycle N. TEXT`。出處：py/docs/05-commands/02；knowledge/aos/clock.md。
10. **kernel 請求站介面**。收件 `$STACK/requests/`；`kernel.json`；hook 事件欄位、判決（`pass／refuse／hold／next`）與退 10 攔；`decisions/<信名>.json`、`forwarded.json`、`hold.json`、`queue.json`。出處：py/tools/aos/kernel/README.md。
11. **llm kernel 介面**。請求信 body、回信、能力包表、`aos-llm ls` 輸出、`budget`／`used.json` 欄位、`priority`（level＋deadline）。出處：py/tools/aos/kernel_llm/docs/01、02。
12. **沙箱設定 JSON 兩套**。aos-sandbox 的鍵（`user base commands ro rw net env mem_mb cpu_s procs file_mb files`）與 `kernels/aos/*.json`（`description／program／config`、`_chain.json` 的 `chain／merge／use／replace／without`）。出處：py/aos/apps/sandbox/README.md；kernels/README.md。
13. **daemon 的 log 與 `.bad-<UTC毫秒>` 留證慣例**。壞狀態檔改名保留而非刪除。出處：cpp/aos-daemon/docs/03、04。
14. **Python 呼叫面**。`aos.daemon_ctl.ask／ping`（`timeout_s` 或 `timeout_cycles`）、`aos.hook_run.fire`、`aos.py.daemon_ctl.attach(D)`、`aos.py.kernel.defs`。出處：py/aos/daemon_ctl/；py/aos/hook_run.py。

## 3. 看起來沒在用、或是歷史包袱

| 項目 | 理由與證據 |
|---|---|
| `proto8/archive/`（langs、tree-swap、aos-home） | archive/README.md 寫明 11-17 封存、「不測、不保證跑得動」。注意 `py/aos/swap.py` 仍被 promote／rollback 用，沒封存。 |
| `cpp/aos-daemon/archive/PLAN-2026-10-19.md` | archive/README.md：已實作完、由 README 取代；其內文路徑仍寫舊的 `proto8/impls/aos-daemon`。 |
| daemon 舊 key／舊名 | `clock` key、`loops`、`execs`、`loops_ctl`、`loops_state`、`loops_added…`、ctl.json 裡的名單 key 全部「當沒看到」（C-48）。出處：cpp/aos-daemon/README.md、docs/02（時鐘段）。 |
| `aos-idle` 沒接到出貨範本 | 範本 `templates/agents/*/loop.json` 搜 `gate` 沒有；`templates` 與 `py/aos` 只有 `stack.gitignore`、`hook_clock.py` 提到 aos-idle。程式與測試完整（cpp/aos-idle/）。是尚未接線，還是接在別處，沒查到。 |
| `kernels/aos/*.json` 與 proto8 程式無關 | kernels/README.md 開頭「用它的程式：proto9/mini-sandbox」；proto8 的 daemon、py 沒讀它。放在 proto8 下是搬家前的位置。 |
| aos-sandbox 的 s6＋sudo 身分層 | 需要 root 的 `root/setup.sh` 建 `aos-run` 帳號；後來 daemon `limits` 加了 `sub:N` 免 root 路線（kernel-limits-plan 11-13），mini-sandbox 又另起一套。三套並存，是否收斂，文件沒明說。 |
| `aos-daemon-ctl prune` | 與後來的 `leftovers`、`sweep` 功能部分重疊，prune 說明為「原樣保留」。出處：py/docs/05-commands/03。 |
| `thinking`、`knowledge-zh-md` 等夾 | 屬使用者／知識庫塊，不在本蒐集範圍，沒查。 |

## 4. 不確定、沒查清楚

- 原始碼只讀了標頭註解與 code-map，沒逐檔讀 C++ 內文；行號沒附，出處用檔案＋文件小節。
- aos-idle 真正有沒有被某個啟用中的 loop.json 掛上（例如使用者家機的專案），沒查到；只確認出貨範本沒掛。
- `proto8/knowledge/aos/kernel.md` 是給 agent 讀的英文說明；概念文件 CONCEPTS／NORMS／CONVENTION 只抽讀了 kernel（C-47）、hub 變數（N-63）、持久檔附錄，沒逐條讀 N-xx。
- cgroup 路線需要 `systemd-run --user --scope -p Delegate=yes` 才可用（docs/09），在 WSL 上實際可用度沒驗。
- `aos-gdb`、`aos-hook`、observed 主要屬 agent 側，這裡只標出，沒細查它們與 daemon 的耦合（gdb 觀察者是掛在 daemon 表上的 proc，名字 `gdbw_` 開頭）。
- `aos-mailbox`、`aos-comm`、`aos-mcp*`、`aos-tools` 等 bin 不在本範圍，沒碰。
- 沒跑任何指令驗證文件所述行為；以上都是文件與註解的陳述，不是實測。
