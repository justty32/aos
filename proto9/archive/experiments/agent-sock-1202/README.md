公司小實驗（12-02，eca-aos 派 opus）：一隻最小的常駐 agent——一支 Python 程式，腦是 OpenAI 形狀的 HTTP（`/chat/completions`）。做了九輪：第一、二輪把它做出來、改成預設不寫檔；第三輪不再靠 proto8、夾擺好後不能寫、加 `ctl cancel`；第四輪修第二次審查找到的 M1～M3 和小問題；第五輪拿掉 `--ws`、一輪不設上限、save／load 可以指定資料夾；第六輪照使用者 12-02 下午定的改：agent 的 cwd 是它的工作區，它的本體是 `/proc/<PID>`；工作區裡放 `.aos/agent/`；放工具的夾預設在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`；起來的四種情況、`--def`、同一個夾的第二支；第七輪照 [架構.md](架構.md) 把 `agentd.py` 拆成 `core/` 和 `parts/`，每個檔最多 300 行，行為不變，加了給新功能用的接點；第八輪把六隻同時做的功能（listen、chat、llm、system、context、history、compact、goal、hook、tools）和拆開的測試合回來；第九輪（這份 README 寫的是第九輪做完的樣子）合第三次審查的修正、把鑰匙的規則接上 `llm`、照審查的類別掃第八輪的新功能。第一到五輪的程式是 9a6c6c6b3、737df56d4、44b466a9a、4d7ede95a、d7d790c2e，第七輪 3649653b7；第三輪的程式審過兩次。第四到六輪審過第三次（修正第九輪合了），第七、八、九輪的改動還沒有人審。

# agent-sock-1202

← [proto9](../../../README.md)｜為什麼做：[fsm-agent寫檔量測與常駐化-1202](../../../../thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)（第六輪照的是「預設存讀的地方」到最後那幾節）｜照的概念與規範：頂層 [concept](../../../../spec/concept.md)、[spec](../../../../spec/README.md) 第 1、2、3 條；[proto9 spec](../../../spec/README.md) 第 7、8、44 條｜第三輪照的設計頁：`~/.aos/scratch/agent-sock-1202/design/agent-sock.html`

第九輪只改了這個夾。沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent。暫存在 `~/.aos/scratch/agent-sock-1202/round9/`（修前的第八輪程式備份在 `round9/dest-before/`，探針與輸出在 `round9/probes/`）。測試、e2e、`perf.py`、`real.py`、`real2.py` 用的 `XDG_RUNTIME_DIR` 都是自己的暫存夾。

第八輪只改了這個夾。沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent。暫存在 `~/.aos/scratch/agent-sock-1202/round8/`（六份副本在 `r8/`）。測試、e2e、`perf.py`、`real.py`、`real2.py` 用的 `XDG_RUNTIME_DIR` 都是自己的暫存夾。

第七輪只改了這個夾。沒跑 install.py。沒碰 `~/aos-home/.stack` 的活 agent。暫存在 `~/.aos/scratch/agent-sock-1202/round7/`（第六輪的 `agentd.py`、`bobtool.py`、`test_agentd.py` 也備份在那裡）。測試、e2e、`real.py` 用的 `XDG_RUNTIME_DIR` 都是自己的暫存夾，沒有用真的 `/run/user/1000`。

## 先講結論

第九輪（合第三次審查的修正，細節見「第九輪」）：

- **第三次審查的中 4、低 11 都修好、合進來了**（修的是另一隻 g，在副本裡做的）。四個中的問題在合完的程式上重跑探針，都是修好的樣子：shell 守門 301 次 0 次漏殺；別人放的存檔拿不到你的鑰匙；短鑰匙不再改掉模型的回答和指令；`--load 別的夾` 不再默默蓋掉這個夾的存檔（舊的留成 `saved.jsonl.prev`）。
- **鑰匙只送到「給鑰匙那時候的位址」，`llm` 指令也照這個規則**：`llm set llm_url=… api_key=…` 不管先後都綁在新位址；只改位址會說「鑰匙不會送過去」；`llm` 和 `ctl state` 看得出鑰匙這次送不送。存檔後在同一個環境光起照常送。
- **第八輪的新功能掃過一遍**，修了一個會讓 agent 整個卡住的：`system set`、`--keep`、`tools add` 給具名管道。`hook` 起程式那份補上 PID 重用的修正；`hook add`／`tools add` 的程式別人改得到時警告。別人的存檔裡帶的 hook／tools 會被照用：沒修，列在「已知限制」。
- **測試全過**：`run.py` 兩次（37 個檔 190 項）、`--e2e` 一次；真模型 `real.py` 8/8、`real2.py` 13/13。效能跟第八輪一樣（shell 工具的延遲新舊交錯量，差在雜訊內）。

第八輪（合六樣功能，細節見「第八輪」）：

- **十樣新功能合進來了**：listen、chat、llm、system、context、history、compact、goal、hook、tools，加上第七輪就有的 say、ask、ctl（含 pause／resume），一共 15 個 parts。每個 `.py` 都不超過 300 行；舊的 `test_agentd.py`（68 項）拆進 `tests/` 13 個檔，`run.py` 沒有例外了。
- **測試全過**：`run.py` 兩次（31 個檔 164 項）、`run.py --e2e` 一次；接真的模型 `real.py` 8 步、新的 `real2.py`（新功能各走一步、自己檢查）13 步。
- **core 補了接點**：一組子指令的預設子指令（`goal`＝`goal get`、`llm -l`、`history -n 5`）、`away=` 可以照第一個參數分、`drop_tool`、存檔不寫 `None`、可取消的內部工作、`HttpBrain.extra`、事件 `paused`／`resumed`；綁 socket 前查路徑長度（太長就不起、說清楚）；指令出錯的 log 不帶參數。
- **`--json` 是各指令自己的**；`client.py` 原樣印回覆的選項改叫 `--raw`。
- 數字（一輪 0 個檔案事件、閒著 0 CPU、延遲）跟第七輪同一個量級；agent 起來約 0.24 秒，常駐記憶體約 24 MiB。

第七輪（拆檔，當歷史；裡面說的 `test_agentd.py` 第八輪已經拆進 `tests/`）：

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

第八輪加的（每個都有 `-h`；全部見「第八輪」的指令總表）：

```
./.aos/agent/use/listen --id 3              # 等第 3 句的回答（say 印的編號）；--last 5、--follow、--json
printf 'hi\nand now?\n' | ./.aos/agent/use/chat   # 一行一句；在終端機上就是對話
./.aos/agent/use/llm                        # 問腦的設定；llm set temperature=0.2 context_window=128000
./.aos/agent/use/system set prompt.txt      # 換系統提示；system 看、system reset 還原
./.aos/agent/use/context                    # 對話多大、上次用了多少 token
./.aos/agent/use/history -n 10              # 最後 10 則；history rm t3、history summarize 4-9 "…"
./.aos/agent/use/compact                    # 把最後 2 輪以前的換成一則摘要；compact auto 70
./.aos/agent/use/goal set "make the tests pass"   # 它會一直做到自己標完成（最多提醒 10 次）
./.aos/agent/use/hook add --event tool_before ./guard.sh   # 退出碼不是 0 就擋下那次工具
./.aos/agent/use/tools add -n weather ./weather.py         # 一支程式變成模型的工具
./.aos/agent/use/ctl pause ; ./.aos/agent/use/ctl resume
./.aos/agent/use/ctl --raw state            # --raw 放最前面：原樣印 agent 回的每一行 JSON
```

位址和模型名都沒有內建值。選項、`--def`、存檔、環境變數都沒有，就不起，訊息說缺哪一個。

環境變數：

- agent 自己讀：`OPENAI_BASE_URL`、`OPENAI_API_KEY`、`AOS_AGENT_MODEL`（位址和模型在優先序裡排在存檔之後，見下）、`XDG_RUNTIME_DIR`（每支行程的夾放哪）、`TMPDIR`（`XDG_RUNTIME_DIR` 不能用時）。有 key 就送 `Authorization: Bearer …`，沒有就不送；送到哪見「起來時怎麼決定」最後的「API key 送到哪」（第九輪）。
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
- 存檔夾裡只放一個 `saved.jsonl`（存的時候還有一個暫存的 `.saved.jsonl.<PID>.tmp`；第九輪起還可能有一份 `saved.jsonl.prev`，見「存檔格式」）。
- DIR 是一行剩下的全部，可以有空白；前後的空白去掉；`~` 不展開。
- 相對的 DIR：`ctl` 工具照你所在的資料夾算，socket 和 `ctl.in` 照 agent 的 cwd 算；`--save-dir`、`--load`、`--def`、`--agent-dir` 照 agent 的 cwd 算。

### 起來時怎麼決定

| 給了什麼 | 結果 |
|---|---|
| `--def`、`--load` 都沒給 | 讀預設存讀的地方（`.aos/agent/`，或 `--save-dir`）的存檔；沒有存檔就用內建的值起一支新的 |
| 只給 `--def PATH` | 照那份定義起一支新的；不自動讀存檔。預設存讀的地方原本有存檔時 stderr 說一聲；第一次存的時候先把它改名留成 `saved.jsonl.prev`，不會直接蓋掉 |
| 只給 `--load DIR` | 讀那一份；定義照那一份記的 |
| 兩個都給 | 定義照 `--def`，對話照 `--load` |
| 加 `--no-load` | 從空的開始（不能跟 `--load` 一起給） |

每一項設定（系統提示、模型、位址、名字、autosave）各自照這個順序，用第一個有給的：

指令列選項 ＞ `--def` ＞ 起來時讀的存檔裡記的 ＞ 環境變數（只有位址 `OPENAI_BASE_URL`、模型 `AOS_AGENT_MODEL`）＞ 內建（名字：有 `--dir` 就是它的最後一段，不然是 `agent`；系統提示：內建的那句；autosave：關）。

stderr 有一行 `settings: name from save, system from save, model from option, ...` 說每一項是從哪裡來的。

`ctl load`（起來之後）只換對話和 autosave，名字、系統提示、模型、位址不變（見【擬】）。

**API key 送到哪**（第三次審查 中 2，第九輪合進來）。位址照上面的優先序決定，鑰匙另外看「位址是在哪裡說的」：

- 位址來自 `--llm-url` 或 `OPENAI_BASE_URL`：照常送 `OPENAI_API_KEY`。
- 位址來自存檔或 `--def`：只有跟 `OPENAI_BASE_URL` 是同一個位址時才送（比的時候不管大小寫的 scheme／主機、預設的 port、尾巴的 `/`）。所以平常「存檔、停、在同一個環境光起」照樣送。不同、或環境沒給位址時**不送鑰匙**，stderr 印一行：`not sending the API key to URL (llm_url from save): it differs from OPENAI_BASE_URL (…); to send it there, say so with --llm-url URL`。要送就用 `--llm-url` 明說。
- 位址不是從選項或環境來的時候，`settings:` 那行後面會印出完整位址（`; llm_url is http://…`，帳密遮成 `***@`）。
- 跑起來後 `llm set llm_url=…` 而沒有同時給鑰匙：原來那把就不再送，`llm set` 在 stderr 說 `note: llm_url changed: the API key is not sent to the new address …; to send it there: llm set api_key=-`。改回原來的位址（或 `llm rm llm_url`）又會送，也會說一聲。
- `llm set llm_url=… api_key=…` 同時給：不管寫的先後，先設位址再設鑰匙，鑰匙綁在新位址上。
- 看得到送不送（看不到鑰匙本身）：`llm` 的 `api_key` 那行是 `(not set)`、`(set, sent)` 或 `(set, not sent: other llm_url)`（`--json` 是 `{"set", "sent", "from"}`）；`ctl state` 的 `brain` 多一欄 `api_key`：`not set`、`sent`、`not sent`。

