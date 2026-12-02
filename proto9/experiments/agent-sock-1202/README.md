公司小實驗（12-02，eca-aos 派 opus）：一隻最小的常駐 agent——一支 Python 程式，腦是 OpenAI 形狀的 HTTP（`/chat/completions`）。做了六輪：第一、二輪把它做出來、改成預設不寫檔；第三輪不再靠 proto8、夾擺好後不能寫、加 `ctl cancel`；第四輪修第二次審查找到的 M1～M3 和小問題；第五輪拿掉 `--ws`、一輪不設上限、save／load 可以指定資料夾；第六輪照使用者 12-02 下午定的改：agent 的 cwd 是它的工作區，它的本體是 `/proc/<PID>`；工作區裡放 `.aos/agent/`；放工具的夾預設在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`；起來的四種情況、`--def`、同一個夾的第二支；第七輪（這份 README 寫的是第七輪做完的樣子）照 [架構.md](架構.md) 把 `agentd.py` 拆成 `core/` 和 `parts/`，每個檔最多 300 行，行為不變，加了給新功能用的接點。第一到五輪的程式是 9a6c6c6b3、737df56d4、44b466a9a、4d7ede95a、d7d790c2e；第三輪的程式審過兩次。第四到七輪的改動本身還沒有人審。

# agent-sock-1202

← [proto9](../../README.md)｜為什麼做：[fsm-agent寫檔量測與常駐化-1202](../../../proto8/thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)（第六輪照的是「預設存讀的地方」到最後那幾節）｜照的概念與規範：頂層 [concept](../../../spec/concept.md)、[spec](../../../spec/README.md) 第 1、2、3 條；[proto9 spec](../../spec/README.md) 第 7、8、44 條｜第三輪照的設計頁：`~/.aos/scratch/agent-sock-1202/design/agent-sock.html`

第七輪只改了這個夾。沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent。暫存在 `~/.aos/scratch/agent-sock-1202/round7/`（第六輪的 `agentd.py`、`bobtool.py`、`test_agentd.py` 也備份在那裡）。測試、e2e、`real.py` 用的 `XDG_RUNTIME_DIR` 都是自己的暫存夾，沒有用真的 `/run/user/1000`。

## 先講結論

第七輪（拆檔）：

- **`agentd.py` 拆完了。** 現在 `agentd.py` 11 行，叫 `core/main.py`。`core/` 26 個檔、`parts/` 5 個檔（say、ctl_run、ctl_save、shell、files）。除了 `test_agentd.py`（2419 行）以外，每個 `.py` 都不超過 300 行，最長的是 `e2e.py` 298 行、`core/brain_http.py` 262 行。`run.py` 先查行數，有超過的就算失敗。
- **行為照舊。** 舊的 68 項單元測試照過（只改了怎麼叫到 core 的內部，見下方「第七輪」）；`run.py` 兩次、`run.py --e2e` 一次都全過；接真的模型 8 步全過。舊的請求寫法（`{"op","text"}`、`{"op","cmd"}`）照收，回的欄位一樣。和第六輪不一樣的地方列在「第七輪」那節，大多是工具的錯誤訊息和 `-h` 改由 agent 給。
- **加了給新功能用的接點**：事件（`agent.bus`）、登記表（`agent.reg`）、`call`、一般的請求格式 `{"op","args","stdin","cwd"}`、`ctl pause`／`ctl resume`、`agent.loop`／`agent.conv`／`agent.settings` 的接口、存檔第一行的 `parts`。`client.py`（取代 `bobtool.py`）不認得任何指令，加指令不用改它。這些有 29 項新測試（`tests/`）。
- **寫新功能的說明在 [parts/README.md](parts/README.md)**，裡面的例子（`tests/part_note.py`，28 行）有測試跑過。[架構.md](架構.md) 改成實際的名字，和第一版的圖不一樣的地方在它最後一節。

第六輪做的（當歷史）：

- **起法變了。** 先 `cd` 到要它做事的資料夾（工作區），再起 `agentd.py`，不用給 `--dir`。之後在工作區用 `./.aos/agent/use/ask "…"` 叫它。
- **工作區裡有 `.aos/agent/`**（第一次起來時建，只給主人）：
  - `running`：誰在這裡做事（JSON）。agent 活著時鎖著它。正常停時刪掉。
  - `proc` → `/proc/<PID>`：agent 這支行程本身。`cat ./.aos/agent/proc/status` 看得到。
  - `use` → 每支行程的夾：工具和投遞目標都在那裡。
  - `saved.jsonl`：存過才有。這裡是預設存讀的地方（`ctl save`、`ctl load`、autosave、起來時自動讀）。
- **每支行程的夾**（以前的 bob 夾）預設在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`（記憶體檔案系統）。裡面跟以前一樣，只是沒有 `save/` 了。正常停時整個刪掉。被 kill -9 留下的，下一支用預設位置的 agent 起來時清掉。沒有 `XDG_RUNTIME_DIR`（或不能用）時改放 `$TMPDIR/aos-<uid>/proc/<PID>/`（`TMPDIR` 沒設就是 `/tmp`）。`--dir` 還能用，就是固定位置，規則照舊。
- **起來的四種情況**照使用者定的做（見「起來時怎麼決定」）：什麼都沒給就讀 `.aos/agent/` 的存檔，沒有存檔就用內建的值起一支新的；`--def` 起一支新的；`--load` 讀那一份；兩個都給就定義照 `--def`、對話照 `--load`。每一項設定的優先序：選項 ＞ `--def` ＞ 存檔裡記的 ＞ 環境變數 ＞ 內建。
- **存檔多記了定義**（名字、系統提示、模型、位址、autosave；不記 key）。格式升到 2。第五輪的存檔（格式 1）不讀，訊息說清楚。所以 kill -9 之後在同一個夾光起，回來的是同一支 agent。
- **`--def PATH`**：PATH 是檔就是定義檔（JSON）；是資料夾就看它的宣告 `.aos/decl/aos/agent/def/path` 說定義檔在哪。
- **同一個夾起第二支**：在終端機上會問要不要改用 `.aos/agents/<名字>/`；不在終端機上就不起，訊息叫你加 `--agent-dir .aos/agents/<名字>`。
- 做事時照樣不寫檔：一輪在每支行程的夾和 `.aos/agent/` 都是 0 個檔案動作（單元測試和 e2e 都驗了）。起來時寫 `running` 和兩個連結、停下時刪掉，跟擺 `sock`、工具同一類。
- **順手修了 shell 守門的一個競爭（第四輪就有）。** 跑得很快的指令（例 `pwd`），守門在等 agent 的訊號時用 `signal.pause()`；訊號剛好在進 `pause()` 之前到，守門就永遠等下去，agent 等 3 秒後殺掉它，還跟模型說 `warning: the tool's process guard ended without cleaning up`。第六輪跑單元測試時碰到一次。探針：修前 300 次 `pwd` 有 3 次，修後 600 次 0 次。改成每 50 ms 看一次（`shellguard.py` 5 行）。
- **單元測試 68 項**（第五輪 60 項，加 8 項；改了的見「單元測試」）。最後的程式上 `run.py` 兩次、`run.py --e2e` 一次都全過（中間兩次沒過的原因見「沒驗到」）。
- **接真的模型 8 步全過**（`results/round6-real.txt`）。新加的兩步：kill -9 之後在同一個夾光起（環境裡沒有位址和模型），回來的名字、模型、位址都對，也記得之前的對話；`--def` 檔起一支新的，答得出定義裡給的名字。

第五輪做的（當歷史）：拿掉 `--ws`（cwd 就是工具做事的地方）；一輪問腦不設上限（`ctl state` 的 `rounds`）；`ctl save [DIR]`、`ctl load [DIR]`、`--save-dir`、`--load`、`--no-load`。第四輪做的見「第二次審查的問題，修前修後」。

## 怎麼用

```
cd ~/proj                                   # 工作區：模型的工具在這裡做事（agent 的 cwd）
python3 ~/aos/.../agentd.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna
                                            # 前景跑；Ctrl-C、kill、關終端機、ctl stop 都會收
./.aos/agent/use/ask "list the files here"  # 等答案、印出來（在工作區以外就給完整路徑）
./.aos/agent/use/say "do this later"        # 印編號就回
echo "do this later" > ./.aos/agent/use/say.in
./.aos/agent/use/ctl save                   # 存到 ./.aos/agent/saved.jsonl
./.aos/agent/use/ctl save snap1             # 另存 ./snap1/saved.jsonl（照你所在的資料夾算）
./.aos/agent/use/ctl load snap1             # 把記憶體裡的對話換成那一份；正在做事時不收
./.aos/agent/use/ctl load                   # 換回 ./.aos/agent 那份
./.aos/agent/use/ctl state                  # 一行 JSON（cwd、agent_dir、proc_dir、save_dir 都在裡面）
./.aos/agent/use/ctl cancel                 # 停掉目前這輪
./.aos/agent/use/ctl stop
cat ./.aos/agent/running                    # 誰在這裡做事
cat ./.aos/agent/proc/status                # agent 這支行程（/proc/<PID>）

python3 .../agentd.py                       # 之後在同一個夾什麼都不給：讀回 ./.aos/agent 的存檔，
                                            #   名字、系統提示、模型、位址、autosave 都照存的
python3 .../agentd.py --def ~/defs/bob.json # 照定義起一支新的（不讀存檔）
python3 .../agentd.py --load ~/saves/x      # 讀那一份；定義照那一份記的
python3 .../agentd.py --def D --load ~/saves/x   # 定義照 D，對話照 ~/saves/x
python3 .../agentd.py --no-load ...         # 有存檔也從空的開始
python3 .../agentd.py --agent-dir .aos/agents/two ...   # 同一個夾的第二支（見下）
python3 .../agentd.py --dir ~/bob ...       # 每支行程的夾放固定的地方（第五輪以前的用法）
python3 .../agentd.py --brain echo          # 不問腦，回 "echo: ..."，試用
printf '{"op":"ctl","cmd":"state"}\n' | nc -U ./.aos/agent/use/sock   # 沒有工具也行
```

