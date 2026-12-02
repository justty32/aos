公司小實驗（12-02，eca-aos 派 opus，第三輪）：一隻最小的常駐 agent——一支 Python 程式住在一個資料夾裡（`bob/`）。第三輪：腦改成直接打 OpenAI 形狀的 HTTP（`/chat/completions`），不再經 proto8 的 aos-llm；bob 夾擺好後不能寫；存檔搬進 `save/`；全部只給主人；加了 `.aos/decl/aos/util/suffix/in`、`out`；加 `ctl cancel`；失敗的輪留下做過的事；修了審查找到的 H1～H3、M1～M6 和幾個小問題。接 localhost:4000 的 chatgpt-gpt-6-luna 跑五步全過。狀態：第一、二輪已 commit（9a6c6c6b3、737df56d4）；第三輪做了、有測試、沒審、沒 commit。

# agent-sock-1202

← [proto9](../../README.md)｜為什麼做：[fsm-agent寫檔量測與常駐化-1202](../../../proto8/thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)｜照的概念與規範：頂層 [concept](../../../spec/concept.md)、[spec](../../../spec/README.md) 第 2、3 條；[proto9 spec](../../spec/README.md) 第 7、8、44 條｜這輪照的設計頁：`~/.aos/scratch/agent-sock-1202/design/agent-sock.html`（標「下一輪」的都做了）

這輪只動了這個夾。沒 commit、沒 `git add`、沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent。暫存都在 `~/.aos/scratch/agent-sock-1202/round3/`。

## 先講結論

- **接真的模型能用。** localhost:4000 的 chatgpt-gpt-6-luna，五步（六項）全過，共 9 次問腦：直接問、要 shell 跑 `uname -r`、要 write 再 read、save → kill -9 → 重起後問前面的事、問到一半 `ctl cancel` 與 `ctl stop`。端點回的形狀都是預期的（`content`、`role`、`tool_calls`，`arguments` 是字串），沒碰到要另外處理的怪形狀。改了 shell 工具之後，第 2 步又單獨跑一次（2 次問腦），也過。詳見 `results/round3-real.txt`。
- **不再靠 proto8。** 沒有 aos-llm、`--kernel`、`--endpoint`、`AOS_LLM_KERNEL`。agent 只讀三個環境變數：`OPENAI_BASE_URL`、`OPENAI_API_KEY`、`AOS_AGENT_MODEL`。五支工具一個都不讀。端到端測試不用 AOS home，也不用 aos-daemon。
- **問腦這件事現在完全不寫檔。** 一輪（2 次問腦＋1 次工具）：bob 夾 0 個事件，run 夾其他地方（工作夾、假端點）0 個，agent 的 write_bytes 是 0。上一輪 kernel 那邊一輪還有 93 個動作，這輪沒有了。整個過程 agent 只有一條執行緒。
- **bob 夾擺好後不能寫（0500）。** agent 沒在跑時 `echo x > bob/say.in` 直接報 `Permission denied`，不會生出一個普通檔。agent 只在起來和停下那一下把夾改成 0700。
- **全部只給主人。** 工具 0500、decl 0400、`save/` 0700、存檔 0400、`sock` 0600、管道 0200。既有的夾不是自己的、或 group／others 能寫，就不起。
- **審查的三個 High 都修了**，前後都跑了審查的探針（見下面「審查的問題，修前修後」）：Ctrl-C 在問腦時 40 次 0 次卡住（修前 20 次 15 次卡住）；回覆或請求裡的孤立代理字元不再讓 dump／save／stop 壞掉；stderr 壞了 agent 照常。
- **失敗或取消的輪留下做過的事**，後面加一則 agentd 的說明（【擬】43）。`ctl cancel` 只停目前這輪，排隊的照做。
- 單元測試 39 項，`run.py` 兩次、`run.py --e2e` 兩次都全過。

## 怎麼用

```
export OPENAI_BASE_URL=http://localhost:4000/v1            # 或用 --llm-url
python3 agentd.py --dir ~/bob --model chatgpt-gpt-6-luna   # 前景跑；Ctrl-C、kill、關終端機、bob/ctl stop 都會收
python3 agentd.py --dir /tmp/bob --brain echo              # 不問腦，回 "echo: ..."，試用
python3 agentd.py --dir ~/bob --autosave 60 ...            # 起來就開 autosave
~/bob/ask "list the files here"      # 等答案、印出來
~/bob/say "do this later"            # 印編號就回
echo "do this later" > ~/bob/say.in  # 同上，不回東西
~/bob/ctl save                       # 存檔（save/saved.jsonl）
~/bob/ctl dump > x.jsonl             # 對話印出來，自己導去哪
~/bob/history.out >> history.jsonl   # 同 ctl dump
~/bob/ctl autosave 60                # 有新東西時每 60 秒存；ctl autosave off 關
~/bob/ctl cancel                     # 停掉目前這輪，排隊的照做
echo save > ~/bob/ctl.in             # 管道下指令；dump、state 會被擋
~/bob/ctl state                      # 一行 JSON；同 bob/state.out
~/bob/ctl stop
printf '{"op":"ctl","cmd":"state"}\n' | nc -U ~/bob/sock                  # 沒有工具也行
```

位址和模型名都沒有預設值。兩個都沒給（選項或環境變數）就不起，訊息說缺哪一個。有 `OPENAI_API_KEY` 就送 `Authorization: Bearer …`，沒有就不送。

其他選項：`--name`、`--ws`（模型工具的工作夾，預設是起它時的 cwd）、`--llm-timeout`（一次問腦最多幾秒，預設 300）、`--system`（系統提示檔）、`--max-rounds`（預設 8）、`--shell-timeout`（預設 60 秒）、`--output-cap`（預設 65536）。`python3 agentd.py -h` 有全部。

### bob 夾裡有什麼