原因：別人給的夾裡放一份 `saved.jsonl`，光起就會把你環境裡的鑰匙送到它寫的位址（第三次審查 中 2）。

**短鑰匙不遮。** 鑰匙短於 16 個字時，錯誤訊息和 log 裡不把它換成 `***`（換了會改掉普通的字），起來時 stderr 說一聲。不管長短，模型正常回的訊息和工具呼叫都不改；只有錯誤訊息（含 HTTP 錯誤內容）裡遮，JSON 的鍵名不換。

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
- `running` 在、但沒人鎖（上一支被 kill -9）：內容是 agentd 寫的就不問、直接接手（先刪舊的 `proc`、`use`）；不是 agentd 寫的就不起。
- 鎖的不只 `running`，`.aos/agent/` 這個夾本身也鎖著：`running` 被刪掉（`rm`、`git clean -fdx`、模型自己的 shell 工具）之後，第二支照樣起不來（`an agent whose running file is gone`）。
- `--agent-dir ""`（例如沒設值的 shell 變數）當錯：`--agent-dir: empty directory name`。`--agent-dir` 指到的夾裡的 `proc`、`use` 是連結但不像 agentd 做的（`proc` 不是 `/proc/<數字>`、`use` 不是絕對路徑）就不起。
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

第九輪（第三次審查的修正）：

- 位址裡的 `user:password@` 不存（存的是拿掉之後的位址）；查詢字串（例如 `?api-key=…`）照存，有些服務把 key 放在那裡，要知道。
- 寫存檔先寫 `.saved.jsonl.<PID>.tmp` 再改名。起來時只刪「擁有它的那支行程已經不在」的暫存檔（和舊版留下、名字沒有 PID 的 `.saved.jsonl.tmp`）。
- 要寫進預設存讀的地方時，那裡如果有一份「不是這支 agent 讀進來的、也不是它寫的」存檔（別的 agent 的、`--load 別的夾`／`--def`／`--no-load` 起來時原本就在的），先改名成 `saved.jsonl.prev`（已有 `.prev` 就換掉），stderr 說 `… held a save this agent did not read or write; kept it as ….prev before saving`；`ctl save` 的回覆多 `kept` 欄位，文字後面加 `; the save that was there (not this agent's) is kept as …`。之後同一支再存就不再改名。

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
| kill -9 之後在同一個夾再起（怎麼起都行） | 發現 `running` 沒人鎖，而且內容是 agentd 寫的那種 JSON，就接手：先刪掉舊的 `proc`、`use`（這次起不來也不會留下指到死掉那支的連結），清掉 `running` 的內容、寫自己的、建兩個連結（stderr：`taking over ...`）。`running` 有內容但不是 agentd 寫的：不起（`not an agentd marker`）。舊的每支行程的夾被清掉（stderr：`removed ..., left by an agent that is gone`）。讀不讀存檔照「起來時怎麼決定」。 |
| 留下的每支行程的夾，誰來清 | 任何一支用預設位置的 agent 起來時，看 `aos/proc/` 底下每一個 `<PID>`、`.<PID>.new`、`.<PID>.dead`：沒人鎖著就是留下的（活著的 agent 一定鎖著自己的夾），而且裡面有 `.aos/agentd` 記號或是空的（`.<PID>.dead` 不看記號）就刪掉。刪之前先改名成 `.<PID>.dead`，刪到一半被殺也會被下一支清掉。別人的 `.<PID>.new` 那支行程還在就不去碰（連鎖都不鎖）。不是 agentd 擺的（沒記號又不空）不動，stderr 說一聲。 |
| 在等答案時 agent 死了 | `ask` 退出碼 4，印清楚的訊息。 |
| 同一個夾起第二支 | 見「同一個夾起第二支」。 |
| 同一個 `--dir` 從別的夾起第二支 | 不起，說 `owned by a running agent (pid N)`（跟以前一樣）。 |
| agent 沒在跑時 `echo x > use/say.in` | 正常停過：`use` 已經刪了，`No such file`。kill -9 過：管道還在，寫的人卡在 open，直到下一支用預設位置的 agent 起來清掉那個夾：清之前先把管道開來讀一下再關，卡著的 open 就回來，接著寫入失敗（`Broken pipe`），那句沒送到。`--dir` 的夾照舊：正常停過是 `Permission denied`，kill -9 過要等 agent 在同一個 `--dir` 再起來。 |

## 夾裡有什麼

第七輪把 `agentd.py` 拆成 `core/`（固定的部分）和 `parts/`（功能）；第八輪合進十樣功能、把舊的 68 項測試拆進 `tests/`。每個 `.py` 最多 300 行，沒有例外（`run.py` 會查）。每個檔管什麼見 [架構.md](架構.md)；要加功能看 [parts/README.md](parts/README.md)。

| 檔 | 行數 | 是什麼 |
|---|---|---|
| `agentd.py` | 11 | 入口：叫 `core/main.py` |
| `core/text.py`、`errors.py`、`definition.py`、`settings.py` | 72、19、105、243 | 小工具與 log、錯誤種類、讀 `--def`、設定的六層（第九輪：鑰匙綁位址、`set_many`、`key_state`） |
| `core/events.py`、`registry.py`、`conv.py` | 69、128、94 | 事件、登記表（預設子指令、`away` 的表、`drop_tool`）、記憶體裡的對話 |
| `core/loop.py`、`turn.py` | 242、81 | 排隊、閘（`paused`／`resumed`）、內部工作；一輪裡面 |
| `core/brain_http.py`、`brain_fake.py`、`reply.py` | 272、31、39 | HTTP 的腦（`extra`）、假腦、整理模型回的訊息 |
| `core/call.py`、`dispatch.py`、`server.py`、`fifo.py` | 202、142、106、135 | 一次請求、找指令並交給它、socket、具名管道 |
| `core/life.py`、`savefile.py`、`store.py` | 133、163、192 | 訊號與收尾、存檔格式、存到哪讀哪 |
| `core/place_agent.py`、`place_proc.py`、`place_fixed.py` | 216、221、105 | 工作區的 `.aos/agent/`、每支行程的夾、`--dir` |
| `core/install.py`、`parts.py`、`agent.py`、`main.py` | 196、59、181、167 | 擺工具與 decl（綁 socket 前查路徑長度）、載入 `parts/`、接起來、命令列 |
| `parts/say.py`、`ctl_run.py`、`ctl_save.py` | 54、99、186 | `say`、`ask`；`ctl state`／`dump`／`cancel`／`stop`／`pause`／`resume`、`history.out`、`state.out`；`ctl save`／`load`／`autosave` |
| `parts/shell.py`、`files.py` | 253、87 | 模型的工具 `shell`；`read`、`write`、`edit` |
| `parts/listen.py`、`chat.py`、`_listen_util.py` | 181、82、73 | `listen`、`chat`（第八輪，甲） |
| `parts/llm.py`、`_llm_util.py`、`system.py`、`context.py` | 230、74、113、61 | `llm`、`system`、`context`（第八輪，乙；第九輪把鍵的表和 `parse` 搬進 `_llm_util.py`） |
| `parts/history.py`、`compact.py`、`_convo.py` | 186、228、197 | `history`、`compact`、自動壓縮（第八輪，丙） |
| `parts/goal.py`、`hook.py`、`_hookrun.py` | 199、281、144 | `goal`（含模型的工具 `goal`）、`hook`（第八輪，丁） |
| `parts/tools.py`、`_tools_run.py` | 267、178 | `tools`（第八輪，戊） |
| `parts/README.md` | | 怎麼寫一樣功能（五種登記、`call`、事件、loop／conv／settings 的接口、大家一樣的地方、測試、例子） |
| `client.py` | 192 | 工具：每個工具名一份，不認得任何指令；`--raw` 原樣印回覆 |
| `shellguard.py` | 174 | shell 工具（和 `tools` 加的程式）的守門 |
| `fakellm.py` | 177 | 測試用的假 `/chat/completions` |
| `tests/helper.py`、`helper_base.py`、`helper_sock.py` | 167、170、258 | 共用：同一支程式裡起一隻 agent；agent 自己一支行程（假端點）；對著夾送請求、`InProc`、`old_tools` |
| `tests/test_*.py` | 59～263 | 38 個檔（第十輪加 `test_fix_r10`；第九輪加 `test_fix_guard`、`test_fix_key`、`test_fix_places`、`test_fix_save`〔g 寫的，共用 `tests/fixhelp.py`〕、`test_llm_key`、`test_r9_sweep`）。第八輪的 31 個：從 `test_agentd.py`（第七輪以前的 68 項，第八輪拆掉）搬來的 13 個（`test_layout`、`test_use_tools`、`test_pipes`、`test_save`、`test_save_dir`、`test_tool_loop`、`test_shell_kill`、`test_http_brain`、`test_http_edges`、`test_lifecycle`、`test_startup_faults`、`test_startup`、`test_agent_dir`；對照表 [TESTS-MAP.md](TESTS-MAP.md)），第七輪的接口 6 個，第八輪功能 11 個，`test_round8.py` |
| `tests/part_note.py` | 28 | `parts/README.md` 裡的例子 |
| `e2e.py`、`e2e_ops.py` | 298、43 | 端到端（檔案事件、閒置、延遲） |
| `perf.py` | 175 | 第八輪加：起來多久、記憶體、`ctl state`／`ask` 走工具與走 socket、載入 parts 多久 |
| `real.py`、`real2.py` | 245、248 | 接真的模型：舊的 8 步；第八輪的新功能 13 步 |
| `run.py` | 146 | 一次跑完：先查行數、`tests/test_*.py`、延遲、（`--e2e`）端到端 |
| `inowatch.py` | 51 | inotify 監看 |
| `TESTS-MAP.md` | | 舊的 68 項各在哪個檔 |
| `results/round9-*.txt` | | 第九輪的結果；`round8-*`、`round7-*`、… 是前幾輪的 |

## 第十一輪：照 12-03 定的介面改（12-03 下午，公司；副本上做，沒提交）

結論：五層介面規劃第 9 節列給 agent-sock-1202 的要補的，做了前三樣；「收的人先開口」和 `say` 換成 sh／C 沒做。測試：`AGENTD_TEST_TMP=/tmp/agentd-r11 python3 run.py` 全過，39 個測試檔、207 項，0 失敗；沒有檔超過 300 行。e2e、`perf.py`、`real.py`、`real2.py` 沒跑（`real.py` 讀 `name` 的四處照新名字改了，沒驗）。

改了什麼：