位址和模型名都沒有內建值。選項、`--def`、存檔、環境變數都沒有，就不起，訊息說缺哪一個。

環境變數：

- agent 自己讀：`OPENAI_BASE_URL`、`OPENAI_API_KEY`、`AOS_AGENT_MODEL`（位址和模型在優先序裡排在存檔之後，見下）、`XDG_RUNTIME_DIR`（每支行程的夾放哪）、`TMPDIR`（`XDG_RUNTIME_DIR` 不能用時）。有 key 就送 `Authorization: Bearer …`，沒有就不送。
- key 讀完就從 agent 的環境拿掉，所以 shell 工具跑的指令看不到。key 不進存檔。
- 不用代理：`HTTP_PROXY`、`HTTPS_PROXY`、`NO_PROXY` 這些都不看，一律直接連。
- https 用 OpenSSL 的預設信任清單；OpenSSL 自己會看 `SSL_CERT_FILE`、`SSL_CERT_DIR`。
- 五支工具一個環境變數都不讀。

要 Python 3.11 以上（用到 `asyncio.timeout`），只在 Linux 上跑（`prctl`、`/proc`）。

`--llm-url` 平常給到 `/v1` 就好，agent 會接上 `/chat/completions`；如果已經寫到 `/chat/completions`，就照原樣用。

其他選項：`--name`、`--system FILE`（系統提示檔）、`--autosave`、`--llm-timeout`（一次問腦最多幾秒，預設 300）、`--save-dir`、`--load`、`--no-load`（`--load` 和 `--no-load` 不能一起給）、`--shell-timeout`（預設 60 秒）、`--output-cap`（預設 65536）。`python3 agentd.py -h` 有全部。

模型的工具在哪裡做事：agent 起來時的 cwd（工作區）。`read`、`write`、`edit` 的相對路徑照它算；`shell` 的指令在它裡面跑。起來之後不會變，也沒有選項改。

save／load 給的資料夾（DIR）規則跟第五輪一樣：

- 最後一段不能是 symlink；要是自己的；不能別人可寫（group 或 others 有 w 就不收）。
- `save` 時 DIR 不存在就建一層（0700），它的上一層要已經在。已經存在的 DIR 權限不動。
- 存檔夾裡只放一個 `saved.jsonl`（存的時候還有一個暫存的 `.saved.jsonl.tmp`）。
- DIR 是一行剩下的全部，可以有空白；前後的空白去掉；`~` 不展開。
- 相對的 DIR：`ctl` 工具照你所在的資料夾算，socket 和 `ctl.in` 照 agent 的 cwd 算；`--save-dir`、`--load`、`--def`、`--agent-dir` 照 agent 的 cwd 算。

### 起來時怎麼決定

| 給了什麼 | 結果 |
|---|---|
| `--def`、`--load` 都沒給 | 讀預設存讀的地方（`.aos/agent/`，或 `--save-dir`）的存檔；沒有存檔就用內建的值起一支新的 |
| 只給 `--def PATH` | 照那份定義起一支新的；不自動讀存檔（預設存讀的地方有存檔時 stderr 說一聲：之後存的會蓋掉它） |
| 只給 `--load DIR` | 讀那一份；定義照那一份記的 |
| 兩個都給 | 定義照 `--def`，對話照 `--load` |
| 加 `--no-load` | 從空的開始（不能跟 `--load` 一起給） |

每一項設定（系統提示、模型、位址、名字、autosave）各自照這個順序，用第一個有給的：

指令列選項 ＞ `--def` ＞ 起來時讀的存檔裡記的 ＞ 環境變數（只有位址 `OPENAI_BASE_URL`、模型 `AOS_AGENT_MODEL`）＞ 內建（名字：有 `--dir` 就是它的最後一段，不然是 `agent`；系統提示：內建的那句；autosave：關）。

stderr 有一行 `settings: name from save, system from save, model from option, ...` 說每一項是從哪裡來的。

`ctl load`（起來之後）只換對話和 autosave，名字、系統提示、模型、位址不變（見【擬】）。

### `--def PATH`

- PATH 是一般檔：它就是定義檔。內容是一個 JSON 物件，鍵都可以不給：`system`（字串）或 `system_file`（系統提示檔的路徑，相對於定義檔所在的夾）、`model`、`llm_url`、`name`、`autosave`（秒數，至少 1；`"off"`、`0`、`false`、`null` 是關）。
- PATH 是資料夾 `D`：讀 `D/.aos/decl/aos/agent/def/path` 這個宣告的第一行，那是定義檔的路徑（相對於 `D`）。沒有這個宣告就不起，訊息說找的是哪個檔。（比照 aos-daemon 的 `aos/ctl/file/path`：宣告說東西在哪。）
- 不認得的鍵、型別不對、`system` 和 `system_file` 都給、讀不到、不是 JSON：都不起，訊息說原因。這些都在擺任何東西之前檢查，所以不起時什麼都沒動。

例：

```
{"name": "bob", "model": "chatgpt-gpt-6-luna", "llm_url": "http://localhost:4000/v1", "system_file": "bob.txt"}
```

### 同一個夾起第二支

第二支起來時發現 `.aos/agent/running` 被活著的 agent 鎖著：

- 在終端機上（stdin 和 stderr 都是終端機）：印出已經在這裡的是誰（名字、pid、從什麼時候），問要不要改用 `.aos/agents/<自己的名字>/`。答 `y` 就用那裡當它的 `.aos/agent/`（`running`、兩個連結、預設存讀的地方都在那裡）；其他回答就不起（退 1）。
- 不在終端機上：不起（退 1），訊息是 `an agent is already working in <cwd>: <名字> (pid N, since …). To run another agent in this folder, start it with --agent-dir .aos/agents/<名字>`。
- `--agent-dir DIR` 一開始就可以給：DIR 就是這支 agent 的 `.aos/agent/`（相對的照 cwd 算；沒有的層會建，0700）。
- `.aos/agents/<名字>/` 也被活著的佔了：不起。
- `running` 在、但沒人鎖（上一支被 kill -9）：不問，直接接手，換掉兩個連結。
- 問的時候用的名字是起來前就知道的那個（`--name`、`--def`、`--dir`，不然 `agent`），不是存檔裡的。

兩支在同一個夾時，工具都在同一個 cwd 做事，會互相看到對方寫的檔。

### 兩個夾裡有什麼

工作區那邊：

```
<cwd>/.aos/                   drwx------  沒有就建（0700）；已經在就不改權限
<cwd>/.aos/agent/             drwx------  沒有就建；正常停時留著
├── running                   -rw-------  {"name", "pid", "proc_start", "proc_dir", "started_at"}；活著時鎖著；正常停時刪掉
├── proc -> /proc/<PID>       symlink     正常停時刪掉
├── use  -> 每支行程的夾       symlink     正常停時刪掉
└── saved.jsonl               -r--------  存過才有；正常停時留著
<cwd>/.aos/agents/<名字>/      同上，給同一個夾的第二支以後
```

`proc_start` 是那支行程的起動時間（`/proc/<PID>/stat` 第 22 欄，開機後的 tick 數）。PID 被別的程式拿去用時，對它就知道不是同一支。

每支行程的夾（預設 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`；`--dir` 時是那裡）：

```
$XDG_RUNTIME_DIR/aos/         drwx------  沒有就建
$XDG_RUNTIME_DIR/aos/proc/    drwx------  沒有就建
└── <PID>/                    dr-x------  擺好後不能寫；正常停時整個刪掉（--dir 的留著，0500）
    ├── sock                  srw-------  投遞目標（connect；請求與回覆在同一條連線）
    ├── say.in  ctl.in        p-w-------  投遞目標（具名管道，只能寫，不回）
    ├── say  ask  ctl         -r-x------  工具
    ├── history.out  state.out -r-x------ 執行就印東西的工具
    └── .aos/                 dr-x------（底下每一層都是）
        ├── agentd                      -r--------  記號：這個夾是 agentd 擺的
        └── decl/aos/name、description          -r--------
            decl/aos/util/suffix/in、out        -r--------
