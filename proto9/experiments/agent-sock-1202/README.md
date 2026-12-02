公司小實驗（12-02，eca-aos 派 opus，第二輪）：一隻最小的常駐 agent——一支 Python 程式住在一個資料夾裡（`bob/`）。第二輪照使用者後來定的改：**預設什麼檔都不寫**（對話也放記憶體），`ctl save` 才寫、設了 autosave 才定期寫；`ctl` 一支工具收 `save`／`dump`／`autosave`／`state`／`stop`；加兩個只能寫的具名管道 `say.in`、`ctl.in`；加兩支印東西的工具 `history.out`、`state.out`；agent 被 kill -9 時子行程跟著死。一輪（2 次問腦＋1 次工具）在 bob 夾 0 個檔案動作，一次 save 1 個，autosave 開著閒置 30 秒 0 個、CPU 0 ns。30 項單元測試全過，經真的 aos-llm 與假腦 kernel 的端到端也跑通兩次。狀態：做了、有測試、沒審、沒 commit。

# agent-sock-1202

← [proto9](../../README.md)｜為什麼做：[fsm-agent寫檔量測與常駐化-1202](../../../proto8/thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)（使用者選 A；第二輪照「預設都不寫檔」到 `.out` 那幾節）｜照的概念與規範：頂層 [concept](../../../spec/concept.md)、[spec](../../../spec/README.md) 第 2、3 條；[proto9 spec](../../spec/README.md) 第 7、8 條

這個夾以外的檔都沒動。沒 commit、沒 `git add`、沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent，也沒送請求給活的 llm kernel。暫存都在 `~/.aos/scratch/agent-sock-1202/`。第一輪是 commit 9a6c6c6b3。

## 先講結論

- **預設不寫檔做到了。** 起來時擺好 `sock`、兩個管道、五支工具、`.aos/decl` 之後，問幾輪都不會動 bob 夾：單元測試問 7 輪（含工具呼叫、`say`、`ctl state`、`ctl dump`、`history.out`、`state.out`），前後比對每個檔的名字、大小、mtime、inode 都一樣，inotify 一個事件都沒有。端到端一輪（2 次問腦＋1 次工具）bob 夾 0 個事件。
- **後果要講清楚：沒 save 過就當掉，整段對話都沒了。** 正常 `ctl stop` 也一樣：沒開 autosave 就不存。開了 autosave 時，正常停會先存一次（【擬】）。
- `ctl save` 一次＝bob 夾 1 個動作（暫存檔寫好、fsync、改名蓋過 `saved.jsonl`；inotify 看到 6 個事件）。重起時讀回來接著聊。
- autosave 只在有新東西時寫：一輪之後寫 1 次，之後閒著 30 秒 0 次、CPU 0 ns、沒有計時器。連著三輪擠在同一段時間只寫 1 次。
- `echo hello > bob/say.in` 能送話、`echo save > bob/ctl.in` 能下指令。一次寫好幾行就是好幾則。要回覆的 `dump`、`state` 從管道送會被擋下，`ctl state` 裡看得到擋了幾次、最後一次是什麼。
- `bob/history.out >> history.jsonl` 從哪個 cwd 跑都行，跟 `ctl dump` 印的一樣。
- agent 被 kill -9：在等的 `aos-llm` 子行程收到 SIGTERM（它會撤信），shell 工具連背景子行程整組殺掉。測試裡 3 秒內全沒了。
- **跟早上的 fsm agent、第一輪比**（同一種一輪：2 次問腦＋1 次工具）：

| | fsm agent（早上） | 第一輪 | 第二輪 |
|---|---|---|---|
| 一輪在 agent 自己夾裡的檔案動作 | 66 | 4（附加 `history.jsonl`） | **0** |
| 一輪在 llm kernel 那邊 | 76 | 94 | 93 |
| 一輪合計 | 約 145 | 約 98 | **約 93** |
| 一次 save | — | — | 1（6 個 inotify 事件） |
| 閒著 30 秒寫檔 | 18（hook） | 0 | **0**（autosave 開著也是 0） |
| 閒著起的程式 | 每秒 2.5 支 | 0 | 0 |
| 閒著 30 秒的 CPU | （沒量） | 0 ns | **0 ns**（兩個管道開著） |

