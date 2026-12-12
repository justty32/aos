aos9-hire 用的範本片段與說明：在一個 aos9 根底下起一隻「簡單積木」或「普通積木」員工（自己的夾、自己的範本、職務 prompt、連線帳一行）。

# proto9/install/hire：起一隻員工

← [proto9/install](../README.md)｜腳本：[aos9-hire](../aos9-hire)（`aos9-hire -h` 有全文）｜測試：[test-hire.sh](../test-hire.sh)

12-12 第 453 段「第一段成果」第 3 步（線 alt-hire-1212）。不改規範：`kernel exec` 只收 `--cwd` 一個參數，所以在 exec 之前，用這支腳本把這隻員工自己的範本夾與它的夾備好。

**員工不是預設常駐**（董事長 12-12 第 456 段）：常駐的只有兩個窗口；其他員工有活才起（`new --go`），做完若留著更順更省就 `park`（整理筆記、壓縮、留著待命），不要了就 `fire`（整理筆記後停掉）。

## 這夾的檔

- `system-simple.md`：職務 prompt 的五段（你是誰與上層／職務／收發信與回報／記憶／不准做的），帶 `{{…}}` 佔位字，第一行是說明、拼的時候拿掉；2.5 KB 內、短句、祈使句。收發信段有看信、回 DONE、回 BLOCKED 各一行可照抄的工具呼叫；工具名依 `--kind` 代進（eca 型是 Claude Code，agent 的工具經 aos-mcp 掛成 `mcp__aos__mail_show` 這種名字；fsm 型直接叫 `mail_show`），所以展開後的 prompt 只講一種。「被叫收尾」只整理自己的 notes.md、cabinet/、status 並回 done，不停任何 proc（包含自己），停不停由上層決定。
- `system-normal.md`：普通積木（`--block normal`）的五段，段名與佔位字同上，3.25 KB 內、寫給 opus 讀。差別：一件任務書一件活；只改任務書列出的檔（要多碰先寄信問上層），不 commit、不 git add、不 push、不刪檔，改動留在 repo 的工作樹，改完回報、上層用 `git diff` 讀過後交件；可以開 Claude 子 agent（Agent 工具、`model` 給 sonnet、不帶 `run_in_background`，一則訊息裡多個呼叫並行；同時最多 `{{SUBMAX}}` 隻，派一批之前在 `status` 寫 `subagents: N running`、回來後寫 `subagents: 0`），子 agent 的任務書要寫只改哪些檔、測試只在暫存夾跑、不碰 `{{ROOT}}`、不 commit；不碰 `{{ROOT}}`（自己的夾與信件工具除外），測試只在 `~/.aos/scratch/` 底下自己的夾跑。**它平常沒開畫面（上層開了畫面例外）、走 `claude -p` 一輪一輪跑，一輪結束時還在背景的東西會被停掉或把這一輪卡住**（alt/main 12-12 實測；品管帽讀程式：正常結束不殺，但背景握著輸出管線會卡到逾時），所以子 agent 與測試一律前景、同一輪等全部回來；**每個 Bash 呼叫都給 timeout 參數（最多 600000 ms，Claude Code 的上限）**，一套要在十分鐘內跑完，跑不完的分節跑。同一封信可能送兩次（被切斷的那輪重送）：先看 notes.md、能改的檔的 `git status`／`git diff`、寄件匣，做完了只補寄回覆；每做完一步把進度寫進 notes.md，被切斷後記下哪些沒做完再接著做。`status` 一行的格式寫定：`<部門>/<名字>, reports to <上層>; now: <在做什麼>; subagents: <N> running`。多一行「問上層」的寄信例子（REQUEST，答案以新信回來）。
- `job-dev-lead.md`：職務範例，開發組的實作主導（普通積木、opus），寫成編號步驟，每做完一步把進度寫進 notes.md（哪一步做完、哪些檔改好了、派過哪些子 agent），重送的同一封信才接得上：讀任務書（六欄，見下面「兩種積木怎麼選」；手上已有一件沒做完的，回 BLOCKED「busy with letter <n>」）→ 缺欄回 BLOCKED → 記進 notes.md 第三行與 `status` → 讀規劃頁與要改的檔 → 不清楚的寄信問上層、不猜，問了就把待答的題記進 notes.md、什麼都不留著跑地結束這一輪，等答案的信來再接 → 分工（自己做或派 sonnet 子 agent）→ 改 → 加測試 → 在 `scratch:` 的 `git archive` 副本蓋上改動，清掉 `AOS_*`、`AOS9_*`（任務書另有說的照任務書），只跑 `tests:` 列的套或節（0 FAIL、不低於基準）；整套 `run.sh`（約 10 分鐘上下）不由主導跑，由上層另派品管帽跑 → 沒有東西還在跑時回 DONE（改了哪些檔各一句、各套數字、`done-when:` 逐項回答、沒做或拿不準的、開了幾隻子 agent；300 字內）。
- `job-recorder.md`：職務範例，thinking 部門的記錄員，寫成給 haiku 照做的編號步驟：窗口來信的欄位（when／where／context／quote／reading／expect）→ 用寫檔工具寫 `quote.json`（不經殼，原話裡的引號、`$`、反斜線不會被吃掉）→ `quotes append < quote.json` → 回段號給寄件人、另一個窗口與上層。要殼跑 `quotes`，所以是 eca 型的職務（fsm 型沒有殼）。

