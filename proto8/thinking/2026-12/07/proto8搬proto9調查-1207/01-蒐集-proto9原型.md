# 01 蒐集：proto9 的原型與程式（12-07）

## 結論
- 照 12-07 新規範（呼叫格式 v0.0.8＋kernel／proc／agent／tooldef）做出來的只有一個：`proto9/experiments/agent-1207/`，Python 標準庫、自成一套；run.sh 521 項、real.sh 17 項（真模型）全過。
- 它做了：呼叫格式（含 `.sock`、`.in/.out`）、kernel、proc 狀態、agent 全部子指令（v0.1.0～0.1.7）、tooldef、hook、goal、真 llm 轉接。**沒做 eca agent 規範**（要 tmux 與真的 CLI）。
- `proto9/py/` 是 12-05～06 照舊介面（`.aos`、`NAME.json`、argv 傳參數）寫的實作，12-07 只小改（入口 `.exec`、答案走 stdout）；README 自己寫「算退場中」，新做法在 agent-1207。
- proto9 沒有 sandbox／pack／channels／sky／fuse 的 12-07 版；這些只有 11 月底的舊實驗（跟 aos-daemon 綁，不是新規範）。clock／計時器：沒查到有 proto9 版。
- agent-1207 README 列 74 個洞；多數已解，開著的大洞：56（只往下、物件要在每個前綴擺東西）、59（走 `.sock` 的工具／hook／llm 表達不了失敗）、61（notify 一列被慢 hook 拖住）、63（goal，已被第 82 段改選蓋過，README 沒更新）。

## 2. agent-1207 實作清單
路徑根：`/home/guanyu/repo/aos/proto9/experiments/agent-1207/`（下稱 E/）。規範主檔：`proto9/user-advice/20261207-aos呼叫格式.md`（下稱 SPEC）。行數取自 wc。

