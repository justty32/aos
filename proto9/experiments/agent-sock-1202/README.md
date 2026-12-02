公司小實驗（12-02，eca-aos 派 opus）：一隻最小的常駐 agent——一支 Python 程式住在一個資料夾裡（`bob/`），底下有 `sock`（投遞目標）、`say`／`ask`／`state`／`stop`（工具）、`history.jsonl` 與 `.aos/decl/aos/{name,description}`（給你看的）；狀態全在記憶體，一輪只附加 `history.jsonl`，閒著 30 秒 CPU 0 ns、起 0 支程式、寫 0 個檔；問腦走現有的 `aos-llm ask`。19 項單元測試全過，經真的 aos-llm 與假腦 kernel 的端到端也跑通。狀態：做了、有測試、沒審、沒 commit。

# agent-sock-1202

← [proto9](../../README.md)｜為什麼做：[fsm-agent寫檔量測與常駐化-1202](../../../proto8/thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)（使用者選 A）｜照的概念與規範：頂層 [concept](../../../spec/concept.md)、[spec](../../../spec/README.md) 第 2、3 條；[proto9 spec](../../spec/README.md) 第 7、8 條

這個夾以外的檔都沒動。沒 commit、沒 `git add`、沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent，也沒送請求給活的 llm kernel。暫存都在 `~/.aos/scratch/agent-sock-1202/`。

## 先講結論

- **能用。** `bob/ask "..."` 送一句話、在同一條連線等答案；`say` 交了就回、印編號；`state` 隨時答（腦在想的時候也答）；`stop` 乾淨收掉、`sock` 會被刪。三個人同時 `ask`，各拿到自己那句的答案、照到的順序排。agent 被 kill -9 時，在等的 `ask` 馬上退 4、說連線斷了；再起一次就接著舊的對話。
- **跟早上量的 fsm agent 比**（同一種一輪：2 次問腦＋1 次工具）：

| | fsm agent（早上） | 這隻 |
|---|---|---|
| 一輪在 agent 自己夾裡的檔案動作 | 66 | **4**（`history.jsonl` 附加 4 行：問、腦要工具、工具結果、答） |
| 一輪在 llm kernel 那邊 | 76 | 94（每次問腦約 47，見下） |
| 一輪合計 | 約 145 | **約 98** |
| 閒著 30 秒寫檔 | 18（hook） | **0** |
| 閒著起的程式 | 每秒 2.5 支 | **0** |
| 閒著 30 秒的 CPU | （沒量） | **0 ns**（`/proc/PID/schedstat`，整整 30 秒沒被排上 CPU） |

- **kernel 那邊反而多了**（76 → 94）：早上 fsm 用 `aos-llm send --reply-to think/reply`，回信信箱在 agent 自己的夾，那幾個動作算在 66 裡；這隻用 `aos-llm ask`，回信信箱是 kernel 夾裡共用的 `requests/reply/`，還多一個 `sender.flock`。所以 94 不是 kernel 變差，是同一批動作換了地方算。剩下的大頭是 kernel 每個請求一個小格（`loop.json`、`proc.json`、`state.json`、`request.json`、`reply.json`…先寫後刪），要再減就是之前說的「第二步給 kernel 開 socket」。逐項在 [`results/turn-kernel-ops.txt`](results/turn-kernel-ops.txt)。
- **慢在 kernel，不在 agent。** 經 aos-llm＋假腦 kernel，一次 `ask`（沒叫工具）中位數 1.34～1.38 秒；同一台直接 `aos-llm ask`、不經 agent 也是 1.36～1.37 秒。agent 本身：用 socket 直接問（假腦在同一支程式裡）一來一回 0.75～0.83 ms，`state` 0.2～0.5 ms；用 `ask`／`state` 工具是 50～70 ms，幾乎都是起 python3 的時間。

## 怎麼用