`--job` 檔的全文放進第 2 段，跟其他段一起代換佔位字：`{{SUBMAX}}`（`--sub-max`，1～5，預設 3）、`{{REPO}}`（repo 的絕對路徑）、`{{SELF}}`（這隻的根，new 時算好的真路徑）、`{{BOSS}}`、`{{FOLDER}}`、`{{NOTES}}`、`{{ROOT}}`、`{{USERBOX}}`、`{{PEERS}}`（`--peer 名字=根` 每個一行「名字: 根」，沒給是 `(none given)`）、`{{MAIL_LS}}`／`{{MAIL_SHOW}}`／`{{MAIL_SEND}}`（依 `--kind` 的信件工具名）、`{{NAME}}`、`{{DEPT}}`、`{{KERNEL}}`、`{{KIND}}`。不認得的 `{{…}}` 原樣留著並印 warning；職務檔用了 `{{PEERS}}` 卻沒給 `--peer` 也印 warning。

## 兩種積木怎麼選

董事長 12-12 第 447 段：簡單積木＝笨模型＋腳本工具；普通積木＝普通模型帶幾個笨模型。`--block` 選哪一種，預設 `simple`（不給就跟以前一樣）。

| | `--block simple` | `--block normal` |
|---|---|---|
| 適合 | 一件固定的活，靠腳本、工具照步驟做完（例：記錄員） | 一件要想、要拆的活，自己帶幾隻子 agent 做完（例：開發組的實作主導） |
| 模型 | 笨的那級（haiku、sonnet） | 普通那級（opus、sonnet）；子 agent 用 sonnet |
| repo | 唯讀；要改的交給上層 | 只改任務書 `files:` 列的檔；不 commit，上層讀 diff 後交件 |
| 子 agent | 開之前先問上層 | 自己開，同時最多 `--sub-max`（1～5，預設 3）隻，前景派、同一輪等回來 |
| `--kind` | `eca` 或 `fsm` | 只能 `eca`（`fsm` 沒有殼也沒有 Claude 子 agent；給了退 2） |

其餘機制兩種一樣：員工夾、notes.md、cabinet/、status、範本夾、`.from`、`.hire`、`slots.jsonl`、park、fire。`.hire` 與帳上那行多記 `block`（`.hire` 另記 `sub_max`；`--block simple` 帶了 `--sub-max` 也照記，另印一行 `note:` 說用不到）；notes.md 第一行寫「a simple …」或「a normal … employee」。子 agent 的連線帳要等 hook 寫（還沒有），現在靠員工自己在 `status` 記幾隻在跑。

**任務書六欄**（給普通積木的 REQUEST 信，text 一欄一行 `key: value`；`files:`、`tests:` 可以往下多行，每行 `- ` 開頭）：

