照 12-07 的規範（呼叫格式 v0.0.8、kernel v0.1.0～0.1.2、proc v0.1.0、agent 原始碼 v0.1.0～0.1.3、agent 執行中的本體 v0.1.0～0.1.7、tooldef v0.1.0）做的一個能跑的原型，Python 標準庫、自成一套（不靠 proto8／proto9 的 py）；`run.sh` 355 項全過；目的是用實作把規範的洞逼出來，洞列在最後一節。

# agent-1207：照 12-07 規範的 agent 原型

← [proto9](../../README.md)｜規範：[20261207-aos呼叫格式](../../user-advice/20261207-aos呼叫格式.md)（分隔線之前）｜過程：[agent介面-1207](../../../proto8/thinking/2026-12/07/agent介面-1207.md)

**結論：規範裡能測的條目都做出來、都測過，`run.sh` 355 項 PASS、0 FAIL（約 70 秒，連跑兩次都一樣）。** `kernel exec defs/alice` 一秒內回 id（實測約 0.3 秒，含 `aoscall` 啟動），`X kernel ls`、`X/kernel ls`、`X/kernel/ls`、往 `X/.sock` 寫 `kernel ls`、往 `X/kernel/.sock` 寫 `ls`、`X.sock` 六種寫法結果相同；agent 的說話、插話共用回答、`--queue`、ask `-t` 逾時（還沒收進去的自動退回、已收進的照答）、ctl、history、system、llm、tools（schema 驗、`--desc` 蓋掉說明、叫工具時 env 帶 `AOS_AGENT_SELF`＝根基絕對路徑，hook 與 llm 不帶）、hook（能擋／不能擋、逾時、當掉、事件 JSON 帶 `"agent"`）、emit（任何 id、內建名與 before_ 不准發、不等 hook）、goal（純語法糖：`goal set` 掛 done→`goal remind`、tool→`goal progress` 兩個 notify hook 與 `goal_done` 工具〔靠 `AOS_AGENT_SELF` 叫 `goal done`〕；預設 3 次暫停、`-n` 調、`remind`／`progress` 人也能叫、emit goal_set／goal_done／goal_paused）都照條文跑得出來。模型是假的（`fake-llm`），不連網。**照字面做卡住或要自己定的地方有 40 多處**，最大的幾個：kernel exec 怎麼把 target 變成 proc 規範沒說（只好自訂 `T run BODY`）、cancel／llm 失敗後 history 留什麼沒說、goal 的 progress 與 remind 是兩個 notify hook、誰先到不一定、相對路徑一律照被叫方的 cwd 讓 `tools add ./x` 對人不能用。eca agent 規範這輪**沒做**（要 tmux 與真的 CLI）。

## 夾裡有什麼

| 檔 | 做什麼 |
|---|---|
| `aoslib.py` | 共用：呼叫格式（找根基怎麼叫、自己執行／`.sock`、返回碼尾巴）、unix socket 小伺服器、會丟例外的 argparse、找檔規則、role JSON、JSON Schema 小子集、讀 tooldef |
| `aoscall` | 給殼用的呼叫：`aoscall ROOT [argv...]`，stdin 照轉 |
| `kernel` | kernel 常駐：`kernel K` 開 `K/.sock`（argv 以 `kernel` 開頭）與 `K/kernel/.sock`（不帶 `kernel`）；`K/kernel/procs/<id>` 連到各 proc 的本體 |
| `agent.py` | 執行中的 agent（一支行程，開 `BODY/.sock`、寫 `BODY/state`；v0.1.0～0.1.7，含 ask `-t`、emit、goal 的三個事件）＋讀原始碼夾的預設＋一次性 ask |
| `agent-src` | 原始碼夾的 `.exec`（`S/.exec` 是連到它的符號連結）：`run BODY`、`agent ask [-t S]`、唯讀的 `agent llm|system|tools|hook` |
| `fake-llm` | 假模型：最後幾句 user 寫 `use NAME {json}` 就回 call；`slow S`、`llmfail`、`badjson`、`show system|tools|descs|history|args|self` |
| `tools/` | 範例工具：`echo`、`fail`、`notool`（檔案）、`add/`、`sleep/`（資料夾＋`tooldef.json`） |
| `builtin/` | goal 掛的三樣：`goal_done`（工具，叫 `$AOS_AGENT_SELF agent goal done`）、`goal_remind`（done 事件的 notify hook）、`goal_progress`（tool 事件的 notify hook）；兩個 hook 是小殼，用事件 JSON 的 `"agent"` 叫 `X agent goal remind|progress` |
| `defs/alice/` | 範例原始碼夾：`.exec`、`agent/llm`、`agent/system.md`、`agent/tools/{echo,add}`、`agent/hooks/before_tool/blockable/deny-danger` |
| `run.sh`、`out.txt` | 一鍵驗收與上一次的結果 |

