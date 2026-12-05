給使用者親手玩的一套：root kernel → 底下一個 llm kernel（包本機 LiteLLM 的 gpt）和一個普通 kernel → 普通 kernel 底下一隻 fsm agent（bob），bob 的腦經 llm kernel 問真模型；`./try up` 一行起整套。

# try-1205：從 root kernel 到 fsm agent 的試玩組（12-05，家機）

← [proto9](../../README.md)｜用到的現成程式：[py/](../../py/README.md)（aos-kernel、aos-call 原樣叫用；agent-client 回爐時小改）、[pi-sandbox/llm_kernel.py](../../pi-sandbox/README.md)（原樣叫用；同夾的 fake_brain.py 回爐時加兩個預設關掉的環境變數）｜量的介面：[iface-modules-1205](../iface-modules-1205/README.md)

使用者 12-05 下午（逐字）：「都按照推薦。然後我都想要試試看。對了，本地的litellm proxy我架好了，gpt系可以用。幫我弄一套從root kernel，普通kernel，到fsm agent的吧。對了，順便弄一個llm kernel，讓fsm agent接上。」

我自己定的標【擬】。

## 兩分鐘試法

在家機開一個殼，照抄（`#` 後面是會看到的）。先用不花錢的 fake 版；**真模型版只差第二行：`./try up`（不加 `--fake`）**，其他一字不改。

```sh
cd ~/repo/aos/proto9/experiments/try-1205
./try up --fake                            # 印四行：root kernel、llm kernel、plain kernel、fsm agent 各在哪
R=~/.aos/scratch/try-1205/root
ls $R/procs                                # kernel  llm-kernel          ← root kernel 的名冊
ls $R/procs/kernel/procs                   # bob                         ← 普通 kernel 的名冊
./try ls                                   # 整棵樹：每格是 kernel／agent／llm kernel、PID、bob 在哪一格
B=$R/procs/kernel/procs/bob
$B/ask "Use the upper tool on 'hello aos', then tell me what it returned."
                                           # fake：(fake) I ran the upper tool on 'hello aos'; it returned HELLO AOS.
                                           # 真模型（約 5 秒）：It returned `HELLO AOS`.
grep -E 'stage|trail' $B/state             # stage: idle
                                           # trail: idle think tool think answer idle   ← 剛剛走過的格
$B/say "What time is it? Use the now tool."; sleep 0.3; grep stage $B/state
                                           # 1796460208198179507-564663（收據，見下）；stage: think   ← 正在問腦
$B/prompts                                 # 整段對話，第 5～8 行是剛剛 say 的那句：user、[calls: now()]、tool: 2026-12-05 …、答案
cat $R/procs/llm-kernel/status             # requests_used: 0（fake 不記）／4（真模型）、requests_limit: 20
$R/procs/kernel/procs_ctl kill bob         # 回 0
ls $R/procs/kernel/procs                   # （空）                      ← bob 那格當場不見
```

再起一隻 bob（下一步要看它跟著普通 kernel 被收）。`K/exec` 會**等到它起的東西結束才回來**，bob 不會自己結束，所以要在最後加 `&` 丟到背景；bob 的 log 接到 log 檔，終端機才不會被它的記錄洗版：

```sh
$R/procs/kernel/exec ~/repo/aos/proto9/experiments/try-1205/bob 2>>~/.aos/scratch/try-1205/log/bob.log &
                                           # [1] 564750                  ← 殼的背景工作編號
ls $R/procs/kernel/procs                   # bob
$R/procs_ctl kill kernel                   # 回 0：殺普通 kernel；殼接著印 [1] + exit 125 …（背景那支 exec 發現它的 kernel 不在了）
ls $R/procs                                # llm-kernel                  ← 普通 kernel 那格不見，bob 跟著被收，llm kernel 還在
pgrep -af fsm-agent                        # （沒東西）
./try down                                 # down: root kernel (PID …) stopped; …/root is gone
ls ~/.aos/scratch/try-1205                 # log                         ← 只剩 log
```