- 剩下的大頭全在 kernel 那邊（每次問腦約 47），要再減還是「給 kernel 開 socket」那一步。
- 延遲沒變：經 aos-llm＋假腦 kernel 一次 `ask` 中位數 1.32～1.34 秒，跟直接 `aos-llm ask` 的 1.30～1.32 秒差不多；socket 直接問 0.6～0.7 ms；工具 46～57 ms（起 python3）。`say.in` 寫進去到這輪開始：同一支程式裡 0.19～0.24 ms；經真的 aos-llm 中位數 5～6 ms（最慢一次 31 ms），多的是起 aos-llm 子行程（fork 時 agent 不回 socket，見下）。

## 怎麼用

```
python3 agentd.py --dir ~/bob --kernel $AOS_LLM_KERNEL --endpoint CODE    # 前景跑；Ctrl-C 或 bob/ctl stop 收
python3 agentd.py --dir /tmp/bob --brain echo                              # 不問腦，回 "echo: ..."，試用
python3 agentd.py --dir ~/bob --autosave 60 ...                            # 起來就開 autosave
~/bob/ask "list the files here"      # 等答案、印出來
~/bob/say "do this later"            # 印編號就回
echo "do this later" > ~/bob/say.in  # 同上，不回東西
~/bob/ctl save                       # 存檔（saved.jsonl）
~/bob/ctl dump > x.jsonl             # 對話印出來，自己導去哪
~/bob/history.out >> history.jsonl   # 同 ctl dump
~/bob/ctl autosave 60                # 有新東西時每 60 秒存；ctl autosave off 關
echo save > ~/bob/ctl.in             # 管道下指令；dump、state 會被擋
~/bob/ctl state                      # 一行 JSON；同 bob/state.out
~/bob/ctl stop
printf '{"op":"ctl","cmd":"state"}\n' | nc -U ~/bob/sock                  # 沒有工具也行
```

其他選項：`--name`、`--ws`（模型工具的工作夾，預設是起它時的 cwd）、`--aos-llm`、`--system`（系統提示檔）、`--max-rounds`（預設 8）、`--shell-timeout`（預設 60 秒）、`--output-cap`（預設 65536）。`python3 agentd.py -h` 有全部。

### bob 夾裡有什麼

```
bob/
├── sock          srw-------  投遞目標（connect；請求與回覆在同一條連線）
├── say.in        p-w-------  投遞目標（具名管道，只能寫，不回）
├── ctl.in        p-w-------  投遞目標（具名管道，只能寫，不回）
├── say  ask  ctl           -r-xr-xr-x  工具
├── history.out  state.out  -r-xr-xr-x  印東西的工具
├── .aos/decl/aos/{name,description}  -r--r--r--
└── saved.jsonl   -r--r--r--  只在 save 之後才有
```

`sock`、兩個管道在正常停的時候刪掉；被 kill -9 時會留著，下次起來處理（見【擬】）。

### socket 上的格式

