公司小實驗（12-02，eca-aos 派 opus）：一隻最小的常駐 agent——一支 Python 程式住在一個資料夾裡（`bob/`），腦是 OpenAI 形狀的 HTTP（`/chat/completions`）。做了五輪：第一、二輪把它做出來、改成預設不寫檔；第三輪不再靠 proto8、夾擺好後不能寫、加 `ctl cancel`；第四輪修第二次審查找到的 M1～M3 和小問題；第五輪（這份 README 寫的是第五輪做完的樣子）照使用者定的三件改：拿掉 `--ws`、一輪不設上限、save／load 可以指定資料夾。第一到四輪的程式是 9a6c6c6b3、737df56d4、44b466a9a、4d7ede95a；第三輪的程式審過兩次。第四、五輪的改動本身還沒有人審。

# agent-sock-1202

← [proto9](../../README.md)｜為什麼做：[fsm-agent寫檔量測與常駐化-1202](../../../proto8/thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)｜照的概念與規範：頂層 [concept](../../../spec/concept.md)、[spec](../../../spec/README.md) 第 2、3 條；[proto9 spec](../../spec/README.md) 第 7、8、44 條｜第三輪照的設計頁：`~/.aos/scratch/agent-sock-1202/design/agent-sock.html`

第五輪只改了這個夾。沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent。暫存在 `~/.aos/scratch/agent-sock-1202/round5/`。

## 先講結論

第五輪（使用者 12-02 13 點定的三件，原話在 thinking 的最後兩節）：

- **沒有 `--ws` 了。** agent 起來時所在的資料夾（cwd）就是模型的工具（`shell`、`read`、`write`、`edit`）做事的地方，不能另外指定。`ctl state` 多一個 `cwd`。給 `--ws` 現在是用法錯（退 2）。
- **一輪問腦幾次不設上限。** `--max-rounds`、上限、`round_cap` 這個狀態全拿掉（程式、description、README、測試）。模型一直要工具，這輪就一直跑，要停用 `ctl cancel`。`ctl state` 多一個 `rounds`：這輪到現在問了腦幾次（沒有在做的輪時是 `null`），人看得出來是不是停不下來。
- **save、load 可以指定資料夾。**
  - `ctl save [DIR]`：沒給就存到預設的存檔夾；給了就存到 DIR（沒有就建、只給主人）。存到別處是「另存一份」：不改 autosave 寫的地方，也不算「存過了」（`dirty` 不變）。
  - 新的 `ctl load [DIR]`：把記憶體裡的對話（連 autosave 設定）換成 DIR 裡存的。正在做一輪或有排隊的就不收（`busy`）。還沒存的會被丟掉，回的字會說。存檔壞了或不在就回錯，記憶體裡的對話不動。
  - 起來時：`--save-dir DIR` 改預設的存檔夾（autosave 和不帶 DIR 的 save／load 都用它；沒給就是 `bob/save/`）；`--load DIR` 指定起來讀哪一份；`--no-load` 有存檔也從空的開始。
  - 相對路徑：用 `ctl` 工具時照叫的人所在的資料夾算（工具先換成絕對路徑再送）；直接走 socket 或 `ctl.in` 時照 agent 的 cwd 算。
  - 細項是 eca-aos 的讀法和我自己定的，都標【擬】（見【擬】的「第五輪」）。
- **單元測試 60 項**（第四輪 53 項，加 7 項；改了 3 項的內容，見「單元測試」），`run.py` 兩次全過。`run.py --e2e` 第一次的端到端有一個檢查被這台 `/tmp` 裡別的程式的事件弄壞（不是 agent 寫的）；把那個檢查改成跟其他檢查一樣只看 bob 夾和 run 夾後，再跑一次全過。
- **接真的模型照樣能用**，多一步：存到第二個資料夾，在另一個 bob 夾起第二支 agent、`--load` 指到那裡，問它只有第一支的對話才知道的事，答對（見「接真的模型」）。

第四輪做的（當歷史）：

- **第二次審查的三個 Medium 都修了，探針前後都跑了**（見「第二次審查的問題，修前修後」）：
  - M1：`--dir` 指到一個已經有東西的夾，以前會蓋掉使用者的檔（例如自己的 `say`、`.aos/decl/aos/description`），還把夾留成 0500；指到 symlink 會跟過去。現在第一次用的夾必須是不存在或空的；agentd 擺好夾時會留一個記號 `.aos/agentd`；之後再起，夾裡要有這個記號。不空又沒記號就不起、什麼都不動。`--dir` 最後一段是 symlink 也不起。
  - M2：shell 工具以前殺不到離開行程組的程式（`timeout`、`setsid`、`set -m`、Python 的 `setpgid`／`start_new_session`），還跟模型說「killed」。現在每個指令由一支小 Python 守門程式（`shellguard.py`）來跑。守門把自己設成 child subreaper，指令開的所有程式不管怎麼脫離都還掛在它底下；收尾時它沿著 `/proc` 的父子關係找出全部子孫、殺到一個不剩，再回報殺了幾個、有幾個殺不掉。審查的探針裡每一種逃法現在都殺得到。殺不到的情況照實寫在給模型的結果裡（`not_killed`、`warning`），不會說「killed」。指令現在跑在預設的訊號設定下（以前 SIGINT、SIGQUIT 被忽略）。
  - M3：API key 不再外洩。起來時讀一次，然後從環境拿掉，shell 工具跑的指令拿不到；agent 自己的 `/proc/PID/environ` 那一段也蓋成 `*`。端點回的錯誤訊息如果帶著 key，進到任何地方之前都換成 `***`（回給問的人、`ctl state`、stderr、對話、存檔、之後送給模型的訊息）。
- **小問題都修了**：`timeout_s` 收數字字串；同一個 id 的兩個工具呼叫被取消時補的結果數對了；`--name`、夾名有壞位元組不再 traceback；最後那一下 chmod 失敗時會收乾淨，chmod 沒效時照起但會說；HTTP 的 3xx 會說轉到哪、`--llm-url` 已經寫到 `/chat/completions` 就照用、路徑裡的空白與非 ASCII 會編碼、沒長度又不關連線的回覆收到完整 JSON 就算完；第二輪的舊存檔不再讀；autosave 失敗會越等越久、小於 1 秒的間隔不收；起來到一半收到訊號會收乾淨、不 traceback。
- **接真的模型照樣能用。** localhost:4000 的 chatgpt-gpt-6-luna，六項全過，共 9 次問腦（`results/round4-real.txt`）。shell 工具與 HTTP 用戶端都改過，所以整套重跑了一次。
- **單元測試 53 項**（第三輪 39 項，加 14 項），`run.py` 兩次、`run.py --e2e` 一次都全過。端到端的檢查（一輪 bob 夾 0 個檔案動作、write_bytes 0、閒著 0 CPU、一條執行緒）照舊全過。
- 代價：每次 shell 呼叫多起一支 Python（守門），一個 `echo` 從約 20 ms 變約 40 ms。

## 怎麼用

```
export OPENAI_BASE_URL=http://localhost:4000/v1            # 或用 --llm-url
cd ~/proj                                                  # 模型的工具就在這裡做事（agent 的 cwd）
python3 agentd.py --dir ~/bob --model chatgpt-gpt-6-luna   # 前景跑；Ctrl-C、kill、關終端機、bob/ctl stop 都會收
python3 agentd.py --dir /tmp/bob --brain echo              # 不問腦，回 "echo: ..."，試用
python3 agentd.py --dir ~/bob --autosave 60 ...            # 起來就開 autosave
python3 agentd.py --dir ~/bob --save-dir ~/saves/bob ...   # 預設的存檔夾改到別處（autosave、ctl save 都寫這裡）
python3 agentd.py --dir ~/bob2 --load ~/saves/bob ...      # 起來時讀這一份（不是預設存檔夾的那份）
python3 agentd.py --dir ~/bob --no-load ...                # 有存檔也從空的開始
~/bob/ask "list the files here"      # 等答案、印出來
~/bob/say "do this later"            # 印編號就回
echo "do this later" > ~/bob/say.in  # 同上，不回東西
~/bob/ctl save                       # 存到預設的存檔夾（沒給 --save-dir 就是 bob/save/saved.jsonl）
~/bob/ctl save snap1                 # 另存一份到 ./snap1/saved.jsonl（照你所在的資料夾算）
~/bob/ctl load snap1                 # 把記憶體裡的對話換成 ./snap1 存的那份；正在做事時不收
~/bob/ctl load                       # 換回預設存檔夾那份
~/bob/ctl dump > x.jsonl             # 對話印出來，自己導去哪
~/bob/history.out >> history.jsonl   # 同 ctl dump
~/bob/ctl autosave 60                # 有新東西時每 60 秒存到預設的存檔夾；ctl autosave off 關
~/bob/ctl cancel                     # 停掉目前這輪，排隊的照做（一輪停不下來時就用這個）
echo save > ~/bob/ctl.in             # 管道下指令；dump、state 會被擋
echo "save my snaps" > ~/bob/ctl.in  # 管道裡的 DIR 是這行剩下的全部，照 agent 的 cwd 算
~/bob/ctl state                      # 一行 JSON；同 bob/state.out（cwd、rounds、save_dir、last_save 都在裡面）
~/bob/ctl stop
printf '{"op":"ctl","cmd":"state"}\n' | nc -U ~/bob/sock                  # 沒有工具也行
```