- **say 和 ask 差在哪**：`say`＝把話丟過去就走，印的那串數字只是收據（現在沒有任何地方能拿它查東西）；答案寫進對話，用 `$B/prompts` 看。要等答案就用 `ask`。
- `$B/ask`、`$B/say` 不給話：在終端機上印用法、回 2；用管線給（`echo hi | $B/say`）才從那裡讀。`$B/ctl` 不給字：列出它認得的字（bob 只認 `stop`），回 2。
- `procs_ctl kill` 一個名冊上沒有的名字回 0：kernel 規格寫「kill 一個不在的名字也算成了」（[kernel與proc第一版-1204](../../../proto8/thinking/2026-12/04/kernel與proc第一版-1204.md) 第 2 節，那段是【擬】）。
- fake 版的腦每次回答前停 0.5 秒（`./try up --fake --fake-delay 0` 關掉），所以 `sleep 0.3` 看得到 `stage: think`；劇本認 `upper` 與 `now tool` 兩句，各叫各的工具，其他問題回 `FAKE OK …`。
- 另開一個殼 `watch -n0.2 cat $B/state` 可以一邊問一邊看它換格。log 在 `~/.aos/scratch/try-1205/log/`（`bob.log` 每次換格一行，例如 `think -(11)-> tool`）。

## 疊起來長這樣

```
root kernel   ~/.aos/scratch/try-1205/root              py/aos-kernel（從殼起）
├─ llm-kernel   root/procs/llm-kernel                   llm-kernel → pi-sandbox/llm_kernel.py，上游 127.0.0.1:4000
└─ kernel       root/procs/kernel                       py/aos-kernel（root/exec 起的，名冊上一格本身就是 kernel）
   └─ bob       root/procs/kernel/procs/bob             fsm-agent；腦 = bob/llm = llm-ask → 經 llm kernel 的 sock 問
```

## 四樣東西各是哪支

| 東西 | 程式 | 行數 | 沿用 |
|---|---|---|---|
| root kernel | `../../py/aos-kernel`（＋`aos_kernel_lib.py`） | 0（原樣） | 整支沿用；`try up` 從殼起它，記下 PID 在 `root.pid` |
| 普通 kernel | `kernel` → `../../py/aos-kernel` 的連結 | 0 | 同一支；連結只是讓名冊那格叫 `kernel`（kernel 用檔名起名字）。不給資料夾時它用 `$AOS_SELF`＝root 開給它的那格 |
| llm kernel | `llm-kernel` | 45 | `../../pi-sandbox/llm_kernel.py` 原樣；這支只把參數排好、`exec` 過去（同一個 PID，名冊那格的 `.aos/proc` 才對），擋非 gpt 的模型名；exec 前在那格寫一次 `state`（aos_name、aos_pid、models、limit、upstream）、擺 `ctl`（連回自己，一個字都不認，任何字回 2）【擬】，好合 DLC proc-state；用了幾次照舊看 `status` |
| fsm agent | `fsm-agent`＋原始碼夾 `bob/` | 241 | 跟 `../../py/agent` 同一套臉：`say`、`ask`、`prompts`、`ctl` 直接連到 `../../py/agent-client`（同一個 socket 協定），`state`、`.aos/decl`、`.aos/.meta/call` 照舊；主迴圈換成照表跑 |
| agent 的腦 | `llm-ask`（`bob/llm` 連到它） | 112 | 守 `py/agent` 的 llm 約定（`llm - TOOLS`，stdin 是對話 JSON），換成去問 llm kernel；工具一支一個 function、一個字串參數 `args`；人設另抄一份到第一句 user 話前面（見「已知的洞」） |
| 起收與看樹 | `try` | 146 | — |

`bob/` 裡：`fsm.json`（表）、`llm -> ../llm-ask`、`prompts/0000-system`、`tools/upper`、`tools/now`、`.aos/decl`、`.aos/.meta/call -> ../../../fsm-agent`。

## fsm agent 是什麼【擬】