- 一條連線一個請求。送一行 JSON：`{"op": "say"|"ask", "text": "..."}` 或 `{"op": "ctl", "cmd": "save"|"dump"|"state"|"stop"|"autosave 30"|"autosave off"}`。
- 回的每一行都是 JSON 物件。有 `event` 的是進度（`queued`、`started`、`tool`）；有 `dump` 的是對話的一行；最後一行有 `ok` 和 `status`，然後 agent 關掉連線。
- `say` → `{"ok": true, "status": "queued", "id": 2, "position": 0}`
- `ask` → 先 `{"event": "queued", ...}`，最後 `{"ok": true, "status": "done", "id": 3, "answer": "..."}`；失敗是 `{"ok": false, "status": "round_cap"|"brain_error"|"stopped"|"internal_error", ...}`
- `ctl save` → `{"ok": true, "status": "saved", "file": "saved.jsonl", "turns", "bytes", "text"}`；寫不進去是 `save_failed`
- `ctl dump` → 每行 `{"dump": {"turn", "at", "msg"}}`，最後 `{"ok": true, "status": "done", "lines": N}`
- `ctl autosave N|off` → `{"ok": true, "status": "ok", "autosave": N|null, "text"}`
- `ctl state` → `{"ok": true, "stage": "idle"|"thinking"|"tool", "tool", "current", "since", "queue", "waiting", "turns", "messages", "next_id", "spawned", "autosave", "dirty", "saved_at", "saves", "autosaves", "save_errors", "pipes": {"say.in", "ctl.in", "refused", "bad", "last_problem"}, "pid", ...}`
- `ctl stop` → `{"ok": true, "status": "stopped", "dropped": [編號...], "saved": true|false}`
- 壞掉的請求（不是 JSON、不是物件、不認得的 op 或 cmd、沒 text、空行、超過 1 MiB）回 `{"ok": false, "status": "error", "error": "BadRequest", "msg": ...}`，agent 照常。第一輪的 `{"op": "state"}`、`{"op": "stop"}` 現在也算壞請求。

### 存檔格式（`saved.jsonl`）

第一行是設定：`{"aos_agent_save": 1, "name", "saved_at", "next_id", "turns", "autosave"}`。後面一行一則訊息：`{"turn", "at", "msg"}`（`msg` 是 OpenAI 形狀）。只有做完的輪。`ctl dump` 印的就是後面那些行，沒有第一行。

### 工具的退出碼

0 好；1 agent 回了錯（例 `round_cap`、`stopped`、不認得的 ctl 指令）；2 用法錯；3 連不上（沒在跑、留下的舊 sock、沒權限）；4 連線在答案之前斷了（agent 死了或停了，那句話可能掉了）。

## 夾裡有什麼

| 檔 | 行數 | 是什麼 |
|---|---|---|
| `agentd.py` | 971 | agent 本身：起夾、上鎖、裝工具與 decl、讀回存檔、管道、socket 迴圈、排隊、問腦（兩種腦）、四個模型工具、save／autosave、收尾 |
| `bobtool.py` | 126 | 工具的樣板；agentd 起來時抄成 `say`、`ask`、`ctl`、`history.out`、`state.out`（只改 `TOOL` 那行），權限 0555 |
| `test_agentd.py` | 819 | 30 項單元測試（假腦在同一支程式裡；另有幾項用一支假的 aos-llm 起獨立行程） |
| `e2e.py` | 270 | 端到端：起拋棄式的 llm daemon＋假腦 kernel，經真的 aos-llm 跑 agent；量一輪、一次 save、autosave、閒置、`say.in` 延遲 |
| `run.py` | 104 | 一次跑完：單元測試、同一支程式裡的延遲、（`--e2e`）端到端 |
| `inowatch.py` | 51 | inotify 監看（ctypes），沒改 |
| `results/round2-run-1.txt`、`round2-run-2.txt` | | 第二輪兩次 `python3 run.py --e2e` 的完整輸出（家目錄換成 `~`） |
| `results/run-1.txt`、`run-2.txt`、`e2e-3.txt`、`turn-kernel-ops.txt` | | 第一輪留下的，當歷史 |

agentd.py 比第一輪多 300 多行：`description` 長了（每種進法都寫）、管道一個類別、save／autosave、`ctl` 分派、子行程跟著死。

## 測試與數字

重跑：

```
cd proto9/experiments/agent-sock-1202
python3 run.py            # 單元測試＋延遲，約 30 秒
python3 run.py --e2e      # 再加端到端，約 2.5 分鐘；要先有 ~/.aos/scratch/agent-sock-1202/home
```

端到端用的 AOS home 跟第一輪同一份（早上 `~/.aos/scratch/fsm-writes-1202/home/` 的抄本）。llm daemon 用 aos-daemon 起、`interval_ms` 300，kernel 用 `py/tools/aos/kernel_llm`，endpoint 函數是 `py/tools/base/llm_fake`。假腦劇本：訊息含 `NOTOOL` 答 `plain answer`；含 `RUNTOOL` 就要 `shell` 跑 `echo tool-ran`，結果回去後再答。所以「一輪 2 次問腦＋1 次工具」是真的走兩次 aos-llm。