1. **狀態改成純文字為主。** `ctl state`、`state.out`、工作區的 `running` 印一行一個「名稱: 值」；`name`、`pid`、`started_at` 改叫 `aos_name`、`aos_pid`、`aos_started_at`，其餘（`stage`、`queue`、`proc_start`…）不帶前綴。巢狀的名稱用 `.` 接（例 `brain.model`）；字串照印（換行印成 `\n`），其他值照 JSON 寫（`true`、`null`、`3`、`[...]`）。JSON 是第二份：`ctl state --json`、新工具 `state.json.out`、`.aos/agent/running.json`（停的時候跟 `running` 一起收掉；被 `kill -9` 時留著，下一支起來時蓋掉）。socket 上 `ctl state` 的回覆照舊是 JSON（只是 `out` 那段文字變成純文字），欄位一樣改了名。攤平的程式在 `core/flat.py`。
2. **`P` 自己的 aos 那一半**（`core/self_links.py`）：`P/.aos/proc -> /proc/<PID>`、`P/.aos/agent/use -> ../..`、`P/.aos/agent/proc -> ../proc`；宣告 `P/.aos/decl/aos/agent/sock`（內容一行 `aos-agent-sock`）、`P/.aos/decl/aos/proc/persists`（一行：工作區的 `.aos/agent/` 路徑，結尾帶 `/`）。新的夾 0500、宣告檔 0400，跟原有的宣告一樣。預設位置的 `P` 停了整個刪；`--dir` 給的 `P` 停了只拿掉 `.aos/proc`，`agent/use`、`agent/proc` 兩個相對連結留著（`agent/proc` 那時指不到東西）。
3. **`AOS_SELF`**：模型的 `shell` 工具跑的指令拿得到 `AOS_SELF=P`。只放進那支指令的環境，agent 自己的環境沒改；`hook` 跑的程式沒加。

測試：加 `tests/test_round11.py`（4 項：攤平、純文字與 JSON 兩份狀態與 `running`、`P` 的連結與宣告、`AOS_SELF` 與 `--dir` 的 `.aos/proc`）。舊測試裡讀 `name`／`pid`／`started_at`、讀 `running` 當 JSON、列 `P` 內容與 `ctl` 用法的，照新名字改了；`e2e.py` 讀狀態改用 `state.json.out`。

還沒做：

- 「收的人先開口」（第 17 題）：`client.py`、`helper_sock.request`、`run.py`、`e2e.py`、`perf.py` 跟好幾個測試都直接連 socket 送一行，要一起改，這輪來不及。
- `say` 換成 sh 或 C（brief 說先不做）。
- 第 5.4 節的 `AOS_NAME`、`AOS_NAME_PID` 一起設、`hook` 也給 `AOS_SELF`：沒做。
- 讀 `running` 的地方（另一支起來時報「誰在用」）改讀純文字；遇到舊版留下的 JSON `running` 時只會說「不知道是誰」，不會出錯。`--dir` 被占用時問對方 PID 的那段（`core/place_fixed.py`）新舊名字都認。
- 檔案一覽表（上面那張「tests/test_*.py 38 個檔」）、`架構.md`、`TESTS-MAP.md` 沒跟著改。
- `ctl` 回饋四行（`aos_ctl_*`）、`usage.out`：不在這輪。

## 第十輪：第四次審查的七條

第四次審查（審第七～九輪合起來的程式，fable：高 0、中 3、低 14）裡，修了中 1～3 和低 1、8、9、13。其他的低沒動；「別人的存檔裡的 hook、tools 光起就照用」那條已知限制也沒動（等使用者定）。每條都先寫會失敗的測試再修，測試在 `tests/test_fix_r10.py`（13 項）。

### 每條改了什麼

1. **中 1　停下時刪掉工作區的 `sock`（Python 3.13 以上）。** 3.13 起 asyncio 收 socket 時預設會刪掉那個檔，它用 `getsockname()` 拿到相對的 `sock`，刪的就是工作區（agent 的 cwd）的 `./sock`。`core/server.py` 在 3.13 以上傳 `cleanup_socket=False`（3.12 沒這個參數，不傳）。agent 自己的 `sock` 照舊由它自己對過 inode 再刪。對使用者：工作區裡叫 `sock` 的檔不會再不見。測試 `TestWorkspaceSockSurvives`（修前在 3.14 失敗；3.12 本來就不會刪，修前修後都過）。
2. **中 2　模型自己把 goal 的提醒次數歸零。** 【擬】做法：模型的 `resume` 不歸零；模型的 `set` 換新目標時沿用目前的提醒次數，上限不能比目前的大（給大了就用目前的；本來沒有目標時最多是預設的 10）。人下的 `goal set`／`goal resume` 照舊歸零、可以調上限。對使用者：模型走 goal 工具時，`--limit N` 有效，最多被提醒 N 次就停；模型自己換的目標，次數接著算。**但模型有 shell 工具（預設有）時，它可以直接跑 `use/goal resume`，那算人下的指令，照樣歸零**（第五次審查低 1，有跑：42 輪沒停）。所以 shell 開著時，這個上限擋的是模型照說明亂叫，擋不住模型故意繞。工具說明也寫了這兩點。`parts/goal.py`。測試 `TestGoalLimitHolds` 兩項。
3. **中 3　設定改了不算「沒存」；閒著時改了不排 autosave。**
   - `core/agent.py`：`agent.settings` 裡會進存檔的五樣（name、system、model、llm_url、autosave）一改就 `mark_dirty()`，所以 `system set`／`reset`、`llm set model=…`／`llm_url=…`、`ctl autosave` 都算。`parts/llm.py`：`llm set`／`rm` 動到自己那層（temperature、context_window、llm_timeout…）也 `mark_dirty()`。鑰匙不進存檔，不算。
   - `core/store.py`：`mark_dirty()` 會叫登記的函數；`parts/ctl_save.py` 把排 autosave 計時器登記上去，所以 `tools add`、`hook add`、`goal set`、`compact auto`、`system set` 在閒著時做，autosave 開著就會在一個週期後存，不用等下一輪結束。
   - `ctl load` 改成先設 autosave 再換對話，不然設 autosave 會把剛讀回來的狀態標成沒存。
   - 對使用者：上面這些改了之後 `ctl state` 的 `dirty` 是 `true`；autosave 開著時會自己存，`ctl stop` 時也會存。舊的測試 `test_conv_settings.py` 有一行說「改 model 之後沒東西要存、沒有計時器」，照新的規則改成「有計時器」。測試 `TestDirtyAndAutosave` 三項（第三項是修的時候防退步：從預設的夾 `ctl load` 之後不是 dirty）。
4. **低 1　`tool_before` 的 hook 起不來時放行。**
   - `parts/hook.py`：起 hook 時出任何例外（不只 `OSError`；例如參數裡有 NUL 的 `ValueError`、存檔裡參數不是字串的 `TypeError`）都算「起不來」，`tool_before` 就擋下，模型拿到 `error: blocked by hook NAME (cannot start: …)`。
   - `core/events.py`：【擬】`tool_before` 的任何聽的函數出錯也算擋下（`error: blocked: a tool_before listener failed …`），不只 hook。別的事件照舊只記一行 log。`parts/README.md` 寫了。
   - `hook add` 和讀存檔時檢查參數：要是字串的串列、不能有 NUL（存檔裡 `argv` 是字串、空的、有非字串的，那個 hook 不讀、記一行 log）。`hook add` 給 NUL 退 2。
   - 測試 `TestToolBeforeFailsClosed` 三項。
5. **低 8　`OPENAI_BASE_URL` 帶 `user:pass@` 時，重起後鑰匙不送。** `core/settings.py` 的 `same_url` 比位址時不看 `user:password@`；scheme、host、port、path、查詢字串還是要一樣才送。這改了第九輪的【擬】3（「帳密不同就當不同的位址」）。對使用者：用帶帳密的 `OPENAI_BASE_URL` 存檔、在同一個環境光起，鑰匙照送；兩個位址只差在帳密時，鑰匙也會送。測試 `TestKeyAfterRestartWithUserinfo` 兩項（設定的規則、真的重起一次看端點收到的 `Authorization`）。
6. **低 13　起來時位址不對，錯誤訊息印出密碼。** `core/brain_http.py` 三處錯誤訊息改用 `shown_url()`（`user:password@` 變 `***@`）。`shown_url` 補了一種：位址解析不出 host（沒寫 `http://`、IPv6 括號沒關）時，第一個 `/` 前面最後一個 `@` 之前的也遮掉。測試 `TestStartErrorsHidePassword`（四種壞位址，stderr 都沒有密碼）。
7. **低 9　`--system FILE` 直接 `open()`。** `core/main.py` 改用 `core/definition.py` 的 `read_small`（`O_NONBLOCK` 開、不是一般檔就拒絕、最多 1 MiB）。對使用者：給具名管道或大於 1 MiB 的檔，agent 不起、說清楚（以前是卡住、或整個讀進來）。不是 UTF-8 也說清楚。測試 `TestSystemFileIsRegular`。

### 行為改變（跟第九輪比）

1. 模型叫 goal 工具的 `resume`／`set` 不再歸零提醒次數，`set` 不能把上限調大。
2. 設定和各功能的狀態改了就算沒存；autosave 開著時閒著改的也會存。
3. `tool_before` 的 hook 起不來、或 `tool_before` 的聽的函數出錯：擋下那次工具（以前放行）。`hook add` 參數有 NUL 退 2。
4. 比位址時不看帳密。
5. 起來時的位址錯誤訊息遮掉密碼。
6. `--system` 只收一般檔、最多 1 MiB。
7. 工作區的 `sock` 在 3.13 以上不會被刪。

### 結果（都是最後的程式跑的）

| 跑什麼 | 結果 |
|---|---|
| 修前，只跑 `tests/test_fix_r10.py`（3.14） | 13 項裡 12 項失敗（`test_load_from_the_default_dir_is_not_dirty` 是防退步，修前就過） |
| `run.py`，Python 3.14.10 | 沒有超過 300 行的檔；38 個測試檔 203 項 OK |
| `run.py`，Python 3.12 | 同上，203 項 OK |
| `run.py --e2e`，Python 3.14.10 | 同上，加端到端全部 CHECK ok |

沒接真的模型（這輪沒有網路），沒重量效能。

### 第五次審查（審第十輪的改動，fable，12-02 晚家機）

高 0、中 0、低 6。七條裡五條關上，中 3 和低 13 是部分關上。新測試有用：把修好的程式一次退回一小塊，共退回 18 種，每種都至少讓一項測試失敗。

六個低都沒修，留著：

1. **模型用 shell 工具叫 `goal resume`，提醒次數照樣歸零。** 已寫進上面第 2 條。要真的擋，agent 得認得出指令是從自己的工具子行程來的。
2. **`ctl load`（預設的夾）把 dirty 清掉，但記憶體裡還留著改過的設定**（system、temperature 等），停下時不存。修前也會丟。
3. **四種寫壞的位址，起來時的錯誤訊息還是印出密碼**，例如 `http:/user:PW@h`、`http:///user:PW@h`、`https//u:PW@h`，以及密碼裡有沒編碼的 `/`。
4. **`shown_url` 對沒有帳密、但查詢字串或 `#` 後面有 `@` 的位址會遮錯**，例如 `http://h:4000?mail=a@b`。只影響顯示，鑰匙送不送不受影響。
5. **沒改到東西也算 dirty**，例如 `llm rm` 一個沒設的鍵、`ctl autosave` 給同一個值。結果只是多存一次，或 `ctl load` 後留一個空跑的計時器。
6. **`--system FILE` 現在保留 `\r\n`**，以前文字模式會轉成 `\n`。

**附帶，屬於第四次審查還開著的低 2**：存檔裡 hook 的 `timeout_s` 是 `NaN` 時，第一次叫工具，asyncio 的 `select` 就出 `ValueError`，整個事件迴圈死掉（有跑）。

## 第九輪：第三次審查的修正

第三次審查（審的是第四～六輪，中 4、低 11）的修正，是另一隻（g）在第七輪的副本裡做的（`~/.aos/scratch/agent-sock-1202/r8/g-review-fixes/`，回報 `REPORT.md`）。第九輪把它跟第八輪的程式三方合併，再把鑰匙的規則接上第八輪的 `llm` 指令，並照審查的類別把第八輪的新功能掃一遍。

