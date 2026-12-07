照 12-07 的規範（呼叫格式 v0.0.8、kernel v0.1.0～0.1.2、proc v0.1.0、agent 原始碼 v0.1.0～0.1.3、agent 執行中的本體 v0.1.0～0.1.7、tooldef v0.1.0）做的一個能跑的原型，Python 標準庫、自成一套（不靠 proto8／proto9 的 py）；`run.sh` 474 項全過（假模型、不連網），`real.sh` 接本機 LiteLLM proxy 的真模型跑一題；目的是用實作把規範的洞逼出來，洞列在最後一節。

# agent-1207：照 12-07 規範的 agent 原型

← [proto9](../../README.md)｜規範：[20261207-aos呼叫格式](../../user-advice/20261207-aos呼叫格式.md)（分隔線之前與檔尾「AI 自己加的或改的」）｜過程：[agent介面-1207](../../../proto8/thinking/2026-12/07/agent介面-1207.md)

**結論：規範裡能測的條目都做出來、都測過，`run.sh` 474 項 PASS、0 FAIL（約 100 秒，連跑兩次都一樣）；真模型那支 `real.sh` 也過（12-07 用 `chatgpt-gpt-6-sol` 12 項 PASS、0 FAIL，問一題約 5 秒、整支 7 秒，模型叫了 add、答 `1111111111111111110`，done 事件帶 `"tools": 1`、hook 拿到 `AOS_HOOK_EVENT=done`）。** 12-07 晚照使用者第 52～59 段與檔尾「原型撞到的小洞，AI 直接定」改的都做了、都有測：

- **成敗不靠返回碼**（第 56 段乙）：走 `.sock` 不傳返回碼，原型自訂的 `\0exit N\n` 結尾拿掉，`aoscall` 走 `.sock`／`.in/.out` 時有回覆就 0；agent、kernel 的指令失敗時 stdout 第一行一律 `error: <英文>`（自己執行時返回碼也非 0），成功時不以它開頭；stderr 一律不印。run.sh 走 `.sock` 的失敗一律看第一行（第 1.6、13.3 節）。
- **找法只往下**（第 57 段）：N 叫得動（可執行檔、`.exec`、`.sock`、`.in/.out`）就整串交給 N，叫不動才看 N/a，一律不往上；`.aosm` 的 `"lookup": "deep"` 改成從最深的試、叫不動退一層；找到底是叫不動的普通檔就印出它、其餘 argv 與 stdin 不理（第 58 段；1.4 節）。`.in/.out`（兩個 FIFO）也做了（1.3b）。
- **ctl／status 各管各的**（第 59 段乙）：`X agent ctl pause|resume|cancel`、`X agent status`（＝`X agent state`，也是可讀檔 `X/agent/status`）；proc 的 `X ctl stop`、`X/state`（`running`／`stopping`）照舊，兩邊不再互收（3.1、3.2）。
- **hook**（第 52～54 段）：同一隻的 notify hook 排成一列、照事件順序一個跑完才下一個（同事件照 ls 順序），agent 不等，逾時（預設 60、`-t`）就殺掉換下一個（10.9）；叫 hook 時 env 多 `AOS_HOOK_EVENT`（內建與 emit 都帶）；`before_` 開頭保留給內建，掛在不存在的 before_ 事件上（有沒有 `-b` 都一樣）回 error 並列出現有的三個（11.5）；done 事件多 `"tools"`。
- **goal**（第 52 段甲）：只掛一個 done 的 notify hook → `X agent goal remind --tools K`，K>0 歸 0 不催；tool 上的 hook 與 `goal progress` 拿掉（12.x）。
- **檔尾那串小洞**逐條確認：say 等能擋的 hook 才回（10.3）、`agent ctl pause` 真的停住才回（6.1）、`--` 隔開（5.1、8.1）、`--desc -`（9.5）、`tools/` 撞名取排序第一個＋警告（4.3）、`S/agent/llm` 相對路徑從 `S/agent/`（4.3）、agent 與 kernel 起來時清掉繼承的 `AOS_AGENT_SELF`／`AOS_PROC_SELF`／`AOS_HOOK_EVENT`（2.1、9.6）、ask 逾時碰到 hook 中算沒收進去（10.8）、listen 退回的 id 回 `error: withdrawn …`（5.6）、人在一輪中叫 `goal remind` 不催、不算失敗（12.10）。原本沒做而這輪補上的：pause 等停住、撞名的警告寫明取了哪一個、清掉 `AOS_HOOK_EVENT` 與 kernel 也清。

`kernel exec $(realpath defs/alice)` 一秒內回 id（實測約 0.3 秒，含 `aoscall` 啟動）；`X kernel ls`、`X/kernel ls`、`X/kernel/ls`、往 `X/.sock` 寫 `kernel ls`、往 `X/kernel/.sock` 寫 `ls`、`X.sock` 六種寫法結果相同（`X/kernel/ls` 是 kernel 多開的 `K/kernel/ls.sock`，因為不往上找了）。其餘（說話、插話共用回答、`--queue`、ask `-t`、history、system、llm、tools、emit、goal）照舊跑得出來。run.sh 的模型是假的（`fake-llm`），不連網。**照字面做卡住或要自己定的地方有 60 多處**，這輪由條文解了的標「已解」（1、2、5、13、14、22、26、27、32、33、37、39、40、42、44、45 等）；還開著的大的：「只往下」之後 `(N，a b c)≡(N/a，b c)` 要靠物件在每個前綴擺東西（56）；返回碼不傳之後，走 `.sock` 的工具、hook、llm 沒辦法表示失敗（59）；notify 一列被一支慢 hook 拖住（61）；用過工具那輪之後 goal 就不再催（63）。eca agent 規範這輪**沒做**（要 tmux 與真的 CLI）。

## 夾裡有什麼