## 一鍵重現

`./run.sh > out.txt 2>&1`：整支 300 秒上限、每個指令 20 秒上限，不會掛住；暫存在 `~/.aos/scratch/agent-1207/run-<時間>-XXXX/`（新的空夾，不刪）；開頭 unset 所有 `AOS_*`；最後殺 kernel、確認 agent 跟著走、`pgrep` 確認沒有留下任何行程（第 13 節）。

自己玩：

```sh
./kernel /tmp/K &                       # 起一個 kernel
./aoscall /tmp/K kernel exec defs/alice # 印 alice
./aoscall /tmp/K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'
./aoscall defs/alice agent ask hi       # 一次性
```

## 自己定的（規範沒說或叫我們自己定）

- **返回碼過 sock**（第 6 條「要傳回來的自行支援並說明」）：伺服器回完之後送一段尾巴 `\0exit N\n`，`aoscall` 把它吃掉、當自己的返回碼；沒有尾巴就當 0。`aoscall` 自己：127＝那裡沒有能叫的、126＝連不上／跑不起來、2＝用法錯。
- **我們用的返回碼**：0 成功、1 做了但不成（被擋、找不到、llm 失敗、cancel、emit 不准發的名字）、2 用法錯（含不合規則的事件 id）、124 ask 逾時（退回與沒退回都是 124，差別看 stdout）。
- **呼叫格式第 4 條的找法**：先從 N 沿 argv 往下找第一個能叫的（自己執行 > `.sock`，含 `N.sock`），找不到再往 N 的上層找；只做了 `.exec` 與 `.sock`，**`.in`／`.out`（第 3 條 b）沒做**，`.aosm`／meta 也沒做。
- **kernel exec 怎麼起**：`T` 必須能自己執行，kernel 跑 `(T, run <BODY>)`，BODY＝`K/bodies/<id>`，`K/kernel/procs/<id>` 是連到 BODY 的符號連結；id＝target 的檔名，撞了加 `-2`、`-3`；印 id 前最多等 0.8 秒讓 `.sock` 出現。agent 的 cwd 是自己的 BODY。
- **proc 自己結束**就從 `ls` 消失；kernel 收到 SIGTERM 時殺掉它 exec 起、還在管的；`rm` 掉的不管。add 進來的 kill＝叫它 `ctl stop`（沒有 PID）。
- **ctl、status 兩處都收**：`X ctl …` 與 `X agent ctl …`、`X state|status` 與 `X agent status|state`。
- **cancel**：殺掉正在跑的 llm／工具，**這一輪放進 history 的（含 user 那句）全部拿掉**，該輪的 listen 回 1、`cancelled`。llm 失敗、before_llm 被擋則 **user 那句留著**、沒有回答，下一輪會連著送（8.3 測了）。
- **paused 的意思**：真的停在兩步之間（或閒著）才寫 `paused`；`ctl pause` 回了不代表已停，要等 state 變 `paused` 才安全改 history。
- **ask `-t`（v0.1.0）**（以下是我們定的；預設 600 秒、兩種 stdout 是規範的）：逾時返回碼 124；`-t` 要大於 0（否則 2）；「還沒收進去」＝還在 agent 的收件匣裡（`--queue` 排隊的，或不排隊、在等下次問模型的），退回時拿出收件匣、之後 `listen` 那個 id 回 1、文字 `withdrawn: …`；**還在跑 before_received 能擋的 hook（還沒有 id）也算還沒收進去**：ask 照時回、hook 之後放行也不收；已收進這一輪的 stdout 多一句可以 `ctl cancel` 丟掉整輪。stdout 裡的 `X` 寫成這隻的 BODY 絕對路徑。
- **`S agent ask -t`（原始碼 v0.1.1）**：規範沒說一次性的 ask 有沒有 `-t`，我們也給了、預設 600；逾時時那隻一次性的照樣收掉，所以 stdout 改說「不會再答、沒有東西可 listen」。
- **done 事件**只在一輪正常答完時發（cancel、llm 失敗、被擋都不發）。內建事件 JSON：`{"event", "agent": BODY 的絕對路徑, …各自的欄位}`（`"agent"` 是 v0.1.5 規定的，`"event"` 與其他欄位是我們的）；`done` 帶 `ids`、`answer`、`tools_used`、`pending`。**一次性的 `S agent ask` 沒有根基，`"agent"` 是 `null`**。
- **hook**：v0.1.6 起任何合法事件 id 都收（打錯字也收，不再報 2）；`before_` 開頭的新事件也能掛 `-b`（雖然沒有東西會發它）；notify 也吃 `-t`（逾時就殺）；能擋的照掛上順序跑，第一個非 0 就擋；先驗 schema、再跑 before_tool。原始碼夾 `hooks/<任何合法 id>/` 也收。
- **emit（v0.1.6）**：成功時 stdout 空；不合規則的 id（含 `ls`）回 2，八個內建名、`before_` 開頭回 1，原因在 stdout；agent 正在 stopping 時回 1；內容整段讀完才發，每個 hook 各一條執行緒當 notify 跑。
- **tools add `--desc`（v0.1.4）**：`--desc -` 從 stdin 讀說明（我們加的，因為帶空白的參數走 `.sock` 會被拆開）；`tools ls`、`tools get` 也顯示蓋掉後的說明；`tools rm` 時一起丟掉，再 add 沒帶 `--desc` 就回到 tooldef 的。
- **tool**：tool 那則多存 `name`、`ok` 兩欄（brief 顯示要用）；工具執行時 env 多一個 `AOS_AGENT_SELF`（v0.1.4；kernel 起的那隻給 `K/bodies/<id>`，一次性的 `S agent ask` 沒有根基就不給）；**agent 一起來就把自己 env 裡繼承來的 `AOS_AGENT_SELF` 拿掉**（我們加的：不然在別隻的工具裡跑的一次性 ask，它的工具、hook、llm 都會拿到外面那隻的，9.6 測了），所以 hook、llm 都不帶；tooldef 每次用都重讀（記路徑不複製），壞掉的不給模型、記一行 log。
- **history**：`-j` 一則一行 JSON；`--tools skip` 時被藏的那幾行行號照留（會跳號）；`set` 只換 text、角色與 calls 不動；`summarize` 換成的那則預設 `user`（`--role` 可改）；`append` 印新的行號。
- **llm set**：`<路徑>` 之後全部原樣記下、不給 argparse 解析（否則 `--model` 會被當成 llm set 自己的旗標）。
- **原始碼夾**：`S/agent/llm` 的相對路徑從 `S/agent/` 算；`S agent llm` 印原文、跑起來的 `agent llm` 印絕對路徑。工具名取 tooldef 的 name（撞名後到的略過）；hook 名取檔名；`blockable/` 放在非 before_ 事件下略過並警告。system 的 `.json` 是 role 格式時：`role: system` 的串成系統提示、其他的當一開始的 history。
- **goal（v0.1.7）**：`goal` 印 `status:`、`reminders:`、`nudges:`（我們加的一行，即 `-n` 的 N）、`goal:` 四行；`-n` 要 ≥ 1（否則 2）。`goal set` 掛的兩個 hook 名字取 target 檔名：done 上的 `goal_remind`、tool 上的 `goal_progress`（target 在 `builtin/`）；名字或 `goal_done` 已被別人佔就不掛；`goal clear` 只拿掉 target 是自己那支的。`goal remind`：沒有 goal 回 1 `no goal`；goal 不是進行中、收件匣有東西、正在一輪中，都回 0、不說話、stdout 一句 `not reminded: …`（「沒有排隊」我們解成收件匣空**而且**不在一輪中）；說了就印那句的 id；連續 N 次沒進展的**下一次** remind 才暫停並說一句（同時發 goal_paused）。`goal progress`：次數歸 0、不印東西；沒有 goal 回 1；暫停的 goal 不會因此復活（要 `goal set`）。兩個子指令都不收參數、不讀 stdin。三個事件的內容 `{"agent", "status", "goal", "reminders", "nudges"}`（欄位名是我們取的）；`goal done` 狀態真的變了才發 goal_done（工具叫的、人叫的都算），goal clear 不發事件。done 事件裡的 `tools_used`、`pending` 照留，goal 已經不用它們。
- **JSON Schema 小子集**：type（單一或陣列）、enum、const、properties、required、additionalProperties（false 或 schema）、items、minimum、maximum、minLength、maxLength、minItems、maxItems；其他關鍵字不看。