```

跟第五輪比：每支行程的夾裡沒有 `save/` 了。

`XDG_RUNTIME_DIR` 沒設、不是絕對路徑、不是自己的夾、或 group／others 可寫：改放 `$TMPDIR/aos-<uid>/proc/<PID>/`（`TMPDIR` 沒設就是 `/tmp`），stderr 說一聲為什麼。`aos-<uid>` 一定要是自己的、而且 group／others 什麼權限都沒有（0700）；不是就不起。`aos/`、`aos/proc/`、`aos-<uid>/` 是 symlink 也不起。

`--dir DIR` 的規則照舊：第一次給的時候必須是不存在或空的夾；擺好後夾裡有記號 `.aos/agentd`；之後再起要有記號；不空又沒記號、或 `DIR` 本身是 symlink，就不起、什麼都不動。第五輪的 bob 夾可以照用（有記號），裡面的 `save/` 不再用，也不刪。

`.aos/agentd` 的內容是一行：「This directory was set up by agentd.py (agent-sock-1202) and belongs to a resident agent.」

`suffix/in` 的內容：「In this directory, a name ending in .in is a write-only delivery target: write lines into it (echo "hello" > say.in). Nothing comes back; use a tool or the socket to see results.」`suffix/out`：「In this directory, a name ending in .out is a tool that prints something when you run it (./history.out >> history.jsonl). cat shows the program, not the output.」

### socket 上的格式

- 第七輪起的一般寫法：`{"op": 工具名, "args": [...], "stdin": 字或 null, "cwd": 資料夾}`；回的行可以帶 `out`、`err`、`prompt`、`read_stdin`，最後一行多 `exit`（見 [架構.md](架構.md)「夾裡的工具與 socket 上的格式」）。下面這些舊寫法照收，回的欄位不變：
- 一條連線一個請求。送一行 JSON：`{"op": "say"|"ask", "text": "..."}` 或 `{"op": "ctl", "cmd": "save"|"save DIR"|"load"|"load DIR"|"dump"|"state"|"cancel"|"stop"|"autosave 30"|"autosave off"}`。`cmd` 裡相對的 DIR 照 agent 的 cwd 算。
- 回的每一行都是 JSON 物件。有 `event` 的是進度（`queued`、`started`、`tool`）；有 `dump` 的是對話的一行；最後一行有 `ok` 和 `status`，然後 agent 關掉連線。
- 連上了 30 秒都沒送一行，agent 回一行 BadRequest 就關。
- `say` → `{"ok": true, "status": "queued", "id": 2, "position": 0}`
- `ask` → 先 `{"event": "queued", ...}`，最後 `{"ok": true, "status": "done", "id": 3, "answer": "..."}`；失敗是 `{"ok": false, "status": "brain_error"|"cancelled"|"stopped"|"internal_error", ...}`
- `ctl save [DIR]` → `{"ok": true, "status": "saved", "file", "turns", "bytes", "dirty", "text"}`。`file`：存到工作區的 `.aos/agent/`（或 `.aos/agents/<名字>/`）時寫成照 cwd 算的 `.aos/agent/saved.jsonl`；其他一律是絕對路徑。存到別處時 `text` 後面加 `; a copy: the default save directory is unchanged`。寫不進去是 `{"ok": false, "status": "save_failed", "error": "SaveFailed", "msg"}`
- `ctl load [DIR]` → `{"ok": true, "status": "loaded", "file", "turns", "messages", "replaced_turns", "discarded_unsaved", "autosave", "dirty", "text"}`。忙：`busy`。存檔不在、讀不懂、格式舊、DIR 不能用：`load_failed`，`msg` 結尾是 `nothing changed`。
- `ctl dump` → 每行 `{"dump": {"turn", "at", "msg"}}`，最後 `{"ok": true, "status": "done", "lines": N}`
- `ctl autosave N|off` → `{"ok": true, "status": "ok", "autosave": N|null, "text"}`。N 至少 1 秒。
- `ctl cancel` → `cancelled`（那輪停了）、`cancelling`（等了 5 秒還沒停下）、`idle`（沒有在做的輪）。
- `ctl state` → `{"ok": true, "name", "pid", "stage", "tool", "current", "since", "queue", "waiting", "rounds", "turns", "failed_turns", "messages", "cwd", "agent_dir", "proc_dir", "save_dir", "last_save", "next_id", "spawned", "started_at", "autosave", "dirty", "saved_at", "saves", "autosaves", "save_errors", "dir_read_only", "pipes": {...}, "brain": {"url", "model", "calls", "errors", "last_error", "last_seconds", "last_finish_reason", "last_message_keys"}}`。
  - 第六輪新加：`agent_dir`（在用的 `.aos/agent`，絕對路徑）、`proc_dir`（每支行程的夾）。
  - `cwd`：工作區。`save_dir`：預設存讀的地方（沒給 `--save-dir` 就等於 `agent_dir`）。
  - `rounds`：目前這輪到現在問了腦幾次；沒有在做的輪是 `null`。
  - `last_save`、`dirty`、`saved_at`、`dir_read_only` 的意思同第五輪。
- `ctl stop` → `{"ok": true, "status": "stopped", "dropped": [編號...], "saved": true|false}`。拿到這行時 `running`、兩個連結、每支行程的夾都已經刪了。
- 壞掉的請求回 `{"ok": false, "status": "error", "error": "BadRequest", "msg": ...}`，agent 照常。

### 存檔格式（`saved.jsonl`）

第一行是設定：`{"aos_agent_save": 2, "saved_at", "next_id", "turns", "def": {"name", "system", "model", "llm_url", "autosave"}, "parts": {...}}`。`parts`（第七輪加）是各功能自己要存的東西，沒有 `parts` 的存檔照讀；不認得的名字略過並說一聲。`def` 是這支 agent 的定義（系統提示是全文；`model`、`llm_url` 用 `--brain echo` 時是 `null`）。API key 不存。後面一行一則訊息：`{"turn", "at", "msg"}`（`msg` 是 OpenAI 形狀）。只有結束了的輪。`ctl dump` 印的就是後面那些行。

格式 1（第五輪以前）的存檔不讀：起來時不起，訊息 `... is a save of format 1 (an older agentd); this agentd reads format 2 only; move it away to start empty, or start with --no-load (or --def)`；`ctl load` 回 `load_failed`。沒有轉換的程式。

### 工具的退出碼

| 碼 | 意思 |
|---|---|
| 0 | 好。`history.out \| head` 這種讀的人先關掉，也算 0、不印東西 |
| 1 | agent 回了錯：這輪失敗（`brain_error`、`cancelled`、`stopped`、`internal_error`）、壞請求、不認得的 ctl 指令、`save_failed`、`load_failed`、`busy` |
| 2 | 用法錯（第七輪起由 agent 判斷，工具只轉退出碼；所以 agent 沒在跑時用法錯也是 3）：不認得的選項、沒東西可送、參數或 stdin 不是 UTF-8、`history.out`／`state.out` 多給了參數、`ctl save ""`／`ctl load ""` |
| 3 | 連不上：沒在跑、留下的舊 sock（例：kill -9 之後 `use` 還指著舊的夾）、沒權限 |
| 4 | 連線在最後一行之前斷了（agent 死了或停了，那句話可能掉了），或 agent 送來的不是 JSON |
| 5 | 自己這邊的問題：讀不了 stdin、寫不了 stdout、找不到自己在哪、要換相對的 DIR 時找不到自己的 cwd |
| 130 | 被 Ctrl-C 打斷（已經收下的話還在排隊） |

選項只認寫在最前面的：`-h`／`--help`、`-v`（只有 `say`、`ask`）、`--`。工具經過 `use` 連結叫也一樣（工具找自己在哪時會解開連結）。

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
| `ctl stop`、`ctl.in` 的 stop、Ctrl-C（SIGINT）、SIGTERM、SIGHUP（關終端機） | 正在做的那輪中斷，做過的留在對話裡；排隊的丟掉；在等的連線收到 `stopped`；開著 autosave 且有新東西就先存；刪掉 `sock`、管道、每支行程的夾（預設位置的整個刪；`--dir` 的留著、0500）、`running`、`proc`、`use`；退出碼 0。`.aos/agent/` 和裡面的 `saved.jsonl` 留著。 |
| 起來到一半收到 SIGINT／SIGTERM／SIGHUP | 收乾淨（擺過的都拿掉），印一行 `stopped by SIG… while starting`，退出碼 1。擺好了、還沒開始服務時收到，就照正常停的路走，退出碼 0。 |
| 起不來（設定錯、存檔壞、第二支被擋……） | 退 1，訊息說原因。已經擺的都拿掉：`running` 刪掉、每支行程的夾刪掉（`--dir` 的改回原本的權限）。`.aos/agent/` 這個夾如果是這次建的，會留著（空的）。 |
| `ctl cancel`、`ctl.in` 的 cancel | 只停目前這輪。做過的留下，加說明；排隊的照做。 |
| kill -9 | 沒存的對話沒了。shell 工具在跑的指令連它開的所有程式都死掉。留下來的：`running`（內容是死掉那支的，沒人鎖）、`proc`（指到已經不在的 `/proc/<PID>`；PID 之後被別的程式拿去用，就指到別人）、`use`（指到留下來的每支行程的夾，裡面有舊的 `sock` 和管道，夾是 0500）。這時叫 `./.aos/agent/use/ask` 退 3（`left over from a dead agent`）。 |
| kill -9 之後在同一個夾再起（怎麼起都行） | 發現 `running` 沒人鎖，就接手：清掉內容、寫自己的、換掉兩個連結（stderr：`taking over ...`）。舊的每支行程的夾被清掉（stderr：`removed ..., left by an agent that is gone`）。讀不讀存檔照「起來時怎麼決定」。 |
| 留下的每支行程的夾，誰來清 | 任何一支用預設位置的 agent 起來時，看 `aos/proc/` 底下每一個 `<PID>`：沒人鎖著就是留下的（活著的 agent 一定鎖著自己的夾），而且裡面有 `.aos/agentd` 記號或是空的，就刪掉。不是 agentd 擺的（沒記號又不空）不動，stderr 說一聲。 |
| 在等答案時 agent 死了 | `ask` 退出碼 4，印清楚的訊息。 |
| 同一個夾起第二支 | 見「同一個夾起第二支」。 |
| 同一個 `--dir` 從別的夾起第二支 | 不起，說 `owned by a running agent (pid N)`（跟以前一樣）。 |
| agent 沒在跑時 `echo x > use/say.in` | 正常停過：`use` 已經刪了，`No such file`。kill -9 過：管道還在，寫的人卡在 open，直到下一支用預設位置的 agent 起來清掉那個夾：清之前先把管道開來讀一下再關，卡著的 open 就回來，接著寫入失敗（`Broken pipe`），那句沒送到。`--dir` 的夾照舊：正常停過是 `Permission denied`，kill -9 過要等 agent 在同一個 `--dir` 再起來。 |

## 夾裡有什麼

第七輪把 `agentd.py` 拆成 `core/`（固定的部分）和 `parts/`（功能），每個程式檔最多 300 行（只有 `test_agentd.py` 例外）。每個檔管什麼見 [架構.md](架構.md)；要加功能看 [parts/README.md](parts/README.md)。

| 檔 | 行數 | 是什麼 |
|---|---|---|
| `agentd.py` | 11 | 入口：叫 `core/main.py` |
| `core/text.py` | 72 | 小工具、log |
| `core/errors.py` | 19 | 錯誤種類 |
| `core/definition.py` | 103 | 讀 `--def`、autosave 的值 |
| `core/settings.py` | 151 | 設定的六層 |
| `core/events.py` | 67 | 事件 |
| `core/registry.py` | 99 | 登記表 |
| `core/conv.py` | 94 | 記憶體裡的對話 |
| `core/loop.py` | 229 | 排隊、閘、內部工作 |
| `core/turn.py` | 80 | 一輪裡面：問腦、跑工具 |
| `core/brain_http.py` | 262 | HTTP 的腦 |
| `core/brain_fake.py` | 31 | 假腦（測試用） |
| `core/reply.py` | 39 | 整理模型回的訊息 |
| `core/call.py` | 202 | 一次請求（`Call`） |
| `core/dispatch.py` | 137 | 找指令、交給指令、具名管道的行 |
| `core/server.py` | 106 | socket |
| `core/fifo.py` | 135 | 具名管道 |
| `core/life.py` | 133 | 訊號、收尾 |
| `core/savefile.py` | 133 | 存檔的格式 |
| `core/store.py` | 165 | 存到哪、讀哪 |
| `core/place_agent.py` | 178 | 工作區的 `.aos/agent/` |
| `core/place_proc.py` | 208 | 每支行程的夾 |
| `core/place_fixed.py` | 105 | `--dir` |
| `core/install.py` | 184 | 擺工具、decl、description |
| `core/parts.py` | 59 | 載入 `parts/` |
| `core/agent.py` | 177 | 把上面接起來 |
| `core/main.py` | 161 | 命令列 |
| `parts/say.py` | 54 | `say`、`ask` |
| `parts/ctl_run.py` | 99 | `ctl state`、`dump`、`cancel`、`stop`、`pause`、`resume`；`history.out`、`state.out` |
| `parts/ctl_save.py` | 186 | `ctl save`、`load`、`autosave` |
| `parts/shell.py` | 253 | 模型的工具 `shell` |
| `parts/files.py` | 87 | 模型的工具 `read`、`write`、`edit` |
| `parts/README.md` | | 怎麼寫一樣功能（五種登記、`call`、事件、loop／conv／settings 的接口、測試、例子） |
| `client.py` | 186 | 工具（取代 `bobtool.py`）：每個工具名一份，不認得任何指令 |
| `shellguard.py` | 155 | shell 工具的守門。第七輪沒改 |
| `fakellm.py` | 177 | 測試用的假 `/chat/completions`。沒改 |
| `test_agentd.py` | 2419 | 舊的 68 項單元測試（改成用 `core`） |
| `tests/helper.py` | 167 | 新測試共用：同一支程式裡起一隻 agent、跑工具、等 |
| `tests/test_events.py`、`test_registry.py`、`test_call.py`、`test_loop.py`、`test_conv_settings.py`、`test_example.py` | 137、148、169、156、154、45 | 新接口的測試，共 29 項 |
| `tests/part_note.py` | 28 | `parts/README.md` 裡的例子 |
| `e2e.py`、`e2e_ops.py` | 298、43 | 端到端（`e2e_ops.py` 是從 `e2e.py` 搬出來的量測小函數） |
| `real.py` | 245 | 接真的模型。第七輪只改暫存夾名 |
| `run.py` | 148 | 一次跑完：先查行數（有超過 300 行的就算失敗）、`test_agentd.py`、`tests/test_*.py`、延遲、（`--e2e`）端到端 |
| `inowatch.py` | 51 | inotify 監看，沒改 |
| `results/round7-*.txt` | | 第七輪的結果 |
| `results/round6-*`、`round5-*`、… | | 前幾輪的，當歷史 |

## 第七輪：拆檔

照 [架構.md](架構.md) 把第六輪的 `agentd.py`（2571 行）拆開。只搬、不改做法；搬的時候看到的問題記在下面，沒有修的照列。

### 結果（`results/round7-*.txt`，都是最後的程式跑的）

| 跑什麼 | 結果 |
|---|---|
| `run.py`（第一次，`round7-run-1.txt`） | 行數：沒有超過 300 的；`test_agentd.py` 68 項 OK；`tests/` 6 個檔 29 項 OK |
| `run.py`（第二次，`round7-run-2.txt`） | 同上 |
| `run.py --e2e`（`round7-e2e-1.txt`） | 同上，加端到端全部 CHECK ok：一輪在每支行程的夾、`.aos/agent`、run 夾其他地方都是 0 個檔案事件，agent write_bytes 0；閒 30 秒 CPU 0 ns、一條執行緒；停下後每支行程的夾刪了、`.aos/agent` 只剩 `saved.jsonl` |
| `real.py`（`round7-real.txt`） | 8/8 步過，11 次問腦（localhost:4000，chatgpt-gpt-6-luna） |

數字和第六輪同一個量級（e2e）：`say.in` 寫入到這輪開始中位數 1.11 ms（第六輪 0.93）、`ask` 工具 48.0 ms（52.1）、`ask` socket 直接 5.11 ms（5.15）、`ctl state` socket 直接 0.57 ms（0.35）。

### 新的測試（`tests/`，共 29 項）

| 檔 | 驗什麼 |
|---|---|
| `test_events.py`（6） | 一輪裡每個事件的順序和帶的東西；`tool_before` 擋得下、別的事件回 `block` 沒用；聽的函數出錯只記一行；名字打錯會出錯；`turn_end` 的各種狀態、`conv_changed`、`stop` |
| `test_registry.py`（5） | 名字重複、三個字、`away` 值不對都出錯；`before=` 的順序；五個現有的 part 登記了什麼；一個 part 加的工具、管道、`-h`、`description`；壞的 part 報出檔名、`agentd.py` 不起 |
| `test_call.py`（6） | 一般請求回的 `out`／`err`／`exit`；`read_stdin` 和 `prompt` 走 socket；`client.py` 照回的行做（退出碼、`--json`、參數和 stdin 不是 UTF-8 退 2）；`gone`；舊寫法回的跟以前一樣；`ctl.in` 的行和 `pipes` |
| `test_loop.py`（6） | `enqueue`、`job`、`busy`、`result`、`exclusive`；暫停在兩步之間、`ctl.in` 送的暫停；暫停時 cancel、stop 照樣有用；`usage` |
| `test_conv_settings.py`（4） | `turns`、`messages`、`replace`、`size`；設定的六層、改了重做腦、做不出來就改回去、鑰匙能設不能看；存檔的 `parts` 和不認得的名字 |
| `test_example.py`（2） | `parts/README.md` 的例子能跑，而且 README 裡的程式和 `tests/part_note.py` 一字不差 |

`test_agentd.py` 的改法：開頭用 `core` 的東西組出一個叫 `agentd` 的物件，所以 68 項的內容幾乎沒動。真的改了的：看 autosave 計時器和 shell 次數的地方改看 `agent.parts["ctl_save"]`、`agent.parts["shell"]`；停下後再叫 `say` 的退出碼從 2 改成 3（用法錯現在由 agent 判斷，agent 不在就是連不上）。

### 和第六輪不一樣的地方（行為）

1. 工具的用法錯和 `-h` 現在要 agent 在跑才有；agent 不在時一律退 3。`ctl -h` 和 `description` 的字重排過（`description` 照各指令的 `about` 組，`ctl` 排第一個）。
2. `ctl.in` 來的行失敗了（例：存檔失敗）、收尾時才到的行，現在都算進 `ctl state` 的 `pipes.bad`。收尾時寫 `say.in` 的那句 log 字不一樣了。
3. 舊寫法 `{"op": "history.out"}`、`{"op": "state.out"}` 現在也能用（以前回 BadRequest）。
4. 收尾中的檢查排在參數檢查前面：收尾時送錯的參數，回的是 `stopping` 不是用法錯。
5. 指令裡的程式錯誤回一行 `InternalError` 再關，以前是直接關掉連線。
6. `ctl state` 多 `paused`，`stage` 多一種 `paused`。存檔第一行多 `parts`。
7. 設定改了（重做腦）之後，`ctl state` 的 `brain` 計數從 0 算起。
8. `ctl save " x "` 會先去掉前後空白再找資料夾。

### 搬的時候看到、沒修的問題

- `core/` 還有功能的名字（`place_fixed.py` 送 `ctl state`、叫人用 `ctl stop`；`agent.py` 一句警告寫 `say.in`；`description` 開頭和 `--help` 拿 `say`、`ctl` 當例子）。架構的第三條還沒全做到。
- `FifoIn.open` 和 `release_writers` 先查再 `chmod`，中間有空檔（第六輪就有）。
- DNS 同步查、`ctl load` 同步讀整份存檔（第六輪就有，見「已知限制」）。
- `away=` 只存起來，沒有作用（照架構，排在 12 樣功能之後）。

### 第七輪沒驗到的

- 沒有人審過拆完的程式。
- 舊的 68 項是改成用 `core` 之後過的；改測試本身可能漏掉原本要抓的東西，沒有逐項對照第六輪。
- `call.away`、`away=` 沒有作用，沒測。
- `client.py` 的退出碼 3、4 有測（`test_agentd.py`）；5（讀不到 stdin、寫不了 stdout）和 130（Ctrl-C）沒有測。
- 同一支程式裡起很多隻 agent（測試這樣用）以外，多隻 agent 同時載入不同 `parts/` 夾沒試。
- 真的 `$XDG_RUNTIME_DIR` 照舊沒用過（見「沒驗到、做不到的」）。

## 測試與數字

重跑：

```
cd proto9/experiments/agent-sock-1202
python3 run.py            # 單元測試＋延遲，約 2 分鐘
python3 run.py --e2e      # 再加端到端，約 3 分半；不用 AOS home
python3 real.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna   # 真的模型，約 11 次問腦
```

單元測試的暫存夾放在系統的暫存目錄（`$TMPDIR`，通常 `/tmp`）下的 `agentd-tests-UID/`，要放別處就設 `AGENTD_TEST_TMP`。單元測試把 `XDG_RUNTIME_DIR` 設成那底下的一個暫存夾（自己的行程和它起的 agent 都是），跑完刪掉；不碰真的 `$XDG_RUNTIME_DIR`。`run.py` 的延遲量測、`e2e.py`、`real.py` 預設放 `~/.aos/scratch/agent-sock-1202/round7/`，可用 `AGENTD_SCRATCH`（`real.py` 用 `--run`）換。

### 單元測試（第六輪：68 項；第七輪見「第七輪」那節）

第六輪改的：

- 大部分舊測試照舊用 `--dir 暫存夾/bob`（固定位置那種），工作區是暫存夾本身，所以存檔在 `暫存夾/.aos/agent/saved.jsonl`。測試開始時 `chdir` 到暫存夾，不給 cwd 的 `Agent()` 也不會在 repo 裡建 `.aos/`。
- 存檔的位置、回的檔名（`.aos/agent/saved.jsonl`）、`ctl state` 的 `save_dir` 照新的改；bob 夾的清單拿掉 `save`；停下後驗 `.aos/agent` 只剩 `saved.jsonl`；起不來時驗沒留下 `running`。
- `test_half_written_broken_and_old_format_save_files`：第二輪舊存檔那段（相容的程式拿掉了）換成「格式 1 的存檔起來時不起、`ctl load` 回 `load_failed`，訊息說是舊格式」。
- `test_second_instance_refused`：同一個工作區起第二支，現在擋下它的是 `.aos/agent/running` 的鎖（訊息帶名字、pid、從何時）；另外驗同一個 `--dir` 從別的夾起，照舊是 `owned by a running agent (pid N)`。
- `test_zero_file_ops_across_turns`：多看工作區的 `.aos/agent`，也是 0 個事件、快照不變。
- `test_save_kill_restart_restores`：save 的事件改看 `.aos/agent`（暫存檔＋改名，跟以前一樣）。
- 佈局：description 多驗 `proc_start`、`use/ask`、`--agent-dir`、`"aos_agent_save": 2`、`never the API key`。

第六輪新加的 8 項（`TestRound6`，都不給 `--dir`，agent 起在 `work/`）：

- 起來的規則與優先序：①什麼都沒給、沒存檔 → 名字 `agent`、內建系統提示、模型照環境變數；存檔的 `def` 對，key 不在存檔裡。②選項（名字、模型、系統提示檔、autosave）蓋過存檔和環境，存檔照讀。③什麼都沒給 → 回來的是②那支（名字、系統提示、模型、autosave 都對），環境變數的模型蓋不過存檔的。④只給 `--def` → 新的一支、不讀存檔、stderr 說了、存檔沒被動。⑤`--def`＋`--model` → 選項贏。⑥只給 `--load` → 定義照那份存的、`dirty` 是 `true`。⑦`--def`（只有名字、模型）＋`--load` → 名字、模型照 `--def`，系統提示和 autosave 照存檔。⑧`--no-load` → 空的、設定照環境和內建。stderr 從頭到尾沒有 key。
- `--def` 的兩種形式和錯：資料夾＋宣告（宣告第一行 `conf/agent.json`，第二行不讀；`system_file` 照定義檔所在的夾找；相對的 `--def ../defdir` 照 cwd 算）→ 名字、模型、autosave、系統提示都對，存檔記的是檔裡的系統提示全文。沒有宣告的夾、不認得的鍵、`system` 和 `system_file` 都給、`system_file` 不在、autosave 0.5、型別錯、不是物件、不是 JSON、檔不在、宣告指到不在的檔：都退 1、說原因、沒有 traceback；`.aos/agent` 裡什麼都沒多。
- 記號、連結、正常停：`proc_dir` 是 `XDG/aos/proc/<PID>`；`.aos/agent` 裡是 `proc`、`running`、`use`；`proc` 指到 `/proc/<PID>`、`use` 指到 `proc_dir`；`running` 的五個欄位都對（`proc_start` 跟 `/proc/<PID>/stat` 一樣）；`proc/status` 讀得到 `Pid:`；`.aos`、`.aos/agent`、`XDG/aos`、`XDG/aos/proc` 都是 0700，`running` 0600，每支行程的夾 0500；從工作區跑 `./.aos/agent/use/ask`、`use/ctl state`、`use/ctl save`、寫 `use/say.in` 都行；`use/ctl stop` 之後 `.aos/agent` 只剩 `saved.jsonl`，每支行程的夾不在了。
- kill -9 後在同一個夾光起：kill 之後 `running` 還在（是舊 pid）、`proc` 懸空、`use` 指到留下的夾（裡面有 `sock`）、`use/state.out` 退 3；一個寫的人卡在舊的 `say.in` 上。光起之後：讀回存檔、兩個連結和 `running` 換成新的、舊的夾被刪、另放的一個「死掉的 PID」的夾（有記號）被刪、一個被別的行程鎖著的夾留著、一個沒記號又不空的夾留著（stderr 說了）；卡著的寫的人拿到 `BrokenPipeError`（沒有一直卡住）；stderr 有 `taking over`、`removed ...`。
- 同一個夾的第二支（不在終端機上）：不起、訊息照上面寫的、沒有多建每支行程的夾；`--agent-dir .aos/agents/second` 起得來，兩支同時回話，各存各的（`.aos/agent/saved.jsonl`、`.aos/agents/second/saved.jsonl`）；`.aos/agents` 是 0700；第三支用同一個 `--agent-dir` → 不起（`is taken`）；兩支都停下後各自只剩 `saved.jsonl`；再用 `--agent-dir .aos/agents/second` 起，讀回的是第二支的對話。
- 第二支在終端機上（pty）：印出第一支是誰、問 `Use .aos/agents/bee/ for this agent instead? [y/N]`；答 `n` → 退 1、`not started`、沒建 `.aos/agents`；答 `y` → 起在 `.aos/agents/bee/`；再一支同名的答 `y` → `is taken too`、退 1。
- 每支行程的夾放哪：沒有 `XDG_RUNTIME_DIR` → `TMPDIR/aos-<uid>/proc/<PID>`，兩層都 0700，stderr 說原因，停下後刪掉；`XDG_RUNTIME_DIR` 是 0777 的夾 → 也改放 fallback、那個夾沒被動；`aos-<uid>` 改成 0755 → 不起（`is not yours alone`）、沒留 `running`；`aos-<uid>` 是 symlink → 不起、指到的夾沒被動。
- 一輪 0 個檔案動作（預設位置）：2 輪各 2 次問腦＋1 次 shell（工具從 `use/` 叫）、1 輪直接 socket、1 句 `use/say`、`ctl state`、`ctl dump`、`history.out`、`state.out`；每支行程的夾和 `.aos/agent` 的 inotify 事件都是 0、快照不變。

第五輪、第四輪新加的測試（`TestRound5`、`TestRound4`）照留，內容見 git 裡第五輪的 README。

### 數字（第六輪；`results/round6-e2e-1.txt`，假的 HTTP 端點）

| 項目 | 第六輪 | 第五輪（e2e-1／e2e-0） | 第四輪 |
|---|---|---|---|
| 一輪（2 次問腦＋1 次工具）：每支行程的夾／`.aos/agent`／run 夾其他地方的 inotify 事件 | 0／0／0 | 0／（沒有）／0 | 0／（沒有）／0 |
| 一輪：agent 的 write_bytes | 0 | 0 | 0 |
| 一輪所花時間 | 0.111 s | 0.103／0.138 s | 0.155 s |
| 一次 `ctl save`：檔案動作（事件），全在 `.aos/agent` | 1（6） | 1（6），在 `bob/save` | 1（6） |
| autosave 5 秒、一輪＋7 秒：存了幾次 | 1 | 1 | 1 |
| 閒著 30 秒：CPU／執行緒／起的程式 | 0 ns／1／0 | 0 ns／1／0 | 0 ns／1／0 |
| `say.in` 寫入 → 這輪開始（n=10）中位數 | 0.93 ms | 1.11／1.56 ms | 1.39 ms |
| `ask` 工具（經過 `use/`），假端點（n=10）中位數 | 52.1 ms | 63.9／67.4 ms | 54.8 ms |
| `ask` socket 直接（n=50）中位數 | 5.15 ms | 8.64／7.72 ms | 4.24 ms |
| `ctl state` socket 直接（n=50） | 0.35 ms | 0.54／0.32 ms | 0.35 ms |

第六輪 e2e 的每支行程的夾在 run 夾裡的 `xdg/`（硬碟上），不是真的 tmpfs；數字是在那裡量的。一輪、存檔、閒著的路沒有改，數字跟第五輪同一個量級。

同一支程式裡的假腦（`run.py` 的 bench，`--dir` 那種；第六輪 run-1／run-2／e2e 裡那次）：ask socket 1.08／0.58／0.70 ms、ask 工具 58.2／56.0／45.7 ms、state socket 0.32／0.70／0.44 ms、讀 `state.out` 56.7／52.9／45.8 ms、寫 `say.in` 0.24／0.22／0.18 ms。

### 接真的模型（`results/round6-real.txt`）

localhost:4000，chatgpt-gpt-6-luna，沒有 API key。三個工作區都不給 `--dir`，每支行程的夾放在這次 run 自己的 `xdg/`。環境裡沒有 `OPENAI_BASE_URL`、`AOS_AGENT_MODEL`：第一支用 `--name bob --llm-url … --model …` 起，之後光起的那支只能從存檔拿到位址和模型。8 步全過，共 11 次問腦。

| 步驟 | 過了嗎 | 時間 | 問腦次數 | 模型的回答 |
|---|---|---|---|---|
| 1 只問一句 | 過 | 1.70 s | 1 | `pong` |
| 2 shell 工具 | 過 | 2.86 s | 2 | `6.6.114.1-microsoft-standard-WSL2`（跟這台 `uname -r` 一樣） |
| 3 寫檔再讀回 | 過 | 4.39 s | 3 | `hello from bob` |
| 4 存檔、kill -9、光起、問之前的事 | 過 | 1.85 s | 1 | `6.6.114.1-microsoft-standard-WSL2` |
| 4b 存到別的夾、第二支 `--load` | 過 | 1.66 s | 1 | The file was `note.txt`, and it contained `hello from bob`. |
| 5a 問腦時 `ctl cancel` | 過 | 0.00 s | 1 | 問的人拿到 cancelled |
| 5b 問腦時 `ctl stop` | 過 | 0.03 s | 1 | 結束碼 0，問的人拿到 stopped |
| 6 用 `--def` 檔起 | 過 | 1.59 s | 1 | `deffy` |

第 4 步 kill -9 之後 `.aos/agent` 裡留著 `proc`、`running`、`saved.jsonl`、`use`；光起的那支（沒有任何選項）讀回 3 輪 12 則、名字 `bob`、模型和位址照存檔，`proc` 換成新的 PID，舊的每支行程的夾被刪。答得出之前 `uname -r` 印的字，表示對話也回來了。第 6 步停下後 `.aos/agent` 是空的（沒存過、autosave 關）。跑完後這次 run 的 `xdg/aos/proc/` 是空的。

第五輪的（`results/round5-real.txt`）7 步全過，10 次問腦。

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

第六輪新加或改過的：1、3、13、19、47、49（拿掉）、50、71、74、77、85、87，和新的一段 89～114（「第六輪」）。標「第四輪」「第五輪」的是那一輪的。brief 自己標【擬】的也列在這裡：fallback 到 `/tmp/aos-<uid>/proc/<PID>/`（我改成跟著 `TMPDIR`，見 96）、清留下的每支行程的夾、`--def` 不認得的鍵不起、`--agent-dir` 這個選項名、`.aos/agent/` 建成 0700。使用者 12-02 定的大方向（cwd 是工作區、本體是 `/proc/<PID>`、`.aos/agent/` 與 `running`、`proc`／`use` 兩個連結、每支行程的夾預設在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`、起來的四種情況、`--def` 是檔或夾、存檔記定義、同夾第二支）照做；細節（thinking 裡 eca-aos 標【擬】的那些）也都照 brief 做，一樣算【擬】。