`--dir` 第一次給的時候，必須是還不存在、或是空的夾。agentd 擺好後夾裡有 `.aos/agentd` 這個記號，之後再起就認得。不空又沒有記號的夾（例如不小心指到一個專案）不起，訊息會說原因，夾裡什麼都不動。`--dir` 本身是 symlink 也不起，要給它指到的那個夾。第三輪以前做的 bob 夾沒有記號，會被當成「別人的夾」擋下；要沿用就自己搬走或砍掉重來。

位址和模型名都沒有預設值。兩個都沒給（選項或環境變數）就不起，訊息說缺哪一個。

環境變數：

- agent 自己讀三個：`OPENAI_BASE_URL`、`OPENAI_API_KEY`、`AOS_AGENT_MODEL`（`--llm-url`、`--model` 蓋過前後兩個）。有 key 就送 `Authorization: Bearer …`，沒有就不送。
- key 讀完就從 agent 的環境拿掉，所以 shell 工具跑的指令看不到。指令拿到的是 agent 其餘的環境（PATH、HOME 那些照舊）。
- 不用代理：`HTTP_PROXY`、`HTTPS_PROXY`、`NO_PROXY` 這些都不看，一律直接連。
- https 用 OpenSSL 的預設信任清單；OpenSSL 自己會看 `SSL_CERT_FILE`、`SSL_CERT_DIR`。
- 五支工具一個環境變數都不讀。

要 Python 3.11 以上（用到 `asyncio.timeout`），只在 Linux 上跑（`prctl`、`/proc`）。

`--llm-url` 平常給到 `/v1` 就好，agent 會接上 `/chat/completions`；如果已經寫到 `/chat/completions`，就照原樣用。

其他選項：`--name`、`--llm-timeout`（一次問腦最多幾秒，預設 300）、`--system`（系統提示檔）、`--save-dir`、`--load`、`--no-load`（見上；`--load` 和 `--no-load` 不能一起給）、`--shell-timeout`（預設 60 秒）、`--output-cap`（預設 65536）。`python3 agentd.py -h` 有全部。第五輪拿掉了 `--ws` 和 `--max-rounds`，給了是用法錯（退 2）。

模型的工具在哪裡做事：agent 起來時的 cwd。`read`、`write`、`edit` 的相對路徑照它算；`shell` 的指令在它裡面跑。起來之後不會變，也沒有選項改。

save／load 給的資料夾（DIR）：

- 最後一段不能是 symlink；要是自己的；不能別人可寫（group 或 others 有 w 就不收）。
- `save` 時 DIR 不存在就建一層（0700），它的上一層要已經在。已經存在的 DIR 權限不動。
- 存檔夾裡只放一個 `saved.jsonl`（存的時候還有一個暫存的 `.saved.jsonl.tmp`）。
- DIR 是一行剩下的全部，可以有空白；前後的空白去掉；`~` 不展開（你的 shell 會展開的照樣會）。
- 相對的 DIR：`ctl` 工具照你所在的資料夾算，socket 和 `ctl.in` 照 agent 的 cwd 算；`--save-dir`、`--load` 照起 agent 時的 cwd 算（就是 agent 的 cwd）。

### bob 夾裡有什麼

```
bob/                          dr-x------  擺好後不能寫；只在起來、停下時暫時 0700
├── sock                      srw-------  投遞目標（connect；請求與回覆在同一條連線）
├── say.in  ctl.in            p-w-------  投遞目標（具名管道，只能寫，不回）
├── say  ask  ctl             -r-x------  工具
├── history.out  state.out    -r-x------  執行就印東西的工具
├── .aos/                     dr-x------（底下每一層都是）
│   ├── agentd                          -r--------  記號：這個夾是 agentd 擺的
│   └── decl/aos/name、description          -r--------
│       decl/aos/util/suffix/in、out        -r--------  宣告：.in 是往裡寫的，.out 是執行就印的
└── save/                     drwx------  預設的存檔夾；起來時建（給了 --save-dir 就不建）；agent 在 bob 夾裡只寫這裡
    └── saved.jsonl           -r--------  只在 save 之後才有

別處的存檔夾（--save-dir DIR、ctl save DIR）
DIR/                          drwx------  agent 建的是 0700；本來就在的不改權限（別人可寫就不收）
└── saved.jsonl               -r--------
```

`sock`、兩個管道在正常停的時候刪掉。被 kill -9 時會留著，夾是 0500；下次起來會先把夾改成 0700，刪掉舊 `sock`、接手舊管道，再改回 0500。

`.aos/agentd` 的內容是一行：「This directory was set up by agentd.py (agent-sock-1202) and belongs to a resident agent.」

`suffix/in` 的內容：「In this directory, a name ending in .in is a write-only delivery target: write lines into it (echo "hello" > say.in). Nothing comes back; use a tool or the socket to see results.」`suffix/out`：「In this directory, a name ending in .out is a tool that prints something when you run it (./history.out >> history.jsonl). cat shows the program, not the output.」

### socket 上的格式

- 一條連線一個請求。送一行 JSON：`{"op": "say"|"ask", "text": "..."}` 或 `{"op": "ctl", "cmd": "save"|"save DIR"|"load"|"load DIR"|"dump"|"state"|"cancel"|"stop"|"autosave 30"|"autosave off"}`。`cmd` 裡相對的 DIR 照 agent 的 cwd 算。
- 回的每一行都是 JSON 物件。有 `event` 的是進度（`queued`、`started`、`tool`）；有 `dump` 的是對話的一行；最後一行有 `ok` 和 `status`，然後 agent 關掉連線。
- 連上了 30 秒都沒送一行，agent 回一行 BadRequest 就關。
- `say` → `{"ok": true, "status": "queued", "id": 2, "position": 0}`
- `ask` → 先 `{"event": "queued", ...}`，最後 `{"ok": true, "status": "done", "id": 3, "answer": "..."}`；失敗是 `{"ok": false, "status": "brain_error"|"cancelled"|"stopped"|"internal_error", ...}`（第五輪拿掉了 `round_cap`）
- `ctl save [DIR]` → `{"ok": true, "status": "saved", "file", "turns", "bytes", "dirty", "text"}`。`file` 在預設存檔夾是 `bob/save/` 時寫 `save/saved.jsonl`（照 bob 夾算），其他一律是絕對路徑。存到別處時 `text` 後面加 `; a copy: the default save directory is unchanged`。寫不進去（含 DIR 是 symlink、不是自己的、別人可寫、上一層不在）是 `{"ok": false, "status": "save_failed", "error": "SaveFailed", "msg"}`
- `ctl load [DIR]` → `{"ok": true, "status": "loaded", "file", "turns", "messages", "replaced_turns", "discarded_unsaved", "autosave", "dirty", "text"}`。`text` 例：`loaded 2 turns from /x/saved.jsonl; replaced the 3 turns that were in memory (unsaved ones discarded); autosave off; not in the default save directory yet (dirty)`。正在做一輪或有排隊的：`{"ok": false, "status": "busy", "error": "Busy", "msg"}`。存檔不在、讀不懂、DIR 不能用：`{"ok": false, "status": "load_failed", "error": "LoadFailed", "msg": "...; nothing changed"}`，記憶體裡的對話不動
- `ctl dump` → 每行 `{"dump": {"turn", "at", "msg"}}`，最後 `{"ok": true, "status": "done", "lines": N}`
- `ctl autosave N|off` → `{"ok": true, "status": "ok", "autosave": N|null, "text"}`。N 至少 1 秒。
- `ctl cancel` → 三種：
  - `{"ok": true, "status": "cancelled", "cancelled": 編號, "turn_status", "text"}`：那輪停了（`turn_status` 是 `cancelled`；剛好在生效前做完的是 `done`）。
  - `{"ok": true, "status": "cancelling", "cancelled": 編號, "text": "turn N is being cancelled"}`：等了 5 秒那輪還沒停下（例如正在跑的工具要收尾）。之後會停，問的人會拿到 `cancelled`。
  - `{"ok": true, "status": "idle", "cancelled": null, ...}`：沒有在做的輪。