### 單元測試（30 項，兩次都全過）

- 佈局與權限：每個名字的種類與權限（工具 0555 一般檔、`sock` 0600 socket、管道 0200 FIFO、decl 0444、`.aos` 夾 0755、`saved.jsonl` 0444），並用 `os.access` 看叫的人眼中「能讀／能寫／能執行」；description 提到每種進法、「沒叫就不寫」、「沒存就全沒」、不含絕對路徑；正常停之後 `sock` 與管道不在。
- 工具：`say`、`ask`（參數與 stdin）、`ctl state／dump／autosave／stop`、`ctl` 沒指令退 2、壞指令退 1；`history.out >> 檔` 從 `/` 跑兩次、跟 `ctl dump` 一樣；`history.out | head` 不報錯；從別的 cwd、相對路徑、symlink 叫；沒在跑時退 3。
- **不寫檔**：7 輪（3 輪各 2 次問腦＋2 次工具）加各種查詢，前後快照（名字＋種類＋權限＋大小＋mtime＋inode）一樣，inowatch 0 個事件。
- **存檔**：save → kill -9 → 重起，輪數、訊息、下一個編號都回來，送給腦的是存過的那兩輪＋新的一句；save 之後沒存的那輪不見。沒 save → kill -9 → 重起是空的；沒開 autosave 時正常停也不存。存到一半的暫存檔起來時刪掉；存檔壞了就不起、說第幾行。
- **autosave**：乾淨時沒有計時器、不寫；一輪之後寫 1 次；之後 5 個週期 inowatch 0 事件；三輪擠在一個週期只寫 1 次；`autosave off` 之後不寫；手動 save 會把等著的計時器取消；開著 autosave 正常停會先存；設定跟著存檔回來；`--autosave` 蓋過存檔裡的設定；`--autosave -3` 用法錯。
- **管道**：一次寫 4 行（含空行）→ 3 則；`echo >` 與 `echo >>` 都行；開了就關的寫入者不會讓 agent 空轉；非 ASCII；沒換行的一段等 1 秒後收下；超過 1 MiB 的一行丟掉、記在 `bad`；`ctl.in` 一次寫 `autosave 60`、`dump`、`state`、`bogus`、`save` → 設定、存檔都生效，擋 2、壞 1；`ctl.in` 送 `stop` 會停。兩個管道開著，獨立行程閒著 2 秒 CPU 0 ns。
- **留下的管道**：上次當掉留下的 `say.in`，有人卡在 open 等著寫；起來後那人寫得進去、那句變成一輪、權限改回 0200。名字被一般檔佔了（停的時候有人 `echo save > ctl.in`）就不起、那個檔不動。
- **kill -9 不留子行程**：`aos-llm` 在等的時候 kill -9 agent，它 3 秒內死；shell 工具跑 `sleep 300 & sleep 301` 時 kill -9 agent，兩個 sleep 3 秒內死；最後沒有任何行程的命令列提到測試夾。
- 第一輪就有的照留：回覆走同一條連線；三個同時 ask 照順序；慢的腦在想時 state 0.2 秒內答；壞請求；工具迴圈；shell 超時、截斷、FIFO 不卡；輪數上限（失敗的輪不留）；腦回錯；壞回覆；舊 sock；`sock` 不是 socket 不碰；第二支被擋；經 aos-llm 的後端；stop 中斷這輪丟掉排隊的；SIGTERM。

### 數字（第二輪；run-1／run-2）