**起法與結構**

1. （第六輪改）起法是 `cd 工作區 && agentd.py [選項]`，前景跑，log 寫 stderr（起、停、設定從哪來、讀回、接手、清掉留下的、失敗的輪、存檔失敗、管道問題），不自己變背景。寫 stderr 失敗就算了。
2. 用 asyncio、一條執行緒。問腦是 HTTP，在這條執行緒裡做；shell 是子行程。
3. （第六輪改）「已經有人在跑」：工作區那邊用 `.aos/agent/running` 的 flock；每支行程的夾用 flock 鎖夾本身（跟以前一樣，`--dir` 時擋同一個夾的第二支）。拿到夾的鎖時，留下來的 `sock` 一定是死掉的那支的，直接刪；`sock` 不是 socket 就不碰、報錯。
4. `sock` 綁的時候先把 umask 設成 177。listen backlog 511。
5. （第五輪，使用者定的）一輪問腦幾次不設上限。腦回錯就讓這輪失敗（`brain_error`），不重試。
6. 送給腦的是：系統提示＋全部結束了的輪＋這一輪。不壓縮、不截短。
7. 模型工具：`shell`、`read`、`write`、`edit`。相對路徑照 agent 的 cwd 算、不限範圍；`edit` 只改 UTF-8 檔。任何工具出錯都回 `error: …` 給模型。
8. 工具是 `client.py` 的抄本（第六輪以前是 `bobtool.py`），每個工具名一份；第一行換成 `#!<agent 用的 python> -I`。
9. 多一個 `--brain echo`，給人試用；單元測試用 `FakeBrain`。
10. 叫 `ask` 的人中途斷線，那一輪照樣做完。
11. 收尾完、程式要退出時，再來的 SIGINT／SIGTERM／SIGHUP 不理。
12. （第四輪）起來到一半收到 SIGINT／SIGTERM／SIGHUP：擺夾中就中斷、收乾淨、退出碼 1；擺好了還沒開始服務，就照正常停的路走，退出碼 0。終端機上問要不要用 `.aos/agents/<名字>` 時按 Ctrl-C 也一樣。
13. （第六輪改）名字的內建值：有 `--dir` 就是它的最後一段，不然是 `agent`。壞位元組換成 U+FFFD；換行換成空白。
14. （第四輪）Python 低於 3.11 就不起。