- `ctl state` → `{"ok": true, "stage": "idle"|"thinking"|"tool", "tool", "current", "since", "queue", "waiting", "rounds", "turns", "failed_turns", "messages", "cwd", "save_dir", "last_save", "next_id", "spawned", "autosave", "dirty", "saved_at", "saves", "autosaves", "save_errors", "dir_read_only", "pipes": {...}, "brain": {"url", "model", "calls", "errors", "last_error", "last_seconds", "last_finish_reason", "last_message_keys"}, "pid", ...}`。
  - `rounds`：目前這輪到現在問了腦幾次；沒有在做的輪是 `null`。
  - `cwd`：模型的工具做事的地方。`save_dir`：預設的存檔夾（絕對路徑）。
  - `last_save`：最近一次成功的存檔（存到哪裡都算）`{"file", "at"}`，沒存過是 `null`。
  - `dirty`：有沒有還沒存進預設存檔夾的東西。`saved_at`：最近一次存進預設存檔夾（或從那裡讀回）的時間。`saves`、`save_errors` 算所有的存。
  - `dir_read_only` 是 `false` 表示 chmod 0500 沒生效（見【擬】）。
- `ctl stop` → `{"ok": true, "status": "stopped", "dropped": [編號...], "saved": true|false}`
- 壞掉的請求（不是 JSON、巢狀太深、不是物件、不認得的 op 或 cmd、沒 text、空行、超過 1 MiB）回 `{"ok": false, "status": "error", "error": "BadRequest", "msg": ...}`，agent 照常。

### 存檔格式（存檔夾裡的 `saved.jsonl`）

一個存檔夾裡只有一個檔 `saved.jsonl`（第五輪照舊；brief 說先這樣）。第一行是設定：`{"aos_agent_save": 1, "name", "saved_at", "next_id", "turns", "autosave"}`。後面一行一則訊息：`{"turn", "at", "msg"}`（`msg` 是 OpenAI 形狀）。只有結束了的輪（做完的、失敗的、取消的；失敗和取消的最後一則是 agentd 的說明）。`ctl dump` 印的就是後面那些行，沒有第一行。

### 工具的退出碼

| 碼 | 意思 |
|---|---|
| 0 | 好。`history.out \| head` 這種讀的人先關掉，也算 0、不印東西 |
| 1 | agent 回了錯：這輪失敗（`brain_error`、`cancelled`、`stopped`、`internal_error`）、壞請求（例：送的東西超過 1 MiB，印的是 agent 的 BadRequest）、不認得的 ctl 指令、存檔失敗（`save_failed`）、讀檔失敗（`load_failed`）、正在忙不收 load（`busy`） |
| 2 | 用法錯：不認得的選項、沒東西可送、參數或 stdin 不是 UTF-8、`history.out`／`state.out` 多給了參數、`ctl save ""`／`ctl load ""`（空的資料夾名） |
| 3 | 連不上：沒在跑、留下的舊 sock、沒權限 |
| 4 | 連線在最後一行之前斷了（agent 死了或停了，那句話可能掉了），或 agent 送來的不是 JSON |
| 5 | 自己這邊的問題：讀不了 stdin、寫不了 stdout（不是讀的人關掉那種）、找不到自己在哪、要換相對的 DIR 時找不到自己的 cwd（例如已經被刪掉） |
| 130 | 被 Ctrl-C 打斷（已經收下的話還在排隊） |

選項只認寫在最前面的：`-h`／`--help`、`-v`（只有 `say`、`ask`）、`--`。`bob/say what does -h mean` 會把整句送出去。要送開頭是 `-` 的話，前面加 `--`。

### shell 工具給模型的結果

一個 JSON 字串：`exit_code`、`stdout`、`stderr`，有需要時再加：

| 欄位 | 什麼時候 |
|---|---|
| `timed_out` | 超時。全部殺掉了是 `killed after N s`；有殺不掉的是 `stopped after N s; see not_killed` |
| `background` | 指令的 shell 結束時還有它開的程式在跑，被殺了（帶個數） |
| `killed` | 指令還沒結束，守門就收到訊號（多半是指令自己 `kill $PPID`），把它和它開的都殺了 |
| `not_killed` | 有幾個殺不掉，可能還在跑（例如 set-uid 的程式） |
| `warning` | 守門自己沒能收尾（指令把它 kill -9 了），或守門沒能變成 subreaper；指令開的程式可能還在跑 |
| `truncated` | 輸出超過 `--output-cap` |

指令被訊號殺掉時，`exit_code` 照 shell 的習慣是 128＋訊號號碼（例：被 SIGKILL 是 137）。

### 停、當掉、留下的東西

| 發生什麼 | 結果 |
|---|---|
| `ctl stop`、`ctl.in` 的 stop、Ctrl-C（SIGINT）、SIGTERM、SIGHUP（關終端機） | 正在做的那輪中斷，做過的留在對話裡；排隊的丟掉（編號回給叫停的人）；在等的連線收到 `stopped`；開著 autosave 且有新東西就先存；刪掉 `sock` 和管道；退出碼 0。收尾每一步都有時間上限，第二個訊號不會打斷收尾。正在跑的 shell 指令連同它開的所有程式都殺掉。 |
| 起來到一半（擺夾時）收到 SIGINT／SIGTERM／SIGHUP | 收乾淨（`sock`、管道刪掉，夾改回原本的權限），印一行 `stopped by SIG… while starting`，退出碼 1。擺好了、還沒開始服務時收到，就照正常停的路走，退出碼 0。 |
| `ctl cancel`、`ctl.in` 的 cancel | 只停目前這輪。做過的留下，加說明；排隊的照做。正在跑的 shell 指令連同它開的都殺掉。 |
| kill -9 | 沒存的對話沒了。問腦的連線跟著斷。shell 工具在跑的指令，連它開的所有程式（含 `setsid`、`timeout`、換了行程組的）都死掉：守門收到核心送的 SIGTERM 就收尾（測試有驗，3 秒內）。例外見「已知限制」。`sock`、管道留著，夾是 0500。 |
| 在等答案時 agent 死了 | `ask` 退出碼 4，印清楚的訊息。 |
| 同一個資料夾起第二支 | 第二支不起，說已經有人在跑（帶 pid）。 |
| agent 沒在跑時 `echo x > bob/say.in` | 正常停過：`Permission denied`，什麼都沒造出來。kill -9 過：管道還在，寫的人卡在 open，直到 agent 再起來（起來後那句會收到）。 |

## 夾裡有什麼

| 檔 | 行數 | 是什麼 |
|---|---|---|
| `agentd.py` | 2069 | agent 本身：起夾（記號、權限、上鎖、工具、decl、存檔夾、`sock`、管道）、讀回存檔、HTTP 腦（asyncio streams，http／https、Content-Length／chunked／讀到關）、socket 迴圈、排隊、四個模型工具、save／load／autosave、cancel、收尾 |
| `shellguard.py` | 153 | 第四輪新加。shell 工具的守門：subreaper、用預設訊號跑 `/bin/sh -c`、收尾時沿 `/proc` 殺光子孫、在 fd 3 回報 |
| `bobtool.py` | 218 | 工具的樣板；agentd 起來時抄成 `say`、`ask`、`ctl`、`history.out`、`state.out`（改 `TOOL` 那行和第一行），權限 0500。第五輪：`ctl save|load DIR` 的相對 DIR 先換成絕對路徑再送、用法說明 |
| `fakellm.py` | 177 | 測試用的假 `/chat/completions`：照最後一句話裡的字決定回什麼。第五輪沒改 |
| `test_agentd.py` | 1949 | 60 項單元測試 |
| `e2e.py` | 319 | 端到端：agent 和 `fakellm.py` 各自一支行程；量一輪、一次 save、autosave、閒置、延遲，並檢查（不合就退 1）。第五輪：agent 起在 `ws/`（不給 `--ws`）；「一次 save」的檢查不再算 `/tmp`、家目錄裡別的程式的事件 |
| `real.py` | 198 | 接真的模型的煙霧測試（要自己叫；約 10 次問腦；`--steps 2` 只跑一部分）。第五輪加 4b：存到第二個夾、第二支 agent `--load` 讀它 |
| `run.py` | 110 | 一次跑完：單元測試、同一支程式裡的延遲、（`--e2e`）端到端。第五輪只改暫存夾名和 `cwd=` |
| `inowatch.py` | 51 | inotify 監看（ctypes），沒改 |
| `results/round5-run-1.txt`、`round5-run-2.txt` | | 第五輪兩次 `python3 run.py` |
| `results/round5-e2e-1.txt` | | 第五輪 `python3 run.py --e2e`（改了 e2e 的一個檢查之後那次） |
| `results/round5-e2e-0-outside-noise.txt` | | 第五輪第一次 `--e2e`：單元測試過、e2e 的「一次 save」檢查被 `/tmp` 裡別的程式的事件弄壞（見「沒驗到」） |
| `results/round5-real.txt` | | 第五輪接真的模型 |
| `results/round4-*`、`round3-*`、`round2-*`、`run-*`、`e2e-3.txt`、`turn-kernel-ops.txt` | | 前幾輪的，當歷史 |