| 檔 | 做什麼 |
|---|---|
| `aoslib.py` | 共用：呼叫格式（第 4 條只往下找、`.aosm` deep、自己執行／`.sock`／`.in/.out`、普通檔印出）、unix socket 小伺服器（不回返回碼；失敗沒以 `error: ` 開頭就在 log 記 BUG）、會丟例外的 argparse、找檔規則、role JSON、JSON Schema 小子集、讀 tooldef |
| `aoscall` | 給殼用的呼叫：`aoscall ROOT [argv...]`，stdin 照轉；自己執行時返回碼是對方的，走 `.sock`／`.in/.out` 有回覆就 0 |
| `kernel` | kernel 常駐：`kernel K` 開 `K/.sock`（argv 以 `kernel` 開頭）、`K/kernel/.sock`（不帶 `kernel`）與 `K/kernel/{exec,kill,add,rm,ls}.sock`；exec 直接執行 target（不帶 argv、env `AOS_PROC_SELF=K/bodies/<id>`）；`K/kernel/procs/<id>` 連到各 proc 的本體；起來時清掉繼承的三個 `AOS_*` |
| `agent.py` | 執行中的 agent（一支行程，開 `BODY/.sock` 與 `BODY/agent/.sock`、寫 `BODY/state`〔proc 的〕與 `BODY/agent/status`〔agent 的〕；v0.1.0～0.1.7，含 ask `-t`、emit、notify 一列、goal）＋讀原始碼夾的預設＋一次性 ask |
| `agent-src` | 原始碼夾的 `.exec`（`S/.exec` 是連到它的符號連結）：不帶 argv、有 `AOS_PROC_SELF` 就在那裡起成一隻（kernel exec 用的）；`agent ask [-t S]`、唯讀的 `agent llm|system|tools|hook` |
| `llm/litellm` | 真的 llm：v0.1.3 最小格式 ⇄ OpenAI chat completions，打本機 LiteLLM proxy；只准 `chatgpt-*`／`gpt-*` 模型；不讀、不送、不印任何金鑰 |
| `fake-llm` | 假模型：最後幾句 user 寫 `use NAME {json}` 就回 call；`slow S`、`llmfail`、`badjson`、`show system|tools|descs|history|args|self` |
| `tools/` | 範例工具：`echo`、`fail`、`notool`（檔案）、`add/`、`sleep/`（資料夾＋`tooldef.json`） |
| `builtin/` | goal 掛的兩樣：`goal_done`（工具，叫 `$AOS_AGENT_SELF agent goal done`，看第一行 `error: ` 判斷成敗）、`goal_remind`（done 事件的 notify hook，小殼，用事件 JSON 的 `"agent"`、`"tools"` 叫 `X agent goal remind --tools K`） |
| `defs/alice/` | 範例原始碼夾：`.exec`、`agent/llm`、`agent/system.md`、`agent/tools/{echo,add}`、`agent/hooks/before_tool/blockable/deny-danger` |
| `run.sh`、`out.txt` | 一鍵驗收與上一次的結果（不連網） |
| `real.sh`、`real-out.txt` | 真模型跑一題與上一次的結果（proxy 沒開就 SKIP） |

## 一鍵重現

`./run.sh > out.txt 2>&1`：整支 300 秒上限、每個指令 20 秒上限，不會掛住；暫存在 `~/.aos/scratch/agent-1207/run-<時間>-XXXX/`（新的空夾，不刪）；開頭 unset 所有 `AOS_*`；`t` 的期待值：`0`＝成功（返回 0、第一行不是 `error: `）、`E`＝走 `.sock` 的失敗（第一行 `error: `、`aoscall` 返回 0）、`E<n>`＝自己執行的失敗（返回 n、第一行 `error: `）、純數字＝只看返回碼（`llm/litellm`、工具）。第 1 節起兩個 `.in/.out` 小伺服器（`$W/ioserver.py`）、2.1 另起一個帶著三個 `AOS_*` 的 kernel，各自用完就殺；8b 節在 127.0.0.1 隨機埠起一個假的 OpenAI 伺服器（`$W/fakeoai.py`）驗 `llm/litellm` 的轉換，驗完就殺；最後殺 kernel、確認 agent 跟著走（用 `/proc/*/environ` 的 `AOS_PROC_SELF` 找）、`pgrep` 確認沒有留下任何行程、各 log 沒有 `BUG`（第 13 節）。

**真模型**：`./real.sh > real-out.txt 2>&1`（可帶一個參數換模型，例如 `./real.sh chatgpt-gpt-6-luna`；只准 gpt／chatgpt 系，別的 `llm/litellm` 會回 2）。先 `curl localhost:4000/v1/models`，失敗就印 `SKIP` 退出 0；開著就在 `~/.aos/scratch/agent-1207/real-<時間>-XXXX/` 擺一份原始碼夾 `calc`（llm＝`llm/litellm --model <模型>`、tools 只有 `add`、system 叫它一定用工具算、`hooks/done/notify/keep-done` 留下 done 事件與 `AOS_HOOK_EVENT`），kernel exec 起來，`ask -t 120` 問 `987654321987654321 + 123456789123456789`，檢查回答（第一行不是 `error: `）含 `1111111111111111110`、history 裡有 add 的 call 與 tool 那則（ok、結果正確）、done 事件 `"tools"` ≥ 1 且 hook 拿到 `AOS_HOOK_EVENT=done`、status 只有 `idle`；整支 180 秒上限，最後殺 kernel、確認沒留行程。上一次：12-07 用 `chatgpt-gpt-6-sol` 12 項 PASS、0 FAIL，問一題約 5 秒、整支 7 秒。

自己接真模型：`./aoscall X agent llm set $(realpath llm/litellm) --model chatgpt-gpt-6-sol`（`llm set` 後面的參數原樣帶給它：`--model`、`--url`〔預設 `http://localhost:4000/v1/chat/completions`〕、`--effort`〔送成 `reasoning_effort`〕、`--temperature`、`--max-tokens`、`--timeout`〔預設 120 秒〕）。

自己玩：

```sh
./kernel /tmp/K &                                   # 起一個 kernel
./aoscall /tmp/K kernel exec "$(realpath defs/alice)" # 印 alice（只收絕對路徑）
./aoscall /tmp/K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'
./aoscall /tmp/K/kernel/procs/alice/agent/status     # 可讀檔：印出 agent 的狀態
./aoscall defs/alice agent ask hi       # 一次性
```

## 自己定的（規範沒說或叫我們自己定）