**每支行程的夾（以前的 bob 夾）**

15. （第四輪）記號是 `.aos/agentd`，一般檔 0400，內容一行英文。
16. （第四輪）夾是空的（或不存在）才算第一次用；這時第一件事就是建 `.aos/` 和記號。
17. （第四輪）`--dir`：不空又沒記號就不起，在改任何權限之前就擋。
18. （第四輪）`--dir` 最後一段是 symlink 就不起。中間的 symlink 照跟。
19. （第六輪改）夾擺好後 0500。預設位置的夾正常停時整個刪掉；`--dir` 的停下後留 0500。起來失敗：預設位置的刪掉，`--dir` 的改回原本的權限。
20. （第四輪）最後改 0500 那一下失敗就跟其他擺夾失敗一樣收；改了沒生效就照起、警告、`dir_read_only: false`。
21. `.aos` 底下每一層資料夾都是 0500。
22. `--dir` 既有的夾是 0755 也收（只擋別人能寫的），起來後變 0500。
23. 收尾時用起來時開著的 dir_fd 刪 `sock` 和管道。

**socket 與工具**

24～32 同第五輪：三種 op；`dump` 一行一則；`ctl` 各指令印的字（`save` → `saved N turns to .aos/agent/saved.jsonl (B bytes)`）；編號接著存檔的 `next_id`；工具只認最前面的選項；退出碼 5、130；超過 1 MiB 照送；30 秒沒送一行就關；收尾後才到的 `stop` 也回最後一行。

