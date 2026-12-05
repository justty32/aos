給使用者親手玩的一套：root kernel → 底下一個 llm kernel（包本機 LiteLLM 的 gpt）和一個普通 kernel → 普通 kernel 底下一隻 fsm agent（bob），bob 的腦經 llm kernel 問真模型；`./try up` 一行起整套。

# try-1205：從 root kernel 到 fsm agent 的試玩組（12-05，家機）

← [proto9](../../README.md)｜用到的現成程式：[py/](../../py/README.md)（aos-kernel、aos-call、agent-client 原樣叫用，沒改）、[pi-sandbox/llm_kernel.py](../../pi-sandbox/README.md)（原樣叫用，沒改）｜量的介面：[iface-modules-1205](../iface-modules-1205/README.md)

使用者 12-05 下午（逐字）：「都按照推薦。然後我都想要試試看。對了，本地的litellm proxy我架好了，gpt系可以用。幫我弄一套從root kernel，普通kernel，到fsm agent的吧。對了，順便弄一個llm kernel，讓fsm agent接上。」

我自己定的標【擬】。

## 兩分鐘試法

在家機開一個殼，照抄（`#` 後面是會看到的）：

```sh
cd ~/repo/aos/proto9/experiments/try-1205
./try up                                   # 印四行：root kernel、llm kernel、plain kernel、fsm agent 各在哪（真模型版）
R=~/.aos/scratch/try-1205/root
ls $R/procs                                # kernel  llm-kernel          ← root kernel 的名冊
ls $R/procs/kernel/procs                   # bob                         ← 普通 kernel 的名冊
./try ls                                   # 整棵樹：每格是 kernel／agent／llm kernel、PID、bob 在哪一格
B=$R/procs/kernel/procs/bob
$B/ask "Use the upper tool on 'hello aos', then tell me what it returned."
                                           # 約 5 秒後：It returned `HELLO AOS`.
grep -E 'stage|trail' $B/state             # stage: idle
                                           # trail: idle think tool think answer idle   ← 剛剛走過的格
$B/say "What time is it? Use the now tool."; sleep 0.3; grep stage $B/state
                                           # 先印一個編號；stage: think               ← 正在問模型
$B/prompts                                 # 整段對話：user、assistant [calls: upper(hello aos)]、tool: HELLO AOS…
cat $R/procs/llm-kernel/status             # requests_used: 4 / requests_limit: 20 / models: chatgpt-gpt-6-luna-nothink
$R/procs/kernel/procs_ctl kill bob         # 回 0
ls $R/procs/kernel/procs                   # （空）                      ← bob 那格當場不見
$R/procs/kernel/exec $PWD/bob 2>/dev/null &   # 再起一隻 bob，好看下一步
$R/procs_ctl kill kernel                   # 回 0：殺普通 kernel
ls $R/procs                                # llm-kernel                  ← 普通 kernel 那格不見，bob 跟著被收
pgrep -af fsm-agent                        # （沒東西）
./try down                                 # down: root kernel (PID …) stopped; …/root is gone
ls ~/.aos/scratch/try-1205                 # log                         ← 只剩 log
```

**不花錢的版本**：第二行改成 `./try up --fake`，其他照抄。差別：llm kernel 不叫模型，照 `fake-script.json` 答——第一句只要有 `upper`，它就叫 upper 工具、再回 `(fake) I ran the upper tool on 'hello aos'; it returned HELLO AOS.`；之後的問題都回 `FAKE DONE (scripted fake brain)`。假的答得很快，`sleep 0.3` 那步多半已經回到 `stage: idle`，換格看 `trail` 那行；`requests_used` 停在 0（假的不記次數，ledger 照記）。

另開一個殼 `watch -n0.2 cat $B/state` 可以一邊問一邊看它換格。log 在 `~/.aos/scratch/try-1205/log/`（`bob.log` 每次換格一行，例如 `think -(11)-> tool`）。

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
| llm kernel | `llm-kernel` | 32 | `../../pi-sandbox/llm_kernel.py` 原樣；這支只把參數排好、`exec` 過去（同一個 PID，名冊那格的 `.aos/proc` 才對），擋非 gpt 的模型名 |
| fsm agent | `fsm-agent`＋原始碼夾 `bob/` | 240 | 跟 `../../py/agent` 同一套臉：`say`、`ask`、`prompts`、`ctl` 直接連到 `../../py/agent-client`（同一個 socket 協定），`state`、`.aos/decl`、`.aos/.meta/call` 照舊；主迴圈換成照表跑 |
| agent 的腦 | `llm-ask`（`bob/llm` 連到它） | 106 | 守 `py/agent` 的 llm 約定（`llm - TOOLS`，stdin 是對話 JSON），換成去問 llm kernel；工具一支一個 function、一個字串參數 `args` |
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
7. `try` 的三個字 `up`、`ls`、`down`，執行期放 `~/.aos/scratch/try-1205/`（`--base` 可換）。`fake-script.json` 是 JSON，第一行沒辦法寫說明句。

## aos-fits 量的結果

`tests/run.sh` 第 1 節（量的程式是 `../iface-modules-1205/fits`，介面名字指那裡的 `iface/`）：