| 項目 | run-1 | run-2 |
|---|---|---|
| 一輪（2 次問腦＋1 次工具）：bob 夾的 inotify 事件 | 0 | 0 |
| 一輪：kernel 夾的檔案動作（照早上 ops.py 的算法；括號連 MODIFY） | 93（124） | 93（124） |
| 一輪所花時間 | 2.64 s | 2.36 s |
| 一次 `ctl save`：bob 夾動作（inotify 事件） | 1（6） | 1（6） |
| autosave 5 秒、一輪＋7 秒：存了幾次 | 1 | 1 |
| 閒著 30 秒（autosave 開著、沒新東西）：bob 夾事件 | 0 | 0 |
| 閒著 30 秒：agent 的 CPU（schedstat） | 0 ns | 0 ns |
| 閒著 30 秒：agent 起的程式／執行緒數／存檔次數 | 0／1／0 | 0／1／0 |
| `echo` 寫一行進 `say.in`：bob 夾事件 | 2（`MODIFY`、`CLOSE_WRITE` 在 `say.in`，是寫的人做的） | 2（同左） |
| `say.in` 寫入 → 這輪開始，經 aos-llm（n=10）中位數 | 6.34 ms（4.23～10.7） | 5.23 ms（4.28～31.1） |
| `say.in` 寫入 → 這輪開始，假腦在同一支程式（n=50） | 0.236 ms | 0.188 ms |
| `ask` 經 aos-llm 中位數（n=10） | 1.318 s | 1.336 s |
| 直接 `aos-llm ask`、不經 agent（n=10） | 1.299 s | 1.317 s |
| `ask` socket 直接、假腦在同一支程式（n=50） | 0.69 ms | 0.59 ms |
| `ask` 工具、假腦在同一支程式（n=50） | 56.1 ms | 45.9 ms |
| `ctl state` socket 直接（n=50） | 0.33 ms | 0.31 ms |
| `state.out` 工具（n=50） | 56.8 ms | 47.3 ms |

說明：

- 管道的 `MODIFY`、`CLOSE_WRITE` 是寫的人那邊的動作：Linux 寫進具名管道時會改管道的 mtime（inode 更新），所以 `echo x > bob/say.in` 會讓 bob 夾的 `say.in` 有一次 inode 變動。agent 自己讀管道不算寫。用 `ask`／`say`／socket 送就完全沒有。
- `say.in` 經 aos-llm 量到的 4～31 ms，是從寫入到 `ctl state` 看到 `current` 變成那一輪。這輪一開始 agent 就去起 `aos-llm`；起子行程（帶 preexec，不能走 vfork）那幾毫秒 agent 不回 socket，所以量到的包含起子行程。同一支程式裡用假腦量是 0.19～0.24 ms。
- 「整台機器的 fork 數」還是有印（30 秒約 5600～6000），那是這台別的東西，不是 agent。
- `round2-run-1.txt` 裡有兩行 ResourceWarning（測試讀 pid 檔沒關檔），之後改掉了；run-2 沒有。
- 第一輪的數字留在下面「第一輪的數字（歷史）」。

### 第一輪的數字（歷史）

第一輪（9a6c6c6b3）一輪附加 `history.jsonl` 4 行＝bob 夾 4 個 MODIFY；kernel 夾 93～94（126～128）；一輪 2.53～2.91 s；閒著 30 秒 CPU 0 ns、0 事件；`ask` 經 aos-llm 中位數 1.34～1.38 s、直接 `aos-llm ask` 1.36～1.37 s；socket 直接 `ask` 0.75～0.83 ms、`state` 0.24～0.53 ms；`ask`／`state` 工具 50～72 ms。完整輸出在 `results/run-1.txt`、`run-2.txt`、`e2e-3.txt`。

## 【擬】（brief 沒說、我自己定的，請看）

第一輪的 5、6、7 條（`history.jsonl` 的格式、0444 拿著 fd 的招、讀回 history）被這輪的「預設不寫檔」換掉，拿掉了。其餘留下的照改過的內容寫。

**起法與結構（第一輪留下）**