| 欄 | 寫什麼 |
|---|---|
| `goal:` | 做完時要成立的事 |
| `plan:` | 規劃頁的絕對路徑 |
| `files:` | 可以改的檔（repo 裡的路徑）；別的不碰 |
| `tests:` | 要跑哪幾套（或哪幾節）與各套的基準數字，例 `- proto9/install/test-hire.sh 49/0`；**只列十分鐘內跑得完的套或節**（主導每個 Bash 呼叫最多 600 秒）。`proto9/experiments/agent-1207/run.sh` 沒有只跑某幾節的用法（各節共用狀態、照順序 source，單跑一節跑不起來），一整套約 10 分鐘上下，不列進來，由上層另派品管帽跑 |
| `scratch:` | 暫存夾，`~/.aos/scratch/` 底下 |
| `done-when:` | 上層驗收看什麼 |

缺一欄或空的，它回 BLOCKED「work order lacks: …」。環境（PATH、`LC_ALL` 等）照品管帽子的寫法寫進 `tests:` 或 `scratch:` 那幾行；沒寫的，主導跑測試前清掉 `AOS_*`、`AOS9_*`。

## 放在哪

| 東西 | 位置 | 誰寫 |
|---|---|---|
| 員工的夾＝它的 cwd | `ROOT/persist/<kernel>/<部門>/<名字>/` | 腳本建；之後歸員工 |
| └ `notes.md` | L1 小筆記本：開頭三行 `who I am:`（含這隻的根的真路徑）／`who I report to:`（上層的根）／`what I am doing now:`，再兩行寫自己的夾與 `cabinet/`；上限 2 KB，超過把舊的搬進 cabinet | 腳本只在沒有時寫初值，**已有就不碰** |
| └ `cabinet/` | L2 小櫃子：一件事一個檔、檔名英文 | 員工 |
| └ `status` | 一行：我是誰、歸誰管、現在在做什麼（`cat` 就看懂） | 腳本寫初值（沒有時），之後員工 |
| 員工自己的範本夾 | `RUN/src/<部門>-<名字>/`（kernel `main`）、`RUN/src-<kernel>/<部門>-<名字>/`（其他 kernel；照現有 `run/src`、`run/src-alt` 的慣例） | 腳本；每次 `new` 重做 |
| 範本的來歷 | 範本旁的 `<範本夾>.from`（`aos9-switch` 的格式）與 `<範本夾>.hire`（一行 JSON） | 腳本 |
| 連線帳 | `ROOT/persist/<kernel>/slots.jsonl` | 腳本；之後子 agent 的 hook 也寫 |

proc id＝範本夾的名字 `<部門>-<名字>`，根是 `<上層>/kernel/procs/<部門>-<名字>`（kernel 的 `new_id` 照範本夾名取，撞名才加 `-2`；撞名腳本先擋了）。`new` 時就把這個根當真路徑寫進 notes.md、status 與 system；`--go` 後 kernel 給的根若不同，改寫這次新建的那幾個檔與範本並印 warning。

範本夾的內容：eca 型從 `ROOT/home/src/eca-claude` 抄（`.exec`、`.aosm`、`meta.json`、`agent/`、`eca/` 照舊），fsm 型從 `ROOT/home/src/alice` 抄（拿掉示範工具、測試用的 `before_tool` hook、`eca/` 與 kernel，掛 base 十支）。所有連結與 `agent/llm` 第一個字都改成經 `ROOT/home` 的絕對路徑（跟 `aos9-switch templates` 一樣），換版只換 `ROOT/home` 連結就跟著走。改三處：`agent/system.md`（五段）、`notes_path`（員工夾裡 notes.md 的絕對路徑）、`agent/llm`（有 `--model` 加在後面；`--llm` 給整行）。

### `.from` 與 `.hire`

範本旁兩個小檔：`<範本夾>.from` 照 `aos9-switch mark` 的格式（eca 型兩行 `from eca-claude`、`notes <notes.md 的絕對路徑>`；fsm 型只有 `from alice`，因為 alice 沒有 `notes_path`，記了筆記 `templates` 會拒絕），`<範本夾>.hire` 是一行 JSON，記這次給的全部參數（`at`、`from`、`home`、`kind`、`block`、`sub_max`、`model`、`llm`、`kernel`、`under`、`dept`、`name`、`boss`、`peers`、`repo`、`root`、`job`、`cwd`、`notes`）。