```
bob/                          dr-x------  擺好後不能寫；只在起來、停下時暫時 0700
├── sock                      srw-------  投遞目標（connect；請求與回覆在同一條連線）
├── say.in  ctl.in            p-w-------  投遞目標（具名管道，只能寫，不回）
├── say  ask  ctl             -r-x------  工具
├── history.out  state.out    -r-x------  執行就印東西的工具
├── .aos/                     dr-x------（底下每一層都是）
│   └── decl/aos/name、description          -r--------
│       decl/aos/util/suffix/in、out        -r--------  宣告：.in 是往裡寫的，.out 是執行就印的
└── save/                     drwx------  起來時建；agent 只在這裡寫
    └── saved.jsonl           -r--------  只在 save 之後才有
```

`sock`、兩個管道在正常停的時候刪掉。被 kill -9 時會留著，夾是 0500；下次起來會先把夾改成 0700，刪掉舊 `sock`、接手舊管道，再改回 0500。

`suffix/in` 的內容：「In this directory, a name ending in .in is a write-only delivery target: write lines into it (echo "hello" > say.in). Nothing comes back; use a tool or the socket to see results.」`suffix/out`：「In this directory, a name ending in .out is a tool that prints something when you run it (./history.out >> history.jsonl). cat shows the program, not the output.」

### socket 上的格式

- 一條連線一個請求。送一行 JSON：`{"op": "say"|"ask", "text": "..."}` 或 `{"op": "ctl", "cmd": "save"|"dump"|"state"|"cancel"|"stop"|"autosave 30"|"autosave off"}`。
- 回的每一行都是 JSON 物件。有 `event` 的是進度（`queued`、`started`、`tool`）；有 `dump` 的是對話的一行；最後一行有 `ok` 和 `status`，然後 agent 關掉連線。
- 連上了 30 秒都沒送一行，agent 回一行 BadRequest 就關。
- `say` → `{"ok": true, "status": "queued", "id": 2, "position": 0}`
- `ask` → 先 `{"event": "queued", ...}`，最後 `{"ok": true, "status": "done", "id": 3, "answer": "..."}`；失敗是 `{"ok": false, "status": "round_cap"|"brain_error"|"cancelled"|"stopped"|"internal_error", ...}`
- `ctl save` → `{"ok": true, "status": "saved", "file": "save/saved.jsonl", "turns", "bytes", "text"}`；寫不進去是 `save_failed`
- `ctl dump` → 每行 `{"dump": {"turn", "at", "msg"}}`，最後 `{"ok": true, "status": "done", "lines": N}`
- `ctl autosave N|off` → `{"ok": true, "status": "ok", "autosave": N|null, "text"}`
- `ctl cancel` → `{"ok": true, "status": "cancelled", "cancelled": 編號, "turn_status", "text"}`；沒有在做的輪是 `{"ok": true, "status": "idle", "cancelled": null, ...}`
- `ctl state` → `{"ok": true, "stage": "idle"|"thinking"|"tool", "tool", "current", "since", "queue", "waiting", "turns", "failed_turns", "messages", "next_id", "spawned", "autosave", "dirty", "saved_at", "saves", "autosaves", "save_errors", "pipes": {...}, "brain": {"url", "model", "calls", "errors", "last_error", "last_seconds", "last_finish_reason", "last_message_keys"}, "pid", ...}`
- `ctl stop` → `{"ok": true, "status": "stopped", "dropped": [編號...], "saved": true|false}`
- 壞掉的請求（不是 JSON、巢狀太深、不是物件、不認得的 op 或 cmd、沒 text、空行、超過 1 MiB）回 `{"ok": false, "status": "error", "error": "BadRequest", "msg": ...}`，agent 照常。

### 存檔格式（`save/saved.jsonl`）

第一行是設定：`{"aos_agent_save": 1, "name", "saved_at", "next_id", "turns", "autosave"}`。後面一行一則訊息：`{"turn", "at", "msg"}`（`msg` 是 OpenAI 形狀）。只有結束了的輪（做完的、失敗的、取消的；失敗和取消的最後一則是 agentd 的說明）。`ctl dump` 印的就是後面那些行，沒有第一行。

### 工具的退出碼

| 碼 | 意思 |
|---|---|
| 0 | 好。`history.out \| head` 這種讀的人先關掉，也算 0、不印東西 |
| 1 | agent 回了錯：這輪失敗（`brain_error`、`round_cap`、`cancelled`、`stopped`、`internal_error`）、壞請求（例：送的東西超過 1 MiB，印的是 agent 的 BadRequest）、不認得的 ctl 指令、存檔失敗 |
| 2 | 用法錯：不認得的選項、沒東西可送、參數或 stdin 不是 UTF-8、`history.out`／`state.out` 多給了參數 |
| 3 | 連不上：沒在跑、留下的舊 sock、沒權限 |
| 4 | 連線在最後一行之前斷了（agent 死了或停了，那句話可能掉了），或 agent 送來的不是 JSON |
| 5 | 自己這邊的問題：讀不了 stdin、寫不了 stdout（不是讀的人關掉那種）、找不到自己在哪 |
| 130 | 被 Ctrl-C 打斷（已經收下的話還在排隊） |

選項只認寫在最前面的：`-h`／`--help`、`-v`（只有 `say`、`ask`）、`--`。`bob/say what does -h mean` 會把整句送出去。要送開頭是 `-` 的話，前面加 `--`。

### 停、當掉、留下的東西

| 發生什麼 | 結果 |
|---|---|
| `ctl stop`、`ctl.in` 的 stop、Ctrl-C（SIGINT）、SIGTERM、SIGHUP（關終端機） | 正在做的那輪中斷，做過的留在對話裡；排隊的丟掉（編號回給叫停的人）；在等的連線收到 `stopped`；開著 autosave 且有新東西就先存；刪掉 `sock` 和管道；退出碼 0。收尾每一步都有時間上限，第二個訊號不會打斷收尾。 |
| `ctl cancel`、`ctl.in` 的 cancel | 只停目前這輪。做過的留下，加說明；排隊的照做。 |
| kill -9 | 沒存的對話沒了。問腦的連線跟著斷。shell 工具在跑的指令連它開的背景程式整組死掉（3 秒內；測試有驗）。用 `setsid` 自己開新 session 的程式不會死。`sock`、管道留著，夾是 0500。 |
| 在等答案時 agent 死了 | `ask` 退出碼 4，印清楚的訊息。 |
| 同一個資料夾起第二支 | 第二支不起，說已經有人在跑（帶 pid）。 |
| agent 沒在跑時 `echo x > bob/say.in` | 正常停過：`Permission denied`，什麼都沒造出來。kill -9 過：管道還在，寫的人卡在 open，直到 agent 再起來（起來後那句會收到）。 |

