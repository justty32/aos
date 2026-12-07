給使用者親手玩的一套：root kernel → 底下一個 llm kernel（包本機 LiteLLM 的 gpt）和一個普通 kernel → 普通 kernel 底下一隻 fsm agent（bob），bob 照一張三格的表一格一格叫外面的小程式，腦經 llm kernel 問真模型；`./try up` 一行起整套。

# try-1205：從 root kernel 到 fsm agent 的試玩組（12-05，家機）

← [proto9](../../README.md)｜fsm agent 的規劃：[fsm-agent規劃-1205](../../../proto8/thinking/2026-12/05/fsm-agent規劃-1205.md)（fable）｜用到的現成程式：[py/](../../py/README.md)（aos-kernel、aos-call、agent-client 原樣叫用）、[pi-sandbox/llm_kernel.py](../../pi-sandbox/README.md)（原樣叫用）｜量的介面：[iface-modules-1205](../iface-modules-1205/README.md)

使用者 12-05（逐字，依序）：「幫我弄一套從root kernel，普通kernel，到fsm agent的吧。對了，順便弄一個llm kernel，讓fsm agent接上。」→「1.好。2.老實說，proto8的fsm好是好，但就是要一直寫檔，我不太喜歡，我現在想要的是一個超輕量型的普通proc，各種外接的東西都能跟aos體系對上(界面)，所以應該說是甲。」→「可以讓fable去重新規劃fsm。我的要求就是KISS，然後盡量從aos體系長出來，並且超級輕量。」→（`state` 要不要每換格重寫）「甲」。原話全文在 [介面表示規範-1205](../../../proto8/thinking/2026-12/05/介面表示規範-1205.md) 第 70～72 段。

我自己定的標【擬】。

## 兩分鐘試法

在家機開一個殼，照抄（`#` 後面是會看到的）。先用不花錢的 fake 版；**真模型版只差第二行：`./try up`（不加 `--fake`）**，其他一字不改。

```sh
cd ~/repo/aos/proto9/experiments/try-1205
./try up --fake                            # 印四行：root kernel、llm kernel、plain kernel、fsm agent 各在哪
R=~/.aos/scratch/try-1205/root
B=$R/procs/kernel/procs/bob
ls $R/procs                                # kernel  llm-kernel          ← root kernel 的名冊
ls $R/procs/kernel/procs                   # bob                         ← 普通 kernel 的名冊
./try ls                                   # 整棵樹：bob [fsm agent, PID …]  stage: idle   queue: 0
$B/ask "Use the upper tool on 'hello aos', then tell me what it returned."
                                           # fake：(fake) I ran the upper tool on 'hello aos'; it returned HELLO AOS.
                                           # 真模型（約 5 秒）：It returned `HELLO AOS`.
grep -o '[a-z]* -([0-9]*)-> [a-z]*' ~/.aos/scratch/try-1205/log/bob.log
                                           # idle -(0)-> think / think -(11)-> tool / tool -(0)-> think / think -(0)-> idle
$B/say "What time is it? Use the now tool."; sleep 0.3; $B/ctl state
                                           # 1796461452582976969-586769（收據）；stage: think / queue: 0
$B/prompts                                 # 整段對話，第 5～8 行是剛剛 say 的那句：user、[calls: now()]、tool: 2026-12-05 …、答案
cat $R/procs/llm-kernel/status             # requests_used: 0（fake 不記）／4（真模型）、requests_limit: 20
cat $B/fsm.json                            # 三格的表：idle（wait）、think（cells/think）、tool（cells/tool）
ls $B/cells                                # mark  think  tool            ← mark 是留給你自己加的一格
$R/procs/kernel/procs_ctl kill bob         # 回 0
ls $R/procs/kernel/procs                   # （空）                      ← bob 那格當場不見
```

再起一隻 bob（下一步要看它跟著普通 kernel 被收）。`K/exec` 會**等到它起的東西結束才回來**，bob 不會自己結束，所以最後加 `&` 丟到背景；bob 的 log 接到 log 檔，終端機才不會被洗版：