**HTTP 腦**

33～43 同第四輪（逾時 300 秒、送的欄位與標頭、主機名、https、大小上限、3xx 不跟、路徑編碼、沒長度的回覆、怎麼收訊息、遮 key、key 讀一次後從環境拿掉）。

**孤立代理字元、失敗與取消的輪**

44～46 同第四輪。

**存檔**

47. （第六輪改）預設存讀的地方是工作區的 `.aos/agent/`（或 `--save-dir`）。存檔 0400。存的設定在第一行的 `def` 裡（見 102）。
48. 寫法：暫存檔 O_EXCL|O_NOFOLLOW、寫完、fsync、改 0400、改名、再 fsync 夾。全部用 dir_fd。
49. （第六輪拿掉）第二輪留在 bob 夾裡的 `saved.jsonl` 不再特別說一聲（相容的程式都拿掉了）。
50. （第六輪改）起來時存檔讀不懂（含格式 1）就不起，訊息帶第幾行或格式，叫人搬走或用 `--no-load`（或 `--def`）；擺過的都拿掉。
51. 手動 `save` 不管有沒有新東西都寫。

**autosave**

52～56 同第四輪（只算結束了的輪；一個計時器；失敗退避到 10 分鐘；至少 1 秒；正常停時有開就先存）。