使用者沒細說「fsm agent」指哪一種。我採的讀法：**主迴圈就是一台照表跑的有限狀態機，表是 agent 原始碼夾裡的一個檔 `fsm.json`，格式照 proto8 的 `aos-fsm`**（`{"start", "states": {名: {"exec", "next"}}}`，`next` 是字串＝只接 0，是物件＝照結束碼查、`"*"` 接其他；[proto8 P-07](../../../proto8/docs/CONVENTION/01-保證佈局入口/02-三-入口-loop-fsm.md)）。現在在哪一格就是 `state` 的 `stage` 行，`trail` 行是最近 8 格。

bob 的表：

```
idle   (wait)   0 → think      10 → idle（等了 1 秒沒人說話）
think  (think)  0 → answer     11 → tool（模型要叫工具）   其他 → fail
tool   (tool)   → think
answer (answer) → idle         把答案交給這一輪問的人
fail   (fail)   → idle         把「沒答案」交給他們
```

格的 `exec` 是內建五種之一（`wait`、`think`、`tool`、`answer`、`fail`），或一個帶 `/` 的路徑＝一支程式（從原始碼夾算，在跑起來那隻的夾裡跑，結束碼決定下一格）——所以要加一格（例如答完先記帳）改表就好，`tests/run.sh` 第 4 節的 carl 就是在 answer 後面插一格 `cells/mark`。表壞了（`next` 指到沒有的格、`exec` 認不得）起不來、退 1、說哪裡壞。

為什麼這樣讀：使用者 11-24「aos agent，這不必多說，就是fsm，一個簡單的東西」（`wf/user/advice/20261124.md`）；proto8 的標準範本就叫 agent-fsm、表就是 `fsm.json`。`py/agent` 已經有 `stage`（idle／thinking／tool），但那是寫死在程式裡的 if/elif，不是「一台看得見的狀態機」。

其他讀法：(a) 直接用 `py/agent`、只把 fake-llm 換成 `llm-ask`——最省，但沒有表；`bob/llm` 的寫法兩邊通用，`py/alice` 把 `llm` 連到 `llm-ask` 就是這種。(b) 照 proto8 那樣，每格是一支獨立程式、狀態落在檔裡、外面一個 loop 一次推一格——最貼 proto8，但 say／ask 要改走檔案、程式多好幾支。

## 其他【擬】

1. **agent 靠什麼找到 llm kernel**：環境變數 `AOS_LLM_KERNEL`＝llm kernel 那格的路徑（proto8 殼設定檔本來就有這個名字）。`try up` 先清掉所有 `AOS_*`，再只設這一個給 root kernel；kernel 起東西時把自己的環境傳下去，所以普通 kernel、bob 都拿得到。其他做法：原始碼夾放一個 `brain` 連結（要在執行期產生，原始碼夾就不能直接放 repo）；或 llm-ask 從 `$AOS_SELF` 往上找 kernel 的名冊裡有 `.aos/decl/aos/llm` 的那格（不用設東西，但要定「往上找」的規則）。
2. **llm kernel 由誰起**：root kernel 起（`root/exec llm-kernel`），跟普通 kernel 並排；所以殺普通 kernel 不會連腦一起殺，`try down` 才收。其他做法：普通 kernel 底下起（每個 kernel 自己一個腦，收 kernel 時一起收）；或從殼另起、`procs_ctl add` 進 root 的名冊（add 進來的 kernel 結束時不收）。
3. **llm kernel 擺在名冊那一格裡**：`llm_kernel.py --dir` 給的就是 root 開給它的那格，`sock`、`status`、`.aos/decl/aos/llm/`、`budget.json`、`ledger.jsonl` 都在格裡，跟 kernel 擺的 `.aos/proc` 並存。格被收就全部不見，**次數不跨次保留**。
4. **模型**：預設 `chatgpt-gpt-6-luna-nothink`（便宜、pi-sandbox 用過），`--model` 可換；名字裡沒 `gpt` 或有 `claude`／`codex`／`terra` 的不收。每次 up 最多 20 次（`--limit`）。
5. **tool 的形狀**：每支工具給模型一個 function，只有一個字串參數 `args`，說明取工具檔第二行（`# ` 後面）。一個問題最多 6 輪工具，超過就走 fail。
6. **llm-ask 用 llm kernel 宣告的第一個模型**，不自己挑。
7. **人設抄進第一句 user 話**：`llm-ask` 照舊送 system，另把同一段用 `[Your role for this whole conversation: …]` 包起來放在第一句 user 話前面（原因見「已知的洞」）。其他做法：只在這條路由這樣做（要 llm-ask 認得路由）；或放進 llm kernel（所有客戶都受影響）。
8. `try` 的三個字 `up`、`ls`、`down`，執行期放 `~/.aos/scratch/try-1205/`（`--base` 可換）。`fake-script.json` 是 JSON，第一行沒辦法寫說明句。