### 結論

- **中 4、低 11 都修了，合進來了。** g 改的 11 個檔裡，只有 `core/brain_http.py`、`core/store.py` 第八輪也改過；兩邊改的地方不重疊，`git merge-file` 沒有衝突，兩邊的改動都在。其他 9 個檔第八輪沒動，直接用 g 的。g 的 19 項新測試照搬，全過。
- **四個中的問題在合完的程式上各重現一次，都是修好的樣子**（見下面「第三次審查的問題，修前修後」，修後的輸出在 `~/.aos/scratch/agent-sock-1202/round9/probes/g/after-*.out`）：守門漏殺 301 次 0 次、直接打守門 1000 次 0 次卡住 0 次漏；存檔的位址收到的 `Authorization` 是 `None`；四種短鑰匙回答和指令都沒被改；`--load 別的夾` 之後原本的存檔在 `saved.jsonl.prev`。
- **鑰匙的規則接上 `llm`。** 同時給 `llm_url` 和 `api_key` 時不管先後，鑰匙綁在新位址；只改 `llm_url` 時回覆說「鑰匙不會送到新位址」；`llm` 的 `api_key` 那行和 `ctl state` 的 `brain.api_key` 看得出「沒設／會送／設了但不送」。存檔後在同一個環境光起照常送鑰匙（有測試）。
- **掃第八輪新功能，找到一個真的會卡住 agent 的：** `system set FILE`、`history … --keep FILE`、`compact --keep FILE`、`tools add 定義檔`、`tools add --params FILE` 給一個具名管道（FIFO），agent 唯一的那條執行緒卡在 `open()` 上，之後什麼指令都不回（連 `ctl state`）。改成用 `parts/files.py` 原本就有的 `open_regular`（`O_NONBLOCK` 開、不是一般檔就拒絕）。`hook` 起程式用的是自己一份（`parts/_hookrun.py`），低 10 那處 PID 重用的修正沒跟到，補了。
- **測試全過**：`run.py` 兩次、`run.py --e2e` 一次（37 個測試檔 190 項＝第八輪 164＋g 的 19＋第九輪 7）；真模型 `real.py` 8/8、`real2.py` 13/13。
- **效能沒變差**：shell 工具的延遲新舊交錯量，`SH:true` 中位數 53.2 → 54.4 ms、丟背景的 `sleep 30 &` 361.1 → 360.4 ms（差在雜訊內，機器 load 約 11）；`perf.py` 的數字跟第八輪同一個量級。
- 每個 `.py` 都不超過 300 行（`parts/llm.py` 加了東西會超過，把鍵的表和 `parse` 搬進新的 `parts/_llm_util.py`）。

### 合了哪些檔、怎麼合的

| 檔 | 第八輪改過？ | 怎麼合 |
|---|---|---|
| `shellguard.py`、`parts/shell.py`、`core/settings.py`、`core/main.py`、`core/agent.py`、`core/savefile.py`、`core/definition.py`、`core/place_agent.py`、`core/place_proc.py` | 沒有（跟第七輪一樣） | 直接用 g 的；`settings.py`、`agent.py` 之後再加第 9 輪自己的（見下） |
| `core/brain_http.py` | 有（`extra`） | `git merge-file`，沒衝突：g 的 `MASK_MIN`、短鑰匙不遮、只在錯誤訊息裡遮，加上第八輪的 `self.extra` 和送出時 `{**self.extra, …}` |
| `core/store.py` | 有（`dump()` 回 `None` 不寫） | `git merge-file`，沒衝突：g 的 `.prev`、`keep_other`、暫存檔帶 PID、存檔不寫帳密，加上第八輪的「`None` 不寫進 `parts`」 |
| 新檔 `tests/fixhelp.py`、`test_fix_guard.py`、`test_fix_key.py`、`test_fix_places.py`、`test_fix_save.py` | — | 照搬，沒改就能跑（它們用的 `tests/helper.py` 第八輪沒改到它們要的東西） |
| `tests/test_save.py` | — | g 列的那項：`test_save_kill_restart_restores` 的暫存檔名改成 `.saved.jsonl.<PID>.tmp` |

g 改的 `parts/shell.py` 只有 `shell()`；`tools` 加的程式走的就是 `parts/shell.shell`，守門也是同一支 `shellguard.py`，所以中 1、低 5、低 10 第一處都跟著修到了。`hook` 不一樣，見「掃第八輪的新功能」。

### 鑰匙與 `llm`（第 9 輪做的）

- `core/settings.py` 加兩個方法：
  - `set_many(項目)`：一次改好幾個，全改或全不改，`watch` 只叫一次；不管給的順序，`api_key` 最後設，所以鑰匙綁在同一次給的新 `llm_url` 上。`llm set` 改用它（原本一個一個 `set`，改位址那一下會先重做一次腦，stderr 多一行誤導的「鑰匙不送」）。
  - `key_state()`：`"not set"`、`"sent"`、`"not sent"`。不回鑰匙本身。
- `llm set`／`llm rm`／`llm reset` 前後各看一次 `key_state()`：從「會送」變「不送」時 stderr 印 `note: llm_url changed: the API key is not sent to the new address (a key goes only to the llm_url it was given for); to send it there: llm set api_key=-`，回覆的 JSON 多 `note`；從「不送」變回「會送」（又改回原來的位址）而這次沒給鑰匙時，印 `note: the API key is sent again: llm_url is the address it was given for`。
- `llm ls` 的 `api_key` 那行：`(not set)`、`(set, sent)`、`(set, not sent: other llm_url)`；`--json` 是 `{"set": true|false, "sent": true|false, "from": 層}`（第八輪只有 `set`，而且「設了但不送」會顯示成沒設）。`llm -l` 的說明加了「只送到給的時候的位址」。
- `ctl state` 的 `brain` 多 `api_key`：`not set`／`sent`／`not sent`。
- 順手：`llm ls` 和 `llm set` 的錯誤訊息裡，`llm_url` 的 `user:password@` 遮成 `***@`（第八輪原樣印出來）。
- 測試 `tests/test_llm_key.py`（5 項）：只改位址→不送、說一聲、`ls`／`ctl state` 看得出、端點收到的 `Authorization` 是 `None`，`llm rm llm_url` 後又送；位址和鑰匙兩種先後都綁在新位址；沒設；位址的密碼不出現；**存檔後在同一個環境光起（存檔的位址＝`OPENAI_BASE_URL`），`ctl state` 是 `sent`、兩次請求都帶鑰匙、stderr 沒有「not sending」**。

### 掃第八輪的新功能（照審查的類別）

| 看什麼 | 結果 | 處理 |
|---|---|---|
| `tools` 加的程式怎麼起 | 走 `parts/shell.shell`＋`shellguard.py`，跟 shell 工具同一套 | 不用改，中 1、低 5、低 10 第一處都修到了 |
| `hook` 的程式怎麼起 | `parts/_hookrun.py` 自己一份（同一支 `shellguard.py`，所以中 1、低 5 有修到），但收尾還是舊的寫法：守門沒回報時，先收掉守門再 `killpg`（PID 可能已被重用，低 10 第一處） | **修了**：照 `parts/shell.py` 改成收守門之前 `killpg` |
| `system set FILE`、`history rm／summarize／set --keep FILE`、`compact --keep FILE`、`tools add X.json`、`tools add --params FILE` 給具名管道 | 修前 agent 卡住：工具 5 秒沒回、`ctl state` 3 秒沒回（探針 `round9/probes/fifo_probe.py`，`before-fifo.out`） | **修了**：都用 `open_regular`；修後退 1、說 `not a regular file`（`--keep` 是 `No such device or address; nothing changed`），`ctl state` 照回（`after-fifo.out`）；測試 `tests/test_r9_sweep.py` |
| `--keep FILE` 會不會蓋掉既有的檔 | 不會：本來就是附加（`O_APPEND`、新建 0600） | 不用改。是 symlink 就跟過去附加（同一個使用者，沒擋） |
| `tools add`、`hook add` 的程式別人改得到 | 第八輪不看 | **加了警告**（不擋）：程式不是你的（也不是 root 的）、或它或它的夾 group／others 可寫（有 sticky 的夾例外），stderr 印 `warning: … is writable by group or others; whoever can change it chooses what runs here`，照樣加 |
| 同名的 hook／tool 會不會默默換掉 | 不會：`hook add` 同名退 1；`tools add` 同名要 `--replace` | 不用改 |
| 鑰匙會不會經由新指令漏出去 | `llm` 的錯誤訊息（第八輪就不寫參數、`bad key`）、`history`／`ctl dump` 裡端點回的錯（長鑰匙已遮，短鑰匙照「已知限制」）、hook 的 stdin（事件資料裡沒有指令參數，環境拿掉 `OPENAI_API_KEY`）、`context`（不碰腦的設定）、存檔的 `parts`（`llm` 只存自己那層，沒有鑰匙）：都沒看到漏 | 不用改；`llm_url` 的帳密那處見上 |

**沒修、列在這裡的**：

- **別人的存檔裡的 `hook`、`tools` 會被照用。** 存檔第一行的 `parts.hook`、`parts.tools` 記著程式的路徑；光起就讀回來，下一個事件就跑那支程式（`tools` 的要等模型叫）。g 對鑰匙做了「位址來自存檔就不送」，但存檔帶來的 hook 沒有對應的規則。要擋得定規則（例如存檔裡的 hook 起來時先不啟用、要 `hook` 指令確認；或只啟用這支自己存的），這是行為的決定，沒做。寫進「已知限制」。
- `hook add`／`tools add` 的程式是別人可寫時只警告、不擋（擋的話 `/mnt/c` 這種不理 chmod 的檔案系統上就加不了）。
- `--keep FILE` 寫到一半失敗（例如磁碟滿）時，前面寫進去的那部分留在檔裡，訊息卻說 `nothing changed`（對話確實沒變）。沒改。

### 第九輪的【擬】（g 定的；有兩條被第九輪改過）

1. 短鑰匙的門檻是 16 個字（審查建議的數字）。
2. （第九輪改）鑰匙送不送，`ctl state` 的 `brain.api_key` 看得到（g 原本沒加欄位，只有 stderr 那行）。
3. 比位址時，`user:password@` 算位址的一部分（帳密不同就當不同的位址）。
4. 跑起來後改位址再改回原來的，原來的鑰匙又會送（綁的是位址，不是「改過沒」）。（第九輪改）`llm set llm_url=… api_key=…` 不管先後都先設位址（`Settings.set_many`）。
5. `saved.jsonl.prev` 只留一份。「這支讀過或寫過的」用檔案的 (dev, inode) 認；別的 agent 在同一個存檔夾存過（【擬】88），下一次存也會把那份改名成 `.prev`。
6. `--no-load` 起來、原本有存檔：第一次存時也改名成 `.prev`（跟 `--def` 一樣）。
7. `.prev` 是資料夾等改名失敗的情況：那次存檔失敗（`save_failed`），不硬蓋。
8. 空的系統提示：只有空白也算空。`--def` 裡直接寫 `"system": "   "` 沒擋（以前就要求非空字串）。存檔裡已經是 `""` 的不擋（照讀）。
9. `running` 是不是 agentd 寫的：能解析成 JSON 物件，而且有 `name`、`pid`（可轉成整數）、`started_at`。
10. `--agent-dir` 的夾裡已經有 `proc`、`use` 連結時：`proc` 要指到 `/proc/<數字>`、`use` 要是絕對路徑，不然不起（不是 agentd 做的就不碰）。
11. 舊版留下、名字沒有 PID 的 `.saved.jsonl.tmp` 起來時照舊刪掉。
12. 守門把 SIGTERM、SIGHUP、SIGINT、SIGCHLD 擋住，用 `sigtimedwait`（每 50 ms 醒一次）收；中 1 和低 5 用同一種寫法。殺完的條件改成「沒有小孩了」（`waitpid` 回 ECHILD）；2 秒內清不完時 `ALIVE` 至少報 1。