```sh
$R/procs/kernel/exec ~/repo/aos/proto9/experiments/try-1205/bob 2>>~/.aos/scratch/try-1205/log/bob.log &
                                           # [1] 586800                  ← 殼的背景工作編號
ls $R/procs/kernel/procs                   # bob
$R/procs_ctl kill kernel                   # 回 0；殼接著印 [1] + exit 125 …（背景那支 exec 發現它的 kernel 不在了）
ls $R/procs                                # llm-kernel                  ← 普通 kernel 不見，bob 跟著被收，llm kernel 還在
pgrep -af fsm-agent                        # （沒東西）
./try down                                 # down: root kernel (PID …) stopped; …/root is gone
ls ~/.aos/scratch/try-1205                 # log
```

**自己加一格**（在表上 think 答完之後多走一格 `mark`：它把答案寫一行到 bob 的 log，對話不動）。整套起著時照抄：

```sh
cat bob/cells/mark                         # 三行的小程式：讀 stdin 的對話，往 stderr 印一行，stdout 不印＝對話不變
python3 -c 'import json; p="bob/fsm.json"; t=json.load(open(p)); t["states"]["think"]["next"]["0"]="mark"; t["states"]["mark"]={"exec": "cells/mark", "next": "idle"}; json.dump(t, open(p, "w"), indent=2)'
$R/procs/kernel/procs_ctl kill bob         # 換表要重起 bob（表只在起來時讀一次）
$R/procs/kernel/exec ~/repo/aos/proto9/experiments/try-1205/bob 2>>~/.aos/scratch/try-1205/log/bob.log &
$B/ask "Use the upper tool on 'hello aos', then tell me what it returned."
grep -E 'mark|-> idle' ~/.aos/scratch/try-1205/log/bob.log | tail -3
                                           # think -(0)-> mark / mark: answered: (fake) I ran the upper tool … / mark -(0)-> idle
git -C ~/repo/aos checkout -- proto9/experiments/try-1205/bob/fsm.json    # 玩完把表還原
```

- **say 和 ask 差在哪**：`say`＝把話丟過去就走，印的那串數字只是收據（現在沒有任何地方能拿它查東西）；答案寫進對話，用 `$B/prompts` 看。要等答案就用 `ask`。
- **在哪一格**：問 `$B/ctl state`（`stage`、`queue`）；`$B/state` 只有 `aos_name`、`aos_pid`，起來時寫一次就不再動（定・使用者 12-05「甲」）。邊問邊看：另開一個殼 `watch -n0.2 $B/ctl state`。
- `$B/ask`、`$B/say` 不給話：在終端機上印用法、回 2；用管線給（`echo hi | $B/say`）才從那裡讀。`$B/ctl` 不給字：列出它認得的字（`state`、`stop`），回 2。
- `procs_ctl kill` 一個名冊上沒有的名字回 0：kernel 規格寫「kill 一個不在的名字也算成了」（[kernel與proc第一版-1204](../../../proto8/thinking/2026-12/04/kernel與proc第一版-1204.md) 第 2 節，那段是【擬】）。
- fake 版的腦每次回答前停 0.5 秒（`./try up --fake --fake-delay 0` 關掉），所以 `sleep 0.3` 看得到 `stage: think`；劇本認 `upper` 與 `now tool` 兩句，各叫各的工具，其他問題回 `FAKE OK …`。
- 每次 `./try up` 都把 `~/.aos/scratch/try-1205/log/` 裡的 log 清空重寫。

## 疊起來長這樣

```
root kernel   ~/.aos/scratch/try-1205/root              py/aos-kernel（從殼起）
├─ llm-kernel   root/procs/llm-kernel                   llm-kernel → pi-sandbox/llm_kernel.py，上游 127.0.0.1:4000
└─ kernel       root/procs/kernel                       py/aos-kernel（root/exec 起的，名冊上一格本身就是 kernel）
   └─ bob       root/procs/kernel/procs/bob             fsm-agent 照 bob/fsm.json 走：idle(wait) → think(cells/think) ⇄ tool(cells/tool)
                                                        cells/think 叫 bob/llm = llm-ask → 經 llm kernel 的 sock 問
```