| 物件 | 介面 | 結果 |
|---|---|---|
| root kernel | kernel-release | 合（0） |
| 普通 kernel `root/procs/kernel` | kernel-release | 合 |
| llm kernel `root/procs/llm-kernel` | proc-demo | 合 |
| llm kernel | `iface/llm-kernel.schema.json`【擬】 | 合 |
| bob（跑起來的） | agent-release | 合 |
| bob | `iface/fsm-agent.schema.json`【擬】 | 合 |
| `bob/`（原始碼夾） | agent-src-demo | 合 |
| 普通 kernel | llm-kernel | 不合（1）：沒有 `sock`、`status`、`.aos/decl`，照預期 |
| llm kernel、bob | kernel-release | 不合：沒有 `exec`、`procs`、`procs_ctl`，照預期 |

兩個新介面檔都照 [spec/iface.md](../../spec/iface.md) 的 `.schema.json` 寫法、用 `$override` 疊在 iface-modules-1205 的模組上：

- `llm-kernel`【擬】＝proc-demo＋`sock`（在就好；介面只能說檔或夾，說不了 socket）＋`status`（r）＋`.aos/decl/aos/llm/` 六個檔（`kind`、`path`、`protocol`、`api`、`base`、`models`，r），照 `llm_kernel.py` 本來寫的。內容（`kind` 是不是 `socket`）量不到。
- `fsm-agent`【擬】＝agent-release＋`fsm.json`（r）。

## 測試

`tests/run.sh > tests/out.txt 2>&1`：fake 全自動，**43 項照預期**，約 2 秒；`tests/run.sh --real` 多一節真模型（一個問題、最多 4 次請求），**48 項照預期**（`tests/out.txt` 是 `--real` 那次）。暫存在 `~/.aos/scratch/try-1205/test-*`，跑完刪掉；開頭 unset 所有 `AOS_*`。每次都核對：行程（記下的 PID 都不在）、cgroup（root kernel 開的 `aos-<PID>-*` 不剩）、資料夾。

測了：起整套與兩層名冊、10 項 aos-fits、ask 經 llm kernel 叫工具再回答、`trail` 換格、ledger 兩筆、say、ctl 不認得的字退 2、kill bob 那格與行程都不見、再起 bob 後殺普通 kernel 底下一起收、壞表起不來、路徑格會跑、`ctl stop`、`try down` 收掉 llm kernel 與 root。

## 真模型實跑（家機，12-05 下午）

模型 `chatgpt-gpt-6-luna-nothink`，經 llm kernel 到本機 LiteLLM（`127.0.0.1:4000`，家機不用金鑰）。

- 「Use the upper tool on 'hello aos', then tell me what it returned.」→ 模型叫 `upper(hello aos)`、工具回 `HELLO AOS`、答「It returned `HELLO AOS`.」；兩次請求，約 4.2 秒＋1.1 秒，每次約 1750 個輸入 token。跑了三次（開發、`--real`、照兩分鐘試法走一遍），答法一樣。
- 「What time is it? Use the now tool.」→ 叫 `now()`，答「It’s 4:34:34 PM CST on December 5, 2026.」；兩次請求。
- 總共 8 次請求。

## 還沒做、不順的

- **公司 WSL 沒試**：那台的 LiteLLM 要金鑰，`llm_kernel.py` 不往上游帶 `Authorization`（它故意不帶），要用得改 llm_kernel 或在中間加一層。
- **沒有可寫的 cgroup 時**（例如殼不在自己可寫的 cgroup），aos-kernel 對自己起的 `procs_ctl kill` 回 1（fixes-1205 的新版也是），兩分鐘試法的 kill 那兩步會失敗；家機的終端機殼可以。在 fixes-1205 交件後（`1058380c7`、`aa2867e88`，aos-kernel 拆成兩檔）重跑過，照樣 43 項全過。
- **fake 腳本只認第一句**：`fake_brain.py` 看整段對話的第一句 user 話與第幾次回答，所以第二個問題起都是 `FAKE DONE`。
- **say 的答案沒人收**：照 `py/agent` 的意思，say 只交話、不等答案，答案只能在 `prompts` 看到。
- **K/exec 的等待者**：`try up` 起的三支 `K/exec` 會一直在背景等（kernel 要回結束碼給它們），收掉時它們跟著結束；殺普通 kernel 時，bob 那支印一行 `hung up without an answer` 到 `log/bob.log`。
- **llm kernel 的次數不跨次**（見【擬】第 3 條）；`--fake` 不記次數。
- **`try ls` 判斷種類是猜的**：有 `procs_ctl` 算 kernel、`state` 有 `stage` 算 agent、`status` 有 `requests_used` 算 llm kernel。

## 希望 aos-kernel 加什麼

這次沒有缺到非包不可的功能。順手記兩件，不急：

1. `K/exec` 能給名冊那格指定名字（現在用檔名，所以這裡要放一個叫 `kernel` 的連結）。
2. `K/exec` 有一種「起了就回」的叫法（現在一定等到結束，背景起就留一支等待的行程）。