## 夾裡有什麼

| 檔 | 行數 | 是什麼 |
|---|---|---|
| `agentd.py` | 1610 | agent 本身：起夾（權限、上鎖、工具、decl、`save/`、`sock`、管道）、讀回存檔、HTTP 腦（asyncio streams，http／https、Content-Length／chunked／讀到關）、socket 迴圈、排隊、四個模型工具、save／autosave、cancel、收尾 |
| `bobtool.py` | 205 | 工具的樣板；agentd 起來時抄成 `say`、`ask`、`ctl`、`history.out`、`state.out`（改 `TOOL` 那行和第一行），權限 0500 |
| `fakellm.py` | 173 | 測試用的假 `/chat/completions`：照最後一句話裡的字決定回什麼（工具呼叫、慢、不回、500、壞 JSON、chunked……）。單元測試在同一支程式裡開，端到端另起一支 |
| `test_agentd.py` | 1205 | 39 項單元測試 |
| `e2e.py` | 318 | 端到端：agent 和 `fakellm.py` 各自一支行程；量一輪、一次 save、autosave、閒置、延遲，並檢查（不合就退 1） |
| `real.py` | 173 | 接真的模型的煙霧測試（要自己叫；約 10 次問腦；`--steps 2` 只跑一部分） |
| `run.py` | 110 | 一次跑完：單元測試、同一支程式裡的延遲、（`--e2e`）端到端 |
| `inowatch.py` | 51 | inotify 監看（ctypes），沒改 |
| `results/round3-run-1.txt`、`round3-run-2.txt` | | 這輪兩次 `python3 run.py` |
| `results/round3-e2e-1.txt`、`round3-e2e-2.txt` | | 這輪兩次 `python3 run.py --e2e` |
| `results/round3-real.txt` | | 接真的模型的兩次（全部五步；改 shell 後只跑第 2 步） |
| `results/round2-*`、`run-*`、`e2e-3.txt`、`turn-kernel-ops.txt` | | 前兩輪的，當歷史 |

agentd.py 比第二輪（971 行）多 600 多行：HTTP 用戶端約 200 行、收尾每一步都包起來、權限與 dir_fd 的處理、失敗的輪留下、cancel、shell 工具改成等守門 shell 回報。

## 測試與數字

重跑：

```
cd proto9/experiments/agent-sock-1202
python3 run.py            # 單元測試＋延遲，約 45 秒
python3 run.py --e2e      # 再加端到端，約 2 分鐘；不用 AOS home
python3 real.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna   # 真的模型，約 10 次問腦
```

### 單元測試（39 項，四次都全過）

- 佈局與權限：每個名字的種類與權限、`os.access` 看叫的人眼中能讀／寫／執行；工具第一行是 `#!/usr/bin/python3 -I`；四個 decl 檔與內容；description 提到每種進法、退出碼、管道的兩個限制、不含絕對路徑；夾裡不能生檔；正常停之後 `echo hello > say.in` 報 Permission denied、沒造出檔。
- 設定：沒給位址或模型名就不起，說缺哪個；`ftp://` 不收；環境變數有效、選項蓋過環境變數；`OPENAI_API_KEY` 變成 Bearer；路徑是 `/v1/chat/completions`、`stream: false`。夾是 0770 不起（不動它）；`/` 不是自己的不起。
- 工具：`say`、`ask`（參數與 stdin）、`ctl` 各指令；選項只認最前面（`say what does -h mean`、`say grep -v foo` 原句送出；`--`；不認得的選項退 2）；非 UTF-8 參數、stdin 退 2；3 MB stdin 退 1 並印 agent 的 BadRequest；從 `/`、相對路徑、symlink、讀不了的 cwd、刪掉的 cwd 叫都行；夾裡放一個 `json.py`，直接叫和 `python3 bob/ask` 都不會載入它；`history.out | head -c 10`、`| true`、`| head -n 1`（對話約 4.8 MB）都退 0、stderr 空。
- 不寫檔：7 輪加各種查詢與 `ctl cancel`，前後快照一樣，inowatch 0 事件。
- 存檔：save → kill -9（夾 0500、留著 sock 與管道）→ 重起，輪數、訊息、下一個編號都回來，送給腦的順序對；save 事件只在 `save/`；半寫的存檔暫存、半裝的 `.ask.new` 起來時刪掉；存檔壞一行就不起、說第幾行、夾的權限改回去；存檔有非 UTF-8 就不起、說第幾行、沒有 traceback；第二輪留在 bob 夾的 `saved.jsonl` 會讀、不刪，下一次存到 `save/`。
- autosave：同第二輪的各項；再加開著 autosave 時 SIGINT、SIGTERM、SIGHUP、`ctl stop` 四種停法都先存、退出碼 0、`sock` 與管道都刪了。
- 管道：同第二輪；再加超過 1 MiB 且沒換行的一段之後（多 1、5000、196608 位元組三種），下一行照收（審查探針 p4 A／A2）；`ctl.in` 收 `cancel`；agent 獨立行程問過一輪 HTTP 後閒著 2 秒 CPU 0 ns、執行緒 1 條；被當掉留下的管道、夾是 0500 時照接。
- 模型工具：同第二輪；再加 edit 非 UTF-8 檔、write 含孤立代理字元、缺參數、`timeout_s` 是 NaN 或負數，都回 `error: …` 給模型、這輪照走完；`sleep … & echo started` 不再等到逾時，回 `background` 說留下的程式被殺；`setsid` 開的兩個留下（測試自己清掉）；agent 沒多拿著 fd。
- 失敗的輪：`round_cap`、`brain_error` 都留下做過的事和說明，下一次問腦看得到。
- HTTP 腦：Content-Length、chunked、讀到關三種回覆；工具呼叫；`arguments` 是物件、沒有 `id`；content 是一串 parts；孤立代理字元；500、不是 JSON、沒有 choices、200 帶 error、連上就關、沒內容也沒工具呼叫、壞的 tool_calls → 都是 `brain_error` 而且說原因；https（用 openssl 臨時做的憑證：預設不信它 → TLS error；信了就通，chunked 也通）；連不上的埠；不回的端點 0.5 秒逾時。
- cancel：問腦時 cancel 1.5 秒內回、問的人拿到 `cancelled`、排隊的接著做；跑工具時 cancel，沒有結果的工具呼叫補一則 `error: no result …`，下一次問腦送出去的訊息就是那樣。
- 生命週期：舊 sock、`sock` 不是 socket 不碰、第二支被擋；kill -9 時 shell 的子孫 3 秒內死（含「指令的 shell 已經結束、背景程式還拿著輸出」那一刻）、之後重起正常；問腦或跑工具時對整個行程組送 SIGINT 8 次（其中一次連送兩下）都在 4 秒內退 0；SIGTERM、SIGHUP 各連送兩下也退 0；收尾時夾被 chmod 000 也退 0；stderr 的讀的人走了，問腦出錯照常回、stop 照常。