## 四樣東西各是哪支

| 東西 | 程式 | 行數 | 沿用 |
|---|---|---|---|
| root kernel | `../../py/aos-kernel`（＋`aos_kernel_lib.py`） | 0（原樣） | 整支沿用；`try up` 從殼起它，記下 PID 在 `root.pid`；擺一個空的 `ns`（DLC kernel-ns） |
| 普通 kernel | `kernel` → `../../py/aos-kernel` 的連結 | 0 | 同一支；連結只是讓名冊那格叫 `kernel`（kernel 用檔名起名字） |
| llm kernel | `llm-kernel` | 46 | `../../pi-sandbox/llm_kernel.py` 原樣；這支只把參數排好、`exec` 過去（同一個 PID），擋非 gpt 的模型名；先在那格寫一次 `state`、擺一個 `ctl`（一個字都不認）【擬】，好合 DLC proc-state；用了幾次看 `status` |
| fsm agent 主程式 | `fsm-agent` | 169 | fable 的原型（規劃第 8 節）搬進來：`PY` 改指 `../../py`；`ctl stop` 叫醒等待後不再多走一格（原型多印一行 `idle -(0)-> think`，修掉）；接不住的碼那兩行 log 併成一行 |
| fsm agent 的格 | `bob/cells/think`、`bob/cells/tool` | 31、12 | 原型：think 叫 `./llm`、把回答接進對話（要工具退 11、答完退 0、失敗退 1，一題最多 6 輪工具；12-06 晚起 llm 在 stderr 說的話〔例如哪支工具被藏起來〕轉進 bob 的 log）；tool 照最後一則的 `calls` 一支支叫 `tool-call ./tools 名 參數`（12-06 晚起：不合 tool 介面＝127、參數不合 `inputSchema`＝2，都不執行） |
| 自己加一格的示範 | `bob/cells/mark` | 3 | 新：往 log 印一行「answered: …」，對話不動；預設的表沒用它 |
| agent 的腦 | `llm-ask`（`bob/llm` 連到它） | 106 | 守 `py/agent` 的 llm 約定（`llm - TOOLS`），換成去問 llm kernel；人設另抄一份到第一句 user 話前面（見「已知的洞」）；12-06 晚起給模型看的工具＝`py/tool-ls` 列的（合 tool 介面的），`parameters` 就是各工具 `NAME.json` 的 `inputSchema`，模型回的參數 JSON 原樣留著 |
| 起收與看樹 | `try` | 149 | `ls` 對 fsm agent 改問 `ctl state` |

`bob/` 裡：`fsm.json`（表）、`cells/`（think、tool、mark）、`llm -> ../llm-ask`、`prompts/0000-system`、`tools/upper`、`tools/now`（各帶 `upper.json`、`now.json`）、`.aos/decl`、`.exec -> ../fsm-agent`（12-07 照 aos 呼叫格式 v0.0.8 第 2 條，從 `.aos/.exec` 搬出來）。

## fsm agent 是什麼

照 fable 的規劃（[fsm-agent規劃-1205](../../../proto8/thinking/2026-12/05/fsm-agent規劃-1205.md)，標【擬】的照它標）：