1. 起法是 `agentd.py --dir DIR [選項]`，前景跑，log 寫 stderr（只有起、停、讀回、存檔失敗、管道問題幾行），不自己變背景。
2. 用 asyncio、一條執行緒。腦與 shell 是子行程，等它們時 socket、管道照樣處理。
3. 「已經有人在跑」用 flock 鎖 bob 資料夾本身判斷，不另外放鎖檔。拿到鎖時，留下來的 `sock` 一定是死掉的那支的，直接刪；`sock` 不是 socket 就不碰、報錯。
4. `sock` 綁的時候先把 umask 設成 177，不會有一瞬間是開的。
5. 輪數上限預設 8 次問腦；到了還在要工具就讓這輪失敗（`round_cap`）。腦回錯就讓這輪失敗（`brain_error`），不重試。失敗的輪不留在記憶體、不進存檔、不算「有新東西」。
6. 送給腦的是：系統提示＋全部做完的輪＋這一輪。不壓縮、不截短。
7. 模型工具：`shell`、`read`、`write`、`edit`，細節同第一輪（`shell` 用 `/bin/sh -c`、在 ws 跑、自己一個行程組、預設 60 秒、每個輸出留 64 KiB；`read`／`write`／`edit` 只認一般檔、相對 ws、不限範圍）。ws 預設是起 agent 時的 cwd。
8. 工具是 `bobtool.py` 的抄本，只改 `TOOL` 那行；每次起來時內容或權限不一樣才重寫（寫暫存檔再改名，只在起來時）。從自己的真實位置找 `sock`，symlink 也行；路徑太長時先 chdir 再用相對名字。
9. 多一個 `--brain echo`，給人試用；單元測試用 `FakeBrain`。
10. 叫 `ask` 的人中途斷線，那一輪照樣做完、留在記憶體，答案沒人收。
11. 第一輪留下的檔（`history.jsonl`、`state`、`stop` 兩支舊工具）起來時不刪，也不讀。

**socket 與工具**

12. socket 上只有三種 op：`say`、`ask`、`ctl`（帶 `cmd` 字串，跟 `ctl` 工具的參數、`ctl.in` 的一行同一種寫法，同一個函數解析）。第一輪的 `{"op":"state"}`、`{"op":"stop"}` 不再收。
13. `dump` 在 socket 上一行一則 `{"dump": {...}}`，最後一行 `ok`；工具把 `dump` 裡面那個物件印成一行 JSON。只印做完的輪，正在做的那輪不印。
14. `ctl` 各指令印的字：`save` → `saved N turns to saved.jsonl (B bytes)`；`autosave` → `autosave every N s (...)`／`autosave off`；`stop` → `stopped`（有先存就加 `(saved first)`）；`state` → 一行 JSON；`dump` → JSONL。`history.out | head` 這種讀的人先關的情況安靜退 0。
15. `ctl state` 多了 `messages`、`next_id`、`autosave`、`dirty`、`saved_at`、`saves`、`autosaves`、`save_errors`、`pipes`。
16. 編號接著存檔裡的 `next_id` 往下編。失敗的輪用掉的編號只有存過才記得；沒存就重起，編號可能跟丟掉的那些重複。

**存檔**

17. 存檔叫 `saved.jsonl`，放在 bob 夾，權限 0444（給你看的）。格式見上面「存檔格式」。存的設定只有 `autosave`；系統提示、ws、輪數上限等照起的時候給的參數。
18. 寫法：先刪舊的暫存檔 `.saved.jsonl.tmp`，O_EXCL 開新的、寫完、fsync、改 0444、改名蓋過 `saved.jsonl`、再 fsync 夾。當掉時舊檔不受影響；起來時看到暫存檔就刪。
19. 存檔讀不懂（不是 JSON、第一行不對、空的）就不起，訊息帶第幾行，叫人自己搬走。不自動當成空的，免得之後 autosave 把它蓋掉。
20. 手動 `save` 不管有沒有新東西都寫。
21. save 在 agent 的那條執行緒裡同步做（含兩次 fsync），存的時候 socket 晚幾毫秒回。

**autosave**