**管道**

57～62 同第五輪。

**shell 工具**

63～70 同第四輪。

115. （第六輪修）指令的 shell 結束後，守門等 agent 的訊號時改成「收孤兒＋睡 50 ms」一直重複，不再用 `os.wait()`／`signal.pause()`。這段通常只有 0.3 秒內，所以多醒幾次不要緊。

**第五輪：cwd、不設上限、save／load 指定資料夾**

72. 模型工具的工作夾是 agent 起來時的 cwd，記成絕對路徑字串。
73. `ctl state` 的 `rounds`：這輪到現在問腦幾次；沒有在做的輪是 `null`。
74. （第六輪改）「預設存讀的地方」只有一個：`--save-dir` 給的，沒給就是 agent 用的 `.aos/agent/`（或 `--agent-dir`、`.aos/agents/<名字>/`）。autosave、不帶 DIR 的 `save`／`load`、起來時自動讀都用它。
75. `dirty` 的意思是「有還沒存進預設存讀的地方的東西」。`ctl save DIR`（別處）不改 `dirty`。
76. 給的 DIR 跟預設的是同一個夾（換個寫法）就當成存到預設的。用 dev＋inode 比。
77. （第六輪改）`ctl load` 把 autosave 設定也換成存檔裡的；名字、系統提示、模型、位址不換（只有起來時才照存檔的定義）。
78. `ctl load` 之後編號不會跟這次已經發過的重複。
79. 從預設的讀 `dirty` 是 `false`；從別處讀的是 `true`。
80. 「忙」：正在做一輪，或有排隊的。忙就回 `busy`。
81. save 時 DIR 不在就只建最後一層（0700）。
82. DIR 的檢查：最後一段不是 symlink、是自己的、group／others 不可寫。存檔本身也要是自己的一般檔。
83. DIR 是那行 `save`／`load` 後面剩下的全部；`~` 不展開。
84. `ctl` 工具把相對的 DIR 換成「`os.getcwd()` ＋ DIR」再送。
85. （第六輪改）`--save-dir` 不能是每支行程的夾本身（它不能寫）；`--dir` 時會擋到。
86. `--load DIR` 裡沒有存檔就不起；預設的沒有存檔就照「起來時怎麼決定」起一支新的。
87. （第六輪改）回覆裡的 `file`：見 111。
88. 兩支 agent 用同一個存檔夾不擋；最後存的贏。

**第六輪：工作區的 `.aos/agent/`、每支行程的夾、起來的規則、`--def`、第二支**