- **一支普通 proc**，記憶只有兩樣：現在在哪一格、整段對話。kernel 起它、kill 它、圈它，跟起一支 `sleep` 一樣。
- **表**：原始碼夾的 `fsm.json`，格式照 proto8 aos-fsm（`start`、`states`、`exec`、`next`；`next` 字串只接 0，物件照碼查、`"*"` 接其他）。最小三格：`idle`（wait）→ `think` → `tool` → `think` → `idle`。起來時查一次，指到不存在的格就起不來、退 1。
- **一格**：任何 `py/aos-call` 叫得動的東西（可執行檔，或帶 `.exec` 的資料夾），在跑起來那格（`P`）裡跑。stdin＝整段對話（JSON 陣列）；stdout 空＝對話不變，有東西＝整份新的對話（印的不是 JSON 陣列算 125）；結束碼選下一格；接不住的碼回 `start`。唯一的內建格是 `wait`：先把上一句答案交給在等的 `ask`（成不成功＝進 `wait` 的前一步退的是不是 0），再睡到有人說話。
- **不寫檔**：跑起來之後主程式一個檔都不寫；`state` 起來時寫一次（`aos_name`、`aos_pid`），在哪一格用 `ctl state` 問（定・使用者 12-05「甲」）。閒著睡在 socket 上，不輪詢。
- **長**：加能力＝原始碼夾多放一支格、表多一列，或 `tools/` 多放一樣；主程式不動。

### 跟 proto8 的 agent-fsm 比

- **照的**：表的格式原樣；主程式只看結束碼、不管格裡怎麼做；加狀態＝表加一格；格是獨立的程式，什麼語言都行。
- **刻意不照的**：狀態落檔（`stage.txt` 那些）→ 全在行程記憶體；外面的 loop 每 300 毫秒推一格 → 一支常駐的、睡在 socket 上；格之間靠檔傳東西 → stdin 進、stdout 出。
- **小地方**：接不住的碼不停在原格（沒有拍，會空轉）而是回 `start`；`exec` 就是一個交給 `aos-call` 的路徑；沒有 `timeout_ms`。
- **因此沒有了的**：當掉後從同一格接著做。對話在記憶體，行程沒了就沒了。

### bob 外接的每一樣對上哪個介面

| 外接的 | 它是什麼形狀 | 合哪個介面模組（執行介面檔量的） | bob 怎麼叫它 |
|---|---|---|---|
| 腦（近）`llm` | 原始碼夾的成員，能 call | agent-src-demo（`bob/` 量過，合） | `cells/think` 跑 `aos-call ./llm - ./tools`；`llm - TOOLS` 這個約定是 `py/agent` 的私下約定，介面量不到 |
| 腦（遠）llm kernel | root 名冊上的一格 proc | proc-demo、DLC proc-state、試玩組的 `iface/llm-kernel`（都合） | `llm-ask` 讀 `.aos/decl/aos/llm/`、連 `sock`；**靠 `AOS_LLM_KERNEL` 環境變數找到它＝私下約定**，對不上任何介面 |
| 工具 `tools/*` | 原始碼夾的成員，各是能 call 的東西加旁邊一份 `NAME.json` | **tool 介面** `proto9/iface/tool`、整夾 `proto9/iface/tools`（12-06 晚，[spec/tool.md](../../spec/tool.md)）；agent-src-demo 只要求 `tools` 是夾 | `llm-ask` 經 `tool-ls` 給模型看合的；`cells/tool` 跑 `tool-call ./tools 名 '{JSON}'`：先驗再 `aos-call`，參數是 argv 一個 JSON 字串【擬】 |
| 表裡的格 `cells/*` | 能 call 的東西 | 沒有模組管（格的約定是內容，量不到） | `aos-call <exec>`，對話 stdin 進 stdout 出 |
| 表 `fsm.json` | 跑起來那格的檔 | 試玩組的 `iface/fsm-agent`（合；規劃說之後升成 DLC） | 起來時讀一次 |
| 被 kernel 起 | `K/exec bob/` → `aos-call` → `.exec` | kernel-release、kernel-ns（兩個 kernel 都合） | kernel 叫它 |
| 被 kill／obey | kernel 殺整個 cgroup | [obey 條文](../../spec/obey.md) | bob 這邊 0 行；SIGTERM 退 143 |
| `say`、`ask`、`prompts`、`ctl`、`state`、`.aos/decl` | 跑起來那格的成員 | agent-release、DLC proc-state、DLC agent-decl（都合） | `py/agent-client` 原樣，走 `P/.agent.sock` |