另外拿第二輪的 bobtool 換上去跑新測試，`history.out | head` 與 `-h` 那兩項會失敗；把 shell 守門改回舊的（指令一結束守門就走），kill -9 那一項會失敗。所以這幾項不是永遠會過的測試。

### 數字（第三輪；e2e-1／e2e-2，假的 HTTP 端點）

| 項目 | e2e-1 | e2e-2 |
|---|---|---|
| 一輪（2 次問腦＋1 次工具）：bob 夾的 inotify 事件 | 0 | 0 |
| 一輪：run 夾其他地方（工作夾、假端點）的事件 | 0 | 0 |
| 一輪：`/tmp`、家目錄最上層的事件（任何程式，只列出） | 0 | 0 |
| 一輪：agent 的 write_bytes | 0 | 0 |
| 一輪所花時間 | 0.062 s | 0.055 s |
| 一次 `ctl save`：bob 夾動作（inotify 事件），全在 `save/` | 1（6） | 1（6） |
| autosave 5 秒、一輪＋7 秒：存了幾次 | 1 | 1 |
| 閒著 30 秒（autosave 開著、沒新東西）：bob／run 夾其他地方／`/tmp` 與 ~ 的事件 | 0／0／0 | 0／0／0 |
| 閒著 30 秒：agent 的 CPU（schedstat） | 0 ns | 0 ns |
| 閒著 30 秒：起的程式／執行緒數／存檔／問腦次數 | 0／1／0／0 | 0／1／0／0 |
| `echo` 寫一行進 `say.in`：bob 夾事件 | 2（`MODIFY`、`CLOSE_WRITE` 在 `say.in`，是寫的人做的） | 2（同左） |
| `say.in` 寫入 → 這輪開始（n=10）中位數 | 1.23 ms（0.79～1.47） | 1.26 ms（0.83～3.34） |
| `ask` 工具，假端點（n=10）中位數 | 51.1 ms | 66.0 ms |
| `ask` socket 直接，假端點（n=50）中位數 | 5.67 ms | 6.21 ms |
| 同一個 HTTP 呼叫不經 agent（n=50）中位數 | 2.74 ms | 3.37 ms |
| `state.out` 工具（n=50） | 44.0 ms | 53.0 ms |
| `ctl state` socket 直接（n=50） | 0.56 ms | 0.49 ms |

同一支程式裡的假腦（`run.py` 的 bench，run-1／run-2）：`ask` socket 0.86／1.10 ms、`ask` 工具 47.4／46.2 ms、`state` socket 0.72／0.37 ms、`state.out` 工具 44.1／45.6 ms、`say.in` → 這輪開始 0.38／0.16 ms。

說明：

- 「run 夾其他地方」是 inotify 看 run 夾整棵（agent 夾以外還有工作夾、假端點；log 夾是量的人自己寫的，不算）。`/tmp` 和家目錄最上層也一起看，但這台別的程式（例如我自己的 shell）也會寫那裡，所以只印出來、不拿來判斷；前兩次 e2e 的第二次就因為 `/tmp` 裡我自己的 shell 的暫存檔判成失敗，之後改成這樣、重跑兩次（就是表上這兩次）。agent 自己有沒有寫檔，看它的 `/proc/PID/io` 的 write_bytes：一輪是 0。問腦改成直接走 HTTP 之後，一輪除了 socket 什麼都不寫。
- 假端點在同一台機器，所以一次問腦只要幾毫秒；`ask` socket 直接比「HTTP 呼叫本身」多約 3 毫秒（假端點是 Python 的 http.server，它自己就佔了大半）。真的模型那幾秒都是模型自己的時間。
- `say.in` 寫入 → 這輪開始從第二輪的 4～31 ms（經 aos-llm 要起子行程）降到約 1 ms：不用起行程了。
- 管道的 `MODIFY`、`CLOSE_WRITE` 是寫的人那邊的動作（Linux 寫進管道會改它的 mtime），agent 讀管道不算寫。用 `ask`／`say`／socket 送就完全沒有。
- 一次 save 的 6 個事件全在 `bob/save/`：建暫存、寫、改權限、關、改名兩個。

### 跟前兩輪比（同一種一輪：2 次問腦＋1 次工具）