第九輪自己定的：

13. `llm` 的 `api_key` 那行的三種字：`(not set)`、`(set, sent)`、`(set, not sent: other llm_url)`；`ctl state` 的 `brain.api_key` 是 `not set`／`sent`／`not sent`。
14. 「鑰匙不再送」的提醒寫在 stderr（以 `note:` 開頭）和回覆的 `note` 欄，不寫進 stdout 的表（表照舊一行一個設定）；agent 的 log 也記一行（不帶鑰匙）。
15. 讀使用者給的檔遇到不是一般檔就拒絕（不等、不讀）；資料夾照舊說 `is a directory`。
16. 別人改得到的 hook／tool 程式：警告、照加。

### 行為改變（跟第八輪比）

1. 鑰匙只送到給鑰匙那時候的位址；位址來自存檔或 `--def` 而跟 `OPENAI_BASE_URL` 不同時不送（要鑰匙的端點會回 401，要 `--llm-url` 明說）。
2. 短鑰匙不再遮；長鑰匙只在錯誤訊息裡遮，模型的回答和工具呼叫不改。
3. 寫進預設存讀的地方前，那裡不是這支讀或寫的存檔會先改名 `saved.jsonl.prev`；`ctl save` 回覆多 `kept`。
4. 暫存檔名 `.saved.jsonl.<PID>.tmp`。存檔裡的位址拿掉 `user:password@`。
5. `--system` 空檔、`system_file` 空檔不起。
6. `running` 不是 agentd 寫的、`proc`／`use` 不像 agentd 做的、`--agent-dir ""`：不起。`.aos/agent/` 本身也鎖。
7. 清留下的每支行程的夾先改名 `.<PID>.dead`；別人活著的 `.<PID>.new` 不碰。
8. `llm` 的 `api_key` 那行與 `--json` 的樣子變了（見上）；`llm set` 可能在 stderr 印 `note:`；`llm_url` 的帳密遮掉。
9. `ctl state` 的 `brain` 多 `api_key`。
10. 給具名管道等不是一般檔的路徑：`system set`、`--keep`、`tools add` 退 1（第八輪是卡住）。
11. `hook add`／`tools add` 的程式別人可寫時 stderr 多一行 `warning:`。

### 結果（`results/round9-*.txt`，都是最後的程式跑的）

| 跑什麼 | 結果 |
|---|---|
| `run.py`（`round9-run-1.txt`） | 沒有超過 300 行的檔；`tests/` 37 個檔 190 項 OK（約 3 分鐘） |
| `run.py`（`round9-run-2.txt`） | 同上 |
| `run.py --e2e`（`round9-e2e-1.txt`） | 同上，加端到端全部 CHECK ok：一輪在每支行程的夾、`.aos/agent`、run 夾其他地方都是 0 個檔案事件，agent write_bytes 0；閒 30 秒 CPU 0 ns、一條執行緒；停下後每支行程的夾刪了、`.aos/agent` 只剩 `saved.jsonl` |
| `real.py`（`round9-real.txt`） | 8/8 步過，11 次問腦（localhost:4000，chatgpt-gpt-6-luna，沒有鑰匙）；第 4 步光起讀回位址與模型 |
| `real2.py`（`round9-real2.txt`） | 13/13 步過，19 次問腦 |
| 審查探針（合完的程式上） | r9 `0 of 301`；r8 1000 次 `hang 0`、`left alive 0`；r1、r2、r5 修好的樣子（見「第三次審查的問題，修前修後」） |
| FIFO 探針（`round9/probes/fifo_probe.py`） | 修前（第八輪的程式）三種都卡住、`ctl state` 也不回；修後都退 1、`ctl state` 照回 |

測試的暫存夾：設 `AGENTD_TEST_TMP=/tmp/agentd-r9`（socket 路徑要短，上限 107 個位元組）。

### 效能（`results/round9-perf.txt`）

假的 HTTP 端點（`fakellm.py`），同一台機器上還有別的 agent 在跑（load average 約 11）。

| 項目 | 第九輪 | 第八輪 |
|---|---|---|
| shell 工具：`ask "SH:true"`（2 次問腦＋1 次 shell），第八輪與第九輪的程式交錯量，中位數（n=50） | 54.4 ms | 53.2 ms |
| shell 工具：`ask "SH:sleep 30 & echo started"`（守門要殺背景的 sleep），同上 | 360.4 ms | 361.1 ms |
| 一輪（2 次問腦＋1 次 shell）：三處的檔案事件／write_bytes | 0／0／0、0 | 0／0／0、0 |
| 一輪所花時間（e2e） | 0.086 s | 0.081 s |
| 閒著 30 秒：CPU／執行緒 | 0 ns／1 | 0 ns／1 |
| `ask` 走工具（e2e n=10／perf n=50） | 50.3／52.1 ms | 51.4／55.9 ms |
| `ask` 直接走 socket（e2e／perf，n=50） | 5.26／5.25 ms | 5.06／8.59 ms |
| `ctl state` 直接走 socket（e2e／perf） | 1.45／1.67 ms | 1.60／1.23 ms |
| 起程式到 socket 能回（n=5，中位數） | 233 ms | 235 ms |
| RSS：剛起來／聊 50 輪後 | 23.9／24.2 MiB | 24.0／24.2 MiB |
| 載入 15 個 parts（第一次／再一次） | 51 ms／1.2 ms | 52 ms／1.1 ms |

守門改成「擋住訊號、`sigtimedwait` 每 50 ms 醒一次」沒有讓每次工具變慢：指令結束的那一刻守門是被 SIGCHLD（擋住的訊號照樣排著）叫醒的，不是等 50 ms；要殺背景程式的那種，時間主要花在 `SHELL_GRACE_S`（等留下的程式吐完輸出），前後一樣。

### 已知限制（第九輪新加或改的；全部見「已知限制」）

- 短鑰匙（少於 16 個字）不遮；鑰匙沒送時端點回 401；工作區是 git repo 時要自己忽略 `.aos/agent/`；別人的存檔裡的 hook、tools 會被照用；`.prev` 只留一份。

### 第九輪沒驗到的

- 合起來的程式（第七、八、九輪）沒有人審過。
- 要鑰匙的真端點、https 的真端點沒接過；鑰匙的規則只在假端點上驗。
- 審查的低 2、3、4、6、7、8、9 沒有在合完的程式上另外跑探針，靠 g 的單元測試（`tests/test_fix_*.py`，都在 `run.py` 裡過了）。低 10 第一處（PID 剛好重用）照舊沒有會在修前失敗的測試。
- r8b（守門「指令還在跑」那段，3000 次）沒有重跑；r8（1000 次）和 r9（301 次）重跑了。
- `away` 照舊只存不做事。

## 第八輪：合六樣功能

第七輪拆完後，六隻同時在各自的副本裡做：甲 listen＋chat、乙 llm＋system＋context、丙 history＋compact、丁 goal＋hook、戊 tools、己把 `test_agentd.py` 拆進 `tests/`。第八輪把六份合回這個夾，補 core 缺的接點，對齊各指令的樣子。第七隻（修第三次審查找到的問題）這一輪沒合。各隻的回報與 `CORE-NEEDS.md` 在 `~/.aos/scratch/agent-sock-1202/r8/<副本>/`。

### 結論

- **15 樣功能都在**（`parts/` 15 個檔、4 個共用小檔）：say、ask、ctl（含 pause／resume）、shell、read／write／edit，加上這輪的 listen、chat、llm、system、context、history、compact、goal、hook、tools。每個 `.py` 都不超過 300 行，`test_agentd.py` 拆掉了，`run.py` 不再有例外。
- **測試**：`run.py` 連跑兩次全過（31 個測試檔、164 項；第七輪是 68＋29＝97 項）、`run.py --e2e` 全過。偶爾失敗的那項改了等待條件後單獨連跑 40 次都過。
- **接真的模型**：`real.py` 8 步 全過（11 次問腦）；新的 `real2.py` 把新功能各走一步、自己檢查 13 步全過（19 次問腦）。
- **core 加的接點**（都是副本裡已經做過、這輪合成一份的，加上收攏時定的）：一組子指令的預設子指令、`away=` 收表、`reg.drop_tool`、`dump()` 回 `None` 不寫進存檔、`exclusive(cancellable=)`、`HttpBrain.extra`、事件 `paused`／`resumed`、綁 socket 前查路徑長度、指令出錯時 log 不寫參數、一輪的用量取自回答的那個腦。
- **`--json` 歸指令自己**：`client.py` 原樣印每一行的選項改名 `--raw`；寫了 `--json` 的指令都自己印 JSON。

### 指令總表（`./.aos/agent/use/NAME`）

| 指令 | 做什麼 |
|---|---|
| `say TEXT` | 排一句話，印編號就回 |
| `ask TEXT` | 排一句話，等這輪做完，印回答 |
| `listen` | 等最新那句的回答（沒有在排的就印最後一個回答）；`--id N` 第 N 句的；`--last K` 最後 K 輪；`--follow` 之後每輪結束就印；`--json` 每輪一行 JSON |
| `chat` | 一行一句：打一行、等回答、再打；stdin 給也行；`-v` 在 stderr 印進度 |
| `ctl save｜load｜dump｜state｜cancel｜stop｜autosave｜pause｜resume` | 存、讀、印對話、狀態、停這輪、停 agent、自動存、暫停、恢復（同第七輪；`ctl cancel` 也停得掉正在做的 `compact`） |
| `history.out`、`state.out` | 同 `ctl dump`、`ctl state` |
| `llm [ls]` | 列出問腦的設定（名字、值、從哪一層來）；`-l` 多說明、`--json` |
| `llm set K=V…`、`llm rm K…`、`llm reset` | 改、拿掉、全部還原：`model`、`llm_url`、`api_key`（`api_key=-` 從 stdin 讀）、`llm_timeout`、`context_window`、`temperature` 這類送給端點的欄位 |
| `system [get]`、`system set [FILE｜-]`、`system reset` | 看、換、還原系統提示 |
| `context` | 對話多大（輪、則、位元組）、上次用了多少 token、佔視窗幾成；`--json` |
| `history [ls]` | 一則一行列出對話（預設最後 20 則；`-a`、`-n K`、範圍 `N-M`／`tK-tM`；`-l`、`--json`） |
| `history rm`、`history summarize`、`history set` | 刪一段、把一段換成一則摘要、換掉一則；`--keep FILE` 先把拿掉的寫進檔 |
| `compact` | 叫模型把最後 K 輪以前的寫成一則摘要換上去；`compact auto PCT｜off` 自動做；`compact status` |
| `goal [get]`、`goal set｜done｜pause｜resume｜clear` | 給 agent 一個目標，一輪結束、沒別的事時提醒它，直到它自己用工具 `goal` 標完成（最多提醒 N 次） |
| `hook [ls]`、`hook add --event E PROGRAM`、`hook get｜rm｜reset` | 事件發生時跑一支程式；`tool_before` 的 hook 退出碼不是 0 就擋下那次工具 |
| `tools [ls]`、`tools get｜add｜rm｜reset` | 看、加（把一支程式變成模型的工具）、拿掉（內建的也可以）、還原模型的工具 |