## 其他【擬】

1. **agent 靠什麼找到 llm kernel**：環境變數 `AOS_LLM_KERNEL`＝llm kernel 那格的路徑。`try up` 先清掉所有 `AOS_*`，再只設這一個給 root kernel，底下一路繼承。其他做法：原始碼夾放一個連結（要在執行期產生）；或從 `$AOS_SELF` 往上找名冊裡有 `.aos/decl/aos/llm` 的那格。
2. **llm kernel 由誰起**：root kernel 起，跟普通 kernel 並排；殺普通 kernel 不會連腦一起殺。其他做法：普通 kernel 底下起；或從殼另起再 add。
3. **llm kernel 擺在名冊那一格裡**：`sock`、`status`、`state`、`ctl`、`.aos/decl/aos/llm/`、`budget.json`、`ledger.jsonl` 都在格裡；格被收就不見，次數不跨次保留。
4. **模型**：預設 `chatgpt-gpt-6-luna-nothink`，`--model` 可換；沒 `gpt` 或有 `claude`／`codex`／`terra` 的不收；每次 up 最多 20 次（`--limit`）。
5. **人設抄進第一句 user 話**：`llm-ask` 照舊送 system，另把同一段放在第一句 user 話前面（原因見「已知的洞」）。
6. `try` 的三個字 `up`、`ls`、`down`，執行期放 `~/.aos/scratch/try-1205/`（`--base` 可換）。`fake-script.json` 是 JSON，第一行沒辦法寫說明句。
7. **工具的參數**（12-06 晚，線 tool-iface-1206，[spec/tool.md](../../spec/tool.md)）：一個 JSON 物件，argv 一個字串交給工具；描述放工具旁邊 `NAME.json`；fake 劇本 `fake-script.json` 的 `args` 改成照各工具的 `inputSchema` 寫（`{"text": "hello aos"}`、`{}`）。

## 執行介面檔量的結果

使用者 12-05 傍晚「1.好。」＝iface-modules-1205 的 DLC 三塊都上。`tests/run.sh` 第 1 節直接執行介面檔：`介面檔 物件`，0 合、1 不合（12-05 晚起介面是可執行檔，使用者第 73～75 段；介面名字指 `../iface-modules-1205/iface/`，輸出裡寫成 `M/`）。自己量一次（12-06 起）：另開一個殼 `export AOS_HOME=~/repo/aos/proto9/home`（proto9 自己的固定 home，`bin` 連到 `py/`〔12-07 下午前是 `tool`〕；`aos-directive` 靠 `PATH` 上 proto8 那支），再打 `../iface-modules-1205/iface/agent-release <bob 那格>`；也可以經通用檢查程式 `$AOS_HOME/bin/iface-check 介面 物件`，介面是資料夾也行（例 `../iface-dir-1206/iface/kernel-demo <普通 kernel 那格>`），`$AOS_HOME/bin/iface-ls 介面` 列出一個介面會被怎麼讀、不執行任何東西。教學頁 `proto9/docs/pages/try-1205/try.html` 有照抄版。

| 物件 | 介面 | 結果 |
|---|---|---|
| root kernel | kernel-release | 合（0） |
| 普通 kernel `root/procs/kernel` | kernel-release | 合 |
| llm kernel `root/procs/llm-kernel` | proc-demo | 合 |
| llm kernel | `iface/llm-kernel`【擬】 | 合 |
| bob（跑起來的） | agent-release | 合 |
| bob | `iface/fsm-agent`【擬】 | 合 |
| `bob/`（原始碼夾） | agent-src-demo | 合 |
| root kernel、普通 kernel | DLC kernel-ns | 合（`py/aos-kernel` 傍晚起多擺一個空的唯讀 `ns`） |
| llm kernel | DLC proc-state | 合（`llm-kernel` 傍晚起在那格多擺 `state` 與 `ctl`） |
| bob | DLC proc-state、DLC agent-decl | 合（本來就合：`state` 有 `aos_name`、`aos_pid`；`.aos/decl` 是一個 JSON 物件的檔） |
| 普通 kernel | llm-kernel | 不合（1）：沒有 `sock`、`status`、`.aos/decl`，照預期 |
| llm kernel、bob | kernel-release | 不合：沒有 `exec`、`procs`、`procs_ctl`，照預期 |