## aos-fits 量的結果

使用者 12-05 傍晚「1.好。」＝iface-modules-1205 的 DLC 三塊都上。`tests/run.sh` 第 1 節（量的程式是 `../iface-modules-1205/fits`，介面名字指那裡的 `iface/`）：

| 物件 | 介面 | 結果 |
|---|---|---|
| root kernel | kernel-release | 合（0） |
| 普通 kernel `root/procs/kernel` | kernel-release | 合 |
| llm kernel `root/procs/llm-kernel` | proc-demo | 合 |
| llm kernel | `iface/llm-kernel.schema.json`【擬】 | 合 |
| bob（跑起來的） | agent-release | 合 |
| bob | `iface/fsm-agent.schema.json`【擬】 | 合 |
| `bob/`（原始碼夾） | agent-src-demo | 合 |
| root kernel、普通 kernel | DLC kernel-ns | 合（`py/aos-kernel` 傍晚起多擺一個空的唯讀 `ns`） |
| llm kernel | DLC proc-state | 合（`llm-kernel` 傍晚起在那格多擺 `state` 與 `ctl`） |
| bob | DLC proc-state、DLC agent-decl | 合（本來就合：`state` 有 `aos_name`、`aos_pid`；`.aos/decl` 是一個 JSON 物件的檔） |
| 普通 kernel | llm-kernel | 不合（1）：沒有 `sock`、`status`、`.aos/decl`，照預期 |
| llm kernel、bob | kernel-release | 不合：沒有 `exec`、`procs`、`procs_ctl`，照預期 |

兩個新介面檔都照 [spec/iface.md](../../spec/iface.md) 的 `.schema.json` 寫法、用 `$override` 疊在 iface-modules-1205 的模組上：

- `llm-kernel`【擬】＝proc-demo＋`sock`（在就好；介面只能說檔或夾，說不了 socket）＋`status`（r）＋`.aos/decl/aos/llm/` 六個檔（`kind`、`path`、`protocol`、`api`、`base`、`models`，r），照 `llm_kernel.py` 本來寫的。內容（`kind` 是不是 `socket`）量不到。
- `fsm-agent`【擬】＝agent-release＋`fsm.json`（r）。

## 測試

`tests/run.sh > tests/out.txt 2>&1`：fake 全自動，**58 項照預期**，約 6 秒（fake 腦每次停 0.5 秒）；`tests/run.sh --real` 多一節真模型（兩個問題、最多 5 次請求），**64 項照預期**（`tests/out.txt` 是 `--real` 那次）。暫存在 `~/.aos/scratch/try-1205/test-*`，跑完刪掉；開頭 unset 所有 `AOS_*`。每次都核對：行程（記下的 PID 都不在）、cgroup（root kernel 開的 `aos-<PID>-*` 不剩）、資料夾。`proto9/py/tests/run.sh` 加 DLC 4 項後 **93 項照預期**。

測了：起整套與兩層名冊、15 項 aos-fits（含 DLC 5 項）、llm kernel 的 `state`／`ctl`、ask 經 llm kernel 叫工具再回答、`trail` 換格、ledger 兩筆、say 之後 0.3 秒是 `stage: think`、now 工具的輸出進了對話、ask 不給話在終端機上馬上回 2（用 `script` 給它一個假終端機）、`echo hi | say`、ctl 不給字列出認得的字、ctl 不認得的字退 2、kill 名冊上沒有的名字回 0、kill bob 那格與行程都不見、再起 bob 後殺普通 kernel 底下一起收、壞表起不來、路徑格會跑、`ctl stop`、`try down` 收掉 llm kernel 與 root；`--real` 多問「你是誰？」要答出 bob。