| 根基／子指令／檔 | 做到什麼程度 | 對應規範 | 測試涵蓋 | 出處 |
|---|---|---|---|---|
| `aoslib.py`（607 行）呼叫格式 | 自己執行／`.sock`／`.in/.out`（兩個 FIFO 才算）／叫不動的普通檔印出；只往下找；`.aosm` 的 `lookup: deep`；argparse 會丟例外；JSON Schema 小子集；讀 tooldef | 呼叫格式 v0.0.8 第 1～7 條；第 57、58、69 段 | run.sh 第 1 節（1.3b、1.4）、4.3 | E/README.md 第 20～30 行、55～86 行 |
| `aoscall`（32 行） | 殼用的呼叫：`aoscall ROOT argv…`；自己執行回對方返回碼，走 `.sock` 有回覆就 0；自己的 127／126／2 | 呼叫格式第 5～6 條、第 56 段乙 | run.sh 全篇 | E/README.md 夾裡有什麼 |
| `kernel`（200 行）`exec` | 直接執行 target、不帶 argv、env `AOS_PROC_SELF`、先建空 BODY `K/bodies/<id>`、cwd 在 BODY；id＝檔名；一秒內回 id（最多等 0.8 秒等 sock）；只收絕對路徑、含 `://` 不收 | kernel v0.1.0；AI 定第四輪 | 2.1、2.5 | E/kernel；README 自己定的 |
| `kernel` `kill`／`add`／`rm [--kill]`／`ls`／`procs` | kill 殺自己起的；add 進來的靠 `ctl stop`（無 PID）；rm 只拿掉 `procs/<id>` 連結；ls 一行一個 id；`K/kernel/procs/<id>` 連到本體；自己的 log 在 `K/log`；SIGTERM 收掉自己起的 | kernel v0.1.0～0.1.2 | 2.x（2.6 測 rm 後本體還在） | E/kernel 第 2 行說明；README 洞 9～11 |
| kernel 多開的 sock | `K/.sock`、`K/kernel/.sock`、`K/kernel/{exec,kill,add,rm,ls}.sock`，六種寫法結果相同 | 呼叫格式第 4 條（只往下） | 2.x | README 洞 56 |
| `agent.py`（1168 行）`say／ask／listen／chat` | 收下＝過了 before_received；插話共用回答；`--queue`；`ask -t`、`-k`；ask 不乾等（llm 失敗／被擋馬上 `error: llm failed|blocked`）；chat＝say＋listen | agent 本體 v0.1.0、v0.1.3（第 128～129 行） | 5、8、8a、10.3、real.sh 4b | E/README.md 第 5～17 行 |
| `agent` `status`／`state`／`ctl pause|resume|cancel` | status 第一行 idle/busy/paused/stopping；`ctl pause` 等真的停住才回；cancel 丟掉這一輪（含 idle 時停著的那幾句）；proc 的 `X ctl stop`、`X/state` 分開 | agent v0.1.1；第 59 段乙 | 3.1、3.2、6.1、8.11 | README 第 55～86 行；洞 13、14、66、74 |
| `agent` `history`／`system`／`summarize` | history ls/append/set/rm；工具呼叫預設濃縮一行；system 可讀可設 | agent v0.1.2 | 有（節號沒逐一核對） | agent.py 約 828、945 行 |
| `agent` `llm`／`tools`／`hook` | `llm set <路徑> 參數…`；`tools add [--name --desc(-)]`；`hook <事件> add [-b -t]`；before_ 只准內建三個；notify 排成一列、逾時預設 60 | agent v0.1.3～0.1.6 | 8、9、10、11 | README 洞 21、22、27、39、40 |
| `agent` `emit` | 發自訂事件，原樣給 hook；env `AOS_HOOK_EVENT` | agent v0.1.6 | 11.x | README 洞 25、37、38 |
| `agent` `goal`（set/remind/done/clear） | done 事件掛 notify hook `goal remind --tools K`；K>0 歸 0 不催；`goal_done` 工具 | agent v0.1.7（第 52 段甲） | 12.x | README 洞 28～31、41、42、45、63；**第 82 段已改選乙（用過工具也照催、`-m M` 總上限），README 沒反映，程式未查** |
| `agent-src`（75 行）原始碼夾 `.exec` | 不帶 argv、有 `AOS_PROC_SELF` 起成一隻；沒有就一次性 `agent ask`（沒有 status、警告丟掉、llm 失敗馬上 error）；唯讀 `agent llm|system|tools|hook` | agent 原始碼 v0.1.0～0.1.3 | 4.x、8.3 | README 洞 51、53、70 |
| 範例原始碼夾 `defs/alice/` | `.exec`、`agent/llm`、`agent/system.md`、`agent/tools/{echo,add}`、`agent/hooks/before_tool/blockable/deny-danger` | 原始碼 v0.1.3 | 4.x | `E/defs/alice` |
| tooldef（`tools/add`、`tools/sleep` 夾＋`tooldef.json`；`echo`、`fail`、`notool` 檔） | 夾讀 `tooldef.json`；檔叫 `X tooldef`；參數走 stdin；env `AOS_AGENT_SELF` | tooldef v0.1.0；agent v0.1.4 | 9.x | README 洞 23、24、43 |
| `llm/litellm`（129 行） | 最小格式 ⇄ OpenAI chat completions，打本機 LiteLLM；只准 gpt／chatgpt；不讀金鑰 | agent v0.1.3 最小格式（由 llm 自己轉） | 8b（假 OpenAI 伺服器）、real.sh | README 洞 55 |
| `fake-llm`（57 行） | 假模型：`use NAME {json}`、`slow`、`llmfail`、`badjson`、`show …` | 測試用 | run.sh 用 | E/fake-llm |
| `builtin/goal_done`、`goal_remind` | goal 的工具與 done hook 小殼 | agent v0.1.7 | 12.x | E/builtin |
| `run.sh`（956 行）、`real.sh`（91 行） | run.sh 521 PASS／0 FAIL（約 134 秒、假模型）；real.sh 17 PASS（chatgpt-gpt-6-sol、13 秒，含 4b 打不到 proxy 的情形） | — | — | `E/out.txt`、`E/real-out.txt` 末行 |

**沒做**：eca agent 規範（open／close／watch／peek）（E/README.md 第 15 行）；kernel／`.aosm` 的 `meta`（SPEC 說「留著、現在不需要」，沒查到實作）；`.aosm` 除 `lookup` 與 `description` 外的用法（沒查到）。

## 3. agent-1207 README「照規範寫時碰到的洞」（共 74 條）
出處：`E/README.md` 第 86～163 行。狀態以 README 自己的標記為準（劃掉＋「已解」＝已補）。