| | fsm agent（早上） | 第一輪 | 第二輪 | 第三輪 |
|---|---|---|---|---|
| 一輪在 agent 自己夾裡的檔案動作 | 66 | 4 | 0 | **0** |
| 一輪在別處（第一、二輪是 llm kernel） | 76 | 94 | 93 | **0** |
| 一次 save | — | — | 1 | 1（在 `save/` 裡） |
| 閒著 30 秒寫檔 | 18 | 0 | 0 | 0 |
| 閒著 30 秒的 CPU | （沒量） | 0 ns | 0 ns | 0 ns |
| 一次問腦起的程式 | — | 1（aos-llm） | 1（aos-llm） | **0** |

### 接真的模型（`results/round3-real.txt`）

localhost:4000，chatgpt-gpt-6-luna，沒有 API key。

| 步驟 | 過了嗎 | 時間 | 問腦次數 | 模型的回答 |
|---|---|---|---|---|
| 1 直接問（「Reply with exactly one word: pong」） | 過 | 1.10 s | 1 | `pong` |
| 2 要 shell 跑 `uname -r` | 過 | 4.58 s | 2 | `6.6.114.1-microsoft-standard-WSL2`（用了 shell） |
| 3 write 建 note.txt 再 read | 過 | 4.10 s | 3 | `hello from bob`（用了 write、read；檔案內容對） |
| 4 save → kill -9 → 重起 → 問剛才 `uname -r` 印了什麼 | 過 | 1.63 s | 1 | `6.6.114.1-microsoft-standard-WSL2`（讀回 3 輪 12 則） |
| 5a 叫它寫長文，1 秒後 `ctl cancel` | 過 | 0.00 s | 1 | 問的人拿到 `cancelled`；對話留下說明 |
| 5b 再叫它寫長文，1 秒後 `ctl stop` | 過 | 0.05 s | 1 | 退出碼 0；問的人拿到 `stopped` |
| 2（改了 shell 工具之後再跑一次） | 過 | 3.96 s | 2 | `6.6.114.1-microsoft-standard-WSL2`（用了 shell） |

端點回的訊息只有 `content`、`role`（要工具時是 `content: null` 加 `tool_calls`），`finish_reason` 是 `stop`，`tool_calls` 的 `id` 是 `call_…`、`arguments` 是 JSON 字串。沒碰到 content parts、物件形式的 arguments 這些，但程式都有處理（單元測試有驗）。

## 審查的問題，修前修後

探針是審查留下的 `~/.aos/scratch/review-agent-sock-1202/`。修前在第二輪的程式上跑（`round3/before/`）；修後的探針把假 aos-llm 換成 `fakellm.py`（`round3/after/`，h.py 和 p10 改過，其他只換關鍵字和存檔路徑）。

| | 修前 | 修後 | 對應的單元測試 |
|---|---|---|---|
| H1 Ctrl-C 在問腦時（p10） | 20 次有 15 次卡住不退（再按一次也不退） | 40 次（一半在問腦、一半在跑 shell）0 次卡住 | `test_signals_during_model_call_and_tool_always_exit` |
| H1 收尾（p7 d：收尾時夾 chmod 000） | 卡住不退，第二個 SIGTERM 也不退 | 4 秒內退，`sock` 也刪了（改用 dir_fd 做） | `test_shutdown_completes_when_dir_is_unreachable` |
| H1 兩個 SIGTERM 隔 10 ms（p7 f） | 退出碼 -15 | 0 | 同上 signals 那項 |
| H2 孤立代理字元（p1） | 之後 dump、save 都不回，stop 卡住；模型回的話裡有就每一輪都 `internal_error` | 換成替代字；dump、save、stop、之後的輪都正常 | `test_surrogate_in_request_text`、`test_reply_shapes`（SURR）、`test_jline_cannot_raise` |
| H3 stderr 壞掉（p2） | 問腦出錯那輪卡住、之後的話都不做、stop 不回 | 照常回 `brain_error`，之後照做，stop 正常退 | `test_broken_stderr` |
| M1 edit 非 UTF-8、write 怪內容（p3） | 整輪 `internal_error`，這輪做的都忘了 | 回 `error: …` 給模型，這輪照走 | `test_shell_read_write_edit` |
| M2 `-h`／`-v` 被吃掉（p5） | `say what does -h mean` 印用法、沒送；`say grep -v foo` 送成 `grep foo` | 原句送出；只認最前面的選項；有 `--` | `test_tool_arguments_and_input` |
| M3 超長無換行之後的下一行（p4 A／A2） | 下一行被丟掉（A 只收到第二行；A2 什麼都沒收到） | 都收到 | `test_over_long_line_without_newline_does_not_eat_the_next` |
| M4 SIGHUP（p2 C） | 被直接殺掉：退出碼 -1，沒存、`sock` 和管道留著 | 跟 SIGTERM 一樣：退 0、先存、都刪了 | `test_autosave_option_and_saved_on_every_clean_stop` |
| M5 `server &`（p3） | `sleep 31337 & echo started` 等到逾時 3 秒，回成逾時 | 0.3 秒回，exit 0，留下的程式被殺 | `test_shell_timeout_cap_fifo_and_background` |
| M6 沒內容也沒工具呼叫、content 是 list（p3） | 回空答案；list 原樣存、`ask` 工具 traceback | 前者 `brain_error`；後者接成字串 | `test_reply_shapes` |
| M7／M8 權限 | 存檔給大家看；夾能寫 | 見上面「全部只給主人」 | `test_layout_and_permissions` |
| 小：`history.out \| head`（p5） | 退 4（或 120）、印「connection broke」 | 退 0、不印 | `test_out_tools_and_closed_stdout` |
| 小：非 UTF-8 參數／stdin、讀不了的 cwd、超大 stdin（p5） | traceback 退 1；讀不了的 cwd traceback；超大 stdin 退 4 | 退 2 一行訊息；照常可用；退 1 印 agent 的 BadRequest | `test_tool_arguments_and_input`、`test_tools_from_odd_places` |
| 小：`[` × 200000（p5） | agent 那條連線 RecursionError、什麼都沒回 | BadRequest | `test_malformed_requests_and_idle_connections` |
| 小：`timeout_s` 是 NaN、負數（p3） | 「killed after nan s」 | 用預設 | `test_shell_read_write_edit` |
| 小：連上不送（p7 b 的 early 連線） | 一直佔著 | 30 秒關（測試用 0.5 秒） | `test_malformed_requests_and_idle_connections` |
| 小：`setsid` 的背景程式拿著輸出（p3） | 等到逾時，agent 多拿 4 個 fd | 0.3 秒回，fd 沒多 | `test_shell_timeout_cap_fifo_and_background` |
| 小：kill -9 時「`sleep 1000 &` 沒 wait」留下的程式（p3 最後一段） | 3 秒後還活著 | 指令照常 0.3 秒回、留下的被殺；就算 kill -9 剛好落在這 0.3 秒裡也一起死 | `test_sigkill_leaves_no_child` |