模型的工具：`shell`、`read`、`write`、`edit`、`goal`，加上 `tools add` 加的。

### 合的時候怎麼處理（收攏前定好的）

- **預設子指令**（乙、丙、丁各做了一份）：留丙那份（`reg.command(..., default=True)`、`reg.default_sub(top)`）。第一個參數不是這組登記過的子指令時（沒有參數、`-` 開頭的選項、打錯的字），整串參數交給預設的那個；`-h`／`--help` 照樣印整組。所以 `goal`、`goal --json`、`llm -l`、`history -n 5`、`history 3-7` 都能動；`goal nope` 變成 `goal get nope`，退 2（丁原本是退 1）。
- **`--json`**：`client.py` 的 `--json` 改名 `--raw`（只認第一個參數），`--json` 原樣交給 agent。listen、llm、system、context 原本靠工具原樣印最後一行，改成自己 `call.out`；listen 的 `--json` 改成每輪一行 `{"id","status","text","answer"}`（失敗的多 `msg`），不再印最後那行 `{"ok","turns"}`。`history ls --json` 的說明拿掉「要寫在 ls 後面」那句；`tools --json` 現在也能用。
- **`away=` 收表**：`{"第一個參數": "read"|"spool"|None, "*": 其他}`；`Command.away_for(args)`。`tools` 用表（ls、get、沒參數＝read；add、rm、reset＝spool），`listen` 只有 `--last` 是 read。還是只存不做事。
- **`dump()` 回 `None`**（乙、丙都做了）：留一份。`tools` 的 `dump()` 也改成沒改過就回 `None`（戊原本是 `{"added": [], "removed": []}`）。
- **`exclusive(cancellable=)`**（丙）：收，連同「內部工作被取消會把 worker 弄掉」的修正。
- **`HttpBrain.extra`**（乙）、**`drop_tool`**（戊）、**`store.mark_dirty()`**：收，寫進 `parts/README.md`。
- **`client.py`**（甲）：每印一行就送出（`listen --follow | grep` 看得到）；提示行上的 Ctrl-C 當 Ctrl-D（`chat` 退 0）。
- **`paused`／`resumed` 事件**：`Loop.pause()`／`resume()` 真的關開時發。`listen`／`chat` 等的時候改成聽 `paused`，不再每 0.25 秒去看。
- **socket 路徑太長**：綁之前查 `realpath(夾)/sock` 的長度，超過 107 個位元組就不起，stderr：`the socket path … is N bytes; a unix socket path can be at most 107 bytes, so no tool could reach the agent. Use a shorter directory: set XDG_RUNTIME_DIR (or TMPDIR) to a shorter path, or give --dir SHORT_DIR`。測試預設的 `/tmp/agentd-tests-UID/…/xdg/aos/proc/PID/sock` 約 70 個位元組，夠短。
- **寫死名單的舊測試**：`test_layout.py`、`test_pipes.py`、`test_save.py`、`test_agent_dir.py` 列夾裡檔名的五處改用 `helper_sock.old_tools()`（拿掉後來功能的工具名再比；`sock`、`.in`、`.aos` 照比，所以「停下後 sock 和管道刪了」照驗）；`test_registry.py`、`test_http_brain.py` 改成「至少有這些」。`test_example.py`、`test_conv_settings.py` 沒改也過（各功能預設時 `dump()` 回 `None`）。戊自己的 `test_tools.py` 寫死內建工具是四個，改成照登記表算（多了 `goal`）。
- **測試檔撞名**：己的 `tests/test_tools.py` 改名 `tests/test_use_tools.py`，`TESTS-MAP.md` 跟著改。
- **偶爾失敗的 `test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup`**：「等指令開始」改用 `pgrep -f "^sleep TAG"`（只配到 sleep 本身，`ask` 工具的命令列開頭是 python）；斷言（含「指令死了」用的原本那個 pgrep）不動。單獨連跑 40 次：40 次過。
- **`test_tools_run_in_cwd` 最後那個檢查**：改查 `core/`、`parts/` 所有 `.py` 都沒有 `round_cap`。
- **`context_window`**：`llm` 管的。`compact` 改成跟 `context` 一樣讀 `agent.parts["llm"].value("context_window")`（丙原本讀 `agent.settings.get`，那裡沒有這個鍵）。`test_compact.py` 的 `test_auto` 改成用 `llm set context_window=1000` 設，接著 `compact auto 50` 能設、能觸發。
- **自動壓縮之後至少再過 3 輪才再自動壓**（【擬】）：`ctl state` 的 `compact` 多 `turns_since_auto`。
- **dispatch 的 log**：指令丟出非預期的錯時只記 `command NAME failed: 型別`，不記參數、不記訊息。
- **`core/turn.py` 的用量**：問腦前先拿住那個腦，回來後讀它的 `usage`，問到一半 `llm set model=…` 換了腦也不會讀錯。有測試（`test_round8.py`）。
- **`goal -h` 的續行**：`set`、`done` 這兩個長的子指令自己佔一行，說明換到下一行，和 `ctl -h`、`history -h`、`hook -h` 一樣從第 20 欄開始；`llm -h`、`system -h` 原本從第 25、26 欄開始，也對齊到第 20 欄。

### 收攏時我自己判斷做的

- `history ls` 沒印全時 stderr 那行改成 `history: note: lines 1-N not shown; -a shows all`（照 `listen: note: …` 的樣子）。
- `hook -h` 的事件清單、`llm -h` 的鍵清單折成幾行；`hook ls` 的說明寫成 `ls [-l | --json]`（和 usage 一樣）。
- `tools` 在 description 裡那句「ls/get answer from the save, add/rm/reset are kept for later」拿掉（`away` 還沒有作用，那句不對）。
- 新加 `tests/test_round8.py`（7 項）：預設子指令收選項和打錯的字、`away` 的表與 `drop_tool`、`paused`／`resumed`、socket 路徑太長不起（`--brain echo` 起一支自己的行程，退 1、說清楚、每支行程的夾刪了、沒留 `running`）、指令出錯 log 不帶參數、自動壓縮隔 3 輪、用量取自回答的那個腦。
- `run.py`、`e2e.py`、`real.py` 的暫存夾換成 `~/.aos/scratch/agent-sock-1202/round8/`。
- 新加 `perf.py`（e2e 沒量的效能數字）、`real2.py`（新功能接真模型）。

### 沒做、留著的（各隻提的）

- `llm_timeout` 沒有設定層（乙）：`llm` 自己記一層，起來時的值叫 `start`。
- 看不出鑰匙有沒有設、從哪來（乙）：`llm` 用 `bool(settings.secret())`。建議 core 給 `settings.key_info()`。（第九輪：core 給了 `key_state()`，`llm` 改用它。）
- `reg.saved` 的 `load` 分不出是起來時還是 `ctl load`（乙）：`llm` 聽 `start` 自己分。建議 `load(value, who)`。
- `test_tools_from_odd_places` 最後驗 `say` 退 3，註解說的是「用法由 agent 判斷」（己）：沒改。
- `tools ls`、`tools add` 的錯誤訊息裡又寫了一次 `tools ls:`／`tools add:`（印出來是 `tools: error: tools add: …`）：沒改。
- `away` 本身（`parts/away.py`、`client.py` 的堆放）：排在下一步。

### 【擬】彙整（各隻自己定的，請看）

**listen、chat（甲）**
1. `listen` 不帶參數、什麼都沒說過也沒在排：退 1，`no answers yet`，不等下一句。
2. `--id N` 不能跟 `--last`、`--follow` 一起；`--id N`、`--id=N` 都收；數字不對、`--last 0`、`--timeout-s` 負的、不認得的：退 2 附用法。
3. `--follow --timeout-s S`：S 秒後停，退 0（看一段時間不算失敗）；等單一句超時退 1。
4. `--follow` 遇到 agent 停下就結束，退 0；先掛上 `turn_end` 才印 `--last` 的舊輪，不漏。
5. 失敗或被取消的那輪標題 `== #N (cancelled)`，內容 `error: 原因`；從對話找回的舊輪狀態是 `ended`。
6. 暫停時 stderr 一行 `listen: note: the agent is paused; turns wait until ctl resume`（chat 開頭 `chat:`），每次變成暫停印一次。
7. `chat` 每句的錯 `chat: error: #N STATUS: MSG`；有句失敗時最後印 `chat: error: K of M messages failed`、退 1。
8. `chat` 後面帶文字退 2；舊寫法回 BadRequest。`chat -v` 在 stderr 印 `#N queued (position P)`、`started`、`tool NAME`。
9. 等回答時 Ctrl-C：工具照舊退 130，那句留在佇列照做（之後 `listen --id N` 拿）；提示行上 Ctrl-C 才算正常結束、退 0。
10. （收攏時改）`listen --json`：每輪一行，沒有最後的總結行。

**llm、system、context（乙）**
11. `llm` 每行 `名字⇥值⇥層`；層名沿用 core 的，`llm_timeout` 的底層叫 `start`。
12. 能改的鍵與檢查：`model`、`llm_url`、`api_key`、`llm_timeout`（>0）、`context_window`（整數 ≥1），額外欄位 `temperature`、`top_p`、`max_tokens`、`max_completion_tokens`、`presence_penalty`、`frequency_penalty`、`seed`、`stop`、`reasoning_effort`、`parallel_tool_calls`；額外欄位有設才列、才送。
13. `llm set` 全成或全不變；鍵不認得、值不對退 2；core 拒絕（網址不對等）退 1、說 nothing changed。
14. `llm rm` 拿掉這次改的；額外欄位、`context_window`、`llm_timeout` 連存檔帶來的那層也拿掉；`model`、`llm_url` 只拿掉這次的。`llm reset` 只動 llm 管的鍵。
15. `api_key=-` 從 stdin 讀、`api_key=` 明確不用；輸出、log、存檔、`ctl state` 都不出現鑰匙。
16. 一輪中間改：不打斷，下一次問腦（同一輪的下一次也算）用新值。`ctl load` 時 llm 的設定不變（同 core 對 `model`）。
17. `system set FILE｜-`（沒給讀 stdin），最大 1 MiB；空的或只有空白退 2；讀不到、是資料夾退 1；不是 UTF-8 退 2。`system -l` 第一行 `# from 層, N characters, N lines`。
18. `context` 的「用掉幾成」＝上次回報的 `total_tokens` ÷ `context_window`（沒有 total 用 prompt＋completion）；重開後要問過一次腦才有用量。
19. `away`：`llm ls`、`system get`、`context` 是 read，其餘 spool。