已補（README 標已解／已消失）：1 往上找邊界（第 57 段）；2 普通檔印出（第 58 段）；4 stderr 混進答案（第 51 段）；5 `-` 開頭的話（`--`）；6 相對路徑（第 50 段只收絕對）；7 exec 怎麼變 proc（第 46 段）；9 rm 毀本體；13 ctl 位置（第 59 段乙）；14 pause 等停住；15 cancel 的 history；16 llm 失敗那句（第 49 段甲）；21（局部，相對路徑從 `S/agent/`）；22 tools 撞名；23 工具不知誰叫它（`AOS_AGENT_SELF`）；25 事件 id；26 before_received 與 say；27 notify 逾時；28 goal 計數；32 ask -t × before_received；33（局部，`error: withdrawn`）；37 emit 分不出事件（`AOS_HOOK_EVENT`）；39 `-b` 掛自訂；40（局部，`--desc -`）；42 goal 兩 hook 競賽；44 env 繼承；45 remind 給人叫；47 AOS_PROC_SELF 誰建；48 什麼叫 unix 路徑；50（局部，idle cancel 丟停著的）；51 一次性 ask；52 ask 乾等（第 64～66 段）；53 一次性沒 status；54 行程 log；55 最小格式轉各家；29 變成 63。

未補／開著（README 自己的說法）：
- 3 空白：自己執行傳得過去、走 `.sock` 會被拆（呼叫格式第 7 條規範就說傳不了）。
- 8 一秒內回 id 不等於已能叫（只等 0.8 秒）。
- 10 add 進來的 proc 沒 PID，只能請它 `ctl stop`，不理就砍不掉。
- 11 proc 自己結束後是否還算「底下的」（原型：拿掉）。
- 12 `state` 沒有「活著」那層，`kill -9` 後檔案停在最後狀態。
- 17 插話在最後一次問模型時進不了這一輪；`--queue` 那輪別人照樣插。
- 18 一則只有 role／text／id，濃縮要成功與否（原型：tool 那則多存 `name`、`ok`）。
- 19 summarize 換成什麼角色、`set` 換掉帶 calls 的 assistant、`-j` 格式。
- 20 system 的 `.json` 一串 role 是什麼意思。
- 24 每輪問模型都要重跑每支檔案工具的 `tooldef`；壞了報給誰；驗 schema 與 before_tool 誰先。
- 30、31 goal 一輪失敗算不算 done（原型：不算）；說「暫停」那句本身又是一輪。
- 34 ask 兩種逾時（退回／退不了）第一行相同。
- 35、36 一次性 ask 的 `-t`；`"agent"` 欄位（一次性寫 `null`）。
- 38 `emit goal_done` 可冒名（第 55 段選乙「這叫 feature」）。
- 41 goal 事件細節（變了才發、蓋掉不發）。
- 43 走 `.sock` 的工具拿不到 env `AOS_AGENT_SELF`（沒測）。
- 46 同一支 target 被 kernel 起／當工具／當 hook 叫，argv 都空、靠 env 分。
- 49、67 停下那句 × `-t`；ask 回 `error:` 但其實已收下，重試會重複。
- 56 「只往下」：每個前綴都要擺東西，物件負擔（kernel 多開 5 個 sock，agent 只多開一個）。
- 57 `.aosm` deep 的細節。
- 58 印內容的指令（listen、history、可讀檔）內容可能以 `error: ` 開頭被誤判（第 81 段已選「印內容的指令豁免」，原型未必跟上）。
- 59 返回碼不傳 × `.sock` 的工具／hook／llm 表達不了失敗。
- 60 `.in/.out` 的請求邊界（原型自定）。
- 61、62 notify 一列被慢 hook 拖住、hook 回頭 ask 時整列卡住。
- 63 goal「K>0 不催」之後安靜（第 82 段已改選乙）。
- 64 done `"tools"` 只數真的執行的。
- 65 pause 等多久（第 81 段已擬 `-t S`）。
- 66 proc 的 `X/state` 不反映 agent 的 paused；kernel kill 的 stderr 句。
- 68 chat 在 llm 壞時卡住（照字面，未改）。
- 69 ask「這一輪」指哪一輪。
- 70 `ask -k` × 一次性 ask。
- 71 `llm failed` 原因的多行／長度（縮成一行、300 字）。
- 72 `/data/a://b` 這類合法路徑被拒。
- 73 target 一起來就死，kernel 不收輸出，exec 錯誤說不出原因。
- 74 cancel 一次全丟、不發事件。
備註：README 也記了「自己定的」一節（第 55～85 行），如工具／llm 各 300 秒逾時（`agent.py` 的 `TOOL_TIMEOUT`、`LLM_TIMEOUT`，規範沒有）。