修後的 p7 c（200 個連上就走的 ask）一開始因為 listen backlog 100 不夠而連不上（探針自己那邊拿到 EAGAIN），backlog 改成 511 後過了。p7 e（跑著時把夾改名）修前 `ctl save` 失敗，修後成功（存檔改用 dir_fd）。

## 【擬】（brief 沒說、我自己定的，請看）

這輪 brief 定掉的就從這裡拿掉了：第二輪的 5（失敗的輪不留）、17（存檔放 bob 夾、0444）、27 的一半（agent 停著時寫管道會造出普通檔）、33（守門 shell 的寫法）都改了，改過的寫在下面。brief 自己標【擬】的（`--llm-timeout` 預設 300、讀舊存檔、各個權限、連線 30 秒、shell 收尾、失敗的輪留下、`ctl cancel`）也列在這裡，讓你一起看。

**起法與結構**

1. 起法是 `agentd.py --dir DIR [選項]`，前景跑，log 寫 stderr（只有起、停、讀回、失敗的輪、存檔失敗、管道問題幾行），不自己變背景。寫 stderr 失敗就算了，不會讓 agent 出事；但 stderr 如果是一條塞滿沒人讀的管道，寫的那一下會卡住（沒改成不阻塞，因為那會改到別人共用的終端機設定）。
2. 用 asyncio、一條執行緒。問腦是 HTTP，在這條執行緒裡做；shell 是子行程。等它們時 socket、管道照樣處理。
3. 「已經有人在跑」用 flock 鎖 bob 資料夾本身判斷，不另外放鎖檔。拿到鎖時，留下來的 `sock` 一定是死掉的那支的，直接刪；`sock` 不是 socket 就不碰、報錯。
4. `sock` 綁的時候先把 umask 設成 177，不會有一瞬間是開的。listen backlog 511。
5. 輪數上限預設 8 次問腦；到了還在要工具就讓這輪失敗（`round_cap`）。腦回錯就讓這輪失敗（`brain_error`），不重試。
6. 送給腦的是：系統提示＋全部結束了的輪＋這一輪。不壓縮、不截短。
7. 模型工具：`shell`、`read`、`write`、`edit`。`shell` 用 `/bin/sh -c`、在 ws 跑、自己一個行程組、預設 60 秒、每個輸出留 64 KiB；`read`／`write`／`edit` 只認一般檔、相對 ws、不限範圍；`edit` 只改 UTF-8 檔。任何工具出錯都回 `error: …` 給模型，不讓整輪失敗。參數是空字串當成 `{}`。
8. 工具是 `bobtool.py` 的抄本，改 `TOOL` 那行；第一行換成 `#!<agent 用的 python> -I`（路徑有空白就留 `#!/usr/bin/env python3`）。被直接用 `python3 bob/ask` 跑時，工具第一件事把 `sys.path[0]` 拿掉。每次起來時內容或權限不一樣才重寫（O_EXCL|O_NOFOLLOW 寫暫存檔再改名，只在起來時）；上次留下的 `.X.new` 起來時刪掉。
9. 多一個 `--brain echo`，給人試用；單元測試用 `FakeBrain`。
10. 叫 `ask` 的人中途斷線，那一輪照樣做完、留在記憶體，答案沒人收。
11. 第一輪留下的檔（`history.jsonl`、`state`、`stop` 兩支舊工具）起來時不刪，也不讀。
12. 收尾完、程式要退出時，再來的 SIGINT／SIGTERM／SIGHUP 不理。

**socket 與工具**

13. socket 上只有三種 op：`say`、`ask`、`ctl`（帶 `cmd` 字串，跟 `ctl` 工具的參數、`ctl.in` 的一行同一種寫法，同一個函數解析）。
14. `dump` 在 socket 上一行一則 `{"dump": {...}}`，最後一行 `ok`；工具把 `dump` 裡面那個物件印成一行 JSON。只印結束了的輪，正在做的那輪不印。
15. `ctl` 各指令印的字：`save` → `saved N turns to save/saved.jsonl (B bytes)`；`autosave` → `autosave every N s (...)`／`autosave off`；`cancel` → `cancelled turn N`／`no turn in progress; nothing cancelled`；`stop` → `stopped`（有先存就加 `(saved first)`）；`state` → 一行 JSON；`dump` → JSONL。讀的人先關（`| head`）安靜退 0。
16. 編號接著存檔裡的 `next_id` 往下編。沒存就重起，編號可能跟丟掉的那些重複。
17. 工具的選項只認最前面的；不認得的選項退 2，叫人用 `--`。所以 `ask -5 度冷嗎` 要寫成 `ask -- -5 度冷嗎`。
18. 工具的退出碼多一個 5（自己這邊的問題），130 是 Ctrl-C。非 UTF-8 的參數或 stdin 算用法錯（2）。
19. 送的東西超過 1 MiB：工具照送，agent 回 BadRequest 後關掉，工具讀到那一行印出來、退 1（unix socket 關了之後，已經送來的回覆還讀得到）。
20. 連上 30 秒沒送一行就關（brief 的【擬】）。
21. `ctl state` 多了 `failed_turns`、`brain`（位址、模型、問了幾次、錯幾次、最後的錯、最後一次幾秒、`finish_reason`、回的訊息有哪些欄位）。`spawned` 現在只算 shell。

