照 12-07 的規範（呼叫格式 v0.0.8、kernel v0.1.0～0.1.2、proc v0.1.0、agent 原始碼 v0.1.0～0.1.3、agent 執行中的本體 v0.1.0～0.1.6、tooldef v0.1.0）做的一個能跑的原型，Python 標準庫、自成一套（不靠 proto8／proto9 的 py）；`run.sh` 263 項全過；目的是用實作把規範的洞逼出來，洞列在最後一節。

# agent-1207：照 12-07 規範的 agent 原型

← [proto9](../../README.md)｜規範：[20261207-aos呼叫格式](../../user-advice/20261207-aos呼叫格式.md)（分隔線之前）｜過程：[agent介面-1207](../../../proto8/thinking/2026-12/07/agent介面-1207.md)

**結論：規範裡能測的條目都做出來、都測過，`run.sh` 263 項 PASS、0 FAIL（約 45 秒，連跑三次都一樣）。** `kernel exec defs/alice` 一秒內回 id（實測約 0.3 秒，含 `aoscall` 啟動），`X kernel ls`、`X/kernel ls`、`X/kernel/ls`、往 `X/.sock` 寫 `kernel ls`、往 `X/kernel/.sock` 寫 `ls`、`X.sock` 六種寫法結果相同；agent 的說話、插話共用回答、`--queue`、ctl、history、system、llm、tools（schema 驗）、hook（能擋／不能擋、逾時、當掉）、goal（催、goal_done、10 次暫停、用工具歸 0）都照條文跑得出來。模型是假的（`fake-llm`），不連網。**照字面做卡住或要自己定的地方有 30 多處**，最大的幾個：kernel exec 怎麼把 target 變成 proc 規範沒說（只好自訂 `T run BODY`）、cancel／llm 失敗後 history 留什麼沒說、goal 說是「沒有另外的機制」但計數一定要放在 agent 裡、相對路徑一律照被叫方的 cwd 讓 `tools add ./x` 對人不能用。eca agent 規範這輪**沒做**（要 tmux 與真的 CLI）。

## 夾裡有什麼

| 檔 | 做什麼 |
|---|---|
| `aoslib.py` | 共用：呼叫格式（找根基怎麼叫、自己執行／`.sock`、返回碼尾巴）、unix socket 小伺服器、會丟例外的 argparse、找檔規則、role JSON、JSON Schema 小子集、讀 tooldef |
| `aoscall` | 給殼用的呼叫：`aoscall ROOT [argv...]`，stdin 照轉 |
| `kernel` | kernel 常駐：`kernel K` 開 `K/.sock`（argv 以 `kernel` 開頭）與 `K/kernel/.sock`（不帶 `kernel`）；`K/kernel/procs/<id>` 連到各 proc 的本體 |
| `agent.py` | 執行中的 agent（一支行程，開 `BODY/.sock`、寫 `BODY/state`）＋讀原始碼夾的預設＋一次性 ask |
| `agent-src` | 原始碼夾的 `.exec`（`S/.exec` 是連到它的符號連結）：`run BODY`、`agent ask`、唯讀的 `agent llm|system|tools|hook` |
| `fake-llm` | 假模型：最後幾句 user 寫 `use NAME {json}` 就回 call；`slow S`、`llmfail`、`badjson`、`show system|tools|history|args` |
| `tools/` | 範例工具：`echo`、`fail`、`notool`（檔案）、`add/`、`sleep/`（資料夾＋`tooldef.json`） |
| `builtin/` | goal 用的 `goal_done`（工具）與 `goal_nag`（done 事件的 notify hook） |
| `defs/alice/` | 範例原始碼夾：`.exec`、`agent/llm`、`agent/system.md`、`agent/tools/{echo,add}`、`agent/hooks/before_tool/blockable/deny-danger` |
| `run.sh`、`out.txt` | 一鍵驗收與上一次的結果 |

## 一鍵重現

`./run.sh > out.txt 2>&1`：整支 300 秒上限、每個指令 20 秒上限，不會掛住；暫存在 `~/.aos/scratch/agent-1207/run-<時間>-XXXX/`（新的空夾，不刪）；開頭 unset 所有 `AOS_*`；最後殺 kernel、確認 agent 跟著走、`pgrep` 確認沒有留下任何行程（第 12 節）。

自己玩：

```sh
./kernel /tmp/K &                       # 起一個 kernel
./aoscall /tmp/K kernel exec defs/alice # 印 alice
./aoscall /tmp/K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'
./aoscall defs/alice agent ask hi       # 一次性
```

## 自己定的（規範沒說或叫我們自己定）