```
python3 agentd.py --dir ~/bob --kernel $AOS_LLM_KERNEL --endpoint CODE    # 前景跑；Ctrl-C 或 bob/stop 收
python3 agentd.py --dir /tmp/bob --brain echo                              # 不問腦，回 "echo: ..."，試用
~/bob/ask "list the files here"      # 等答案、印出來
~/bob/say "do this later"            # 印編號就回
~/bob/state                          # 一行 JSON
~/bob/stop
printf '{"op":"ask","text":"hi"}\n' | nc -U ~/bob/sock                    # 沒有工具也行
```

其他選項：`--name`、`--ws`（模型工具的工作夾，預設是起它時的 cwd）、`--aos-llm`（aos-llm 的路徑）、`--system`（系統提示檔）、`--max-rounds`（一輪最多問腦幾次，預設 8）、`--shell-timeout`（預設 60 秒）、`--output-cap`（每個輸出最多留幾個位元組，預設 65536）。`python3 agentd.py -h` 有全部。

### socket 上的格式

- 一條連線一個請求。送一行 JSON：`{"op": "say"|"ask"|"state"|"stop", "text": "..."}`（`say`、`ask` 要 `text`）。
- 回的每一行都是 JSON 物件。有 `event` 的是進度（`queued`、`started`、`tool`），最後一行有 `ok` 和 `status`，然後 agent 關掉連線。
- `say` → `{"ok": true, "status": "queued", "id": 2, "position": 0}`
- `ask` → 先 `{"event": "queued", ...}`，最後 `{"ok": true, "status": "done", "id": 3, "answer": "..."}`；失敗是 `{"ok": false, "status": "round_cap"|"brain_error"|"stopped"|"internal_error", ...}`
- `state` → `{"ok": true, "stage": "idle"|"thinking"|"tool", "tool", "current", "since", "queue", "waiting", "turns", "spawned", "pid", ...}`
- 壞掉的請求（不是 JSON、不是物件、不認得的 op、沒 text、空行、超過 1 MiB）回 `{"ok": false, "status": "error", "error": "BadRequest", "msg": ...}`，agent 照常。

### 工具的退出碼

0 好；1 agent 回了錯（例 `round_cap`、`stopped`）；2 用法錯；3 連不上（沒在跑、留下的舊 sock、沒權限）；4 連線在答案之前斷了（agent 死了或停了，那句話可能掉了）。

## 夾裡有什麼

| 檔 | 行數 | 是什麼 |
|---|---|---|
| `agentd.py` | 652 | agent 本身：起夾、上鎖、裝工具與 decl、讀回 history、socket 迴圈、排隊、問腦（兩種腦）、四個模型工具、收尾 |
| `bobtool.py` | 104 | 工具的樣板；agentd 起來時抄成 `bob/say`、`ask`、`state`、`stop`（只改 `OP` 那行），權限 0555 |
| `test_agentd.py` | 435 | 19 項單元測試（假腦在同一支程式裡；另有幾項用一支假的 aos-llm 起獨立行程） |
| `e2e.py` | 217 | 端到端：起拋棄式的 llm daemon＋假腦 kernel，經真的 aos-llm 跑 agent；量檔案動作、閒置 CPU、延遲 |
| `run.py` | 83 | 一次跑完：單元測試、同一支程式裡的延遲、（`--e2e`）端到端 |
| `inowatch.py` | 51 | inotify 監看（ctypes），從 `~/.aos/scratch/fsm-writes-1202/bin/` 原樣抄來，跟早上用同一支 |
| `results/run-1.txt`、`run-2.txt` | | 兩次 `python3 run.py --e2e` 的完整輸出（家目錄換成 `~`） |
| `results/e2e-3.txt` | | 加了 schedstat 之後再跑一次 `e2e.py` |
| `results/turn-kernel-ops.txt` | | 一輪裡 llm kernel 夾的逐項檔案動作 |

agent＋工具 756 行，比說好的 400～700 多一點；多的是錯誤處理（FIFO 不卡、壞回覆不倒、長路徑）。

## 測試與數字

重跑：

```
cd proto9/experiments/agent-sock-1202
python3 run.py            # 單元測試＋延遲，約 15 秒
python3 run.py --e2e      # 再加端到端，約 1.5 分鐘；要先有 ~/.aos/scratch/agent-sock-1202/home（見下）
```