**history、compact（丙）**
20. 行號＝`conv.records` 第幾則（從 1）；範圍 `N`、`N-M`、`N-`、`tK`、`tK-tM`、`tK-`。
21. `history ls` 預設最後 20 則（stderr 說前面沒印的）；一行「行號、t輪、角色、開頭 100 字」；工具呼叫印 `calls NAME(ARGS)`、結果印 `result of CALL_ID: …`。
22. 工具呼叫和它的結果是一組：`rm`／`summarize` 只碰到一半就退 1，說該用哪個範圍（不自動擴大）。
23. `history set` 先查訊息的樣子，再查能不能放回原位（同一個 `tool_call_id`、同樣的呼叫 id 和順序）。
24. 正在做一輪或有排隊時，改的指令退 1（`busy`）；讀範圍後對話又變了也拒絕。
25. `summarize` 預設角色 `user`（`--role` 可換 assistant、system），用原範圍第一則的輪號。
26. `--keep FILE` 先附加寫進檔（JSON 行、0600、相對路徑照叫的人），寫成功才改對話。
27. `compact` 預設留最近 2 輪；摘要是一則 `user` 訊息，開頭 `[agentd compact] Summary of the earlier conversation (turns A-B, N messages), written when it was compacted at TIME:`。
28. 給摘要的腦的是純文字逐字稿（每則最多 4000 字）、不帶工具定義；系統提示要它保留事實、名字、數字、路徑、決定、工具找到的東西、沒做完的事。
29. `compact` 沒東西可壓退 0；腦出錯或空摘要退 1、對話不動；`ctl cancel` 停掉退 1（`cancelled`）；做的時候 `stage` 是 `compacting`。
30. `compact auto PCT`：0＜PCT＜100；沒設 `context_window` 就拒絕；只在一輪 `done` 後看 `prompt_tokens`（沒有看 `input_tokens`）；已經排著或輪數不超過 K 不再排。（收攏時加）做過一次後至少隔 3 輪。
31. 改自動設定會標成沒存；存檔裡 `{"auto","keep_last"}`，預設時不寫。

**goal、hook（丁）**
32. 目標四種狀態：active、paused、done、abandoned；提醒上限預設 10（1～1000）。
33. 閒著時 `goal set`／`resume` 馬上排一句 `[goal] New goal: …`（不算提醒次數）；忙或暫停時不排。
34. 提醒只在：這輪 `done`、佇列空、沒 `ctl pause`、沒在收尾；到上限自動轉 paused（原因 `reminded N times without it being done`）。`ctl resume` 後不自己補提醒。
35. `resume` 可以從 paused、done、abandoned 回 active，次數重算；記錄有 `set_by`、`changed_by`（command、model、goal）。
36. hook 預設時限 10 秒、最多 3600；stdout、stderr 各留 64 KiB；stdin 一行 `{"event","hook","agent","at","data"}`；環境多 `AOS_HOOK_EVENT`、`AOS_HOOK_NAME`，拿掉 `OPENAI_API_KEY`。
37. 程式名沒有 `/` 從 PATH 找、有 `/` 照叫的人的夾換成絕對；名字預設「事件-檔名」，重複加 `-2`；手給的重複就拒絕。
38. 一輪裡的事件（`turn_start`、`brain_*`、`tool_*`）等 hook 跑完（`ctl cancel` 連 hook 收掉）；`stop` 也等，每支最多 2 秒；其他事件（含這輪加的 `paused`、`resumed`）在背景依序跑，最多排 100 筆，超過丟掉記 `dropped`。
39. `tool_before`：退出碼不是 0、超時、起不來一律擋；模型拿到 `error: blocked by hook NAME (exit N): <stdout>`（空的用 stderr、再空 `(no output)`）；第一個擋下就停。
40. 讀存檔時程式不在了：照樣留著、記 log、之後每次跑記失敗。`ctl state` 的 `hooks`；存檔只存設定。

**tools（戊）**
41. 名字沒給：程式檔名去副檔名、不合規定的字換 `_`；參數樣子沒給＝不收參數；描述沒給有一句預設的。
42. 時限預設跟 shell 一樣（`--shell-timeout`），最多 3600 秒。
43. 程式：有 `/` 照路徑（相對照叫的人的夾），沒有 `/` 先找叫的人的夾再找 PATH；要是能執行的一般檔。
44. 只給一個參數而且是 `.json` 就當定義檔（只能再加 `--replace`）；`tools get` 印的可以直接拿回來 `add`；`--params` 開頭是 `{` 當 JSON、不然當檔名。
45. 不經過 shell：交給 `shellguard.py` 的是 `exec '程式' '參數'…`（每個字加引號），模型的參數用加引號的 here-document 從 stdin 給；參數上限約 120 KB。
46. 結果：stdout（沒有就 `(no output)`，太長截掉加 `[output cut at N bytes per stream]`）；退出碼不是 0：`error: NAME exited with code N` 加 stderr 最後 2000 字；超時、起不來各有一句。
47. 檢查沒過退 1、用法錯退 2；`--replace` 換掉內建的也算拿掉，`tools reset` 照原本順序放回；`tools ls` 最後印 `removed: …`。
48. 存檔 `{"added": [完整定義…], "removed": [名字…]}`；讀回時程式不在了照樣加、記 log；跟內建撞名的略過；呼叫次數只在記憶體。

**收攏時定的**
49. 預設子指令收打錯的字（交給預設的那個去回用法錯），不是 core 統一回「must be one of」。
50. `away` 表用 `"*"` 表示「其他的字或沒有參數」。
51. socket 路徑上限算 107 個位元組（`sun_path` 108 減結尾的 0），算的是 `realpath(夾)/sock`（工具連的就是這個）。

### 跟第七輪行為不同的地方

1. `client.py` 的 `--json` 改叫 `--raw`；`--json` 交給 agent。
2. `client.py` 每印一行就送出；提示行的 Ctrl-C 等於 Ctrl-D（之前退 130）。
3. 事件多 `paused`、`resumed`。
4. 指令出錯時的 log 不再帶參數。
5. 夾的路徑讓 `sock` 超過 107 個位元組時不起（之前起得來，但沒有工具連得上）。
6. 存檔第一行的 `parts` 不再有值是 `null` 的名字（`dump()` 回 `None` 不寫）。
7. 一輪的用量取自回答的那個腦。
8. `ctl cancel` 在沒有輪、只有可取消的內部工作（`compact`）時，取消它（回 `"internal": "compacting"`）。
9. 內部工作被取消時不再把 worker 弄掉。
10. 多了 10 支工具（listen、chat、llm、system、context、history、compact、goal、hook、tools）和一個模型的工具 `goal`；description、`ctl state`（`context`、`compact`、`goal`、`hooks`、`tools`）跟著多。
11. `test_agentd.py` 沒了，68 項在 `tests/` 13 個檔。

### 結果（`results/round8-*.txt`，都是最後的程式跑的）

| 跑什麼 | 結果 |
|---|---|
| `run.py`（`round8-run-1.txt`） | 沒有超過 300 行的檔；`tests/` 31 個檔 164 項 OK（約 145 秒） |
| `run.py`（`round8-run-2.txt`） | 同上 |
| `run.py --e2e`（`round8-e2e-1.txt`） | 同上，加端到端全部 CHECK ok：一輪在每支行程的夾、`.aos/agent`、run 夾其他地方都是 0 個檔案事件，agent write_bytes 0；閒 30 秒 CPU 0 ns、一條執行緒；停下後每支行程的夾刪了、`.aos/agent` 只剩 `saved.jsonl` |
| `real.py`（`round8-real.txt`） | 8/8 步過，11 次問腦（localhost:4000，chatgpt-gpt-6-luna） |
| `real2.py`（`round8-real2.txt`） | 13/13 步過，19 次問腦：`say`＋`listen --id`、`listen --last`（含 `--json`）、`chat` 管子餵兩行、`llm set` 後問、`system set` 後問（回答開頭是 Arr）、`context`、`history ls`＋`history rm t6`、`compact --keep-last 1` 後答得出先前的 `TEAL-4821`、`goal set` 到模型自己標完成、`hook add --event tool_before` 擋下 `rm victim.txt`（檔還在）、`tools add` 一支小程式模型叫了它（答出 7349）、`ctl pause` 時 `listen` 說暫停中、`resume` 後拿到回答、`ctl save`＋`stop`＋不給選項光起：llm／system／goal／hook／tools 都還在，也答得出 `TEAL-4821` |
| 偶爾失敗的那項單獨連跑 40 次 | 40 次過（暫存在 `~/.aos/scratch/agent-sock-1202/round8/flaky40.txt`） |

測試的暫存夾：我跑的時候設 `AGENTD_TEST_TMP=/tmp/agentd-r8m`（不跟同一台上另一隻共用預設的 `/tmp/agentd-tests-1000`）；長度跟預設的一樣短。

### 效能（`results/round8-perf.txt`）

假的 HTTP 端點（`fakellm.py`），agent 自己一支行程、不給 `--dir`。量的時候同一台機器上還有別的 agent 在跑（load average 約 9），延遲的數字會比較浮。

| 項目 | 第八輪 | 第七輪（e2e） |
|---|---|---|
| 一輪（2 次問腦＋1 次 shell）：每支行程的夾／`.aos/agent`／run 夾其他地方的檔案事件 | 0／0／0 | 0／0／0 |
| 一輪：agent 寫出的位元組（write_bytes）／寫的系統呼叫（都是 socket） | 0／3 | 0 |
| 一輪所花時間 | 0.081 s | — |
| 閒著 30 秒：CPU／執行緒 | 0 ns／1 | 0 ns／1 |
| `say.in` 寫入 → 這輪開始，中位數（n=10） | 1.68 ms | 1.11 ms |
| `ask` 走工具，中位數（e2e n=10／perf n=50） | 51.4／55.9 ms | 48.0 ms |
| `ask` 直接走 socket，中位數（e2e／perf，n=50） | 5.06／8.59 ms | 5.11 ms |
| 同樣的 HTTP 呼叫不經過 agent（n=50） | 5.23 ms | — |
| `ctl state` 直接走 socket，中位數（e2e／perf，n=50） | 1.60／1.23 ms | 0.57 ms |
| `ctl state` 走工具（`use/ctl state`），中位數（n=50） | 46.9 ms | — |
| `state.out` 走工具（n=50） | 45.3 ms | — |
| 起程式到 socket 能回 `ctl state`（n=5，中位數；最小／最大） | 235 ms（219／238） | — |
| 常駐記憶體 RSS：剛起來／聊 50 輪後（50 輪、120 則、對話 17.7 KB）／再 100 次問答後 | 24.0／24.2／24.3 MiB | — |
| 載入 15 個 parts：一支新程式裡第一次（import＋attach）／再一次（只 attach），中位數 | 52 ms／1.1 ms | — |

`ctl state` 走 socket 比第七輪慢一點（0.57 → 1.2～1.6 ms）：`ctl state` 多了 `context`、`compact`、`goal`、`hooks`、`tools` 這些欄位；沒有細查是哪一欄花的。

### 第八輪沒驗到的

- 合起來之後沒有人審過（第三次審查的修正在另一份副本，這輪沒合）。
- `away` 還沒有作用，read／spool 的表只驗了存得對。
- 鑰匙設了之後真的送到要鑰匙的端點：只在假端點上驗（`llm set api_key=-`）。
- 真模型上沒試：一輪中途 `llm set`、`ctl cancel` 停 `compact`、hook 超時、`tools` 的程式超時；這些單元測試有。
- `--keep FILE` 寫到不准寫的地方：只驗了夾不存在。
- 對話大到超過模型視窗時 `compact`：逐字稿沒有總長上限，太大時腦回錯、對話不動；沒實測。
- 真的 `$XDG_RUNTIME_DIR`（tmpfs）照舊沒用過。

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