- **成敗**（v0.1.0 第 5 條、kernel 成敗，第 56 段乙）：走 `.sock` 不回返回碼，失敗＝stdout 第一行 `error: <英文>`（多行時只有第一行帶），成功的第一行不以它開頭（ask、listen 的回答是模型的話，不在此限）。`aoscall`：自己執行時返回碼照傳；走 `.sock`／`.in/.out` 有回覆就 0；它自己 127＝那裡沒有能叫的、126＝連不上／跑不起來、2＝用法錯，這三種也印 `error: `。**自己執行時我們用的返回碼**：0 成功、1 做了但不成、2 用法錯、124 ask 逾時（`S agent ask`、`S/.exec`）。伺服器端：處理完返回非 0、輸出卻沒以 `error: ` 開頭，就在行程 log 記一行 `BUG`（run.sh 13.3 查）。**agent 自己叫工具、hook、llm 時**，若對方走 `.sock`／`.in/.out`，照呼叫格式第 6 條一律當 0、不拿 `error: ` 去推（見洞 59）；只有 kernel 對 add 進來的 proc 叫 `ctl stop`（那是 proc 的指令）時看第一行 `error: `。
- **呼叫格式第 4 條的找法**（第 57、58 段）：預設從給的根基 N 開始、只往下：N 叫得動（自己執行 > `.sock` > `.in/.out`，含 `N.sock`、`N.in`/`N.out`）就整串 argv 給它；叫不動、N 是資料夾就看 N/a，以此類推；N 是叫不動的普通檔（沒執行權、不是 sock）就印出它、其餘 argv 與 stdin 不理；路徑不存在或 argv 用完就是「沒有能叫的」。**`.aosm`**：只讀給的那個根基的 `N/.aosm`（JSON）；`{"lookup": "deep"}` 時先沿 argv 往下走到最深（碰到不存在或不是資料夾就停），從最深試起、叫不動退一層；**最深那個是普通檔就印出它**（算「找到底」，不退）；`.aosm` 壞掉或沒有就是預設。**`.in/.out`**：兩個都是 FIFO 才算（普通檔的 `.in/.out` 不算叫得動）；寫入方開 `.in`（5 秒內沒人讀算連不上）、寫 argv 一行＋stdin、關掉＝輸入結束；再開 `.out` 讀到對方關掉＝答完；一次一個請求，多人同時用不管（第 7 條）。
- **物件為了「只往下」多擺的**：kernel 除了 `K/.sock`、`K/kernel/.sock`，再開 `K/kernel/{exec,kill,add,rm,ls}.sock`，所以 `X/kernel/kill <id>`、`X/kernel/ls` 叫得到；`X/kernel/procs <id> …` 不另開 sock，往下走到 `procs/<id>`（連到本體）就叫得到。agent 開 `BODY/.sock`（整串 argv）與 `BODY/agent/.sock`（`agent` 之後的），所以 `X/agent status` 也通；`X/agent/status` 是可讀檔（印出 agent 的狀態）；`X/agent/ctl pause` 這種再往下的**沒有**（見洞 56）。
- **kernel exec 怎麼起**（條文 v0.1.0 第 46 段起有了，以下是條文沒說的）：`T` 必須能自己執行（檔案或 `T/.exec`；只有 `.sock` 的回 error），kernel 先建好空的 BODY＝`K/bodies/<id>`，再跑 `T`（不帶 argv）、env 多 `AOS_PROC_SELF=BODY`、cwd 也是 BODY、stdout／stderr 進 `K/logs/<id>.log`；`K/kernel/procs/<id>` 是連到 BODY 的符號連結（v0.1.2，`rm` 只拿掉它，2.6 測了本體還在、還能叫）；id＝target 的檔名，撞了加 `-2`、`-3`；印 id 前最多等 0.8 秒讓 `.sock` 出現。`agent-src` 不帶 argv 又沒有絕對的 `AOS_PROC_SELF` 時回 error、返回 2。
- **起來時清掉繼承的 `AOS_*`**（檔尾小洞）：agent（kernel 起的與一次性的）與 kernel 一起來就把 env 裡的 `AOS_AGENT_SELF`、`AOS_PROC_SELF`、`AOS_HOOK_EVENT` 拿掉，之後只給自己該給的：kernel 給它起的 target `AOS_PROC_SELF`；agent 給工具 `AOS_AGENT_SELF`、給 hook `AOS_HOOK_EVENT`，llm 什麼都不給（2.1、9.6 測了）。
- **只收絕對路徑**（kernel exec／add、`llm set`、`tools add`、`hook <事件> add`）：不以 `/` 開頭就算相對路徑，回 error（自己執行時返回 2），英文說明、結尾 `e.g. $(realpath x)`；kernel 那邊 `scheme://` 開頭的算「不是 unix 路徑」、回 error（這個 kernel 只收路徑）。收下的路徑只做 `normpath`，不跟連結。
- **proc 自己結束**就從 `ls` 消失；kernel 收到 SIGTERM 時殺掉它 exec 起、還在管的；`rm` 掉的不管。add 進來的 kill＝叫它 `ctl stop`（沒有 PID），回覆第一行是 `error: ` 就算沒停成。
- **ctl、status 各管各的**（第 59 段乙）：`X ctl` 只收 `stop`（proc 的）；`X agent ctl` 只收 `pause|resume|cancel`（沒有 stop）；互打對方的回 error（usage）。`X state`／`X status`／`X/state` 是 proc 的狀態：`running`，停的時候 `stopping`（行程沒了也停在這，同洞 12）；`X agent status`（＝`X agent state`，可讀檔 `X/agent/status`、`X/agent/state` 連到它）是 agent 的：第一行 idle／busy／paused／stopping，後面是我們的 `waiting:`、`warning:` 行。
- **cancel**（v0.1.1，第 48 段）：殺掉正在跑的 llm／工具，這一輪放進 history 的（含觸發的那幾句、途中插進來的、assistant 的 call 與 tool 結果）全部拿掉，那幾句的 listen 回 `error: cancelled`（6.1 測了）。**之前停下、跟著這一輪送的那幾句也算觸發這一輪的**：一起拿掉、一起 cancelled（8.3 測了）。idle 時 cancel 回 error。
- **llm 沒問成、before_llm 擋下**（v0.1.3，第 49 段）：這一輪停下回 idle，這一輪寫進 history 的都留著，那幾句的 id 記成「等下一次」；下一句話開一輪時排在最前面一起送、共用那一輪的回答（8.3、10.3 測了）；listen 一直等，`ctl stop` 時才回 `error: agent stopped`。這時 agent status 第二行是 `waiting: <ids> (their round stopped: <原因>; …)`（我們的）。`ask -t` 逾時時是第三種英文說明（「收進了、但那一輪停了、會跟下一句一起答」）。**一次性的 `S agent ask` 沒有下一次，llm 一失敗就回 error、返回 1**（8.3 測了）。
- **警告**（v0.1.1，第 51 段）：指令一律不往 stderr 印；警告寫進 agent status 的 `warning: …` 行（第二行之後；有 `waiting:` 行時排在它後面），同一句不重複、只留最後 10 句、不會自己清；status 事件只在第一行變時發。現在會產生警告的：原始碼夾裡被略過的工具與 hook（起來時）、問模型時壞掉被略過的 tooldef、一輪裡 agent 自己的例外。在原始碼夾上直接叫的唯讀指令（`S agent hook ls` 等）與一次性 ask 沒有 status，警告丟掉（4.3 測了 stderr 是空的）。kernel、agent 行程自己的 log（起來、結束、`BUG`）照寫 stderr，但那是行程的 log 檔（`K/logs/`、kernel 自己的 log），不是哪一個指令的輸出。
- **pause**（檔尾小洞）：`agent ctl pause` 等它真的停在兩步之間（agent status 第一行已是 `paused`）才回；閒著時馬上回。等的途中被別人 resume、或 agent 要停了，回 error。不設上限：正在跑的工具或 llm 跑多久它就等多久（6.1 測了：工具還要 1.5 秒時，pause 約 1.5 秒才回、回時已是 paused）。
- **say「收下」**（檔尾小洞）：＝過了 before_received 能擋的 hook，所以 say／ask 會等它們跑完才回（最多到各自逾時），不等回答（10.3 測了約 2 秒）。被擋時回 `error: not taken: the before_received hook "<名>" blocked it: <hook 的 stdout>`。
- **ask `-t`（v0.1.0）**（以下是我們定的；預設 600 秒、兩種英文說明是規範的）：逾時時 stdout 是 `error: ask timed out after …`（自己執行時返回 124）；`-t` 要大於 0；「還沒收進去」＝還在 agent 的收件匣裡（`--queue` 排隊的，或不排隊、在等下次問模型的），退回時拿出收件匣，之後 `listen` 那個 id 回 `error: withdrawn: …`；**還在跑 before_received 能擋的 hook（還沒有 id）也算還沒收進去**：ask 照時回、hook 之後放行也不收（10.8）；已收進這一輪的 stdout 多一句可以 `agent ctl cancel` 丟掉整輪。stdout 裡的 `X` 寫成這隻的 BODY 絕對路徑。
- **`S agent ask -t`（原始碼 v0.1.1）**：規範沒說一次性的 ask 有沒有 `-t`，我們也給了、預設 600；逾時時那隻一次性的照樣收掉，所以 stdout 改說「不會再答、沒有東西可 listen」。
- **事件**：done 事件只在一輪正常答完時發（cancel、llm 失敗、被擋都不發）。內建事件 JSON：`{"event", "agent": BODY 的絕對路徑, …各自的欄位}`（`"agent"` 是 v0.1.5 規定的，`"event"` 與其他欄位是我們的）；`done` 帶 `ids`、`answer`、`tools`（v0.1.5；**只數真的執行了的工具**，schema 驗不過、被 before_tool 擋、找不到的不算）、`pending`（我們的）。**一次性的 `S agent ask` 沒有根基，`"agent"` 是 `null`**。
- **hook**：任何合法事件 id 都收（打錯字也收），**除了不存在的 `before_` 事件**：有沒有 `-b` 都回 error 並列出 `before_received before_tool before_llm`（原始碼夾 `hooks/before_xxx/` 略過並警告）；能擋的照掛上順序同步跑，第一個非 0（含當掉、逾時）就擋；先驗 schema、再跑 before_tool。**notify 一列**：同一隻 agent 一條佇列、一支執行緒，事件發生時把掛在上面的 notify hook 依 ls 順序排進去，一次跑一支；每支各自的逾時（預設 60、`-t`），到了就連同它的子行程一起殺、換下一支；列沒有長度上限、不丟；`ctl stop` 時最多再等 2 秒，剩下的丟掉、正在跑的殺掉。能擋的不排隊（在觸發的那條執行緒裡跑）。叫 hook（兩種都是）時 env 多 `AOS_HOOK_EVENT=<事件名>`。
- **emit（v0.1.6）**：成功時 stdout 空；不合規則的 id（含 `ls`）、八個內建名、`before_` 開頭回 error；agent 正在 stopping 時回 error；內容整段讀完才發，hook 一樣排進 notify 那一列，`AOS_HOOK_EVENT` 是 emit 的名字。
- **tools add `--desc`（v0.1.4）**：`--desc -` 從 stdin 讀說明（檔尾小洞，因為帶空白的參數走 `.sock` 會被拆開）；`tools ls`、`tools get` 也顯示蓋掉後的說明；`tools rm` 時一起丟掉，再 add 沒帶 `--desc` 就回到 tooldef 的。
- **`--` 隔開**（檔尾小洞）：參數本身以 `-` 開頭時放在 `--` 後面（argparse），say、ask、goal set 都是；`llm set` 的 `<路徑>` 之後全部原樣記下、不給 argparse 解析（否則 `--model` 會被當成 llm set 自己的旗標），`llm set -- <路徑> …` 的 `--` 拿掉。
- **tool**：tool 那則多存 `name`、`ok` 兩欄（brief 顯示要用）；工具執行時 env 多一個 `AOS_AGENT_SELF`（v0.1.4；kernel 起的那隻給 `K/bodies/<id>`，一次性的 `S agent ask` 沒有根基就不給）；tooldef 每次用都重讀（記路徑不複製），壞掉的不給模型、記一行警告。
- **history**：`-j` 一則一行 JSON；`--tools skip` 時被藏的那幾行行號照留（會跳號）；`set` 只換 text、角色與 calls 不動；`summarize` 換成的那則預設 `user`（`--role` 可改）；`append` 印新的行號。
- **`llm/litellm`**（真的 llm）：預設模型 `chatgpt-gpt-6-sol`、網址 `http://localhost:4000/v1/chat/completions`、逾時 120 秒；模型名要以 `chatgpt-` 或 `gpt-` 開頭，否則回 2（ollama-*、lm-*、claude-* 都擋）。轉換：`system` → system 訊息；user → user；assistant 的 `calls` → `tool_calls`（`args` 轉成 JSON 字串）；tool 那則 → `role: tool`＋`tool_call_id`（`name`、`ok` 不送）；`tools` → `{"type": "function", "function": {name, description, parameters: inputSchema}}`。回來的 `tool_calls` → `calls`（`arguments` 解回 JSON；解不開包成 `{"_unparsed_arguments": …}`，schema 驗不過、錯誤回給模型）。對不上的 tool 那則改成 user 一句 `[tool result <名>]: …`，沒有結果的 call 補一則 `(no result)`，名字不合 OpenAI 規則（`[A-Za-z0-9_-]{1,64}`）的工具不送。HTTP 錯、連不上、回的不是 chat completions，都回 1、原因在 stdout（它是 llm、不是 agent 的指令，不加 `error: `）。不讀金鑰、不送 Authorization（proxy 不用 key）。
- **原始碼夾**：`S/agent/llm` 的相對路徑從 `S/agent/` 算（靜態檔不受「只收絕對路徑」管）；`S agent llm` 印原文、跑起來的 `agent llm` 印絕對路徑。**`S/agent/tools/` 的工具名取 tooldef 的 name；撞名只取檔名排序（Python `sorted`）的第一個，其餘寫進 status 的警告，警告寫明被誰佔了**（4.3）；hook 名取檔名；`blockable/` 放在非 before_ 事件下、或放在不存在的 before_ 事件下，都略過並警告。system 的 `.json` 是 role 格式時：`role: system` 的串成系統提示、其他的當一開始的 history。
- **goal（v0.1.7）**：`goal` 印 `status:`、`reminders:`、`nudges:`（我們加的一行，即 `-n` 的 N）、`goal:` 四行；`-n` 要 ≥ 1。`goal set` 只掛一個 notify hook：done 上的 `goal_remind`（target 在 `builtin/`，它從事件 JSON 取 `"agent"` 與 `"tools"`、叫 `X agent goal remind --tools K`）與 `goal_done` 工具；名字已被別人佔就不掛；`goal clear` 只拿掉 target 是自己那支的。`goal remind [--tools K]`：沒有 goal 回 `error: no goal`；**K>0 先看：次數歸 0、不催、stdout 一句 `not reminded: this round ran K tool call(s), …`**（goal 是什麼狀態都一樣只動次數，不復活暫停的）；否則 goal 不是進行中、收件匣有東西、正在一輪中，都不說話、stdout 一句 `not reminded: …`、不算失敗（「沒有排隊」我們解成收件匣空**而且**不在一輪中）；說了就印那句的 id；連續 N 次沒進展的**下一次** remind 才暫停並說一句（同時發 goal_paused）。`--tools` 不給＝0。三個事件的內容 `{"agent", "status", "goal", "reminders", "nudges"}`（欄位名是我們取的）；`goal done` 狀態真的變了才發 goal_done（工具叫的、人叫的都算），goal clear 不發事件。
- **JSON Schema 小子集**：type（單一或陣列）、enum、const、properties、required、additionalProperties（false 或 schema）、items、minimum、maximum、minLength、maxLength、minItems、maxItems；其他關鍵字不看。