agentd.py 比第四輪（1862 行）多約 200 行：存檔夾的檢查（`open_save_dir`）、讀存檔搬成一個函數（`read_save`）、`ctl load`、`save DIR`、起來的 `--save-dir`／`--load`／`--no-load`、description 變長；拿掉 `--ws`、`--max-rounds`、`round_cap`。

第四輪比第三輪（1610 行）多約 250 行：HTTP 用戶端的轉址、路徑編碼、遮 key、沒長度的回覆（約 70 行）；起夾的記號、symlink、chmod 驗證、起來到一半的訊號（約 80 行）；shell 工具改成跟守門講話、照實寫結果（約 60 行，舊的守門 sh 和找行程組的函數拿掉了）；autosave 退避、取消時照位置補結果、拿掉 key。

## 測試與數字

重跑：

```
cd proto9/experiments/agent-sock-1202
python3 run.py            # 單元測試＋延遲，約 80 秒
python3 run.py --e2e      # 再加端到端，約 2 分半；不用 AOS home
python3 real.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna   # 真的模型，約 11 次問腦
```

單元測試的暫存夾放在系統的暫存目錄（`$TMPDIR`，通常 `/tmp`）下的 `agentd-tests-UID/`，要放別處就設 `AGENTD_TEST_TMP`。`run.py` 的延遲量測和 `e2e.py` 預設放 `~/.aos/scratch/agent-sock-1202/round5/`，可用 `AGENTD_SCRATCH` 換。

### 單元測試（60 項；`run.py` 兩次、`run.py --e2e` 裡一次，三次都全過）

第五輪改的：

- 測試裡起 agent 不再給 `--ws`，改成用子行程的 cwd（同一支程式裡的用 `Agent(cwd=...)`）。
- `test_failed_turns_keep_their_work`：以前是「到上限（`round_cap`）失敗＋腦回錯」；現在沒有上限，改成「3 次工具之後腦回錯」，驗失敗的輪留下做過的事和說明、之後照常。
- `test_say_ask_ctl_tools`：`ctl save now` 現在是存到 `./now`，不再算壞指令；改用 `ctl dump now`。錯誤訊息改成 `save [DIR], load [DIR], dump, ...`。
- 佈局：description 要有 `save [DIR]`、`load [DIR]`、`--save-dir`、`no limit`、`cwd in ctl state`。

第五輪新加的 7 項（`TestRound5`）：

- 工具在 cwd 做事：agent 的 cwd 是 `work/`，叫的人在 `/`；`SH:pwd` 印的是 `work/`、`write` 寫進 `work/`；`ctl state` 的 `cwd` 對；`--ws`、`--max-rounds` 現在退 2；`agentd.py` 裡沒有 `round_cap` 這個字。
- 沒有上限：假腦連要 60 次工具才回答，這輪做完（61 次問腦）；另一支 agent 的腦永遠要工具，等 `rounds` 過 100 後 `ctl cancel`，回 `cancelled`、問的人拿到 `cancelled`、之後腦不再被叫、`rounds` 回到 `null`、對話最後是說明。
- 存到別處、讀回來：`ctl save DIR` 建出 0700 的夾和 0400 的檔、預設存檔夾沒動、`dirty` 還是 `true`、`last_save` 指到 DIR；再問一句（沒存）後 `ctl load DIR`，回的字說丟掉了沒存的、對話跟存的時候一樣、`dirty` 是 `true`；之後的編號不重複；`ctl save`（預設）清掉 `dirty`、DIR 的那份不變；`ctl load`（預設）之後 `dirty` 是 `false`；`save bob/save/.` 當成預設的。
- 忙的時候不收、壞的存檔不動：一輪在想＋一則在排隊時，socket、工具、`ctl.in` 的 load 都回 `busy`（`ctl.in` 記在 `pipes.last_problem`）；讀壞的存檔（第 2 行不是 JSON）、空夾、不存在的夾、symlink 的夾、別人可寫的夾，都回 `load_failed`、說 `nothing changed`、dump 前後一樣；存到 symlink 的夾、別人可寫的夾、上一層不在的夾，都回 `save_failed`，symlink 指到的夾沒被寫。
- 相對路徑：agent 的 cwd 和叫的人的 cwd 不同；工具的 `ctl save rel` 存到叫的人那邊；`ctl save "sp  ace dir"`（兩個空白）照原樣；socket 的 `save rel2` 存到 agent 那邊；`ctl.in` 的 `save my dir` 存到 agent 那邊的 `my dir/`；工具的 `ctl load rel`、`ctl.in` 的 `load rel2` 都讀得回來；`ctl load ""` 退 2。
- 起來的選項：`--save-dir saves`（相對）→ `save_dir` 是絕對路徑、bob 夾裡沒有 `save/`、新建的夾是 0700、`ctl save` 寫到那裡；再起讀得回來且 `dirty` 是 `false`；加 `--no-load` 從空的開始；`--load saves --autosave 1`（預設存檔夾是空的 `bob/save/`）讀得回來、`dirty` 是 `true`、autosave 把它寫進 `bob/save/`；`--load` 不存在的夾、沒有存檔的夾退 1；`--load` 跟 `--no-load` 一起退 2；`--save-dir` 是 bob 夾本身退 1；`--save-dir`、`--load` 給 symlink 都退 1，bob 夾權限改回 0500。
- `ctl save DIR` 之後 autosave 照樣寫預設存檔夾：開 autosave 1 秒，問一句、立刻存到別處（`dirty` 還是 `true`），1 秒後 autosave 寫進 `bob/save/`；`saves` 2、`autosaves` 1、`last_save` 是預設那份；再問一句，autosave 再寫；別處那份只有第一句。

第四輪的單元測試（當歷史）。改的：

- 佈局：多驗 `.aos/agentd` 記號（0400、內容）。
- 測試用的暫存夾改用 `tempfile`；`leftovers()` 除了看命令列，也看工作目錄在不在測試夾裡，所以 tearDown 一定清得掉測試開的程式。`setsid sleep` 那項改成 `addCleanup` 清（斷言失敗也清得到）；那項現在驗的是 `setsid` 開的也被殺了、`pgrep` 找不到。
- 對時間敏感的三項放寬：三個並排的 `ask` 改成等每個 `queued` 回來再送下一個、模型慢到 2 秒；問腦時 `ctl state` 的上限從 0.2 秒放到 1.5 秒（模型 4 秒）；autosave 那項改用 1 秒和 5 秒的間隔（不再有 0.3 秒）。
- 第二輪的舊存檔：改成驗「不讀、stderr 說一次、檔不動」。
- 先放東西再起的幾項（舊 sock、`sock` 不是 socket、留下的管道）先放記號，模擬 agentd 擺過的夾。

第四輪新加的 14 項：

- M1：不空、沒記號的夾（含自己的 `say`、`.aos/decl/aos/description`）不起，整棵快照與權限完全不變；symlink 與斷掉的 symlink 不起，指到的夾不動；空的夾可以用，會有記號，之後再起認得。
- M2：一次 9 個 shell 呼叫——前景的 `timeout 4000 sleep`（`timeout_s` 1）、`bash -c 'set -m; … &'`、Python `start_new_session`、Python `setpgid`、`setsid -f`、兩層 fork、`SigIgn` 全 0、指令 `kill -TERM $PPID`（`killed`）、指令 `kill -KILL $PPID`（`warning`、沒有「killed」）；之後 `pgrep` 一個都沒有。前景 `timeout 4000 sleep` 在 `ctl cancel`、`ctl stop`、agent 被 SIGKILL、agent 收到 SIGHUP 四種情況下都死。
- M3：端點在 401 裡帶回 key；問的人看到 `Bearer ***`；指令的環境沒有 key、`/proc/<agent>/environ` 裡是一串 `*`；`ctl state`、dump、存檔、之後送給模型的請求、stderr 都沒有 key。
- 小問題：`timeout_s` 是 `"1"` 照用、`"soon"` 和 `[1]` 回 `error:`；同一個 id 兩次、三個呼叫跑到第 2 個時 cancel，補的結果按位置對上（形狀與送給模型前的檢查都對）；跑工具時 stop（開著 autosave）、重起，對話形狀對、下一次問腦的訊息合法；夾名與 `--name` 有 `\xff` 照起、沒有 traceback、名字變成替代字；最後的 chmod 失敗（退 1、沒留 `sock` 與管道）和 chmod 沒效（照起、stderr 警告、`dir_read_only: false`）；擺夾到一半 SIGTERM（退 1、收乾淨、沒有 traceback）、擺好還沒服務時 SIGINT（退 0、收乾淨）；收尾做完才到的 stop 也拿到最後一行；autosave 寫不進去時 5 秒內只試 2 次（1 秒、3 秒，下一次在 7 秒）、修好後存成功；`autosave 0.5` 不收。
- HTTP：301 帶 Location、100 Continue、`--llm-url` 寫到 `/chat/completions/` 照用、路徑有空白與 `ü` 會編碼；沒長度又不關連線 2 秒內收完；讀到關超過 64 MiB 擋下；回到一半被 RST；一次一個位元組慢慢滴、1 秒逾時照樣 1.5 秒內結束；`localhost` 只在 `::1` 有人聽時接得上。