22. 「有新東西」只算做完的輪。改 autosave 設定不算（設定跟著下一次存檔一起寫）。
23. 計時：從乾淨變成有新東西的那一刻起，排一個 N 秒的計時器；到了就存（存的是到那時為止做完的輪）。所以最多每 N 秒寫一次，新東西最晚 N 秒後落檔；乾淨的時候一個計時器都沒有。手動 save 會把等著的計時器取消。存失敗就記 `save_errors`、N 秒後再試。
24. 秒數收任何 > 0 的數（小數也行）；`--autosave SECONDS|off`。`--autosave` 有給就蓋過存檔裡的設定；沒給就照存檔，存檔也沒有就是關。
25. 開著 autosave 時，正常停（`ctl stop`、`ctl.in` 的 stop、SIGTERM、Ctrl-C）如果有新東西會先存一次；沒開就什麼都不存。kill -9 當然什麼都來不及。

**管道（`say.in`、`ctl.in`）**

26. 權限 0200（只有主人能寫，不能讀、不能執行），跟 `sock` 一樣只給主人。agent 先用 0600 建、自己用 O_RDWR 開著，再改成 0200。拿著 O_RDWR 的好處：agent 在跑時寫的人不會卡在 open；寫的人關掉時 agent 不會讀到 EOF 而空轉。
27. 上次當掉留下的管道照用（先改回 0600 開、再改 0200），不刪了重建：卡在 open 等著寫的人，agent 一起來就寫得進去，那些話不會掉。同名的東西不是管道（例：agent 停著時有人 `echo x > say.in`，造出一個一般檔）就不起、不動那個檔，叫人搬走。
28. 一行一則，`\n` 分。空白行略過。用 UTF-8 解，壞位元組換成替代字。一行最長 1 MiB，超過的整行丟掉、記一筆。
29. 寫進來的最後一段沒有換行（例 `printf x > say.in`）時，安靜 1 秒後當成一整行收下。因為 agent 拿著 O_RDWR，看不到「寫的人關了」，只能這樣判斷。這 1 秒的計時器只在有半行時才有。
30. `ctl.in` 收 `save`、`autosave N|off`、`stop`；`dump`、`state` 擋下（記 `refused`），不認得的記 `bad`；最後一次的問題連時間記在 `pipes.last_problem`，也寫到 stderr。agent 停下中時 `say.in` 進來的話丟掉、記 `bad`。
31. 正常停時刪掉兩個管道（只刪自己建的那個 inode）。

**子行程跟著死**

32. 用 ctypes 叫 `prctl(PR_SET_PDEATHSIG)`，放在 preexec 裡；agent 死了（含 kill -9），子行程收到 SIGTERM。`aos-llm` 收到 SIGTERM 會撤信，所以選 SIGTERM 不選 SIGKILL。fork 和 prctl 之間 agent 就死了的話，子行程看 getppid 不對就自己退。
33. shell 工具：PDEATHSIG 只管直接的子行程，所以 shell 的指令外面多包一層 `sh`：`trap "kill -KILL 0" TERM HUP; /bin/sh -c "$1" & wait $!`。這層收到 SIGTERM 就把整個行程組殺掉，指令開的背景程式一起死。代價：每次多一個 sh 行程；使用者的指令在這層裡是背景工作，所以它對 SIGINT、SIGQUIT 是忽略的（agent 本來就用 SIGKILL 殺整組，沒差）。
34. 用了 preexec，Python 不能用 vfork／posix_spawn 起子行程，起一次慢一點（量到的 `say.in` 延遲 4～31 ms 大多是這個）。

**description**

35. `description` 不寫絕對路徑，內容依序：一句話是什麼、「沒叫就不寫、沒存當掉全沒」、五支工具與 `ctl` 的每個指令、兩個管道（含 agent 沒在跑時寫的人會卡住或造出一般檔）、`sock` 的格式與例子、存檔格式。`name` 預設是夾名。

## 沒驗到、做不到的