**HTTP 腦**

22. `--llm-timeout` 預設 300 秒（brief 的【擬】），算整個呼叫：連線、送出、等回覆、讀完。
23. 送的內容只有 `model`、`messages`、`tools`、`stream: false`；沒有 temperature 這些。標頭：`Host`、`User-Agent: agentd`、`Content-Type`、`Accept`、`Accept-Encoding: identity`、`Connection: close`、`Content-Length`，有鑰匙再加 `Authorization`。每次問腦開一條新連線，不重用。
24. 主機名：IP 直接用；`localhost` 依序試 127.0.0.1、::1（第一個連不上才試下一個；TLS 錯就不試下一個）；其他名字在 agent 那條執行緒裡同步查 DNS（不開執行緒池）。DNS 慢的話，那一下 agent 不回 socket。
25. https 用系統預設的 CA，一定驗憑證，沒有關掉驗證的選項。
26. 回覆最大 64 MiB，標頭最多 64 KiB、200 行。1xx 回覆略過。
27. 回的訊息怎麼收：`content` 是 list 就把 text 的部分接起來；`content` 空但有 `refusal` 就用 `refusal`；`arguments` 是物件就轉成 JSON 字串；`tool_calls` 沒有 `id` 就自己編一個 `call_<輪>_<第幾次>_<第幾個>`；只留 `role`、`content`、`tool_calls`，其他欄位丟掉（不送回去）。`content` 是空字串又沒有工具呼叫也算「沒內容」，是 `brain_error`。
28. 錯誤訊息的寫法：`HTTP 500 from <url>: <error.message 或回覆前 200 字>`、`reply from <url> is not a JSON object: …`、`… has no choices[0].message[: error.message]`、`connection refused by host:port (is the endpoint running?)`、`no reply from <url> within N s`、`TLS error talking to <url>: …`。

**孤立代理字元**

29. 進門的地方（socket 的 text、模型的回覆、模型給的工具參數、讀回的存檔）一律把孤立代理字元換成替代字（一個換成三個 U+FFFD）。編 JSON 的函數就算還是遇到，也改用 ASCII 跳脫，不會丟例外。

**失敗、取消的輪**

30. 失敗（`brain_error`、`round_cap`、`internal_error`）、`cancelled`、`stopped` 的輪都留在對話裡（brief 的【擬】）：先把還沒有結果的工具呼叫補一則 `error: no result: the turn ended before this call finished (it may have started)`（端點規定每個 tool_call 都要有結果），再加一則 assistant 訊息 `[agentd] Turn N ended without an answer: <status>: <原因>. The messages above in this turn are what happened before that.`。用 assistant 不用 system，是因為對話中間的 system 訊息各家端點收法不一；放在 assistant 也讓 user／assistant 交替不亂。這輪算一輪（`turns` 加 1、`failed_turns` 加 1），算有新東西（autosave 會存）。問的人照樣拿到 `ok: false`。
31. `ctl cancel`（brief 的【擬】）：只停目前這輪，排隊的接著做；回覆最多等 5 秒等那輪真的停下；沒有在做的輪就回 `idle`、`ok: true`。`ctl.in` 也收 `cancel`。剛好在 cancel 生效前做完的，回覆會說 `ended (done) before the cancel took effect`。

**存檔**

32. 存檔在 `save/saved.jsonl`，0400；`save/` 是 0700，起來時就建（空的，存過才有檔）。格式見上面。存的設定只有 `autosave`。
33. 寫法：先刪舊的暫存檔 `save/.saved.jsonl.tmp`，O_EXCL|O_NOFOLLOW 開新的、寫完、fsync、改 0400、改名、再 fsync `save/`。當掉時舊檔不受影響；起來時看到暫存檔就刪。全部用 dir_fd 做，所以跑著時夾被改名也存得了。
34. `save/` 沒有存檔、bob 夾裡有第二輪的 `saved.jsonl`，就讀那個（brief 的【擬】），不刪；下一次存到 `save/`。
35. 存檔讀不懂（不是 JSON、不是 UTF-8、第一行不對、空的）就不起，訊息帶第幾行，叫人自己搬走；夾的權限改回原樣。
36. 手動 `save` 不管有沒有新東西都寫。save 在 agent 的那條執行緒裡同步做（含兩次 fsync）。

**autosave**

37. 「有新東西」只算結束了的輪（含失敗、取消的）。改 autosave 設定不算。
38. 計時：從乾淨變成有新東西的那一刻起，排一個 N 秒的計時器；到了就存。乾淨的時候一個計時器都沒有。手動 save 會把等著的計時器取消。存失敗就記 `save_errors`、N 秒後再試。
39. 秒數收任何 > 0 的數；`--autosave SECONDS|off`。有給就蓋過存檔裡的設定；沒給就照存檔，存檔也沒有就是關。
40. 開著 autosave 時，正常停（`ctl stop`、`ctl.in` 的 stop、SIGINT、SIGTERM、SIGHUP）如果有新東西會先存一次；沒開就什麼都不存。這輪測試四種都驗了。

**權限與夾（brief 定了數字，下面是我補的）**

41. 夾本身擺好後 0500，停下後也留 0500。只在起來、停下時改 0700。起來失敗就改回原本的權限。
42. `.aos` 底下每一層資料夾都是 0500（起來寫 decl 時暫時 0700）。
43. 既有的夾是 0755 也收（只擋別人能寫的），起來後變 0500，別人就讀不到了。
44. 收尾時用起來時開著的 dir_fd 刪 `sock` 和管道，所以夾被 chmod 000 或被改名，照樣刪得掉。

**管道（`say.in`、`ctl.in`）**