端到端用的 AOS home 是早上 `~/.aos/scratch/fsm-writes-1202/home/` 整份抄到 `~/.aos/scratch/agent-sock-1202/home/`（沒動原本那份）。llm daemon 用 aos-daemon 起、`interval_ms` 300，kernel 用 `py/tools/aos/kernel_llm`，endpoint 函數是 `py/tools/base/llm_fake`，跟早上的 driver 一樣。假腦的劇本用 `when`：訊息含 `NOTOOL` 就答 `plain answer`；含 `RUNTOOL` 就要 `shell` 跑 `echo tool-ran`，工具結果回去之後假腦答 `FAKE ANSWER to: ... (tool said: ...)`。所以「一輪 2 次問腦＋1 次工具」是真的走了兩次 aos-llm。

### 單元測試（19 項，兩次都全過）

佈局與權限（工具 0555、sock 0600、history 0444、decl 0444）；say／ask／state／stop 工具；從別的 cwd、絕對路徑、symlink 叫工具；agent 沒在跑時工具退 3；回覆走同一條連線；三個同時 ask 各拿自己的、照順序；慢的腦在想時 state 0.2 秒內答；八種壞請求加超長行加連了就掛；工具迴圈（write、edit、read、shell，含錯的參數、不認得的工具、找不到的檔）；shell 超時連背景子行程一起殺、輸出截斷、寫讀 FIFO 不卡；輪數上限；腦回錯只壞那一輪；腦回的東西壞掉只壞那一輪；重起讀回 history（沒做完的那輪丟掉）；舊 sock；`sock` 是別的東西就不碰；第二支被擋（訊息帶第一支的 pid）；經 aos-llm 的那個後端（body 形狀、endpoint、`AOS_LLM_KERNEL`、四個工具定義）與 agent 半路被 kill -9；stop 中斷這輪並丟掉排隊的（回丟掉的編號、aos-llm 子行程也收掉）；SIGTERM。

### 數字（run-1／run-2；e2e-3 只有端到端）

| 項目 | run-1 | run-2 | e2e-3 |
|---|---|---|---|
| 閒著 30 秒：agent 的 CPU（tick） | 0.0 s | 0.0 s | 0.0 s |
| 閒著 30 秒：agent 的 CPU（schedstat） | — | — | 0 ns |
| 閒著 30 秒：agent 起的程式 | 0 | 0 | 0 |
| 閒著 30 秒：執行緒數 | 1 | 1 | 1 |
| 閒著 30 秒：bob 夾的 inotify 事件 | 0 | 0 | 0 |
| 閒著 30 秒：kernel 夾的檔案動作 | 0（另有 70 次 `requests/.flock` 的 CLOSE_WRITE，kernel 每拍的鎖） | 0（71） | 0（70） |
| 一輪：bob 夾的事件 | 4 個 MODIFY | 4 | 4 |
| 一輪：`history.jsonl` 多的行 | 4 | 4 | 4 |
| 一輪：kernel 夾的檔案動作（照早上 ops.py 的算法；括號是連 MODIFY） | 93（126） | 94（128） | 94（126） |
| 一輪所花時間 | 2.67 s | 2.91 s | 2.53 s |
| `ask` 經 aos-llm 中位數（n=10） | 1.382 s | 1.339 s | |
| 直接 `aos-llm ask`、不經 agent（n=10） | 1.356 s | 1.373 s | |
| `ask` socket 直接、假腦在同一支程式（n=50） | 0.83 ms | 0.75 ms | |
| `ask` 工具、假腦在同一支程式（n=50） | 71.6 ms | 50.4 ms | |
| `state` socket 直接（n=50） | 0.40 ms | 0.53 ms | |
| `state` 工具（n=50） | 66.6 ms | 54.8 ms | |
| `state` socket 直接、接著真的 kernel（n=50） | 0.46 ms | 0.24 ms | |

說明：