### 數字（第五輪；`results/round5-e2e-1.txt`，假的 HTTP 端點）

| 項目 | 第五輪（e2e-1／e2e-0） | 第四輪 | 第三輪（e2e-1／e2e-2） |
|---|---|---|---|
| 一輪（2 次問腦＋1 次工具）：bob 夾／run 夾其他地方的 inotify 事件 | 0／0 | 0／0 | 0／0 |
| 一輪：agent 的 write_bytes | 0 | 0 | 0 |
| 一輪所花時間 | 0.103／0.138 s | 0.155 s | 0.062／0.055 s |
| 一次 `ctl save`：bob 夾動作（事件），全在 `save/` | 1（6） | 1（6） | 1（6） |
| autosave 5 秒、一輪＋7 秒：存了幾次 | 1 | 1 | 1 |
| 閒著 30 秒：CPU／執行緒／起的程式 | 0 ns／1／0 | 0 ns／1／0 | 0 ns／1／0 |
| `say.in` 寫入 → 這輪開始（n=10）中位數 | 1.11／1.56 ms | 1.39 ms | 1.23／1.26 ms |
| `ask` 工具，假端點（n=10）中位數 | 63.9／67.4 ms | 54.8 ms | 51.1／66.0 ms |
| `ask` socket 直接（n=50）中位數 | 8.64／7.72 ms | 4.24 ms | 5.67／6.21 ms |
| `ctl state` socket 直接（n=50） | 0.54／0.32 ms | 0.35 ms | 0.56／0.49 ms |

第五輪沒有動到一輪、存檔、閒著的路（只多了 `rounds` 的計數），數字跟第四輪同一個量級。e2e-1 跑的時候我同時在跑 `real.py`（另一支 agent 問真的模型），延遲那幾項可能被拖慢一點；e2e-0 沒有。`ask` socket 從約 4 ms 變約 8 ms 只量了這兩次，沒有追。

第四輪：一輪變慢約 0.1 秒是 shell 工具多起一支 Python 守門、收尾時再等它回報；審查探針裡單獨量 `echo` 是 0.02 → 0.04 秒。e2e 只跑了一次，0.155 秒這個數沒重複量過。

同一支程式裡的假腦（`run.py` 的 bench，第五輪 run-1／run-2）：`ask` socket 0.39／0.71 ms、`ask` 工具 47.5／51.0 ms、`state` socket 0.51／0.32 ms、`state.out` 工具 44.8／54.8 ms、`say.in` → 這輪開始 0.23／0.21 ms。第四輪：`ask` socket 0.47／0.79 ms、`ask` 工具 50.4／46.4 ms、`state` socket 0.27／0.29 ms、`state.out` 工具 52.7／56.4 ms、`say.in` → 這輪開始 0.20／0.25 ms。

### 接真的模型（`results/round5-real.txt`）

localhost:4000，chatgpt-gpt-6-luna，沒有 API key。agent 起在 `ws/` 裡（它的 cwd），不再給 `--ws`。第五輪多了 4b。共 10 次問腦，7 步全過。

| 步驟 | 過了嗎 | 時間 | 問腦次數 | 模型的回答 |
|---|---|---|---|---|
| 1 直接問（「Reply with exactly one word: pong」） | 過 | 2.30 s | 1 | `pong` |
| 2 要 shell 跑 `uname -r` | 過 | 2.94 s | 2 | `6.6.114.1-microsoft-standard-WSL2` |
| 3 write 建 note.txt 再 read（沒說在哪，就落在 cwd） | 過 | 4.09 s | 3 | `hello from bob`；`ws/note.txt` 有那一行 |
| 4 save → kill -9 → 重起 → 問剛才 `uname -r` 印了什麼 | 過 | 1.86 s | 1 | `6.6.114.1-microsoft-standard-WSL2`（讀回 3 輪 12 則） |
| 4b（第五輪新加）`ctl save <run>/save2` → 在另一個夾 `bob2/` 起第二支 agent，`--load <run>/save2` → 問第二支「剛才用 write 建的檔叫什麼、裡面是哪一行」 | 過 | 2.26 s | 1 | `` `note.txt` — `hello from bob` ``；第二支讀回 4 輪 14 則、`dirty` 是 `true`、`save_dir` 是 `bob2/save`、`ctl stop` 退 0 |
| 5a 叫它寫長文，1 秒後 `ctl cancel` | 過 | 0.00 s | 1 | 問的人拿到 `cancelled`；對話留下說明 |
| 5b 再叫它寫長文，1 秒後 `ctl stop` | 過 | 0.07 s | 1 | 退出碼 0；問的人拿到 `stopped` |

4b 跑的時候第一支 agent 還開著；第二支只認得第一支存下來的那份（第 1～4 步的對話），所以答得出來就表示 `--load` 真的把別的資料夾的存檔讀進來了。

第四輪的（`results/round4-real.txt`）六步也全過，9 次問腦。

## 第二次審查的問題，修前修後

探針是審查留下的 `~/.aos/scratch/review2-agent-sock-1202/`。修前在第三輪的程式（HEAD）上跑，結果在 `round4/before/`；修後在 `round4/after/`。q4 修後的版本改了兩處：第 3 部分 agent 不起時不去叫工具；第 5、7 部分先放記號（不然那些情況全被 M1 擋下，量不到原本要量的東西）。q6 只跑 A 部分（`q6a.py`）、q2 只跑 K 部分（`q2k.py`），是從原檔剪出來的。

| | 修前 | 修後 | 對應的單元測試 |
|---|---|---|---|
| M1 已有東西的夾（q4 第 2 部分） | 起來了；使用者的 `say` 被換成工具、自己的 description 被蓋掉；停下後夾是 0500 | 不起：「is not empty and was not set up by agentd (no .aos/agentd in it); not touching it」；檔案內容、權限 0755 都沒變 | `test_existing_directory_needs_the_marker` |
| M1 `--dir` 是 symlink（q4 第 3 部分） | 跟過去，目標夾被放滿工具、變 0500 | 不起：「is a symbolic link」；目標夾還是 0755、只有 `keep.txt` | 同上 |
| M1 其他（q4 第 4 部分） | `--dir /proc/self`：`Operation not permitted`；斷掉的 symlink：`No such file` | 都說「is a symbolic link」；一般檔說「exists and is not a directory」 | 同上 |
| M2 前景 `timeout 4000 sleep 4300`（q6 A） | 工具逾時、`ctl cancel`、`ctl stop`、agent SIGKILL 四種之後 `sleep` 和 `timeout` 都還活著；結果說「killed after 1 s」 | 四種之後都沒了 | `test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup`、`test_shell_kills_every_descendant` |
| M2 背景逃法（q5） | `setsid`、`setsid -f`、`bash -c 'set -m'`、Python `setpgid`、`start_new_session`、背景 `timeout` 六種逃掉，結果沒說 | 12 種都殺掉，結果都有 `background` | `test_shell_kills_every_descendant` |
| M2 agent SIGKILL 時（q5 最後一段） | `setsid sleep 4206` 活下來 | 8 種都沒有活下來的 | 同上、`test_sigkill_leaves_no_child` |
| M2／Low 1 指令的訊號（q5） | SIGINT、SIGQUIT 被忽略（`1 1`） | 預設（Python 看到的是 `default_int_handler` 和 `0`；`SigIgn` 全 0） | `test_shell_kills_every_descendant` |
| M2 指令把守門殺掉（q5 `kill -KILL 0`） | 舊的守門一起死，結果什麼都沒說 | `warning: … may still be running`，不說 killed | 同上 |
| M2 指令送訊號給守門（q5 `kill $PPID`、`kill -TERM 0`） | 結果什麼都沒說 | `killed: the command did not finish: the tool's process guard got a signal … and killed N process(es)` | 同上 |
| 指令被訊號殺（q5 `kill -9 $$`） | `exit_code` 137 | 137（守門照 shell 的習慣換算成 128＋N） | — |
| M3 key（q2 K） | 出現在：回給問的人 1、`ctl state` 1、dump 2、存檔 2、stderr 1、之後送給模型的請求 2；shell 指令的環境裡有 key | 全部 clean；指令的環境裡沒有 | `test_api_key_never_leaks` |
| Low 2 `timeout_s: "2"`（q5） | 不理，跑到 8 秒的上限 | 2.05 秒停 | `test_timeout_strings_and_duplicate_ids_on_cancel` |
| Low 5 最後的 chmod 失敗（q8 第 2 個） | 退 1，`sock`、`say.in`、`ctl.in` 留在 0700 的夾裡 | 退 1，什麼都沒留，夾是 0500 | `test_final_chmod_fails_or_is_ignored` |
| Low 6 轉址（q1） | `HTTP 301 from …: (empty)` | `HTTP 301 from …: redirected to http://…; agentd does not follow redirects (give that address with --llm-url)` | `test_redirect_continue_and_target` |
| Low 6 `--llm-url …/v1/chat/completions`（q1） | 送到 `/v1/chat/completions/chat/completions` | 送到 `/v1/chat/completions` | 同上 |
| Low 6 路徑有空白、`ü`（q1） | 原樣送出（`POST /v 1/ü/…`，不合法的請求行） | `POST /v%201/%C3%BC/chat/completions` | 同上 |
| Low 6 沒長度、完整 JSON、不關連線（q1） | 等到逾時（1.5 s）才算失敗 | 0.20 秒收下 | `test_body_ends` |
| Low 7 第二輪的舊存檔（q4 第 7 部分） | 讀進來；`save/` 的檔刪掉後又默默讀舊的 | 不讀，stderr 說一次 | `test_half_written_broken_and_old_save_files` |