兩個新介面檔都照 [spec/iface.md](../../spec/iface.md) 的 aos 介面檔寫法（第一行 `#!` 指向 schema-check、下面純 JSON、可執行；12-05 晚以前叫 `x.schema.json`）、用 `$override` 疊在 iface-modules-1205 的模組上：

- `llm-kernel`【擬】＝proc-demo＋`sock`（在就好；介面只能說檔或夾，說不了 socket）＋`status`（r）＋`.aos/decl/aos/llm/` 六個檔（`kind`、`path`、`protocol`、`api`、`base`、`models`，r），照 `llm_kernel.py` 本來寫的。內容（`kind` 是不是 `socket`）量不到。
- `fsm-agent`【擬】＝agent-release＋`fsm.json`（r）。

## 測試

`tests/run.sh > tests/out.txt 2>&1`：fake 全自動，**84 項照預期**（12-06 晚，線 tool-iface-1206：多了沒有描述的工具被擋、參數不合 schema 被擋、llm-ask 每次都送出 bob 的兩支工具三項；之前 81 項），約 25 秒；`tests/run.sh --real` 多一節真模型（兩個問題、最多 5 次請求），**87 項照預期**。fake 連跑三次都 81 項全過。`tests/out.txt` 現在是 12-05 晚改成可執行介面檔後的 fake 那次（81 項，答案跟改之前一樣）；之前那份是 `--real`，這次沒打真模型。暫存在 `~/.aos/scratch/try-1205/test-*`，跑完刪掉；開頭 unset 所有 `AOS_*`。`proto9/py/tests/run.sh` 106 項（12-06 下午）。12-06 下午在 `git archive` 抄出的乾淨複本上重跑：fake 81 項照預期（線 try-page-1206）。12-07 入口照 aos 呼叫格式改成 `bob/.exec`（`fsm-agent` 替跑起來的夾擺 `P/.exec -> ask`）後，在公司 WSL 重跑 fake：84 項照預期，`tests/out.txt` 是這次。

測了：
- **起與量**：整套與兩層名冊、15 項執行介面檔（含 DLC 5 項）、llm kernel 的 `state`／`ctl`。
- **走格**：ask 那句的 log 依序是 `idle→think→tool→think→idle`；`say` 之後 0.3 秒 `ctl state` 是 `think`；**一輪問答前後 bob 那格沒有任何檔的修改時間變了**（`state` 也沒變）；**閒 2 秒，bob 所有執行緒的切換次數不變**（不輪詢）。
- **長**（都只動原始碼夾的複本）：(a) 表插一格 `cells/mark`，log 多走一格、對話不變；(b) 一格改對話（答案後面加 ` [stamped]`），`ask` 拿到的是改過的；(c) `tools/` 放一個連到跑著的 bob 的連結（加一份 `bob.json`），另一隻叫它＝問到 bob（bob 收到的那句是整段 JSON 文字，見 spec/tool.md §5 最後一條）。
- **壞的**：表指到沒有的格起不來；格印的不是 JSON 算 125、接不住就回 `start`、在等的 `ask` 退 1、對話沒壞；模型失敗 `ask` 退 1；**已知的洞那條**（失敗那條路上的格退 0，`ask` 就當成功）固定成現在的行為。
- **插話**：工具在跑時 `say` 一句，下一次問腦時已在對話裡。
- **收**：kill bob 連做 3 次、kill 普通 kernel 連做 2 次（中間重起），每次那格與行程都不見、cgroup 不剩；工具跑到一半 `procs_ctl kill`，bob 與手上的格、工具都不見；工具跑到一半 SIGTERM，退出、那格不見；`ctl stop` 退 0、不再多走一格；**`AOS_KERNEL_NO_CGROUP=1` 起的 kernel**：bob 照樣問得到，`procs_ctl kill bob` 回 1（圈不住、拒絕），SIGTERM 那個 kernel 照樣把 bob 收掉、夾也拿掉。
- 之前七項修正：ask 不給話在終端機上回 2、`echo hi | say`、ctl 不給字列出認得的字、ctl 不認得的字退 2、kill 名冊上沒有的名字回 0。