寫 `.from` 是因為 `aos9-switch templates` 對「有 `.exec`、沒 `.from`」的範本會報 error、退 1，`all` 就停在重起之前。代價：換版時 `templates` 會照 `.from` 從 home 重抄，員工的範本變回通用的（五段 prompt 與 `--model` 不見，fsm 變回 alice）。**跑著或停著的員工不受影響**：agent 的 system、llm、工具、hook 存在它自己根底下的 `agent/save.json`，再起來時蓋過範本（`test-hire.sh` 第 6 節驗過）；只有 fsm 型再起來時照範本的 meta 帶擴充，會多帶 kernel。換版後要把範本做回來，用 `.hire` 裡的參數再跑一次 `new`（不帶 `--go`；它在跑也行，只重做範本與夾，不動那隻）。

## slots.jsonl

一行一個 JSON，只追加、不改舊行：

    {"at": "2026-12-12T05:29:23Z", "root": "<上層>/kernel/procs/think-rec", "kind": "eca", "block": "simple", "model": "haiku",
     "dept": "think", "name": "rec", "kernel": "main", "by": "shell", "state": "hired"}

- `kind`：`eca`、`fsm`；之後子 agent 的 hook 寫 `subagent`。`block`：`simple`、`normal`（`new` 寫的行才有）。`by`：`$AOS_AGENT_SELF`，殼裡叫的寫 `shell`。
- `state`：`hired`（`new`）、`parked`（`park`）、`closed`（`fire`）。同一個 `root` 以最後一行為準；不是 `closed` 的算「開著」（`parked` 也算）。
- 不帶 `--go` 時 `root` 是將來的根；`--go` 寫的是 kernel 真的回的根。同一個根已經開著時，再 `new` 不多寫一行。
- 只記不擋：`--limit N` 超過時印一行 warning，照樣做。

## 用法

```sh
H=~/aos9/home/bin/aos9-hire                  # 裝好的那份（從 repo 跑也行：~/repo/aos/proto9/install/aos9-hire）
# 起 thinking 部門的記錄員，掛在 main 的 repo-aos 底下，上層是窗口 main/main，兩個窗口當 peer（先不起，看一眼再起）
# （窗口的根照公司手冊 ~/aos9/persist/company/handbook/README.md：<機器的 kernel>/kernel/procs/repo-aos/kernel/procs/main；--peer 的根寫 $HOME，不寫 ~）
M=$HOME/aos9/run/main/kernel/procs/repo-aos; A=$HOME/aos9/run/alt/kernel/procs/repo-aos
$H --repo ~/repo/aos new --kernel main --under $M --dept thinking --name recorder \
   --model haiku --job ~/repo/aos/proto9/install/hire/job-recorder.md --boss $M/kernel/procs/main \
   --peer main/main=$M/kernel/procs/main --peer alt/main=$A/kernel/procs/main
$H new …同上… --go                            # 真的起：印 proc id 與根
$H slots                                      # 每個帳上開著幾條、逐行列
$H park ~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/thinking-recorder   # 整理筆記、壓縮、留著
$H fire ~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/thinking-recorder   # 整理筆記、停掉
# 開發組的實作主導（普通積木、opus），上層是窗口 main/main；子 agent 同時最多 3 隻（預設，可省）
$H --repo ~/repo/aos new --kernel main --under $M --dept dev --name lead --block normal --sub-max 3 \
   --model opus --job ~/repo/aos/proto9/install/hire/job-dev-lead.md --boss $M/kernel/procs/main --go
```

`--root`、`--run` 可以指到暫存根（測試用）；`--dry-run` 什麼都不寫，逐樣列出會寫的檔（員工夾三樣、範本、`agent/system.md`、`notes_path`、`agent/llm`、`.from`、`.hire`、連線帳那行）。名字、部門、kernel 名只准英數與 `-`、`_`，而且要英數開頭（`-` 開頭會被當成選項；`_` 開頭在這個 repo 慣例是索引、隱藏用的名字，一併擋）。

repo（寫進 prompt 的 `{{REPO}}`）：`--repo`，再來 `AOS9_REPO`；都沒給時，腳本所在處是 git 工作樹就用它；不是（從裝出來的 home 跑）而 `~/repo/aos` 在，就用它並印 `note: aos9-hire: repo not given, using …`；都沒有就 error 退 2。`new` 一律印一行 `aos9-hire: repo: <路徑> (<從哪來>)`。錯誤行跟 `aos9-switch`、`aos9-up` 一樣印在 stdout。