89. 工作區那邊的夾是 `.aos/agent/`；第二支以後是 `.aos/agents/<名字>/`（使用者定的形狀）。`--agent-dir DIR` 可以指定別的（brief 擬的選項名）。
90. `.aos/`、`.aos/agent/`（和 `--agent-dir` 路上沒有的每一層）沒有就建，0700。已經在的不改權限；但 agent 用的那一層（`.aos/agent/` 本身）是別人的、別人可寫、或是 symlink，就不起。
91. `running`：一行 JSON `{"name", "pid", "proc_start", "proc_dir", "started_at"}`，0600。先 flock 鎖到，才清空、寫。鎖到之後再比一次「這個名字現在還是不是我開的那個檔」（剛停的 agent 可能剛刪掉它），不是就重開。`running` 不是一般檔（或是 symlink）就不起、不動它。
92. `proc_start` 照 `/proc/<PID>/stat` 第 22 欄寫數字（開機後的 tick），不換成時間。
93. 兩個連結用「先做 `.proc.new`、`.use.new`，再改名蓋上去」寫，所以 kill -9 留下的連結直接被換掉。`proc`、`use` 已經在、但不是 symlink：不起、不動。
94. 正常停時只刪自己做的：連結的內容還是自己寫的那個、`running` 還是自己開的那個檔（比 inode）才刪。刪在回 `ctl stop` 之前做，所以拿到 `stopped` 時就已經刪了。
95. 起不來時，`.aos/agent/`（`.aos/`）如果是這次建的，會留著（空的）。`running` 刪掉。設定錯（缺位址或模型、`--llm-url` 寫錯）在建每支行程的夾之前就擋，但在建 `.aos/agent/` 之後（要先讀存檔才知道位址和模型）。
96. 每支行程的夾的位置：`$XDG_RUNTIME_DIR` 要是絕對路徑、是自己的夾、group／others 不可寫，才用 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`；不然改放 `<暫存目錄>/aos-<uid>/proc/<PID>/`，暫存目錄是 Python 的 `tempfile.gettempdir()`（看 `TMPDIR`，沒設就是 `/tmp`）。brief 寫 `/tmp/aos-<uid>`；我讓它跟著 `TMPDIR`，測試才放得進暫存夾。`aos-<uid>` 要是自己的、0700（group／others 什麼權限都沒有）；`aos/`、`aos/proc/`、`aos-<uid>/proc/` 要是自己的、group／others 不可寫；哪一層是 symlink 都不起。
97. 每支行程的夾先建成 `.<PID>.new`、鎖住、再改名成 `<PID>`。所以名字是數字的夾，在用時一定被鎖著。
98. 「留下的」用鎖判斷，不看「行程還在不在、起動時間對不對」：活著的 agent 一定鎖著自己的夾；行程死了鎖就沒了；PID 被別的程式拿去用，那個程式也不會鎖它。brief 說的「行程不在或起動時間不同」都包在裡面。另外要有 `.aos/agentd` 記號或是空的夾才刪；不是就留著、stderr 說一聲。`.<PID>.new` 只有在那個 PID 沒有行程（或就是自己）時才刪。
99. 只有用預設位置的 agent 起來時才清；`--dir` 的 agent 不碰 `$XDG_RUNTIME_DIR/aos/`。
100. 清之前，把留下的 `say.in`、`ctl.in` 開來讀一下再關：卡在 open 上的寫的人會醒來，寫入失敗（`Broken pipe`），不會一直卡著。
101. 正常停時只刪自己的 `<PID>/`；`aos/`、`aos/proc/` 留著。
102. 存檔格式 2：第一行 `{"aos_agent_save": 2, "saved_at", "next_id", "turns", "def": {...}}`；`name`、`autosave` 只在 `def` 裡。`system` 存全文。`llm_url` 存的是起來時用的那個字串（使用者給的，沒補 `/chat/completions`）。
103. 優先序一項一項算：`--def` 沒給 `system`，系統提示就照存檔的（再沒有就內建）。`--def` 的 `autosave` 寫 `null`、`0`、`false`、`"off"` 算「明說關」，會蓋過存檔的。
104. 環境變數只管位址和模型兩項；名字、系統提示、autosave 沒有環境變數。
105. 只給 `--def` 時，預設存讀的地方已經有存檔：不讀，stderr 說一聲，之後存的會蓋掉它（使用者定「只給 `--def` 就起新的」，沒說舊存檔怎麼辦）。
106. `--def` 的檢查：不認得的鍵不起；`system` 和 `system_file` 都給不起；字串的鍵要是非空字串；檔最大 1 MiB、要是一般檔；`system_file` 要是 UTF-8。宣告只看第一行（去掉前後空白），指到資料夾就不起（不再往下找宣告）。
107. `--def` 的錯在建任何東西之前（連 `.aos/agent/` 都不建）。`--load` 的錯在建每支行程的夾之前。
108. 第二支在終端機上：判斷是 stdin 和 stderr 都是 tty；提示寫在 stderr；回 `y` 或 `yes`（不分大小寫）才算是，其他（含直接 Enter、讀到結尾）都算否。
109. 問的時候用的名字裡的 `/` 換成 `_`；空的、`.`、`..` 換成 `agent`。
110. 給了 `--agent-dir` 而那裡被佔：直接不起，不問。
111. 回覆裡存檔的名字：存到 agent 用的那個 `.aos/agent/`（在 cwd 底下時）寫成照 cwd 算的相對路徑（`.aos/agent/saved.jsonl`、`.aos/agents/second/saved.jsonl`）；其他寫絕對路徑。
112. `ctl state` 的 `agent_dir`、`proc_dir` 是絕對路徑。
113. stderr 的 `settings:` 那行說每一項設定是從哪來的（`option`、`--def`、`save`、`environment`、`built-in`）。
114. 第五輪的 bob 夾（`--dir`）裡的 `save/` 不讀、不刪（裡面是格式 1，本來也讀不了；見「已知限制」）。

**description**

71. （第六輪改）`description` 不寫絕對路徑。第六輪多寫了：這個夾是每支行程的夾、預設位置的停下時會刪；工作區和 `.aos/agent/` 裡有什麼（`running` 的欄位、`proc`、`use` 的用法 `./.aos/agent/use/ask "hello"`、`saved.jsonl`）；第二支用 `.aos/agents/NAME/`；預設存檔夾改成 `.aos/agent/`；`ctl load` 不換名字、系統提示、模型；`ctl state` 的 `agent_dir`、`proc_dir`；存檔格式 2 與 `def`、不存 key、什麼時候自動讀。

## 已知限制

- **對話不壓縮。** 對話只會越來越長。長到超過模型的 context 之後，每一輪都會失敗（`brain_error`）。
- **一輪不設上限**，模型一直要工具時這輪就一直跑，直到 `ctl cancel`／`ctl stop`。看 `ctl state` 的 `rounds`。
- **第五輪以前的存檔接不回來。** 格式 1 不讀，也沒有轉換的程式（使用者不要相容）。
- **`proc` 連結在 kill -9 之後可能指到別人。** PID 被別的程式拿去用時，`./.aos/agent/proc` 指到的就是那個程式。要確定是不是這支 agent，看 `running` 有沒有人鎖著（例：`flock -n .aos/agent/running true` 成功就表示沒人在），或對 `running` 裡的 `proc_start`。下一支在同一個夾起來時會換掉。
- **留下的每支行程的夾只在下一支「用預設位置」的 agent 起來時清。** 一直沒有人起，就一直留著（在 tmpfs 上，重開機會沒）。
- **同一個夾的兩支 agent 共用工作區。** 工具都在同一個 cwd 做事，會互相看到、蓋掉對方寫的檔。agentd 不擋。
- **存檔裡有系統提示全文和位址。** 存檔是 0400、`.aos/agent/` 是 0700，但拷到別處、給別人看時要知道。key 不在裡面。
- **兩支 agent 共用一個存檔夾不擋**（`--save-dir`、`--load` 指到同一個）。最後存的蓋掉前面的。
- **`ctl load` 讀的是整份存檔，沒有大小上限**，在 agent 那條執行緒裡同步讀。沒量。
- **DNS 是同步查的。** 慢的 DNS 會讓 `ctl state` 跟著慢。沒量。
- **shell 工具殺不到的**（同第四輪）：交給外面的服務起的程式（`systemd-run --user`、tmux server、`at`、D-Bus）；指令先把守門 kill -9 再開的；set-uid 的程式；2 秒內殺不完的。結果會照實寫。
- 每次 shell 呼叫多起一支 Python，約多 20 ms。
- 有些檔案系統不理 chmod：`--dir` 的夾就擋不住 `echo x > say.in`。agent 照起、會警告。

## 沒驗到、做不到的

- 真的 `$XDG_RUNTIME_DIR`（`/run/user/1000`，tmpfs）沒用過：單元測試、e2e、`real.py` 都把它指到自己的暫存夾（在 `/tmp` 或家目錄，不是 tmpfs）。所以 e2e 的數字是在硬碟上的夾量的。照理 tmpfs 只會更快，沒量。
- 「別的帳號擁有的」`.aos/agent/`、`aos-<uid>`、`XDG_RUNTIME_DIR`：程式會擋，但這台只有一個帳號，做不出別人的夾；只驗了權限不對（0755、0777）和 symlink 的情況。
- 終端機上的提示只用 pty 驗過；真人在終端機上沒試。
- 兩支 agent 同時在同一個夾起（搶 `running`）、一支剛停另一支剛起，只靠 flock 和 inode 比對；沒做壓力測試。
- `release_writers`（讓卡在舊 `say.in` 上的寫的人醒來）只驗了 Python 的寫的人拿到 `BrokenPipeError`；shell 的 `echo x > say.in` 會被 SIGPIPE 殺掉（退出碼 141），沒寫測試。
- 真的模型只接過 localhost:4000 這一個（chatgpt-gpt-6-luna）。沒試 https、要 key 的真端點。
- Python 3.11 沒跑過，只跑過 3.12.3。只在公司這台（WSL2，Linux 6.6，`/bin/sh` 是 dash）跑過；家機沒跑。
- 第四、五、六輪的改動沒有人審過。
- 起來的 cwd 被刪掉或改名之後會怎樣：沒試。
- shell 守門的同一種競爭，在「指令還在跑」那段（`os.wait()` 等指令結束）理論上也有：訊號剛好在進 `os.wait()` 之前到，就要等到有子行程結束才處理。那段的訊號（逾時、cancel、stop）跟守門在做什麼沒有關聯，窗口只有幾微秒，沒碰到過，沒修。碰到時 agent 等 3 秒後殺守門的行程組，結果寫 `warning`。
- 中間兩次沒過的 `run.py`（不在 `results/`，被最後那三次蓋掉了）：一次是測試的小工具 `alive()` 讀 `/proc/PID/stat` 時那支別的程式剛好結束（`ProcessLookupError`；改成當作已經結束）；一次是上面那個守門的競爭。兩個修好後重跑全部。

## 照規範做時卡到的地方（給規範的回饋）

前幾輪寫的照舊有效（socket 能 connect 不能 `>>`、能執行一定能讀、工具其實是投遞的另一個入口、`.in`／`.out` 名字與權限是兩件事、`cat history.out` 印的是程式）。

1. 第三輪提的「第 2 條沒說資料夾」已經在頂層 spec 第 2 條補了（7810d2caa）。
2. 第 3 條「個體可以把自己的資料夾擺成不能寫來擋」做得到，也有用。代價是個體自己要在起來、停下時改權限，而且當掉之後留下的管道還在。第六輪的預設位置每支行程一個夾、停下就刪，這件事變小了；卡在舊管道上的寫的人，下一支起來時會被放掉（見【擬】100）。
3. 全部只給主人之後，別的帳號看這些夾什麼都不能用。如果之後要讓別的帳號用，得另外定 group 的權限。
4. proto9 spec 第 44 條那句還寫 `history.out`、`state.out` 是「只能執行的工具」，可以跟條文一起改成「拿來執行的」。這個夾以外我沒動。
5. 第四輪碰到的：「這個夾是誰擺的」沒有規範（`.aos/agentd` 記號）。第六輪的清理也靠它判斷「這是 agentd 擺的」。
6. 第六輪新碰到的：**`.aos/agent/` 裡混了兩種東西。** `running`、`proc`、`use` 是「活著才有」的；`saved.jsonl` 是「留下來的」。頂層第 1 條說 `X/.aos` 是 `X` 的描述——現在描述裡有指到正在跑的行程（`/proc/<PID>`）的連結，這是第一次。之後如果別的程式要讀 `.aos/`，可能要分開這兩種（例如活著的放一個子夾）。
7. `--def` 的資料夾形式用了一個新的宣告名 `aos/agent/def/path`（照 aos-daemon 的 `aos/ctl/file/path`）。這個名字是 eca-aos 擬的；要不要進規範、跟 daemon 的那個怎麼對齊，還沒定。