- **沒接過真的模型**，只用假腦。tool_calls 照 OpenAI 的形狀讀；真的端點回別的形狀沒試過。
- **agent 停著時寫管道**：管道被正常停刪掉之後，`echo x > bob/say.in` 會造出一個一般檔，話沒人收，下次 agent 還起不來（【擬】27 的選擇）。管道是當掉留下的，寫的人會一直卡在 open，直到 agent 再起來。這兩種都只寫進 description，沒有別的防法。
- 管道沒有回覆，所以 `echo hi > say.in` 的人不知道那句的編號、也不知道是不是被收下（只能看 `ctl state` 的 `pipes`）。
- 寫管道會改管道的 mtime（核心做的），所以「不寫檔」只對 `ask`／`say`／socket 成立；用 `.in` 送的人自己會造成 bob 夾的一次 inode 更新。
- 存檔沒有版本遷移：格式是 `aos_agent_save: 1`，以後改格式要另外處理。
- 一輪做到一半死掉，那一輪就掉了；沒 save 過整段都掉（使用者已同意）。
- 沒有壓縮對話；`saved.jsonl` 每次整份重寫，對話很長時一次 save 會變大。
- 只在公司這台（WSL2，Linux 6.6，`/bin/sh` 是 dash）跑過；家機沒跑。PDEATHSIG 是 Linux 才有。沒有 FUSE。
- 沒有審查。

## 照規範做時卡到的地方（給規範的回饋）

第一輪寫的 1～5 條還在（socket 能 connect 不能 `>>`、同帳號分不出「給你看的」和「投遞目標」、能執行一定能讀、工具其實是投遞的另一個入口、decl 照做沒問題）。這輪多看到的：

1. **管道照第 2 條讀很順。** `p-w-------` 就是「只能寫的，就只能寫」＝投遞目標，`echo x > say.in` 也真的能用。但 agent 自己要讀它，而 agent 跟叫的人是同一個帳號，權限位元對 agent 也是 0200。只能靠「先開好再改權限」繞過去；主人隨時能把它改回去。第 2 條【擬】「照叫的人自己看到的權限算」在同帳號時，等於「照 agent 故意擺給你看的權限算」，不是照「真的能不能」。
2. **socket 照第 2 條讀不出一類。** `srw-------` 是「能讀也能寫」。第 2 條只列了「只能執行／只能寫／能執行也能寫」，沒說「能讀也能寫」是什麼；照概念讀成「能寫＝投遞目標」，r 不算。可是 socket 不能用 `>`、`>>` 寫（會 ENXIO），要 connect。建議第 2 條寫明：socket 的 w 是「能 connect 送請求」。
3. **第 3 條「普通檔用附加」碰不到這隻。** 這隻沒有普通檔的投遞目標。管道 `>` 和 `>>` 結果一樣（第 3 條已寫）。但有個反過來的坑：管道被刪掉之後，`>` 和 `>>` 都會**造出**一個普通檔——叫的人以為投遞了，其實是在 bob 夾裡生了一個沒人讀的檔。規範可以考慮說：投遞目標不在的時候，寫的人不該自己造（例如工具或 description 提醒先看 `ctl state`，或 agent 停的時候不刪管道）。
4. **`.in`／`.out` 的名字規範裡沒有，而且兩邊不對稱。** `X.in` 是投遞目標（只能寫），照第 2 條讀得出來。`X.out` 照使用者的原話做成「執行它就印東西」的工具（r-x），照第 2 條是工具，不是「給你看的」。所以名字尾巴說的方向（往外拿）和第 2 條的分類（工具）是兩件事。一個實際的坑：`cat bob/history.out` 會印出工具的 Python 原始碼，不是對話紀錄。如果之後要把 `.in`／`.out` 寫進規範，建議講明：名字只是習慣，用法還是看權限；`.out` 是要執行的。
5. **概念的例子跟做出來的不一樣。** 概念寫「投遞目標：你寫進去（`echo "hello" >> bob/say`）」，用的是工具的名字 `say`。照第 2 條【擬】（同一個名字不同時當兩種），做出來是工具 `say`＋投遞目標 `say.in`。概念那個例子可以改成 `say.in`，或註明是示意。
6. **「沒叫就不寫」讓「給你看的」那類幾乎是空的。** 這隻 bob 夾裡只剩 `.aos/decl` 和存過之後的 `saved.jsonl` 是給你看的；對話紀錄要看得執行 `history.out`。照概念「給你看的、給你用的」，「看」這件事現在大多變成「用工具看」。不是錯，但概念的分法在這種 agent 身上偏向「給你用的」。