`test_agentd.py`（第八輪拆進 `tests/`，見「第八輪」）的改法：開頭用 `core` 的東西組出一個叫 `agentd` 的物件，所以 68 項的內容幾乎沒動。真的改了的：看 autosave 計時器和 shell 次數的地方改看 `agent.parts["ctl_save"]`、`agent.parts["shell"]`；停下後再叫 `say` 的退出碼從 2 改成 3（用法錯現在由 agent 判斷，agent 不在就是連不上）。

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
- `client.py` 的退出碼 3、4 有測（當時在 `test_agentd.py`，第八輪起在 `tests/test_use_tools.py` 等）；5（讀不到 stdin、寫不了 stdout）和 130（Ctrl-C）沒有測。
- 同一支程式裡起很多隻 agent（測試這樣用）以外，多隻 agent 同時載入不同 `parts/` 夾沒試。
- 真的 `$XDG_RUNTIME_DIR` 照舊沒用過（見「沒驗到、做不到的」）。

## 測試與數字

重跑：

```
cd proto9/experiments/agent-sock-1202
python3 run.py            # 單元測試＋延遲，約 2 分半
python3 run.py --e2e      # 再加端到端，約 4 分鐘；不用 AOS home
python3 real.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna   # 真的模型，約 11 次問腦
python3 real2.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna  # 第八輪的新功能，約 19 次問腦
python3 perf.py           # 起來多久、記憶體、走工具／走 socket 的延遲、載入 parts 多久，約 15 秒
PYTHONDONTWRITEBYTECODE=1 python3 tests/test_goal.py   # 只跑一個檔
```

單元測試的暫存夾放在系統的暫存目錄（`$TMPDIR`，通常 `/tmp`）下的 `agentd-tests-UID/`，要放別處就設 `AGENTD_TEST_TMP`。單元測試把 `XDG_RUNTIME_DIR` 設成那底下的一個暫存夾（自己的行程和它起的 agent 都是），跑完刪掉；不碰真的 `$XDG_RUNTIME_DIR`。`run.py` 的延遲量測、`e2e.py`、`perf.py`、`real.py`、`real2.py` 預設放 `~/.aos/scratch/agent-sock-1202/round8/`，可用 `AGENTD_SCRATCH`（`real.py`、`real2.py` 用 `--run`）換。暫存夾的路徑要短：每支行程的夾裡的 `sock` 超過 107 個位元組時 agent 不起。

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

## 第三次審查的問題，修前修後

審查報告與探針：`~/.aos/scratch/review3-agent-sock-1202/`（審的是拆檔前的程式）。探針複製到 `~/.aos/scratch/agent-sock-1202/r8/tmp-g-review-fixes/probes/` 改成跑拆檔後的程式；修前用 commit 3649653b7 那份，修後用 g 的副本。第九輪合完後在這個夾的程式上重跑了 r1、r2、r5、r8（1000 次）、r9（301 次），結果跟 g 的修後一樣（輸出在 `~/.aos/scratch/agent-sock-1202/round9/probes/g/after-*.out`）：r9 `0 of 301`、各延遲 0/43；r8 `hang 0`、`left alive 0`；r1 `OTHER got Authorization: None`；r2 四種鑰匙都沒改；r5 存檔是 bob 的、alice 的在 `.prev`。

| | 修前 | 修後 | 測試 |
|---|---|---|---|
| 中 1 守門漏殺（r9，經真的 agent） | 105 次漏 44 次（報告 29 次），結果一個字沒說 | 301 次 0 次 | `tests/test_fix_guard.py` `test_late_fork_is_not_missed`（72 次直接打守門，修前漏 35 次） |
| 中 1（r8，直接打守門 1000 次） | 漏 2 次（報告） | 0 次；`hang` 0 | — |
| 中 2 存檔的位址拿到鑰匙（r1） | 存檔寫的那台收到 `Bearer sk-…`；stderr 只說 `llm_url from save` | 收到的 `Authorization` 是 `None`；stderr 印出位址與 `not sending the API key …` | `tests/test_fix_key.py` 前三項 |
| 中 3 短鑰匙（r2） | `none`：回答變 `there are *** here`、跑的指令變 `echo *** of the tests`；`e`：每一輪都失敗 | 四種鑰匙回答和指令都沒被改 | `test_short_key`、`test_long_key_masked_in_errors_only` |
| 中 4 `--load 別的夾`（r5） | alice 的存檔被 bob 的蓋掉，stderr 沒提 | 存檔是 bob 的，alice 的在 `saved.jsonl.prev`，stderr 有一行 | `tests/test_fix_save.py` `TestOtherSaveIsKept` |
| 低 1 `--agent-dir` 指到別人的東西（r3） | 起來，停下後 `running`、`proc`、`use`、`.saved.jsonl.tmp` 全沒了 | 不起，四樣都在 | `tests/test_fix_places.py` |
| 低 2 清夾清到一半死掉 | 留下沒記號的 `<PID>`，之後永遠不清 | 先改名 `.<PID>.dead`，下一支清掉 | `test_removal_cut_short_is_finished_later` |
| 低 3 接手後起不來 | 留下 `proc`、`use` 指到死掉那支 | 接手時就刪 | `test_takeover_removes_old_links_even_if_the_start_fails` |
| 低 4 `running` 被刪後起第二支 | 起得來，兩支互蓋存檔 | 不起 | `test_removed_running_does_not_let_a_second_one_in` |
| 低 5 守門「指令還在跑」那段的競爭（r8b，3000 次） | 卡 1 次（報告） | 卡 0 次；訊號擋住、用 `sigtimedwait` 收 | `test_signals_are_blocked_while_waiting` |
| 低 6 清理鎖到別人剛建的 `.<PID>.new` | 先鎖再看 PID | 先看 PID，活著就不碰 | `test_live_new_dir_is_not_locked` |
| 低 7 空的系統提示檔 | 系統提示變空字串，存檔也記空的 | 不起：`--system … is empty`、`the system prompt file … is empty` | `TestEmptySystemPrompt` |
| 低 8 位址裡的帳密 | 原樣進存檔 | 拿掉 `user:password@`；查詢字串照留 | `test_userinfo_dropped` |
| 低 9 暫存檔名 | `.saved.jsonl.tmp`，起來時無條件刪 | `.saved.jsonl.<PID>.tmp`，只刪擁有者不在的 | `TestTempFileCarriesPid` |
| 低 10 PID 重用兩處 | — | 守門沒回報就收掉時，先 `killpg` 再收（PID 還被殭屍佔著，不會是別人的）；清舊夾先改名 `.<PID>.dead` 再刪，同 PID 的新夾不會被刪到 | 第二處同低 2；第一處沒有會在修前失敗的測試（要等 PID 剛好重用） |
| 低 11 工作區是 git repo | — | 只在「已知限制」提醒 | — |

r8b 修後的 `no report` 比例比報告高（2469／3000）：那是訊號在守門的 Python 還沒起好就送到（機器同時跑好幾隻 agent，起得慢）。同一台、同樣的延遲交錯比修前與修後各 200 次：修前 78 次、修後 72 次，一樣，不是這次改出來的；agent 那邊遇到這種情況照舊殺守門的行程組。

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

115. （第六輪修）指令的 shell 結束後，守門等 agent 的訊號時改成「收孤兒＋睡 50 ms」一直重複，不再用 `os.wait()`／`signal.pause()`。這段通常只有 0.3 秒內，所以多醒幾次不要緊。（第九輪改：訊號先擋住，用 `sigtimedwait` 收，每 50 ms 醒一次收孤兒；見「第九輪」的【擬】。）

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
88. 兩支 agent 用同一個存檔夾不擋；最後存的贏（第九輪起：存的時候發現那份不是自己讀或寫的，先改名 `.prev`）。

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
105. （第九輪改）只給 `--def` 時，預設存讀的地方已經有存檔：不讀，stderr 說一聲，第一次存的時候先把它改名留成 `saved.jsonl.prev`（第三次審查 中 4）。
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

- **對話不會自己壓縮，除非開了 `compact auto`。** 第八輪起有 `compact`（叫模型寫摘要換掉舊的輪）和 `compact auto PCT`（要先 `llm set context_window=N`）；沒開時對話只會越來越長，長到超過模型的 context 之後每一輪都會失敗（`brain_error`）。`compact` 的逐字稿沒有總長上限：對話已經大過模型視窗時，摘要那次也會失敗（對話不動）。
- **`away` 還沒有作用。** 各指令標好了 read／spool（第八輪起可以照第一個參數分），agent 沒在跑時工具一律退 3。
- **`llm_timeout`、`context_window`、送給端點的額外欄位不是 core 的設定**，是 `parts/llm.py` 自己管的層；`--def` 不能給它們。
- **`goal`、`hook` 會讓 agent 自己動起來。** 目標沒完成時每輪結束提醒（最多 N 次；第十輪起模型自己歸零不了、也調不大）；`hook` 的程式在工作區跑、繼承 agent 的權限（鑰匙拿掉了）。
- **一輪不設上限**，模型一直要工具時這輪就一直跑，直到 `ctl cancel`／`ctl stop`。看 `ctl state` 的 `rounds`。
- **第五輪以前的存檔接不回來。** 格式 1 不讀，也沒有轉換的程式（使用者不要相容）。
- **`proc` 連結在 kill -9 之後可能指到別人。** PID 被別的程式拿去用時，`./.aos/agent/proc` 指到的就是那個程式。要確定是不是這支 agent，看 `running` 有沒有人鎖著（例：`flock -n .aos/agent/running true` 成功就表示沒人在），或對 `running` 裡的 `proc_start`。下一支在同一個夾起來時會換掉。
- **留下的每支行程的夾只在下一支「用預設位置」的 agent 起來時清。** 一直沒有人起，就一直留著（在 tmpfs 上，重開機會沒）。
- **同一個夾的兩支 agent 共用工作區。** 工具都在同一個 cwd 做事，會互相看到、蓋掉對方寫的檔。agentd 不擋。
- **存檔裡有系統提示全文和位址。** 存檔是 0400、`.aos/agent/` 是 0700，但拷到別處、給別人看時要知道。key 不在裡面；位址裡的 `user:password@` 拿掉了，查詢字串（`?api-key=…` 之類）還在。
- **兩支 agent 共用一個存檔夾不擋**（`--save-dir`、`--load` 指到同一個）。存的時候發現那份不是自己的，就先改名成 `saved.jsonl.prev` 再寫；`.prev` 只留一份，更早的沒了。
- **工作區是 git repo 時。** `.aos/agent/` 在工作區裡，agentd 不幫你寫 `.gitignore`：`git add -A` 會收進 `saved.jsonl`（系統提示全文、整段對話、位址）和 `running`、`proc`、`use`；`git clean -fdx` 會刪掉存檔。要的話自己在 `.gitignore` 加 `.aos/agent/`、`.aos/agents/`。反過來，clone 來的 repo 裡如果有別人的 `.aos/agent/saved.jsonl`，光起就會用它的定義（鑰匙不會送到它寫的位址，見「起來時怎麼決定」）。**它存的 `hook` 和 `tools` 也會照用**：起來後第一個事件就會跑它寫的 hook 程式（見「第九輪」的「沒修的」）。
- **短鑰匙（少於 16 個字）不遮。** 端點把鑰匙放進錯誤訊息時，短鑰匙會原樣出現在 `brain_error` 的訊息和 stderr。
- **鑰匙沒送時，端點會回 401。** 從存檔或 `--def` 拿位址、又要鑰匙的端點：要用 `--llm-url` 明說，或讓 `OPENAI_BASE_URL` 是同一個位址；跑起來後是 `llm set api_key=-`。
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
- （第九輪拿掉：shell 守門「指令還在跑」那段的競爭，第三次審查低 5 修了。）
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