`--under` 是一隻 agent、還不是 kernel 時，腳本不替它 `ext add kernel`，印 error 退 2：先 `aos req <它> ext add kernel`（`$AOS_HOME/doc/agent.md`「An agent under you」）。

**模型分級**（董事長 12-12 第 456 段；`--model` 照舊由人給，腳本不寫死）：

| 用途 | 聰明 | 普通 | 笨 |
|---|---|---|---|
| 寫程式 | fable | opus | sonnet |
| 記錄、查詢 | fable | sonnet | haiku |

記錄員是記錄查詢的「笨」那一級，所以例子用 `--model haiku`；實作主導是寫程式的「普通」那一級，用 `--model opus`，它派的子 agent 是「笨」那一級 sonnet。

## 收尾：park 與 fire

- `park <根> [--timeout S]`：對它 `agent ask --queue`（排在它手上那輪之後）一句固定的英文：把進度整理進 notes.md（2 KB 內）與 cabinet/、status 改成 idle, waiting、回一行 done。回了以後：fsm 型接著 `agent compact`（沒掛 compact 擴充就 warning 跳過）；eca 型**不從外面壓**，印一行 `compact it yourself: …`——畫面開著時投 `/compact` 會被 eca-a2a 第 8 條擋下、那輪卡住（洞 188），所以請人進畫面自己打 `/compact`。帳上加一行 `parked`。不停那隻 proc。沒在跑、沒答：error，不記 parked。
- `fire <根> [--no-notes] [--timeout S]`：先做同樣的整理（`--no-notes` 跳過；沒答只印 warning，照樣停），再對它的 kernel `kernel kill <id>`，帳上加一行 `closed`。沒在跑的只記帳。
- **fire 不刪任何東西**：員工夾（notes.md、cabinet/、status）與範本夾都留著。之後同名 `new --go` 就是把同一個人請回來：kernel 名單裡還有那隻（stopped），腳本改用 `kernel start <id>`，對話、信、system 與 llm 都是原來那份，筆記不被覆蓋。
- 真的要清掉：停了以後，人自己刪這兩個夾（加上範本旁的 `.from`、`.hire`）：`ROOT/persist/<kernel>/<部門>/<名字>/`、`RUN/src[-<kernel>]/<部門>-<名字>/`；kernel 名單那筆用 `aos req <上層> kernel rm <id>`。腳本不刪。

## 已知限制

- **信任**：eca 的 cwd 在 `ROOT/persist/…`，Claude Code 沒信任過那個夾時，第一次開畫面會停在信任詢問（洞 176、185），答之前畫面裡的 hook 不跑、外面的話投不進去。`-p` 那條路（沒開畫面時）不問。腳本不寫任何帳號設定；要人做的一步：用那個 kernel 的帳號，在 `ROOT/persist`（或 `ROOT/persist/<kernel>`）開一次 Claude Code 答「信任」——底下的夾跟著信任（`eca.sh` 記過 `/tmp` 底下同樣的情形）；或第一次 `aos exec <根>/eca open -a` 時答一次。
- **compact 後先讀 notes.md**：cwd 不在 repo，repo 的 `CLAUDE.md` 與 `.claude/settings.json`（壓縮後重讀）都不載入；現在只靠 system 第 4 段那句話（system 是 `--append-system-prompt` 帶進去的，壓縮後還在）。
- **eca 從外面壓不了**（見上面 park）。
- 員工的範本每次 `new` 都重做，但已經起過的那隻（包括 fire 後請回來的）用的是它自己存下的 system 與 llm，不會跟著範本換；要換用 `aos req <根> agent system set`、`agent llm set`。
- 換版的 `aos9-switch templates` 會把員工範本重抄成通用的（見上面「`.from` 與 `.hire`」）。
- `--under` 不在跑時（沒給 `--go`）改讀它的 `kernel/registry.json` 判斷撞名；`--go` 一定要它在跑。
- 只記不擋：連線數超過只印 warning；namespace 沒做，「不碰別人的夾」只靠 prompt（fsm 的 `write_file` 只准寫 cwd 底下是唯一有程式擋的）。
- 裝出來的 home 裡在 `lib/aos9/aos9-hire`、`lib/aos9/hire/`（`bin/aos9-hire` 連過去）；它照自己的真實位置找 `hire/`。