## 4. proto9 其他元件
### proto9/py（`/home/guanyu/repo/aos/proto9/py/`，README 同夾）
12-07 只改了入口（只認 `.exec`、不認 `.aos/.exec`）與答案走 stdout；`aos-call` 不做 `.sock`／`.in/.out`／往下找／印內容；工具參數走 argv 單一 JSON 字串、旁邊 `NAME.json`，跟 tooldef 不一致。py README 稱此路「算退場中」。

| 元件 | 一句話 | 與 12-07 規範 | 出處 |
|---|---|---|---|
| `aos-kernel`（245）＋`aos_kernel_lib.py` | 舊 kernel：`K/exec`、`K/procs/`、`K/procs_ctl`、cgroup、obey、空 `ns` | 不合：是檔案式介面（`K/exec` 檔），不是 `K kernel exec` 呼叫格式；沒有 `AOS_PROC_SELF` | py/README.md；spec/obey.md |
| `aos-kclient`（45） | `K/exec`、`K/procs_ctl` 背後的程式 | 同上 | py/README.md |
| `aos-call`（78） | 資料夾→`.exec`，不可執行退 126；只會自己執行 | 部分合（第 2 條），第 3～5 條沒搬 | py/README.md「沒做的」 |
| `agent`（202）、`agent-client`（60） | 11-06 的 `agent(llm, prompts, tools)` 迴圈；say/ask/prompts/ctl（只認 stop） | 不合：沒有 `X agent …` 子指令、無 history／hook／goal | py/README.md |
| `fake-llm`（40） | 假模型 | 格式是舊的 | py/README.md |
| `schema-check`（274） | 介面檔（`#!` 指向它＋純 JSON schema）背後的檢查程式；合不印，判不了 `error: schema-check:` 在 stdout | 合 iface.md §11 第 3 條 | py/README.md；tests/schema-check.out.txt 33 項 |
| `iface-check`（269） | 通用介面檢查規則 1～5；答案走 stdout（`ok`／`error:`）；規則 5 檢查器例外 | 合 iface.md §3、§4.5（12-07 改過） | tests/iface-check.out.txt 228 項 |
| `iface-ls`（156） | 列出介面樹怎麼被讀，不執行任何東西 | 合 | tests/iface-ls.out.txt 31 項 |
| `iface-test`（190） | 夾具執行器（ok／bad／why） | 合（只認 exit 0、1 以外算沒回答） | tests/iface-test.out.txt 40 項 |
| `iface_lib.py`（161） | iface-check／ls 共用；入口順序 `.iface`、`.exec` | 合 | py/README.md |
| `tool-ls`（73）、`tool-call`（61）、`tool_lib.py`（257） | 工具清單與叫工具（`NAME.json`、argv 傳 JSON）；tool 介面 | 與 tooldef v0.1.0 不一致（README 自承） | tests/tool.out.txt 88 項 |
| `alice/` | 原始碼夾範例（`.exec`、llm、prompts、tools、`.aos/decl`） | 舊格式 | py/README.md |
| tests | run.sh 107 項、iface-check 228、iface-ls 31、iface-test 40、schema-check 33、tool 88，各檔末行皆 0 not | — | `py/tests/*.out.txt` 末行 |

### proto9/iface、home
| 元件 | 一句話 | 與規範 | 出處 |
|---|---|---|---|
| `iface/`（tool、tools、tools-cases） | `$AOS_HOME/iface/` 標準位置：tool 介面（叫得動＋旁邊 `NAME.json`）、tools、夾具 | 舊 tool 路，12-07 只改入口與 `error:`；與 tooldef 不一致 | `proto9/iface/README.md`；py/README.md |
| `home/` | 固定 `AOS_HOME`：`tool -> ../py`、`iface -> ../iface` | 跟規範沒衝突；`$AOS_HOME` 是使用者 12-06 說的 | `proto9/home/README.md`；`ls -la` 見符號連結 |