q9（起不來時夾的權限有沒有改回去）前後一樣，都對。q1 其他項目前後一樣，只有錯誤訊息裡伺服器送來的那段改成先遮 key 再截短（印出來從 `b'…'` 變成 `'…'`）。

## 第一次審查的問題（第三輪修的，當歷史）

探針是 `~/.aos/scratch/review-agent-sock-1202/`；修前修後在 `round3/before/`、`round3/after/`。

| | 修前 | 修後 |
|---|---|---|
| H1 Ctrl-C 在問腦時 | 20 次有 15 次卡住不退 | 40 次 0 次卡住 |
| H1 收尾時夾 chmod 000 | 卡住不退 | 4 秒內退，`sock` 也刪了 |
| H2 孤立代理字元 | 之後 dump、save、stop 都壞 | 換成替代字，都正常 |
| H3 stderr 壞掉 | 那輪卡住、之後都不做 | 照常 |
| M1～M8 | edit 非 UTF-8 整輪壞、`-h` 被吃、超長行吃掉下一行、SIGHUP 直接死、`server &` 等到逾時、空回覆、權限太開 | 都修了（細節見 git 裡第三輪的 README） |

## 【擬】（brief 沒說、我自己定的，請看）

第五輪新加或改過的：5、7、47、50、62、63、71，和新的一段 72～88（「第五輪」）。標「第四輪」的是第四輪的。brief 自己標【擬】的也列在這裡，讓你一起看。第五輪 brief 寫的細項（save DIR 是另存一份、load 忙時不收、壞的不動、`--load`／`--save-dir`／`--no-load`、相對路徑怎麼算、`ctl.in` 的 DIR 是剩下的整行）全照做，也都算【擬】。

**起法與結構**

1. 起法是 `agentd.py --dir DIR [選項]`，前景跑，log 寫 stderr（只有起、停、讀回、失敗的輪、存檔失敗、管道問題幾行），不自己變背景。寫 stderr 失敗就算了；但 stderr 如果是一條塞滿沒人讀的管道，寫的那一下會卡住。
2. 用 asyncio、一條執行緒。問腦是 HTTP，在這條執行緒裡做；shell 是子行程。等它們時 socket、管道照樣處理。
3. 「已經有人在跑」用 flock 鎖 bob 資料夾本身判斷，不另外放鎖檔。拿到鎖時，留下來的 `sock` 一定是死掉的那支的，直接刪；`sock` 不是 socket 就不碰、報錯。
4. `sock` 綁的時候先把 umask 設成 177，不會有一瞬間是開的。listen backlog 511。
5. （第五輪改，使用者定的）一輪問腦幾次不設上限，沒有 `round_cap`。腦回錯就讓這輪失敗（`brain_error`），不重試。
6. 送給腦的是：系統提示＋全部結束了的輪＋這一輪。不壓縮、不截短（見「已知限制」）。
7. 模型工具：`shell`、`read`、`write`、`edit`。`read`／`write`／`edit` 只認一般檔、相對路徑照 agent 的 cwd 算（第五輪：沒有 ws 了）、不限範圍；`edit` 只改 UTF-8 檔。任何工具出錯都回 `error: …` 給模型，不讓整輪失敗。參數是空字串當成 `{}`。
8. 工具是 `bobtool.py` 的抄本，改 `TOOL` 那行；第一行換成 `#!<agent 用的 python> -I`。每次起來時內容或權限不一樣才重寫；上次留下的 `.X.new` 起來時刪掉。
9. 多一個 `--brain echo`，給人試用；單元測試用 `FakeBrain`。
10. 叫 `ask` 的人中途斷線，那一輪照樣做完、留在記憶體，答案沒人收。
11. 收尾完、程式要退出時，再來的 SIGINT／SIGTERM／SIGHUP 不理。
12. （第四輪）起來到一半收到 SIGINT／SIGTERM／SIGHUP：擺夾中就中斷、收乾淨、退出碼 1；擺好了還沒開始服務，就記下來，一開始服務就照正常停的路走，退出碼 0。
13. （第四輪）`--name`、夾名裡的壞位元組，每個換成一個 U+FFFD；名字裡的換行換成空白。
14. （第四輪）Python 低於 3.11 就不起，說要 3.11。

**夾**

15. （第四輪）記號是 `.aos/agentd`，一般檔 0400，內容一行英文（見上）。放在 `.aos/` 底下，因為那裡本來就是給 aos 的東西；名字用程式名。
16. （第四輪）夾是空的（或不存在）才算第一次用；這時第一件事就是建 `.aos/` 和記號，所以擺到一半失敗，下次還認得是自己的。
17. （第四輪）不空又沒記號就不起，在改任何權限之前就擋。檢查記號時不跟 symlink（`.aos` 是 symlink 也算沒有）。
18. （第四輪）`--dir` 最後一段是 symlink 就不起（`O_NOFOLLOW`），不幫忙解開。中間的 symlink 照跟。
19. 夾本身擺好後 0500，停下後也留 0500。只在起來、停下時改 0700。起來失敗就改回原本的權限。
20. （第四輪）最後改 0500 那一下失敗，就跟其他擺夾失敗一樣收（刪 `sock` 與管道、改回原本的權限、退 1）。改了但沒生效（有些檔案系統不理 chmod）：照起，stderr 寫一行警告，`ctl state` 的 `dir_read_only` 是 `false`。
21. `.aos` 底下每一層資料夾都是 0500（起來寫 decl 時暫時 0700）。
22. 既有的夾是 0755 也收（只擋別人能寫的），起來後變 0500。
23. 收尾時用起來時開著的 dir_fd 刪 `sock` 和管道，所以夾被 chmod 000 或被改名，照樣刪得掉。

**socket 與工具**

24. socket 上只有三種 op：`say`、`ask`、`ctl`（帶 `cmd` 字串，跟 `ctl` 工具的參數、`ctl.in` 的一行同一種寫法，同一個函數解析）。
25. `dump` 在 socket 上一行一則 `{"dump": {...}}`，最後一行 `ok`；只印結束了的輪。
26. `ctl` 各指令印的字：`save` → `saved N turns to save/saved.jsonl (B bytes)`；`autosave` → `autosave every N s (...)`／`autosave off`；`cancel` → `cancelled turn N`／`turn N is being cancelled`／`no turn in progress; nothing cancelled`；`stop` → `stopped`（有先存就加 `(saved first)`）；`state` → 一行 JSON；`dump` → JSONL。
27. 編號接著存檔裡的 `next_id` 往下編。沒存就重起，編號可能跟丟掉的那些重複。
28. 工具的選項只認最前面的；不認得的選項退 2，叫人用 `--`。
29. 工具的退出碼多一個 5（自己這邊的問題），130 是 Ctrl-C。非 UTF-8 的參數或 stdin 算用法錯（2）。
30. 送的東西超過 1 MiB：工具照送，agent 回 BadRequest 後關掉，工具印出來、退 1。
31. 連上 30 秒沒送一行就關（brief 的【擬】）。
32. （第四輪）收尾做完之後才讀到的 `stop`，連線還開著就回最後那一行（盡量，不保證）。

**HTTP 腦**