- bob 夾一輪的 4 次是 `write()` 附加到一直開著的檔（見【擬】6），所以 inotify 看到的是 MODIFY，不是早上 ops.py 算的 CLOSE_WRITE；照早上的算法會是 0，這裡照實際寫了幾次算 4。
- 「整台機器的 fork 數」也印了（30 秒約 5000），那是這台別的東西（包括 llm daemon 每拍），不是 agent；agent 自己起的程式數是它自己數的（`state` 的 `spawned`），加上 agent 的執行緒數沒變。這台沒有 strace，沒法從外面逐一看是誰 fork 的。
- kernel 夾閒著時每拍寫一次 `requests/.flock`，是 llm kernel 自己的事，不算 agent 的。

## 【擬】（brief 沒說、我自己定的，請看）

1. 起法是 `agentd.py --dir DIR [選項]`，前景跑，log 寫 stderr（只有起、停、讀回、失敗幾行），不自己變背景。
2. 用 asyncio、一條執行緒。腦與 shell 是子行程，等它們時 socket 照樣答。
3. socket 格式：一行 JSON 進；每行 JSON 出，進度行帶 `event`，最後一行帶 `ok`、`status`。`ask` 會先收到 `queued`、`started`，叫工具時收到 `tool`。一行最長 1 MiB。
4. 編號是整數，接著 history 裡最大的往下編。`say` 回編號和前面還有幾個。
5. `history.jsonl` 一行一則：`{"turn", "at", "msg"}`（`msg` 是 OpenAI 形狀的一則）或 `{"turn", "at", "event": "aborted", "status", "error"}`。每則訊息一出來就附加一行（一輪有工具時 4 行），不 fsync。
6. `history.jsonl` 權限 0444：agent 起來時開一個附加用的 fd 一直拿著，然後把檔改成唯讀。這樣同一個帳號的人看權限也知道它是「給你看的」（規範第 2 條），agent 照樣寫得進去。代價：有人把檔刪掉或換掉，agent 會一直寫到舊的那個，直到重起。
7. 讀回 history 時只收做完的輪（最後一則是沒有工具呼叫的答）。中斷、失敗的輪留在檔裡，但不再送給腦。
8. 「已經有人在跑」用 flock 鎖 bob 資料夾本身判斷，不另外放鎖檔。拿到鎖時，留下來的 `sock` 一定是死掉的那支的，直接刪；`sock` 不是 socket 就不碰、報錯。
9. `sock` 權限 0600（brief 已標【擬】）。綁的時候先把 umask 設成 177，不會有一瞬間是開的。
10. `stop`、SIGTERM、SIGINT：馬上中斷這一輪（對 aos-llm 子行程送 SIGTERM，它會撤信；shell 整組殺掉），在等的 `ask` 收到 `stopped`，排隊還沒開始的丟掉、編號回給叫 `stop` 的人；history 記一行 aborted。`stop` 等 agent 收完才回。
11. 輪數上限預設 8 次問腦。到了還在要工具就讓這輪失敗（`round_cap`），不再多問一次不給工具的。
12. 腦回錯（aos-llm 退非 0）就讓這輪失敗（`brain_error`），不重試、不冷卻。
13. 送給腦的是：系統提示＋全部做完的輪＋這一輪。不壓縮、不截短。
14. 模型工具：`shell` 用 `/bin/sh -c`、在 ws 跑、自己一個行程組，預設 60 秒（模型可以要短、不能要長），stdout、stderr 各留 64 KiB，結果是一個 JSON 字串（`exit_code`、`stdout`、`stderr`、超時或截斷時多一欄）。`read`／`write`／`edit` 的路徑相對 ws、不限範圍（agent 本來就是主人的權限）、只認一般檔（FIFO、裝置不碰，也不會卡）；`read` 最多 64 KiB；`edit` 的舊字串要剛好出現一次，檔最大 16 MiB。工具出錯回 `error: ...`。
15. ws 預設是起 agent 時的 cwd。
16. 工具是 `bobtool.py` 的抄本，只改 `OP` 那行；每次起來時內容或權限不一樣才重寫（寫暫存檔再改名，只在起來時）。工具從自己的真實位置（realpath）找 `sock`，所以 symlink 也行。路徑太長（unix socket 有 107 位元組上限）時兩邊都先 chdir 進夾再用相對名字。
17. 工具：`TEXT` 從參數來，沒參數就讀 stdin；`state` 印 agent 回的那行 JSON；`-v` 把進度行印到 stderr；退出碼見上面。`ask` 被 Ctrl-C 時退 130，那句話照樣在排隊。
18. `description` 不寫絕對路徑（夾搬了也對），內容是四個工具、socket 格式一個例子、history 的格式。`name` 預設是夾名。
19. 多一個 `--brain echo`（不問腦、回 `echo: ...`），給人試用。單元測試用的是 `FakeBrain`，可以照劇本回、可以慢。
20. 叫 `ask` 的人中途斷線，那一輪照樣做完、寫進 history，答案沒人收。