## 真模型實跑（家機，12-05）

模型 `chatgpt-gpt-6-luna-nothink`，經 llm kernel 到本機 LiteLLM（`127.0.0.1:4000`，家機不用金鑰）。

- 「Use the upper tool on 'hello aos', then tell me what it returned.」→ 叫 `upper(hello aos)`、工具回 `HELLO AOS`、答「It returned `HELLO AOS`.」；兩次請求，約 5 秒。新版主程式上也一樣。
- 「What time is it? Use the now tool.」→ 叫 `now()`，答「It’s 5:04:41 PM CST on December 5, 2026.」。
- 「你是誰？」→ 新版上答「我是 bob，一个小型助手代理。」：人設抄進第一句的緩解照樣有效。
- `--limit 1` 問 upper 那句（第一版時跑的）：第二次請求被 llm kernel 擋（429），`ask` 回 1。
- 總共：第一輪 8 次、回爐 18 次、新版主程式 7 次（`--real` 3 次、照試法走一遍 4 次）。

## 已知的洞

- **這條 LiteLLM 路由會自己塞 Codex 的指示**：`chatgpt-*` 走 ChatGPT 訂閱後端，只問「你是誰？」上游就算 1634 個輸入 token、答「我是 Codex…」。system 有送到但蓋不過，`developer` 角色也一樣；把人設放在第一句 user 話前面就答 bob。這是緩解，別的問題仍可能露出 Codex 的習慣。
- **交答案的規則偏簡單**：在等的 `ask` 成不成功，只看「進 `wait` 的前一步退的是不是 0」。表裡若在失敗那條路上再插一格、那格退 0，`ask` 就被當成功（退 0，拿到的字是「(no answer: the model failed …)」）。最小的三格表沒這問題；`tests/run.sh` 第 3 節 dave 那項把現在的行為固定下來。
- **對話很長時**：每格都把整段對話經管線傳一次；幾 MB 才會慢，那時該長的是一支壓縮對話的格。
- **格要記自己的東西放哪沒定**：現在三支格都不用記。
- **say 的收據查不到東西**：印的 id 只是回聲，agent 不記。
- **當掉就沒了**：對話只在記憶體。
- **公司 WSL 沒試**：那台的 LiteLLM 要金鑰，`llm_kernel.py` 不往上游帶。
- **沒有可寫的 cgroup 時**，kernel 對自己起的 `procs_ctl kill` 回 1（上面測過）；家機的終端機殼可以。
- **K/exec 的等待者**：`try up` 起的三支 `K/exec` 一直在背景等，收掉時跟著結束；殺普通 kernel 時 bob 那支回 125。
- **llm kernel 的次數不跨次**；`--fake` 不記次數。
- **`try ls` 判斷種類是猜的**：有 `procs_ctl` 算 kernel、有 `fsm.json` 且 `ctl state` 答得出 `stage` 算 fsm agent、`status` 有 `requests_used` 算 llm kernel。

## 希望 aos-kernel 加什麼

這次沒有缺到非包不可的功能。順手記兩件，不急：

1. `K/exec` 能給名冊那格指定名字（現在用檔名，所以這裡要放一個叫 `kernel` 的連結）。
2. `K/exec` 有一種「起了就回」的叫法（現在一定等到結束，背景起就留一支等待的行程）。