33. `--llm-timeout` 預設 300 秒（brief 的【擬】），算整個呼叫。
34. 送的內容只有 `model`、`messages`、`tools`、`stream: false`。標頭：`Host`、`User-Agent: agentd`、`Content-Type`、`Accept`、`Accept-Encoding: identity`、`Connection: close`、`Content-Length`，有 key 再加 `Authorization`。每次問腦開一條新連線。
35. 主機名：IP 直接用；`localhost` 依序試 127.0.0.1、::1；其他名字在 agent 那條執行緒裡同步查 DNS。（第四輪）主機名不是 ASCII 就不起，叫人用 `xn--` 的寫法。
36. https 用系統預設的 CA，一定驗憑證，沒有關掉驗證的選項。
37. 回覆最大 64 MiB，標頭最多 64 KiB、200 行。1xx 回覆略過。
38. （第四輪）3xx 不跟，錯誤訊息寫 `redirected to <Location>; agentd does not follow redirects (give that address with --llm-url)`。
39. （第四輪）`--llm-url` 去掉結尾的 `/` 之後已經是 `…/chat/completions` 就照用，否則接上。路徑和 query 裡的空白、控制字元、非 ASCII 用 `%XX`（UTF-8）編碼；其他照原樣送。
40. （第四輪）沒有長度（不是 chunked、沒有 Content-Length）的回覆：讀到伺服器關為止；但只要 0.2 秒沒有新資料、而且已經收到的是一份完整的 JSON，就算收完。只在安靜的時候試著解析，所以大回覆不會一直重解。
41. 回的訊息怎麼收：`content` 是 list 就接起 text 的部分；`content` 空但有 `refusal` 就用它；`arguments` 是物件就轉成字串；沒有 `id` 就自己編一個；只留 `role`、`content`、`tool_calls`。沒內容也沒工具呼叫是 `brain_error`。
42. （第四輪）遮 key：key 有設，就把回覆、錯誤訊息、`last_error`、`finish_reason` 等所有從 HTTP 來的字串裡的 key 換成 `***`；先遮再截短，所以不會留下半截。key 不管多短都遮（很短的 key 可能把一般文字裡同樣的字也換掉）。
43. （第四輪）`OPENAI_API_KEY` 起來時讀一次，然後從環境拿掉（brief 的【擬】）；拿掉之前先把 agent 自己環境區塊裡那段值蓋成 `*`，因為 `/proc/PID/environ` 看的是那一塊，`unsetenv` 不會改它。用 `--brain echo` 時也照樣拿掉。

**孤立代理字元**

44. 進門的地方（socket 的 text、模型的回覆、模型給的工具參數、讀回的存檔）一律把孤立代理字元換成替代字。編 JSON 的函數就算還是遇到，也改用 ASCII 跳脫，不會丟例外。

**失敗、取消的輪**

45. 失敗、`cancelled`、`stopped` 的輪都留在對話裡（brief 的【擬】）：先把還沒有結果的工具呼叫補一則 `error: no result: the turn ended before this call finished (it may have started)`，再加一則 assistant 訊息 `[agentd] Turn N ended without an answer: …`。（第四輪）哪些呼叫沒結果是照位置算的：最後一則 assistant 之後有 k 則工具結果，就是第 k＋1 個起都沒有（兩個呼叫同一個 id 也對得上）。
46. `ctl cancel`（brief 的【擬】）：只停目前這輪，排隊的接著做；回覆最多等 5 秒等那輪真的停下，等不到回 `cancelling`。

**存檔**

47. 存檔在預設存檔夾的 `saved.jsonl`，0400；預設的 `bob/save/` 是 0700，起來時就建（權限不對就改回 0700）。存的設定只有 `autosave`。
48. 寫法：暫存檔 O_EXCL|O_NOFOLLOW、寫完、fsync、改 0400、改名、再 fsync `save/`。全部用 dir_fd。
49. （第四輪改）bob 夾裡第二輪留下的 `saved.jsonl` 不再讀（使用者不保留舊格式相容）；看到就在 stderr 說一次，不刪。
50. 起來時存檔讀不懂就不起，訊息帶第幾行，叫人自己搬走或用 `--no-load`；夾的權限改回原樣。
51. 手動 `save` 不管有沒有新東西都寫。save 在 agent 的那條執行緒裡同步做。

**autosave**

52. 「有新東西」只算結束了的輪（含失敗、取消的）。改 autosave 設定不算。
53. 計時：從乾淨變成有新東西的那一刻起，排一個計時器；到了就存。乾淨的時候一個計時器都沒有。手動 save 會把等著的計時器取消。
54. （第四輪）存失敗之後，下一次等 間隔×2、×4、×8……最多 10 分鐘（間隔本來就超過 10 分鐘就照間隔）；存成功一次就回到原本的間隔。log 每次失敗寫一行，帶下次多久後試。
55. （第四輪改）秒數至少 1（`ctl autosave`、`--autosave`、存檔裡讀回的都一樣；存檔裡的值小於 1 就當成關）。
56. 開著 autosave 時，正常停如果有新東西會先存一次；沒開就什麼都不存。

**管道（`say.in`、`ctl.in`）**

57. 權限 0200。agent 先用 0600 建、自己用 O_RDWR 開著、確認是自己的管道，再改成 0200。
58. 上次當掉留下的管道照用，不刪了重建。同名的東西不是管道就不起、不動它。
59. 一行一則，`\n` 分。空白行略過。壞位元組換成替代字。一行最長 1 MiB。
60. 最後一段沒有換行時，安靜 1 秒後當成一整行收下。
61. 兩個人同時寫超過 4096 位元組的行會混在一起（description 有寫）。
62. `ctl.in` 收 `save [DIR]`、`load [DIR]`、`autosave N|off`、`cancel`、`stop`；`dump`、`state` 擋下。`ctl.in` 的 `load` 不收（忙、讀不懂）時記在 `ctl state` 的 `pipes.last_problem`、算進 `pipes.bad`。

**shell 工具（第四輪整段重寫）**

63. 每個指令由 `shellguard.py` 跑：`<agent 的 python> -I -S shellguard.py COMMAND`，工作夾是 agent 的 cwd，自己一個 session，stdin 是 `/dev/null`，fd 3 是回報管道。agent 對守門設 `PR_SET_PDEATHSIG = SIGTERM`（agent 死了，連 kill -9，守門都收到 SIGTERM）。
64. 守門先 `prctl(PR_SET_CHILD_SUBREAPER)`，再 fork 出 `/bin/sh -c COMMAND`：所有訊號回到預設、訊號遮罩清空、fd 3 關掉。指令和守門同一個行程組。
65. 指令的 shell 結束時，守門在 fd 3 寫 `exit CODE`（被訊號 N 殺的寫 128＋N），放掉輸出管道，然後等。agent 收到後最多再等 0.3 秒讓輸出收完。
66. 收尾一律由守門做：agent 在指令結束後、逾時、cancel、stop 時送 SIGTERM 給守門。守門沿 `/proc/*/stat` 的父子關係找出所有還活著的子孫，全部 SIGKILL，回收，再找，直到一個都沒有或過了 2 秒；然後寫 `done 殺了幾個 還活著幾個 是否subreaper`、退出。agent 最多等 3 秒拿這行回報。
67. 結果怎麼寫見上面「shell 工具給模型的結果」。原則：只有守門確認一個不剩，才寫「killed」；不確定就寫「may still be running」。
68. 守門沒回報（例如指令把它 kill -9 了），agent 再對它的行程組送一次 SIGKILL，然後照實說可能還有程式在跑。
69. 指令結束時還在跑的背景程式：殺掉（brief 的【擬】）。現在沒有辦法讓模型在工具裡留著東西跑（第三輪說的 `setsid … &` 不再有用）。
70. `timeout_s` 收數字或數字字串；NaN、0、負數用預設；其他型別或不是數字的字串回 `error:`。最多是 `--shell-timeout`。指令裡有 NUL 字元回 `error:`。

**第五輪：cwd、不設上限、save／load 指定資料夾**