- **返回碼過 sock**（第 6 條「要傳回來的自行支援並說明」）：伺服器回完之後送一段尾巴 `\0exit N\n`，`aoscall` 把它吃掉、當自己的返回碼；沒有尾巴就當 0。`aoscall` 自己：127＝那裡沒有能叫的、126＝連不上／跑不起來、2＝用法錯。
- **我們用的返回碼**：0 成功、1 做了但不成（被擋、找不到、llm 失敗、cancel）、2 用法錯。
- **呼叫格式第 4 條的找法**：先從 N 沿 argv 往下找第一個能叫的（自己執行 > `.sock`，含 `N.sock`），找不到再往 N 的上層找；只做了 `.exec` 與 `.sock`，**`.in`／`.out`（第 3 條 b）沒做**，`.aosm`／meta 也沒做。
- **kernel exec 怎麼起**：`T` 必須能自己執行，kernel 跑 `(T, run <BODY>)`，BODY＝`K/bodies/<id>`，`K/kernel/procs/<id>` 是連到 BODY 的符號連結；id＝target 的檔名，撞了加 `-2`、`-3`；印 id 前最多等 0.8 秒讓 `.sock` 出現。agent 的 cwd 是自己的 BODY。
- **proc 自己結束**就從 `ls` 消失；kernel 收到 SIGTERM 時殺掉它 exec 起、還在管的；`rm` 掉的不管。add 進來的 kill＝叫它 `ctl stop`（沒有 PID）。
- **ctl、status 兩處都收**：`X ctl …` 與 `X agent ctl …`、`X state|status` 與 `X agent status|state`。
- **cancel**：殺掉正在跑的 llm／工具，**這一輪放進 history 的（含 user 那句）全部拿掉**，該輪的 listen 回 1、`cancelled`。llm 失敗、before_llm 被擋則 **user 那句留著**、沒有回答，下一輪會連著送（8.3 測了）。
- **paused 的意思**：真的停在兩步之間（或閒著）才寫 `paused`；`ctl pause` 回了不代表已停，要等 state 變 `paused` 才安全改 history。
- **done 事件**只在一輪正常答完時發（cancel、llm 失敗、被擋都不發）。事件 JSON：`{"event", "agent": BODY, …各自的欄位}`；`done` 帶 `ids`、`answer`、`tools_used`、`pending`。
- **hook**：事件名只收那 8 個（打錯字會報 2，不默默收下）；notify 也吃 `-t`（逾時就殺）；能擋的照掛上順序跑，第一個非 0 就擋；先驗 schema、再跑 before_tool。
- **tool**：tool 那則多存 `name`、`ok` 兩欄（brief 顯示要用）；工具執行時 env 多一個 `AGENT_BODY`（goal_done 要知道叫回誰）；tooldef 每次用都重讀（記路徑不複製），壞掉的不給模型、記一行 log。
- **history**：`-j` 一則一行 JSON；`--tools skip` 時被藏的那幾行行號照留（會跳號）；`set` 只換 text、角色與 calls 不動；`summarize` 換成的那則預設 `user`（`--role` 可改）；`append` 印新的行號。
- **llm set**：`<路徑>` 之後全部原樣記下、不給 argparse 解析（否則 `--model` 會被當成 llm set 自己的旗標）。
- **原始碼夾**：`S/agent/llm` 的相對路徑從 `S/agent/` 算；`S agent llm` 印原文、跑起來的 `agent llm` 印絕對路徑。工具名取 tooldef 的 name（撞名後到的略過）；hook 名取檔名；`blockable/` 放在非 before_ 事件下略過並警告。system 的 `.json` 是 role 格式時：`role: system` 的串成系統提示、其他的當一開始的 history。
- **goal**：`goal` 印 `status:`、`reminders:`、`goal:` 三行；催的邏輯放在 agent 裡一個內部子指令 `agent goal remind`，掛的 hook（`builtin/goal_nag`）只是把 done 事件轉給它；10 次沒進展的下一次 done 才暫停並說一句；`goal set` 時名字 `goal`／`goal_done` 已被別人佔就不掛；`goal clear` 只拿掉自己掛的。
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
23. **tooldef v0.1.0**：工具不知道是誰叫它（沒有呼叫者的資訊，env 又「預設不支援」）；goal_done 要叫回那隻 agent 就沒辦法。→ 自己加 env `AGENT_BODY`。
24. **agent 本體 v0.1.4**：「記路徑不複製」→ 每次問模型都要重跑每支檔案工具的 `X tooldef`；那時壞了要不要報、報給誰沒說。驗 schema 與 before_tool hook 誰先也沒說。
25. **agent 本體 v0.1.5 事件**：「之後要加再加」意味著任何合法 id 都可以掛，但打錯字（`recieved`）就永遠不會觸發、也不會報錯。→ 只收現有 8 個。事件 JSON 的欄位沒定。
26. **agent 本體 v0.1.5 擋 before_received**：能擋的 hook 在 say 裡同步跑，最多 60 秒；跟 v0.1.0「收下就回、不等做完」打架。
27. **agent 本體 v0.1.5 -t**：只說能擋的有逾時；不能擋的「不等它做完」，那它掛住永遠不結束怎麼辦沒說。→ notify 也用 `-t`（預設 60 秒）殺掉。
28. **agent 本體 v0.1.6 goal「沒有另外的機制」**：要判斷「沒有排隊的話」「用過工具」「連續第幾次」，需要 agent 內部的佇列與這一輪的資訊，計數也得有人記；純 hook＋tool 做不到。→ 事件帶 `pending`、`tools_used`，計數與決定放在 agent 的內部子指令 `goal remind`，hook 只轉手。
29. **agent 本體 v0.1.6「用過工具就算有進展」**：提醒那句如果每次都讓模型用一次工具（但沒真的做完），次數永遠歸 0、永遠不暫停，會一直催下去（11.6 測了：一直是 reminder 1）。
30. **agent 本體 v0.1.6 done 事件**：一輪失敗（llm 失敗、被擋）算不算「一輪做完」沒說；不算的話 llm 一壞 goal 就默默不催了，算的話會對著壞掉的 llm 連催 10 次。→ 不算。
31. **agent 本體 v0.1.6 暫停**：「連續提醒 10 次都沒有進展就暫停（再提醒一句說暫停了）」——說暫停的那句本身又是一輪、又有 done；第 10 次之後是馬上暫停還是下一次 done 才暫停也要選。→ 下一次 done 才暫停並說一句。