## 照規範寫時碰到的洞

（標的是規範的哪一版哪一條；「→」後面是這個原型怎麼處理）

1. **呼叫格式 4**：（N，a b c）≡（N/a，b c）是誰負責成立沒說。物件只開 `X/.sock` 時，`X/kernel ls` 要靠呼叫端往上找；往上找沒有邊界，路徑上任何一層剛好有 `.exec`／`.sock` 就會被它接走。反過來 `X/kernel/.sock` 收不帶 `kernel` 的 argv 要伺服器自己多開一個。→ 呼叫端先往下再往上找；kernel 自己多開 `K/kernel/.sock`。
2. **呼叫格式 2 × 原始碼 v0.1.3**：「`S agent system` 就是 `S/agent/system`，是直接讀的檔」，但沒有執行權的普通檔不在三種呼叫方式裡（跟 state 一樣是「讀」不是「叫」）。→ `aoscall S/agent/system` 往上找到 `S/.exec` 才通；S 沒 `.exec` 就叫不到。
3. **呼叫格式 7（空白）**：同一個呼叫，自己執行時帶空白的參數傳得過去，走 `.sock` 就被拆開；`say` 的話連續空白、tab 會縮成一個空白；argv 裡不能有換行。走哪條路結果不同。
4. **呼叫格式 7（stderr 併進 stdout）× 「返回值走 stdout」**：警告、log 會混進答案。例如原始碼夾裡放錯位置的 hook，`S agent hook ls` 的輸出就多一行警告。
5. **呼叫格式 1（argparse 為準）× agent v0.1.0 say／v0.1.3 llm set**：`say` 的話以 `-` 開頭會被當旗標（要 `--`）；`llm set <路徑> --model x` 後面那串是 llm 自己的旗標，用 argparse 解會報錯，只好繞過 argparse。
6. **呼叫格式 7（路徑照執行方的 cwd）× agent 的 add／set**：`X agent tools add ./mytool`、`hook … add ./h`、`llm set ./m`、`kernel exec ./S` 的相對路徑照 agent／kernel 的 cwd 解，人從自己的殼打一定錯（9.1 測了）。對人很不順手，又跟「人主要用 argv」的設計原則打架。
7. **kernel v0.1.0 第 1 條**：exec 怎麼把 target 變成一個 proc、它的執行期本體擺哪，都沒說；沒有這個約定 kernel 根本做不出來。→ 自訂 `(T, run BODY)`。
8. **kernel v0.1.0 第 1 條（一秒）**：一秒內回 id 不等於那時 proc 已經能叫。→ 最多等 0.8 秒等 `.sock`，等不到也照回。
9. **kernel v0.1.1 rm × v0.1.2 procs**：如果本體就直接住在 `X/kernel/procs/<id>`，`rm`「除此之外不做任何動作」就不可能（拿掉那格＝毀了它的本體）。→ 本體住在 `K/bodies/`，`procs/<id>` 只是連結。
10. **kernel v0.1.0 kill × v0.1.1 add**：add 進來的 proc，proc 規範裡沒有 PID，kernel 沒辦法「砍」，只能請它 `ctl stop`；它不理就砍不掉。
11. **kernel v0.1.1 ls**：proc 自己結束（ctl stop）後還算不算「底下的 proc」沒說。→ 拿掉。
12. **proc v0.1.0 state**：狀態檔沒有「活著」這層；行程被 `kill -9` 後檔案永遠停在最後的狀態（例如 busy）。
13. **agent 本體 v0.1.1 ctl**：pause／resume／cancel 是 `X ctl pause` 還是 `X agent ctl pause` 不清楚（proc 的 ctl 在頂層、agent 的在 agent 子領域）。→ 兩處都收。
14. **agent 本體 v0.1.1 pause**：「改 history 前先 pause 就安全」，但 pause 是要求、真的停下要等目前那一步做完；`ctl pause` 回 0 時還不安全。→ state 真的停住才寫 `paused`，要等它。
15. **agent 本體 v0.1.1 cancel**：丟掉這一輪時 history 怎麼辦沒說。留著的話，沒有回答的那句會在下一輪跟新的話一起送（原型第一版就這樣，被取消的 `slow 5` 在下一輪又睡了 5 秒）。→ 這一輪寫進 history 的全拿掉。
16. **agent 本體 v0.1.3 llm 失敗、v0.1.5 擋 before_llm**：同上，那句 user 留在 history 裡沒有回答，下一輪會連著送；要不要留沒說。listen 拿到的是什麼（失敗原因？返回碼？）也沒說。→ 留著；listen 回 1、文字是原因。
17. **agent 本體 v0.1.0 插話**：「下次問模型前加進去」——如果正在跑的是這一輪最後一次問模型（回來沒有 calls），途中進來的話其實進不了這一輪，會變成下一輪。只有中間有工具呼叫時才會「共用一個回答」。另外 `--queue` 的那句開了一輪之後，別人不帶 `--queue` 的話照樣插進它那輪。
18. **agent 本體 v0.1.2 history × v0.1.3 一則的格式**：濃縮顯示要「用了哪支工具、成功與否」，但一則只有 role、text、id。→ tool 那則多存 `name`、`ok`（也會送給 llm）。
19. **agent 本體 v0.1.2**：summarize 換成的那則是什麼角色、`set` 換掉帶 calls 的 assistant 時 calls 怎麼辦、`-j` 是一行一則還是一個陣列，都沒說。
20. **原始碼 v0.1.3 system 的 .json**：role 格式的「一則」在 llm 那邊只有 user／assistant／tool，沒有 system；一串 role 則放在 system 裡是什麼意思（系統提示？預先的對話？）沒說。→ role system 當提示、其他當開頭的 history。
21. **原始碼 v0.1.3 llm**：`S/agent/llm` 裡的相對路徑從哪算沒說；「同 S agent llm 印的」與跑起來的 `X agent llm`「印現在用的」會不一樣（一個原文、一個解過的路徑）。
22. **原始碼 v0.1.3 tools/**：一個檔一支工具，名字取檔名還是 tooldef 的 name 沒說；兩支 tooldef 同名怎麼辦也沒說（資料夾裡沒有 `--name`）。→ 取 tooldef 的、後到的略過。
23. ~~**tooldef v0.1.0**：工具不知道是誰叫它~~ **已解**：v0.1.4 加了 env `AOS_AGENT_SELF`＝這隻的根基（絕對路徑），原型原本自訂的 `AGENT_BODY` 全部換成它（9.6 測了值、只給工具；11.6 工具 emit、12.3 goal_done 都靠它）。剩下的見 43、44：走 `.sock` 的工具拿不到 env；這個變數會被工具的子孫行程繼承。
24. **agent 本體 v0.1.4**：「記路徑不複製」→ 每次問模型都要重跑每支檔案工具的 `X tooldef`；那時壞了要不要報、報給誰沒說。驗 schema 與 before_tool hook 誰先也沒說。
25. ~~**agent 本體 v0.1.5 事件**：任何合法 id 能不能掛~~ **已消失**：v0.1.6 明說 hook 可掛任何合法 id，原型照改。剩下的是規範的選擇：打錯字（`recieved`）照收、永遠不會觸發、也不報錯（11.1 測了）。事件 JSON 除了 `"agent"` 其他欄位仍沒定（見 37）。
26. **agent 本體 v0.1.5 擋 before_received**：能擋的 hook 在 say 裡同步跑，最多 60 秒；跟 v0.1.0「收下就回、不等做完」打架。
27. **agent 本體 v0.1.5 -t**：只說能擋的有逾時；不能擋的「不等它做完」，那它掛住永遠不結束怎麼辦沒說。→ notify 也用 `-t`（預設 60 秒）殺掉。
28. ~~**agent 本體 v0.1.7 goal「沒有另外的機制」**：純 hook＋tool 做不到計數~~ **已解**：v0.1.7 改成 done→`goal remind`、tool→`goal progress` 兩個公開子指令（人也能叫）、計數明說記在 agent 裡；原型照改，原本的內部 `goal remind`（讀 done 事件的 `tools_used`、`pending`）與 `builtin/goal_nag` 拿掉，hook 只剩 `builtin/` 下兩支小殼（12.2、12.10 測了）。剩下的是拆成兩個 notify hook 帶來的順序問題，見 42。
29. **agent 本體 v0.1.7「用過工具就算有進展」**：提醒那句如果每次都讓模型用一次工具（但沒真的做完），次數永遠歸 0、永遠不暫停，會一直催下去（12.6 測了：一直是 reminder 1）。N 改成 3 也一樣。
30. **agent 本體 v0.1.7 done 事件**：一輪失敗（llm 失敗、被擋）算不算「一輪做完」沒說；不算的話 llm 一壞 goal 就默默不催了，算的話會對著壞掉的 llm 連催 N 次。→ 不算。
31. **agent 本體 v0.1.7 暫停**：「連續提醒 N 次都沒有進展就暫停（再提醒一句說暫停了）」——說暫停的那句本身又是一輪、又有 done；第 N 次之後是馬上暫停還是下一次 done 才暫停也要選。→ 下一次 done 才暫停並說一句、同時發 goal_paused。
32. **agent 本體 v0.1.0 ask `-t` × v0.1.5 before_received**：條文只分「還沒收進去」與「已收進這一輪」兩種，但收話前還有一段是能擋的 hook 在跑（最多 60 秒），那時連 id 都還沒有，條文的 stdout 範例卻都帶 id；不處理的話 `-t 1` 會被 hook 拖到 60 秒。→ 算還沒收進去、照時回、stdout 說沒有 id；hook 之後放行也不收（10.8 測了）。
33. **agent 本體 v0.1.0 ask `-t` × v0.1.5 received 事件**：退回的那句早就發過 received（hook 以為收下了），之後沒有任何事件說它被退回。另外退回的 id 之後再 `listen` 會怎樣沒說。→ 不另發事件；listen 回 1、`withdrawn: …`。
34. **agent 本體 v0.1.0 ask `-t` 返回碼**：只說「非 0」；退回了與退不了是兩種很不同的結果（後者 agent 還會答、會花錢），返回碼卻分不出來，程式只能去讀英文句子。→ 都用 124。
35. **原始碼 v0.1.1 `S agent ask` × ask `-t`**：一次性的 ask 有沒有 `-t` 沒說；有的話，「已收進這一輪、照樣會答、之後 listen」不成立（那隻馬上被收掉）。B3 的卡死（A 等工具、工具 ask B…）用一份定義當工具時一樣會發生。→ 給了 `-t`，逾時就收掉、stdout 說不會答。
36. **agent 本體 v0.1.5 `"agent"` × 原始碼 v0.1.1 一次性 ask**：「一定有 `"agent"`: 這隻的根基」，但一次性的那隻沒有本體、沒有 `.sock`，hook 想回頭叫它也叫不到。→ 寫 `null`（10.7 測了）。另外 kernel 起的那隻有兩個根基都能用（`K/bodies/<id>` 與 `K/kernel/procs/<id>`），要給哪個沒說。→ 給本體的那個。
37. **agent 本體 v0.1.6 emit 的內容「原樣」**：不加 `"agent"`，也就不加事件名；一支 hook 掛在好幾個事件上時，emit 來的它分不出是哪個事件（內建事件我們有放 `"event"`，但那是我們加的，規範沒定）。
38. **agent 本體 v0.1.6 emit × v0.1.7 goal**：`goal_set`／`goal_done`／`goal_paused` 不是保留名，誰能 say 誰就能 `emit goal_done` 假冒，hook 分不出真假。反過來，以後「之後要加再加」新的內建事件時，名字可能早被人拿去 emit 了。
39. **agent 本體 v0.1.5 `-b` × v0.1.6 emit**：`-b` 只能掛 before_ 開頭的，emit 又不能發 before_ 開頭的；所以 `hook before_custom add -b` 照條文合法、卻永遠不會被觸發（11.5 測了）。
40. **agent 本體 v0.1.4 `--desc TEXT` × 呼叫格式 7（空白）**：說明幾乎一定有空白，走 `.sock` 時 argv 被拆開，`--desc "two words"` 會變成用法錯（9.5 測了）；只有自己執行時傳得過去，而跑著的 agent 只能走 `.sock`。→ 加 `--desc -` 從 stdin 讀。另外 `--desc` 只說「送給模型的」，`tools ls`、`tools get` 要顯示哪份沒說（→ 都顯示蓋掉的）；原始碼夾的 `S/agent/tools/` 也沒地方放 `--desc`（跟 `--name` 一樣，見 22）。
41. **agent 本體 v0.1.7 goal 事件**：goal_done 是每次 `goal done` 都發，還是狀態變了才發；`goal set` 蓋掉一個還在進行的 goal 時舊的那個算什麼（不發 done、也不發 paused）；`goal clear` 沒有事件；`-n 0` 是什麼意思。→ 變了才發；蓋掉不發；clear 不發；`-n` 要 ≥ 1。
42. **agent 本體 v0.1.7 goal 的兩個 hook × v0.1.5 notify「不等它做完」**：「用過工具就算有進展」靠 tool 事件的 `goal progress`、催靠 done 事件的 `goal remind`，兩個都是 notify、各自一支行程，誰先到 agent 不保證。一輪裡用了工具，`progress` 通常先到；但如果 `remind` 先到，它看到的還是上一輪的次數：`-n 1` 時已提醒過 1 次、這一輪明明用了工具，還是會被暫停（N 大時只是編號多 1、之後才歸 0）。舊做法把這一輪用過幾次工具放在 done 事件裡，沒有這個問題。→ 原型照條文不處理；12.6 只驗「不會出現 reminder 2」、次數是 0 或 1。
43. **agent 本體 v0.1.4 `AOS_AGENT_SELF` × 呼叫格式（`.sock`）**：env 只有自己執行時傳得過去；工具如果是常駐的、走 `.sock` 叫（呼叫格式允許），它拿不到 `AOS_AGENT_SELF`，goal_done 這類要回頭找 agent 的工具就不能做成常駐的。→ 原型只在自己執行時給，`.sock` 的不給、也不報（沒測，讀 `aoslib.call_capture` 可見）。
44. **agent 本體 v0.1.4 `AOS_AGENT_SELF` 的繼承**：env 會傳給工具開的所有子孫行程。工具裡再跑一次性的 `S agent ask`（原始碼 v0.1.1 允許把一份定義當工具），那隻沒有根基、它的工具（像 goal_done）會拿到外面那隻的 `AOS_AGENT_SELF`、叫錯對象；它的 hook、llm 也會拿到，跟「只給工具」不合。條文沒說 agent 起來時要不要清掉繼承來的。→ agent 一起來就拿掉（9.6 測了：帶著別人的 `AOS_AGENT_SELF` 跑一次性 ask，它的工具拿到的是空的）。另外 kernel 起的那隻有兩個根基，給哪個跟 36 同一個問題 → 給 `K/bodies/<id>`。
45. **agent 本體 v0.1.7 `goal remind` 給人叫**：「若沒有排隊的話」只說排隊；人在它正在一輪中時叫 remind，照字面該說，但說進去會插進正在跑的那一輪（v0.1.0 插話），不是「它停下來時提醒」。人叫時回什麼（說了沒說、為什麼）、沒有 goal 時返回碼多少也沒說。`goal progress` 對一個已暫停的 goal 要不要讓它復活也沒說。→ 收件匣有東西或正在一輪中都不說、回 0、stdout 說原因；說了印 id；沒有 goal 回 1；progress 只歸 0、不復活（12.10 測了）。