## 真模型實跑（家機，12-05 下午與傍晚）

模型 `chatgpt-gpt-6-luna-nothink`，經 llm kernel 到本機 LiteLLM（`127.0.0.1:4000`，家機不用金鑰）。

- 「Use the upper tool on 'hello aos', then tell me what it returned.」→ 模型叫 `upper(hello aos)`、工具回 `HELLO AOS`、答「It returned `HELLO AOS`.」；兩次請求，約 4.2 秒＋1.1 秒，每次約 1750 個輸入 token。跑了五次，答法一樣。
- 「What time is it? Use the now tool.」→ 叫 `now()`，答「It’s 2026-12-05 16:43:56 CST.」；兩次請求。
- 「你是誰？」→ 回爐前答「我是 Codex…」，回爐後答「我是 bob，一个 aos try-1205 小代理。」（見「已知的洞」）。
- `--limit 1` 問 upper 那句：第二次請求被 llm kernel 擋（429），`ask` 回 1、印 `(no answer: the model failed, exit 7: llm-ask: llm kernel answered 429: … request budget used up (1 of 1))`，`trail` 走 `think tool think fail idle`。
- 總共：第一輪 8 次，回爐 18 次（查 Codex 直接打 LiteLLM 4 次、`--real` 測試三次共 9 次、照試法走一遍 4 次、上限 1 次）。

## 已知的洞

- **這條 LiteLLM 路由會自己塞 Codex 的指示**：`chatgpt-*` 走的是 ChatGPT 訂閱後端，只問四個字「你是誰？」上游就算 1634 個輸入 token，答「我是 Codex…」。直接打 LiteLLM 量過：system 有送到（多 24 個 token）但蓋不過；`developer` 角色一樣答 Codex；**把人設放在第一句 user 話前面就答 bob**。所以 `llm-ask` 現在兩邊都放（【擬】第 7 條）。這是緩解，模型仍可能在別的問題露出 Codex 的習慣。

## 還沒做、不順的

- **公司 WSL 沒試**：那台的 LiteLLM 要金鑰，`llm_kernel.py` 不往上游帶 `Authorization`（它故意不帶），要用得改 llm_kernel 或在中間加一層。
- **沒有可寫的 cgroup 時**（例如殼不在自己可寫的 cgroup），aos-kernel 對自己起的 `procs_ctl kill` 回 1（fixes-1205 的新版也是），兩分鐘試法的 kill 那兩步會失敗；家機的終端機殼可以。在 fixes-1205 交件後（`1058380c7`、`aa2867e88`，aos-kernel 拆成兩檔）重跑過，照樣全過。
- **fake 腳本**：`fake_brain.py` 原本只看整段對話的第一句 user 話，回爐時加了 `FAKE_BRAIN_TURN=last`（只看最後一句 user 話之後）與 `FAKE_BRAIN_DELAY`（回答前停幾秒），兩個都預設關、pi-sandbox 原本的用法不變；`llm-kernel --fake` 兩個都開。
- **say 的收據查不到東西**：印的 id 只是回聲，agent 不記，現在沒有任何地方能拿它查答案；答案只能在 `prompts` 看到。
- **K/exec 的等待者**：`try up` 起的三支 `K/exec` 會一直在背景等（kernel 要回結束碼給它們），收掉時它們跟著結束；殺普通 kernel 時，bob 那支印一行 `hung up without an answer` 到 `log/bob.log`、回 125（手動背景起的那支，殼會印 `[1] + exit 125 …`）。
- **llm kernel 的次數不跨次**（見【擬】第 3 條）；`--fake` 不記次數。
- **`try ls` 判斷種類是猜的**：有 `procs_ctl` 算 kernel、`state` 有 `stage` 算 agent、`status` 有 `requests_used` 算 llm kernel。

## 希望 aos-kernel 加什麼

這次沒有缺到非包不可的功能。順手記兩件，不急：

1. `K/exec` 能給名冊那格指定名字（現在用檔名，所以這裡要放一個叫 `kernel` 的連結）。
2. `K/exec` 有一種「起了就回」的叫法（現在一定等到結束，背景起就留一支等待的行程）。