### proto9/cpp（C++20，11 月底，早於 12-07）
| 元件 | 一句話 | 與 12-07 規範 | 出處 |
|---|---|---|---|
| `aos-daemon` | 不用 root 開 user／PID／mount ns 當 1 號、Landlock、各自 net／IPC ns、seccomp；init 判斷、`ctl` 檔工具（start、kill、forget、mount、umount）；有 `vs-codex-srt.md` 對照 | 沒對過：是檔案式 `ctl`，不是呼叫格式；README 內仍用 `.aos/decl` 舊說法 | `cpp/aos-daemon/README.md` |
| `aos-exec` | 從 proto8 抄來瘦身的「執行一個資料夾程式」，用 `AOS_ENTRY`（預設 `_entry`）；75 條測試；README 有「還能砍的」表 | 不合：入口規則是 proto8 的，不是 `.exec` | `cpp/aos-exec/README.md` |
| `aos-procfs` | 不靠 libfuse 自己講 FUSE 協議，讓 proc 把目錄掛出來；含 Maildir 信箱、`events`；154 條測試 | 不合：12-07 規範沒有 FUSE；proto9 README 用「走 `/proc/<PID>/cwd`」的老想法 | `cpp/aos-procfs/README.md` |

### 沙箱類
| 元件 | 一句話 | 與規範 | 出處 |
|---|---|---|---|
| `mini-sandbox/` | `systemd-run --user --scope`＋`unshare` 一行式沙箱，`mini.py` 讀 json；可疊網路 kernel（pasta、nft、tc）、嵌套 kernel（cgroup、檔案遮蔽、uid）；11-27 | 規範沒提；只在舊 `.aos/decl` 時代 | `mini-sandbox/README.md`、`PERF.md` |
| `pi-sandbox/` | 把 pi coding agent 關進 aos-daemon 一隻 proc，腦只經 `/llm`（llm kernel 可疊）；`aos_pi.py`、`accept.py --fake` | 規範沒提 | `pi-sandbox/README.md` |

## 5. 其他 experiments（`/home/guanyu/repo/aos/proto9/experiments/<名>/README.md`）
| 名 | 一句話 | 對應 proto8 功能 | 參考價值 |
|---|---|---|---|
| agent-first-1204 | 12-04 agent 介面第一版：`say`、`ask`、`state`、三題開關 | proto8 agent（aos-agent） | 低，已被 py／agent-1207 取代 |
| agent-sock-1202 | 12-02 常駐 agent（腦是 OpenAI 形狀 HTTP），九輪、`core/`＋`parts/` | proto8 aos-agent 常駐版 | 中：有 `TESTS-MAP.md`、e2e、真模型測試 |
| aos-boot-1130 | `aos-boot root/`＝`aos-exec root/`，起根 kernel | proto8 啟動（aos-boot） | 舊（daemon／aos-exec 世界） |
| aos-run-1130 | `aos-run` 用 C、sh 重寫，~3 ms | proto8 aos-run | 舊 |
| channels-1127 | 量 daemon 底下 proc 除檔案外還有哪些路（IPC、/proc/1/net、nice） | **sandbox 封路** | 中：洞清單可當 sandbox 設計輸入 |
| fuse-proc-1125 | Python 玩具 FUSE proc／daemon | FUSE 掛 proc | 低～中（坑：殘留掛載、自讀卡死） |
| iface-dir-1206 | 資料夾寫介面 5 塊示範，77 項照預期 | 介面檢查 | 中（`py/iface-check` 的示範） |
| iface-modules-1205 | kernel／proc／agent 介面按 demo→測試→正式→DLC 切 12 塊 | proto8 介面規範 | 舊（`.aos/decl` 時代） |
| iface-spec-1205 | 介面表示規範的 `check.py`／`fits.py` 與例子 | — | 舊，已併入 schema-check |
| iface-tree-1204 | 介面是有名字的樹，第四版 | — | 舊 |
| kernel-exec-1129 | `aos-run xxx --kernel K` 六種 K 實跑 | kernel exec | 舊 |
| kernel-first-1204 | 第一版 kernel／proc（aos-call、aos-kernel、aos-kclient） | kernel | 已搬進 `py/` |
| kernel-kill-1204 | kill 一個 kernel 時底下怎麼辦：7 條路實測，只有 PID ns 與 cgroup 能不靠配合收乾淨 | kernel kill | 中（agent-1207 的 kill 沒用 cgroup，沒查到） |
| pack-1129 | 資料夾＋資源限制合成一包 kernel pack（`pack check/build/show/run`，28 項） | **proto8 的 pack／打包** | 舊，綁 aos-daemon |
| pi-pack-1130 | pi 住進 pack，bash 工具經 `/.aos/kernel/exec` 起同級 proc；50 項 | sandbox＋agent 叫工具 | 舊 |
| pi-sandbox-1127 | pi 整隻放進 daemon proc，腦經 `/llm` | **sandbox** | 已搬正成 `pi-sandbox/` |
| quad-1206 | 四合一 agent（agent＋proc＋kernel＋tool）：agent 當 kernel、定義當 tool 等 5 刀 | agent 當 kernel 管別人 | 中：agent-1207 沒做這條（沒查到） |
| schema-1203 | `aos-check` 用 JSON Schema 驗資料夾，14 項 | schema 檢查 | 舊，已被 iface-check 取代 |
| sky-1125 | 玩具 daemon 當 PID ns 的 1 號，十項全過（同 uid 可走 `/proc/<PID>/root` 看進別人） | **sandbox（容器）** | 舊，但發現仍有意義 |
| try-1205 | 給人玩：root kernel → llm kernel＋普通 kernel → fsm agent bob | llm kernel、fsm agent | 低（舊介面） |
- proto8 功能對應：sandbox＝channels／pi-sandbox／mini-sandbox／sky／pi-sandbox-1127；pack＝pack-1129／pi-pack-1130；channels＝channels-1127；fuse proc＝fuse-proc-1125＋`cpp/aos-procfs`；clock：沒查到。以上沒有一個是照 12-07 呼叫格式做的。