## 沒驗到、做不到的

- **沒接過真的模型**，只用假腦。tool_calls 照 OpenAI 的形狀（`function.name`、`function.arguments` 是字串）讀，跟 proto8 的 agent 一樣；真的端點如果回別的形狀沒試過。
- **agent 被 kill -9 時，正在跑的 aos-llm 子行程不會跟著死**：它會一直等到 kernel 回信才退（真的 kernel 會照樣花額度）。單元測試裡的假 aos-llm 是測試收尾時收掉的。要跟著死，可以用 ctypes 叫 `prctl(PR_SET_PDEATHSIG)`，這次沒做。
- 沒有壓縮對話：history 一直長，每次問腦整份送。
- 一輪做到一半死掉，那一輪就掉了（brief 說可以）；要不掉，得在收到時先記一行（每句多一次附加）。
- 經 kernel 的延遲（約 1.3 秒）全在 aos-llm／kernel／daemon 那條路上（daemon 每 300 ms 一拍、aos-llm 每 20 ms 看一次信箱），這次沒拆。
- 只在公司這台（WSL2，Linux 6.6）跑過；家機沒跑。沒有 FUSE。
- 沒有審查。

## 照規範做時卡到的地方（給規範的回饋）

1. **socket 是「能寫」，可是不能「寫入」。** 第 2 條說能寫的是投遞目標，概念的例子是 `echo "hello" >> bob/say`。`sock` 的權限是 `srw-------`，照第 2 條讀是投遞目標（對 socket 來說 w 位元就是「能 connect」），但 `echo hi >> bob/sock` 會失敗（對 socket 做 open 拿到 ENXIO），要用 `nc -U` 或程式 connect。第 3 條「用附加」對 socket 也不適用。要嘛規範說「投遞」包括 connect 後寫，要嘛要附加式投遞的人另外給一個 FIFO 或一般檔（例 `say.in`），這次沒做。
2. **同一個帳號時，權限分不出「給你看的」和「投遞目標」。** agent 自己要寫的檔，主人一定有 w。叫的人跟 agent 同一個帳號（現在全部 agent 都是），照第 2 條看 0644 的 `history.jsonl` 就是「能寫」＝投遞目標。我用「拿著 fd、檔改 0444」繞過（【擬】6），但這只是招，不是每種檔都能這樣做；而且主人隨時能 chmod 回來。`bob/` 這個夾本身也是主人可寫的，第 2 條沒說夾的權限怎麼讀。
3. **能執行的檔一定也能讀。** 腳本要 r 才跑得起來，所以工具是 `r-xr-xr-x`。第 2 條的「只能讀的是給你看的」要讀成「有 x 就是工具，r 不算數」才對得上。socket 的 r 位元也沒有意思（`srw-`）。建議規範寫明：有 x 看 x；socket 看 w；r 只在沒有 x、沒有 w 時才代表「給你看的」。
4. **工具和投遞，在這隻身上其實是同一件事的兩個入口。** `bob/ask` 是工具（在叫的人那邊跑、叫的人的權限），但它做的只是連 `sock` 送請求，真正的事是 agent 做的。照概念「差別就是誰在跑」沒錯，只是讀的人看到「工具」不能以為事情在自己這邊做完——這要靠 description 說清楚。
5. `.aos/decl/aos/name`、`description`（proto9 第 7、8 條）照做沒問題。`description` 的讀者多半是別的 agent，我把 socket 格式也寫進去了，第一行是一句話摘要。