72. 模型工具的工作夾是 agent 起來時的 cwd，記成絕對路徑字串（不是開著的 fd）。之後那個夾被改名或刪掉，工具會照舊路徑找、可能失敗。`Agent()` 留了一個 `cwd` 參數給同一支程式裡的測試用，命令列沒有選項。
73. `ctl state` 的 `rounds`：這輪到現在問腦幾次（開始問就算，所以正在想的那次也算進去）；沒有在做的輪是 `null`。上一輪問了幾次不留。
74. 「預設存檔夾」只有一個：`--save-dir` 給的，沒給就是 `bob/save/`。autosave、不帶 DIR 的 `save`／`load`、起來時（沒給 `--load`）都用它。
75. `dirty` 的意思是「有還沒存進預設存檔夾的東西」。`ctl save DIR`（別處）不改 `dirty`、不改 `saved_at`、不取消等著的 autosave 計時器、存失敗也不讓 autosave 退避。（eca-aos 建議的規則，照做。）
76. 給的 DIR 跟預設存檔夾是同一個夾（換個寫法，例如 `bob/save/.`）就當成存到預設的：清掉 `dirty`。用 dev＋inode 比，不比字串。
77. `ctl load` 把 autosave 設定也換成存檔裡的（brief 說「restorable settings」一起換）。所以 load 一份沒開 autosave 的存檔，autosave 會被關掉；回的字會寫 `autosave off`。起來時的 `--autosave` 照舊蓋過存檔裡的，但只管起來那一次，之後的 `ctl load` 不再看它。
78. `ctl load` 之後編號接著 `max(現在的下一號, 存檔的 next_id, 存檔裡最大的輪號＋1)`，不會跟這次已經發過的號碼重複。`failed_turns`、`saves` 這些計數不跟著換。
79. `ctl load`（從預設的）之後 `dirty` 是 `false`、`saved_at` 是存檔裡的；從別處讀的 `dirty` 是 `true`，有開 autosave 就會在一個間隔後把它存進預設存檔夾。起來時 `--load DIR` 也是一樣的規則。
80. 「忙」的意思：正在做一輪，或有排隊的話。忙就回 `busy`、什麼都不動。沒有「等忙完再讀」。
81. save 時 DIR 不在就只建最後一層（0700）；上一層不在就回錯，不幫忙 `mkdir -p`。load 和 `--load` 不建。
82. DIR 的檢查（save、load、`--save-dir`、`--load` 都一樣）：最後一段是 symlink 不收（中間的照跟）；不是自己的不收；group 或 others 可寫的不收。已經在的 DIR 權限不動（只有 `bob/save/` 會被改回 0700）。存檔本身也要是自己的、一般檔（以前沒查；順手加上 `O_NONBLOCK` 開，有人放一個管道叫 `saved.jsonl` 也不會卡住 agent）。
83. DIR 是那行 `save`／`load` 後面剩下的全部，去掉前後空白，可以有空白、不能有 NUL；`~` 不展開。`ctl` 工具的多個參數用一個空白接起來當一個 DIR（`ctl save my dir` 等於 `ctl save "my dir"`）；`ctl save ""` 是用法錯。
84. `ctl` 工具把相對的 DIR 換成「`os.getcwd()` ＋ DIR」再送，不整理 `..`（跟核心走路徑的方式一樣）。找不到自己的 cwd 退 5。
85. `--save-dir` 不能是 bob 夾本身（它不能寫）；起來時就擋。`--save-dir` 是相對的照起 agent 時的 cwd 算。
86. `--load DIR` 裡沒有存檔就不起（是明白要讀那一份）；預設存檔夾沒有存檔就照舊從空的開始。`--load` 跟 `--no-load` 不能一起給（argparse 擋，退 2）。
87. 回覆裡的 `file`：預設存檔夾是 `bob/save/` 時寫 `save/saved.jsonl`（跟以前一樣，照 bob 夾算）；其他（`--save-dir`、`save DIR`）寫絕對路徑。
88. 兩支 agent 用同一個存檔夾不擋（沒有鎖）；最後存的贏。

**description**

71. `description` 不寫絕對路徑（預設存檔夾寫成「`save/` unless the agent was started with --save-dir」，真正的位置叫人看 `ctl state` 的 `save_dir`）。第五輪多寫了：工具在 agent 的 cwd 做事、一輪不設上限、`rounds`、`save [DIR]`／`load [DIR]` 的規則、DIR 怎麼算。第四輪多寫了：`.aos/agentd` 是記號、agentd 不收別的不空的夾；`autosave` 至少 1 秒、失敗會越等越久；`cancel` 會印 `cancelled turn N` 或 `turn N is being cancelled`。

## 已知限制

- **對話不壓縮。** 對話只會越來越長。長到超過模型的 context 之後，每一輪都會失敗（`brain_error`，訊息是端點回的錯）。現在的辦法是從空的開始（`--no-load` 重起，或 `ctl load` 一份短的存檔），之前的對話就不在記憶體裡了。
- **一輪不設上限，所以模型一直要工具時，這輪就一直跑**：直到有人 `ctl cancel`（或 `ctl stop`），或對話長到超過模型的 context、那次問腦失敗（`brain_error`）為止。這中間每次問腦都花錢、對話一直變長。agent 自己不會發現。要看有沒有這種事，看 `ctl state` 的 `rounds`。
- **兩支 agent 共用一個存檔夾不擋。** 最後存的蓋掉前面的。`--load` 讀別人的存檔夾之後，自己的 autosave 照舊寫自己的預設存檔夾，不會寫回去。
- **`ctl load` 讀的是整份存檔，沒有大小上限**，在 agent 那條執行緒裡同步讀；很大的存檔讀的時候 agent 不回 socket。沒量。
- **DNS 是同步查的。** 主機名不是 IP 也不是 `localhost` 時，查 DNS 那一下 agent 不回 socket。慢的 DNS 會讓 `ctl state` 跟著慢。沒量。
- **shell 工具殺不到的：**
  - 交給外面的服務去起的程式，不是指令的子孫：例如 `systemd-run --user`、已經在跑的 tmux／screen server 開的新視窗、`at`、D-Bus 叫起來的服務。
  - 指令自己把守門 kill -9 掉之後再開的、或已經離開行程組的。結果會寫 `warning: … may still be running`。
  - set-uid 的程式（`sudo` 那些）不能送訊號。結果會寫 `not_killed`。
  - 2 秒內殺不完的（例如 fork bomb）。結果會寫 `not_killed` 帶個數。
- 每次 shell 呼叫多起一支 Python，約多 20 ms。
- 有些檔案系統不理 chmod：夾就沒辦法擋 `echo x > say.in`（會在 agent 停著時造出一般檔）。agent 照起、會警告。

## 沒驗到、做不到的

- 真的模型只接過 localhost:4000 這一個（chatgpt-gpt-6-luna）。沒試 https 的真端點、沒試要 key 的真端點；遮 key 只用假端點驗過（401 帶回 Authorization）。
- 真的模型沒試「跑工具時 cancel」留下的形狀送回去會不會被收；照 OpenAI 的規則是合法的，單元測試用假端點和檢查函數驗過。
- `/proc/PID/environ` 蓋掉 key 那一招只在這台的 glibc 上試過。agent 記憶體裡還有 key（要送出去）；同一個使用者的程式如果能 ptrace agent（`ptrace_scope` 是 0 的機器），還是讀得到。這台是 1（只能 ptrace 自己的子孫，shell 指令是 agent 的子孫但 agent 不是它們的子孫），沒試。
- Python 3.11 沒跑過，只跑過 3.12.3。只在公司這台（WSL2，Linux 6.6，`/bin/sh` 是 dash）跑過；家機沒跑。
- e2e 第五輪跑了兩次：第一次的 `CHECK one save` 沒過，原因是那一下這台的 `/tmp` 有別的程式（`inkos-*`）在動，舊的檢查把「外面」的事件也算進去了；我把那個檢查改成只看 bob 夾和 run 夾（跟其他檢查一樣），第二次全過。第一次的輸出留在 `results/round5-e2e-0-outside-noise.txt`。
- 第四、五輪的改動沒有人審過。
- `ctl load` 從另一個帳號擁有的夾讀、或存檔是別人的：程式會擋，但這台只有一個帳號，單元測試沒辦法做出「別人的夾」，沒驗。
- 起來的 cwd 被刪掉或改名之後，工具會怎樣：沒試（見【擬】72）。

## 照規範做時卡到的地方（給規範的回饋）

前幾輪寫的照舊有效（socket 能 connect 不能 `>>`、能執行一定能讀、工具其實是投遞的另一個入口、`.in`／`.out` 名字與權限是兩件事、`cat history.out` 印的是程式）。

1. 第三輪提的「第 2 條沒說資料夾」已經在頂層 spec 第 2 條補了（7810d2caa）。
2. 第 3 條「個體可以把自己的資料夾擺成不能寫來擋」做得到，也有用。代價是個體自己要在起來、停下時改權限，而且當掉之後留下的管道還在，寫的人是卡住（不是失敗）。
3. 全部只給主人之後，別的帳號看 bob 夾什麼都不能用，連 description 都讀不到。如果之後要讓別的帳號用，得另外定 group 的權限。
4. proto9 spec 第 44 條已經改成「拿來執行的」，「現在照這條做的程式」也指到這裡了。剩一個小地方：那句還寫 `history.out`、`state.out` 是「只能執行的工具」，可以跟條文一起改成「拿來執行的」。這個夾以外我沒動。
5. 第四輪新碰到的：**「這個夾是誰擺的」沒有規範。** M1 要分得出「agentd 擺過的夾」和「使用者自己的夾」，我放了一個記號檔 `.aos/agentd`。這跟 `.aos/decl/aos/...` 的宣告是不同性質的東西（是給程式自己認的，不是給別人看的）。如果之後別的常駐程式也要佔一個夾，可能值得定一個共用的寫法（例如放在 `.aos/` 底下哪裡、內容要不要有程式名）。