45. 權限 0200。agent 先用 0600 建、自己用 O_RDWR 開著、fstat 確認是自己的管道，再用 fchmod 改成 0200。
46. 上次當掉留下的管道照用（改回 0600 開、再改 0200），不刪了重建：卡在 open 等著寫的人，agent 一起來就寫得進去。同名的東西不是管道就不起、不動它（夾不能寫之後，這只有主人自己改過權限才會發生）。
47. 一行一則，`\n` 分。空白行略過。用 UTF-8 解，壞位元組換成替代字。一行最長 1 MiB，超過的整行丟掉、記一筆。
48. 最後一段沒有換行時，安靜 1 秒後當成一整行收下。超過 1 MiB 的那一行如果一直沒有換行，安靜 1 秒後也算它結束了，之後的照收（M3 的修法）。所以寫的人在一行中間停超過 1 秒，那一行會被切成兩則（description 有寫）。
49. 兩個人同時寫超過 4096 位元組的行會混在一起（Linux 只保證 4096 以內一次寫完不被插隊；description 有寫）。
50. `ctl.in` 收 `save`、`autosave N|off`、`cancel`、`stop`；`dump`、`state` 擋下（記 `refused`），不認得的記 `bad`。agent 停下中時 `say.in` 進來的話丟掉、記 `bad`。

**子行程**

51. 用 ctypes 叫 `prctl(PR_SET_PDEATHSIG, SIGTERM)`，放在 preexec 裡；agent 死了（含 kill -9），shell 的守門程式收到 SIGTERM。
52. shell 工具的守門：`trap "kill -KILL 0" TERM HUP; /bin/sh -c "$1" 3>&- & wait $!; echo $? >&3; exec 3>&- 1>&- 2>&-; while :; do sleep 3600 & wait $!; done`。指令的 shell 結束後，守門把退出碼寫到 fd 3、放掉輸出管道、留著等 agent 殺。agent 收到退出碼後最多再等 0.3 秒讓輸出收完，然後殺整個行程組（含守門）。守門一直活到這時，所以 agent 不管哪一刻被 kill -9，整組都會死。代價：每次多一個 sh 和一個 sleep 行程；用了 preexec，Python 不能走 vfork，起一次慢一點。
53. shell 指令結束時還留著的背景程式：殺掉（brief 的【擬】，我選殺）。理由：一次工具呼叫做完就該收乾淨；不殺的話，agent 被 kill -9 時那些程式就沒人管了，跟「子行程跟著死」矛盾。被殺時結果多一個 `background` 欄位告訴模型。要留著跑的，模型得自己用 `setsid … &`（會脫離行程組，agent 不管它，也不會跟著 agent 死）。`nohup` 不夠，還是會被殺。

**description**

54. `description` 不寫絕對路徑，內容依序：一句話是什麼、「沒叫就不寫、沒存當掉全沒」、夾不能寫、五支工具與退出碼與 `ctl` 的每個指令、兩個管道（含兩個限制、agent 沒在跑時會怎樣）、`sock` 的格式與例子、30 秒的限制、存檔格式、失敗的輪留下說明。`name` 預設是夾名。

## 沒驗到、做不到的

- 真的模型只接過 localhost:4000 這一個（chatgpt-gpt-6-luna），沒試 https 的真端點、沒試要 API key 的端點；https 只在單元測試裡用臨時憑證驗過。
- 真的模型沒試「跑工具時 cancel」留下的形狀（tool_calls 後面接 `error: no result` 再接 agentd 說明）送回去會不會被收；照 OpenAI 的規則是合法的，單元測試只驗了假端點。
- 主機名不是 IP、也不是 localhost 時，DNS 是同步查的；DNS 很慢時那一下 agent 不回 socket。沒量。
- 每次問腦都開新連線，沒有 keep-alive。對 localhost 沒差；遠端 https 每次多一次 TLS 交握。
- kill -9 時，用 `setsid` 脫離行程組的程式不會死。
- stderr 是一條塞滿沒人讀的管道時，寫 log 那一下會卡住。
- 存檔沒有版本遷移；對話不壓縮，每次 save 整份重寫。
- 管道沒有回覆；寫管道會改管道的 mtime（核心做的），所以「不寫檔」只對 `ask`／`say`／socket 成立。
- 只在公司這台（WSL2，Linux 6.6，`/bin/sh` 是 dash，Python 3.12.3）跑過；家機沒跑。PDEATHSIG、pidfd 以外的部分沒用到 Linux 特有的東西，但整體只在 Linux 上試過。
- 沒有審查（第二輪的審查是這輪修的依據，這輪本身沒審）。

## 照規範做時卡到的地方（給規範的回饋）

前兩輪寫的照舊有效（socket 能 connect 不能 `>>`、能執行一定能讀、工具其實是投遞的另一個入口、`.in`／`.out` 名字與權限是兩件事、`cat history.out` 印的是程式）。這輪多看到的：

1. **第 2 條沒說資料夾。** bob 夾現在是 `dr-x------`。照第 2 條「看的順序：有執行就看執行」，資料夾會被讀成工具；但資料夾的 x 是「能進去」。建議寫明第 2 條只看資料夾以外的東西，資料夾的 x 不算工具。
2. **第 3 條「個體可以把自己的資料夾擺成不能寫來擋」做得到，也有用**：`echo x > bob/say.in` 變成大聲失敗。代價是個體自己要在起來、停下時改權限，而且當掉之後留下的管道還在，寫的人是卡住（不是失敗）。主人自己隨時能改回去，所以擋的是不小心，不是故意。
3. **全部只給主人之後**，照第 2 條【擬】「照叫的人自己看到的權限算」，別的帳號看 bob 夾什麼都不能用，連 description 都讀不到。這是我們要的，但概念裡「給你看的」那一類在別人眼中就沒了；如果之後要讓別的帳號用，得另外定 group 的權限。
4. **proto9 spec 第 44 條**最後一句「現在照這條做的程式：還沒有」已經過時：這輪的 agent-sock-1202 擺了 `aos/util/suffix/in`、`out`（內容見上面）。這個夾以外我沒動，要請你或主線改。
5. 第 44 條說 `.out`「只能執行」；照第 2 條，能執行的一定也能讀（腳本），這隻的 `.out` 是 `-r-x------`。不衝突，但「只能執行」讀起來像 `--x`。