## 6. 有實作沒規範／有規範沒實作
有實作、規範沒寫（agent-1207 自己定的，見 E/README.md 第 55～85 行）：
- 工具、llm 各 300 秒逾時；`.in` 5 秒沒人讀算連不上；`aoscall` 的 126／127 碼與 `error:` 前綴。
- 自己執行時返回碼：0／1／2／124；`ask` 逾時的第三種英文說明；status 的 `waiting:`／`warning:` 行。
- `kernel exec` 最多等 0.8 秒等 `.sock`；id 撞名加 `-2`；`kernel procs <id> …` 轉送。
- `X/agent/status`、`X/agent/state` 可讀檔；`BODY/log`、`K/log` 行程自己的 log；`ask` 逾時的 hook 判斷。
- 伺服器端 `BUG` 行（失敗沒以 `error: ` 開頭就記）。

規範寫了、沒實作或沒跟上：
- eca agent 規範（SPEC 第 179 行起）：沒做。
- kernel／`.aosm` 的 `meta`：沒查到實作。
- 第 82 段 goal 改選乙（用過工具也照催、`goal set -m M`）：agent-1207 README 仍寫舊行為（洞 29、63）；程式沒查。
- 第 81 段「印內容的指令豁免 `error:`」、第 4 條改「可以、不保證」、走 `.sock` 的工具／hook／llm 看第一行：README 洞 58、59、56 仍標開著；是否已改程式沒查到。
- `ask` 的 `--keep-waiting`、pause `-t S`（題目頁擬 8 條）：`-k` 有；`pause -t` 沒查到。
- py 的 `aos-call` 沒做 `.sock`／`.in/.out`／往下找（README 自述）。

## 7. 不確定的地方
- 12-07 晚上最後兩個 commit（81、82 段）是否已進 agent-1207 程式：README 與 out.txt 是 134822 跑的，commit 16831b570 在 82 段之後但 README 沒提；沒逐行核。
- `docs/pages/holes-1207/holes.html` 只看了標題（「原型第五、六輪撞出的洞：7 題＋12 條 AI 先擬」），沒逐題讀；與 README 洞 67～71 的對應未核。
- `proto9/docs/02-可以抄的現成做法.md` 只看標題（Plan 9、Maildir、cgroup、varlink、s6、systemd、FUSE）；是 11-25 文件，沒跟 12-07 對。
- agent-1207 history／summarize 等子指令對應的 run.sh 節號沒逐一核對。
- py／cpp 各項測試只讀 `*.out.txt` 末行，沒重跑。
- `proto9/spec/` 內 5 份（README、concept、iface、obey、tool）是別人負責，本檔未讀其內容。