## 照規範寫時碰到的洞

（標的是規範的哪一版哪一條；「→」後面是這個原型怎麼處理；劃掉、標「已解」的是 12-07 由條文或檔尾「AI 直接定」解掉的，原文留著對照）

1. ~~**呼叫格式 4**：（N，a b c）≡（N/a，b c）是誰負責成立沒說；往上找沒有邊界~~ **已解**（第 57 段）：只往下、從淺的開始，一律不往上；`.aosm` 可改成 deep（1.4 測了：`look/nosuch` 不會被上面的 `look/.exec` 接走、deep 從最深試、退一層）。剩下的是物件得在每個前綴擺東西，見 56；deep 的細節見 57。
2. ~~**呼叫格式 2 × 原始碼 v0.1.3**：`S agent system` 是直接讀的檔，但普通檔不在三種呼叫方式裡~~ **已解**（第 58 段）：找到底碰到叫不動的普通檔＝印出它，剩下的 argv 與 stdin 不理（1.4 測了 `S/agent llm`、`S/agent/llm more args`）。`S agent system` 在 S 有 `.exec` 時照舊由 `S/.exec` 答（淺的先），內容一樣。
3. **呼叫格式 7（空白）**：同一個呼叫，自己執行時帶空白的參數傳得過去，走 `.sock` 就被拆開；`say` 的話連續空白、tab 會縮成一個空白；argv 裡不能有換行。走哪條路結果不同。
4. ~~**呼叫格式 7（stderr 併進 stdout）× 「返回值走 stdout」**：警告、log 會混進答案~~ **已解**（第 51 段選甲）：agent、kernel 的指令成功時不往 stderr 印，警告寫進 status 第二行之後；`S agent hook ls` 不再多一行警告（4.3 測了 stderr 是空的、跑起來那隻的 status 看得到；9.7 測了壞掉的 tooldef 不混進答案）。剩下的見 53、54。
5. ~~**呼叫格式 1（argparse 為準）× agent v0.1.0 say／v0.1.3 llm set**：`say` 的話以 `-` 開頭會被當旗標；`llm set <路徑> --model x` 用 argparse 解會報錯~~ **已解**（檔尾小洞，AI 定）：`--` 隔開；`llm set <路徑>` 之後原樣記下、不解析（5.1、8.1 測了）。
6. ~~**呼叫格式 7（路徑照執行方的 cwd）× agent 的 add／set**：相對路徑照 agent／kernel 的 cwd 解，人從自己的殼打一定錯~~ **已解**（第 50 段選乙）：這五個記路徑的指令只收絕對路徑，相對的回 2、英文說明並提醒 `$(realpath x)`（2.1、2.5、8.1、9.1、10.1 測了）。剩下的見 48。
7. ~~**kernel v0.1.0 第 1 條**：exec 怎麼把 target 變成一個 proc、它的執行期本體擺哪，都沒說~~ **已解**（第 46 段選乙）：kernel 直接執行 target、不帶 argv，env 多 `AOS_PROC_SELF`；原型自訂的 `T run BODY` 拿掉（2.1 測了：沒有 argv、值是 `K/bodies/<id>` 的絕對路徑、target 在那裡寫 state；一支 sh 寫的光禿 proc 也起得來）。剩下的見 46、47。
8. **kernel v0.1.0 第 1 條（一秒）**：一秒內回 id 不等於那時 proc 已經能叫。→ 最多等 0.8 秒等 `.sock`，等不到也照回。
9. ~~**kernel v0.1.1 rm × v0.1.2 procs**：本體直接住在 `X/kernel/procs/<id>` 的話 rm 就會毀掉本體~~ **已解**：v0.1.2 明寫本體放 kernel 決定的地方（＝`AOS_PROC_SELF`）、`procs/<id>` 連過去、rm 只拿掉連結，就是原型的做法（本體在 `K/bodies/<id>`；2.6 測了 rm 之後本體還在、還能叫）。
10. **kernel v0.1.0 kill × v0.1.1 add**：add 進來的 proc，proc 規範裡沒有 PID，kernel 沒辦法「砍」，只能請它 `ctl stop`；它不理就砍不掉。
11. **kernel v0.1.1 ls**：proc 自己結束（ctl stop）後還算不算「底下的 proc」沒說。→ 拿掉。
12. **proc v0.1.0 state**：狀態檔沒有「活著」這層；行程被 `kill -9` 後檔案永遠停在最後的狀態（例如 busy）。
13. ~~**agent 本體 v0.1.1 ctl**：pause／resume／cancel 是 `X ctl pause` 還是 `X agent ctl pause` 不清楚~~ **已解**（第 59 段乙）：各管各的，`X agent ctl pause|resume|cancel`、`X agent status`；proc 的 `X ctl stop`、`X/state` 照舊；原型原本兩處都收，改成只收各自那處（3.1、3.2 測了）。兩邊怎麼搭（例如 proc 的 state 該不該反映 agent 的 paused）留給「複合領域的盟約」（第 60 段），見 66。
14. ~~**agent 本體 v0.1.1 pause**：pause 是要求，`ctl pause` 回 0 時還不安全~~ **已解**（檔尾小洞）：`agent ctl pause` 等 status 第一行真的是 `paused` 才回（6.1 測了）。剩下的見 65（要等多久）。
15. ~~**agent 本體 v0.1.1 cancel**：丟掉這一輪時 history 怎麼辦沒說~~ **已解**（第 48 段選甲）：這一輪寫進 history 的全部拿掉，包括觸發的那幾句（原型本來就這樣；6.1 加測了帶工具呼叫、途中插話的一輪被 cancel 後 history 回到原樣）。剩下的見 50。
16. ~~**agent 本體 v0.1.3 llm 失敗、v0.1.5 擋 before_llm**：那句留不留、listen 拿到什麼沒說~~ **已解**（第 49 段選甲）：停下回 idle、那幾句留在 history、下次一起送、listen 一直等。原型原本是「留著、listen 回 1」，照條文改成 listen 等到被答到（8.3、10.3 測了）。剩下的見 49～52。
17. **agent 本體 v0.1.0 插話**：「下次問模型前加進去」——如果正在跑的是這一輪最後一次問模型（回來沒有 calls），途中進來的話其實進不了這一輪，會變成下一輪。只有中間有工具呼叫時才會「共用一個回答」。另外 `--queue` 的那句開了一輪之後，別人不帶 `--queue` 的話照樣插進它那輪。
18. **agent 本體 v0.1.2 history × v0.1.3 一則的格式**：濃縮顯示要「用了哪支工具、成功與否」，但一則只有 role、text、id。→ tool 那則多存 `name`、`ok`（也會送給 llm）。
19. **agent 本體 v0.1.2**：summarize 換成的那則是什麼角色、`set` 換掉帶 calls 的 assistant 時 calls 怎麼辦、`-j` 是一行一則還是一個陣列，都沒說。
20. **原始碼 v0.1.3 system 的 .json**：role 格式的「一則」在 llm 那邊只有 user／assistant／tool，沒有 system；一串 role 則放在 system 裡是什麼意思（系統提示？預先的對話？）沒說。→ role system 當提示、其他當開頭的 history。
21. **原始碼 v0.1.3 llm**：~~`S/agent/llm` 裡的相對路徑從哪算沒說~~（檔尾小洞定了：從 `S/agent/` 算，靜態檔不受「只收絕對路徑」管）；「同 S agent llm 印的」與跑起來的 `X agent llm`「印現在用的」仍會不一樣（一個原文、一個解過的路徑）。
22. ~~**原始碼 v0.1.3 tools/**：名字取檔名還是 tooldef 的 name、同名怎麼辦~~ **已解**（檔尾小洞）：取 tooldef 的 name；撞名只取找檔排序的第一個，其餘寫進 status 的警告（4.3 測了，警告寫明被哪個佔了）。剩下的：資料夾裡沒地方放 `--name`／`--desc`，同名的第二支就是用不到；「找檔排序」是哪種排序（照字母與數字的預設排序 → Python `sorted`，大小寫、數字位數不同時跟人眼不一樣）。
23. ~~**tooldef v0.1.0**：工具不知道是誰叫它~~ **已解**：v0.1.4 加了 env `AOS_AGENT_SELF`＝這隻的根基（絕對路徑），原型原本自訂的 `AGENT_BODY` 全部換成它（9.6 測了值、只給工具；11.6 工具 emit、12.3 goal_done 都靠它）。剩下的見 43、44：走 `.sock` 的工具拿不到 env；這個變數會被工具的子孫行程繼承。
24. **agent 本體 v0.1.4**：「記路徑不複製」→ 每次問模型都要重跑每支檔案工具的 `X tooldef`；那時壞了要不要報、報給誰沒說。驗 schema 與 before_tool hook 誰先也沒說。
25. ~~**agent 本體 v0.1.5 事件**：任何合法 id 能不能掛~~ **已消失**：v0.1.6 明說 hook 可掛任何合法 id，原型照改。剩下的是規範的選擇：打錯字（`recieved`）照收、永遠不會觸發、也不報錯（11.1 測了）。事件 JSON 除了 `"agent"` 其他欄位仍沒定（見 37）。
26. ~~**agent 本體 v0.1.5 擋 before_received**：能擋的 hook 在 say 裡同步跑，跟「收下就回」打架~~ **已解**（檔尾小洞）：「收下」＝過了 before_received 的 hook，say／ask 會等它們跑完（最多到逾時），不等回答（10.3 測了約 2 秒）。
27. ~~**agent 本體 v0.1.5 -t**：不能擋的掛住永遠不結束怎麼辦~~ **已解**（第 52 段）：notify 也有逾時（預設 60、`-t`），到了就收掉、換下一個（10.9 測了 `-t 1` 的卡住 hook 一秒後被殺、下一支接著跑）。剩下的是排成一列帶來的，見 61、62。
28. ~~**agent 本體 v0.1.7 goal「沒有另外的機制」**：純 hook＋tool 做不到計數~~ **已解**：v0.1.7 改成 done→`goal remind`、tool→`goal progress` 兩個公開子指令（人也能叫）、計數明說記在 agent 裡；原型照改，原本的內部 `goal remind`（讀 done 事件的 `tools_used`、`pending`）與 `builtin/goal_nag` 拿掉，hook 只剩 `builtin/` 下兩支小殼（12.2、12.10 測了）。剩下的是拆成兩個 notify hook 帶來的順序問題，見 42。
29. ~~**agent 本體 v0.1.7「用過工具就算有進展」**：提醒那句每次都讓模型用一次工具，次數永遠歸 0、會一直催下去~~ **變了**：v0.1.7 改成 `goal remind --tools K`、K>0 就歸 0 **而且不催**，所以不會一直催；反過來變成用過工具的那一輪之後就不再催，見 63。
30. **agent 本體 v0.1.7 done 事件**：一輪失敗（llm 失敗、被擋）算不算「一輪做完」沒說；不算的話 llm 一壞 goal 就默默不催了，算的話會對著壞掉的 llm 連催 N 次。→ 不算。
31. **agent 本體 v0.1.7 暫停**：「連續提醒 N 次都沒有進展就暫停（再提醒一句說暫停了）」——說暫停的那句本身又是一輪、又有 done；第 N 次之後是馬上暫停還是下一次 done 才暫停也要選。→ 下一次 done 才暫停並說一句、同時發 goal_paused。
32. ~~**agent 本體 v0.1.0 ask `-t` × v0.1.5 before_received**：收話前能擋的 hook 在跑、還沒有 id 時算哪種~~ **已解**（檔尾小洞，就是原型原本的做法）：算還沒收進去、退回，hook 之後放行也不收（10.8 測了）。
33. **agent 本體 v0.1.0 ask `-t` × v0.1.5 received 事件**：退回的那句早就發過 received（hook 以為收下了），之後沒有任何事件說它被退回。~~退回的 id 之後再 `listen` 會怎樣沒說~~（檔尾小洞定了：`error: withdrawn …`，5.6 測了）。
34. **agent 本體 v0.1.0 ask `-t` 的兩種逾時**：退回了與退不了是兩種很不同的結果（後者 agent 還會答、會花錢）；第 56 段起走 `.sock` 一律看 stdout 第一行，兩種都是 `error: ask timed out…`，程式要分只能讀後面的英文句子（自己執行的 `S agent ask` 兩種都是 124）。
35. **原始碼 v0.1.1 `S agent ask` × ask `-t`**：一次性的 ask 有沒有 `-t` 沒說；有的話，「已收進這一輪、照樣會答、之後 listen」不成立（那隻馬上被收掉）。B3 的卡死（A 等工具、工具 ask B…）用一份定義當工具時一樣會發生。→ 給了 `-t`，逾時就收掉、stdout 說不會答。
36. **agent 本體 v0.1.5 `"agent"` × 原始碼 v0.1.1 一次性 ask**：「一定有 `"agent"`: 這隻的根基」，但一次性的那隻沒有本體、沒有 `.sock`，hook 想回頭叫它也叫不到。→ 寫 `null`（10.7 測了）。另外 kernel 起的那隻有兩個根基都能用（`K/bodies/<id>` 與 `K/kernel/procs/<id>`），要給哪個沒說。→ 給本體的那個。
37. ~~**agent 本體 v0.1.6 emit 的內容「原樣」**：一支 hook 掛在好幾個事件上時分不出是哪個事件~~ **已解**（第 53 段甲）：叫 hook 時 env 多 `AOS_HOOK_EVENT`，內建與 emit 都帶（9.6、10.9 測了）。內建事件 JSON 裡我們另放的 `"event"` 照留。
38. **agent 本體 v0.1.6 emit × v0.1.7 goal**：`goal_set`／`goal_done`／`goal_paused` 不是保留名，誰能 say 誰就能 `emit goal_done` 假冒；以後新的內建事件名可能早被人拿去 emit 了。→ 第 55 段選乙「這叫做feature」：規範不管，hook 自己看內容判斷；原型照樣不擋。
39. ~~**agent 本體 v0.1.5 `-b` × v0.1.6 emit**：`hook before_custom add -b` 掛得上卻永遠不會被觸發~~ **已解**（第 54 段甲）：`before_` 開頭保留給內建，掛在不存在的 before_ 事件上（不管有沒有 `-b`）回 error、列出現有的三個（11.5 測了）；原始碼夾裡的同樣略過並警告（4.3）。
40. **agent 本體 v0.1.4 `--desc TEXT` × 呼叫格式 7（空白）**：說明幾乎一定有空白，走 `.sock` 時 argv 被拆開（9.5 測了）。~~→ 加 `--desc -`~~（檔尾小洞定了 `--desc -` 從 stdin 讀）。剩下的：`tools ls`、`tools get` 要顯示哪份沒說（→ 都顯示蓋掉的）；原始碼夾的 `S/agent/tools/` 沒地方放 `--desc`（同 22）。
41. **agent 本體 v0.1.7 goal 事件**：goal_done 是每次 `goal done` 都發，還是狀態變了才發；`goal set` 蓋掉一個還在進行的 goal 時舊的那個算什麼（不發 done、也不發 paused）；`goal clear` 沒有事件；`-n 0` 是什麼意思。→ 變了才發；蓋掉不發；clear 不發；`-n` 要 ≥ 1。
42. ~~**agent 本體 v0.1.7 goal 的兩個 hook × notify「不等它做完」**：progress 與 remind 兩個 notify hook 誰先到不一定~~ **已解**（第 52 段甲，再加上 notify 排成一列）：只掛一個 done hook、把 done 事件的 `"tools"` 用 `--tools K` 交給 `goal remind`，tool 上的 hook 與 `goal progress` 拿掉（12.3、12.6、12.10 測了：次數一定歸 0、沒有競賽）。
43. **agent 本體 v0.1.4 `AOS_AGENT_SELF` × 呼叫格式（`.sock`）**：env 只有自己執行時傳得過去；工具如果是常駐的、走 `.sock` 叫（呼叫格式允許），它拿不到 `AOS_AGENT_SELF`，goal_done 這類要回頭找 agent 的工具就不能做成常駐的。→ 原型只在自己執行時給，`.sock` 的不給、也不報（沒測，讀 `aoslib.call_capture` 可見）。
44. ~~**agent 本體 v0.1.4 `AOS_AGENT_SELF` 的繼承**：條文沒說 agent 起來時要不要清掉繼承來的~~ **已解**（檔尾小洞）：agent／proc 起來時把繼承來的 `AOS_AGENT_SELF`、`AOS_PROC_SELF`、`AOS_HOOK_EVENT` 拿掉，只給自己該給的；原型原本只清前兩個，補了第三個，kernel 也清（2.1、9.6 測了）。仍開著：kernel 起的那隻有兩個根基，給哪個跟 36 同一個問題 → 給 `K/bodies/<id>`；工具自己開的子孫行程（不是 agent）會繼承 `AOS_AGENT_SELF`，條文管不到。
45. ~~**agent 本體 v0.1.7 `goal remind` 給人叫**：人在一輪中叫 remind 回什麼~~ **已解**（檔尾小洞）：不催、stdout 一句英文說原因、不算失敗（12.10 測了）。`goal progress` 已拿掉；`--tools K` 對已暫停的 goal 只歸 0、不復活（我們的）。
46. **kernel v0.1.0「自己執行、不帶 argv」× tooldef v0.1.0／agent v0.1.5（工具、hook 被叫時也不帶 argv）**：一支 target 被 kernel 起、被當工具叫、被當 hook 叫，argv 都是空的，只能靠 env 有沒有 `AOS_PROC_SELF` 分。~~proc 起來後要不要清掉~~（檔尾小洞定了：清掉，見 44）。仍開著：一份原始碼夾當工具叫（不帶 argv、參數 JSON 走 stdin）在原型裡叫不動（得用 `S agent ask`），兩條約定撞在同一個「空 argv」上。
47. **kernel v0.1.0 `AOS_PROC_SELF`**：那個根基誰建（kernel 先建好空夾，還是 target 自己建）、target 的 cwd 是什麼、stdout／stderr 往哪去，都沒說。→ kernel 建好空夾、cwd 設在那、輸出進 `K/logs/<id>.log`。另外只寫了 exec，`add` 進來的 proc 不是 kernel 起的、沒有 `AOS_PROC_SELF`，本體就是 add 的那個路徑，`rm` 也只拿掉連結。
48. **「只收絕對路徑」× kernel「`<target>` 不限於 unix 路徑」**：什麼叫「是 unix 路徑」沒說（`alice` 是相對路徑還是一個名字？`~/x` 走 `.sock` 時沒有殼展開）。→ `scheme://` 開頭算不是 unix 路徑（這個 kernel 不收、回 1）、其他不以 `/` 開頭的一律算相對路徑、回 2。「返回碼非 0」取 2（用法錯）；第 56 段起走 `.sock` 時改成 stdout 第一行 `error: `。原始碼夾 `S/agent/llm` 檔裡的相對路徑（原始碼 v0.1.3）不在這條裡，照舊從 `S/agent/` 算，跟跑起來的 `llm set` 規則不同。
49. **agent 本體 v0.1.3 停下的那幾句 × v0.1.0 ask `-t`**：逾時時那句「已收進」、可是那一輪已經停了，條文的兩種 stdout 都不對（「照樣會答」要等到下一句才成立）。→ 第三種英文說明，第一行同樣是 `error: ask timed out…`、自己執行時 124（8.3 測了）。
50. **agent 本體 v0.1.3 停下的那幾句 × v0.1.1 cancel 與 v0.1.2 history**：停下的那幾句跟著下一輪送，下一輪被 cancel 時它們算不算「觸發這一輪的那幾句」沒說。→ 算：一起拿掉、一起回 cancelled（8.3 測了）。反過來，停著的時候沒辦法只把它們退掉：`ctl cancel` 在 idle 時沒東西可取消；用 `history rm` 拿掉那幾行，它們的 id 還在等，會拿到下一輪的回答（10.7 就是這樣）。
51. **agent 本體 v0.1.3「listen 一直等」× 原始碼 v0.1.1 一次性 ask**：一次性的那隻沒有「下次有人說話」，照字面要等到 `-t`（預設 600 秒）才回、而且回的是逾時。→ 一次性的 llm 一失敗（或被 before_llm 擋）就收掉、回 1、原因在 stdout（8.3 測了）。
52. **agent 本體 v0.1.3「listen 一直等」× llm 一直壞**：llm 壞了（proxy 關了、金鑰過期）時，每句話都停下、留著、等下一句；人打 `ask` 不帶 `-t` 要等 600 秒才知道，`say`＋`listen` 永遠等。知道的管道只有 `llm_failed` 事件與 status 第二行（我們加的 `waiting:`）；goal 的催也停了（done 不發）。條文沒有「放棄這幾句」的動作。
53. **agent 本體 v0.1.1「警告寫進 status」× 原始碼 v0.1.2 唯讀查詢與一次性 ask**：原始碼夾沒有跑起來、沒有 status，`S agent hook ls` 的警告（例如放錯位置的 hook、撞名的工具）無處可寫 → 丟掉，起成一隻之後 status 才看得到。警告何時清、留幾條、要不要觸發 status 事件也沒說 → 不清、留 10 條不重複、事件只看第一行。
54. **「agent、kernel 的指令一律不往 stderr 印」× 常駐行程自己的 log**：kernel 與 agent 都是常駐行程，它們自己的 stderr（起來了、某個 proc 結束了、我們的 `BUG` 行）不是哪一個指令的輸出；條文的「指令」包不包括這些沒說。→ 照寫，但只進行程的 log 檔，不進任何呼叫的回覆。
55. **agent 本體 v0.1.3 最小格式 → OpenAI（`llm/litellm`）**：最小格式比 OpenAI 寬：tool 那則可以沒有對應的 call（`history append --role tool`）、assistant 的 call 可以沒有結果（`history rm` 拿掉一半）、工具名沒有字元限制、`calls` 的 `id` 可以重複，OpenAI 都會整個請求拒掉。→ 對不上的 tool 改成 user 一句、沒結果的 call 補 `(no result)`、名字不合的工具不送（8.5 測了第一種）。反方向，OpenAI 回的 `arguments` 是字串、可能不是 JSON → 包成 `{"_unparsed_arguments"}` 讓 schema 驗不過、錯誤回給模型。「要接哪一家由那個 llm 自己轉換」做得到，但每一支轉換都得各自補這些洞。
56. **呼叫格式 4「只往下」× 「（N，a b c）≡（N/a，b c）」**：不往上找之後，`X/kernel/kill <id>` 要成立，`X/kernel/kill` 這個路徑上就得真的有東西；要每一種切法都成立，物件得在每個前綴各擺一個 sock（或檔）。原型的 kernel 為了條文的例子多開 `K/kernel/{exec,kill,add,rm,ls}.sock`；agent 只多開 `BODY/agent/.sock`，所以 `X/agent status` 通、`X/agent/ctl pause`、`X/agent/history/ls` 叫不到（nothing to call）。條文沒說物件必須支援哪些切法，「相同」從「呼叫格式保證」變成「物件願意擺才相同」。另外 `X/agent/status`（可讀檔）與 `X agent status`（叫 sock）內容一樣，是因為 agent 兩邊都寫，不是規範保證的。
57. **呼叫格式 4 的 `.aosm` deep**：讀誰的 `.aosm` 沒說（給的那個根基的？往下走過的每一層的？）→ 只讀給的根基 `N/.aosm`。deep 時最深的是叫不動的普通檔，算「找到底、印出」還是「叫不動、退一層」沒說 → 印出（1.4 測了 `deep notes` 印出 notes、淺的時候是 `deep/.exec` 收到 `notes`；同一個呼叫兩種模式結果不同）。「最深」怎麼算也沒說（argv 裡哪些算路徑段）→ 沿 argv 走到路徑不存在或不是資料夾為止。`.aosm` 壞掉 → 當成沒有。
58. **成敗「成功時第一行不以 error: 開頭」× 印內容的指令**：只有「ask 的回答」被豁免，可是 `listen`、`chat` 印的也是模型的話；`X agent system`、`S agent system`、`history ls -j`、可讀檔被印出（呼叫格式 4）、`kernel procs <id> …` 轉來的別人的回覆，內容都可能剛好以 `error: ` 開頭，呼叫端就會當成失敗。→ 原型沒跳脫：listen、chat 照 ask 豁免，其他照印。
59. **返回碼不傳（第 56 段乙）× 工具、hook、llm 走 `.sock`**：tooldef「返回碼 0 表示成功」、能擋的 hook「返回碼非 0 就擋」、llm「非 0 表示沒問成」都靠返回碼；呼叫格式允許它們是 `.sock`／`.in/.out`，那時返回碼回不來：`.sock` 的 hook 擋不了任何東西、`.sock` 的 llm 永遠不會失敗（回的不是 JSON 才會）、`.sock` 的工具 `ok` 永遠是 true。「stdout 第一行 `error: `」只規定了 agent、kernel 的指令。→ 原型照字面一律當 0，不拿 `error: ` 去推（推的話一支工具的正常輸出剛好以 `error: ` 開頭就變失敗，同 58）。kernel 叫 add 進來的 proc `ctl stop` 例外：那是 proc 的指令，看 `error: `。
60. **呼叫格式 3b `.in/.out`**：條文只說往 `.in` 寫、從 `.out` 讀；什麼算一次請求的結束、`.out` 何時算答完、`.in/.out` 是 FIFO 還是普通檔、沒有人在讀時算不算「叫得動」都沒說（第 7 條「自行處理」）。→ 兩個都是 FIFO 才算叫得動；關掉 `.in` 算輸入結束、伺服器關掉 `.out` 算答完；`.in` 5 秒內沒人讀算連不上（126）；一次一個請求（1.3b 測了）。普通檔的 `.in/.out`、或兩個 FIFO 但沒有伺服器的，在第 4 條的找法裡算法不同：前者叫不動、後者「叫得動」卻會卡 5 秒後失敗（1.5 的 `iosock` 是靠 `.sock` 優先才沒卡）。
61. **v0.1.5 notify 排成一列 × 每支 60 秒**：一支慢的或卡住的 notify hook 會拖住後面所有事件的 hook（包括 goal 的 done hook）：status 事件一輪就有好幾個，掛一支要 60 秒才逾時的 hook，goal remind 可能幾分鐘後才輪到，那時 agent 的狀態早變了（remind 看的是「現在」）。條文沒說列有多長、太長要不要丟、stop 時列上剩的怎麼辦。→ 不設上限、不丟；`ctl stop` 時最多再等 2 秒，剩下的丟掉、正在跑的殺掉；一次性 ask 結束時最多等 5 秒。
62. **v0.1.5 notify 一列 × hook 回頭叫 agent**：notify hook 若 `X agent ask`（等回答），agent 不等 notify 所以不會死結，但整列卡在它身上，直到 ask 答完或逾時；這段時間發生的事件，hook 全晚到。goal 的 `goal_remind` 只 `say`（不等回答）所以沒事。
63. **v0.1.7 `goal remind --tools K`「K>0 就不催」**：一輪用了工具但沒做完 goal，就不催；agent 停下、goal 還是 active，之後沒有任何東西會再提醒它（要等有人說下一句、而那一輪沒用工具才會催）。舊的洞 29（一直催）變成反方向：用過工具的那輪之後就安靜了（12.6 測了：只催了一次、history 不再長、goal 仍是 active）。
64. **v0.1.5 done 的 `"tools"`「這一輪叫了幾次工具」**：schema 驗不過、被 before_tool 擋下、名字找不到的那幾次算不算「叫了」沒說 → 只數真的執行了的（返回碼不管）。所以模型一直叫錯參數不算進展、會照常被催；一支每次都失敗的工具卻算進展。
65. **檔尾「pause 等它真的停住才回」**：要等目前那一步做完（工具、llm 各最長 300 秒），人打的 `agent ctl pause` 可能卡好幾分鐘，`ctl pause` 也沒有 `-t`。等的途中別人 resume 了、或 agent 要停了怎麼回也沒說。→ 不設上限；被 resume 或 stopping 時回 error。
66. **v0.1.1 ctl／status 各管各的 × proc 規範的 state**：分開之後，proc 的 `X/state` 該寫什麼沒有詞（proc 規範只說「內容即爲目前的狀態」）→ `running`、停時 `stopping`（行程沒了也停在那，同 12）；agent 的 `paused` 不反映在 proc 的 state 上，只看 proc 的人不知道它停著。另外 kernel v0.1.0 kill 寫「失敗才在 stderr 輸出」，同一份後面又寫「kernel 的指令一律不往 stderr 印」與成敗條 → 照後者：失敗寫在 stdout 第一行 `error: `。
