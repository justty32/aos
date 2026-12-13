aos9-hire 用的範本片段與說明：在一個 aos9 根底下起一隻「簡單積木」或「普通積木」員工（自己的工位、自己的範本、職務 prompt、連線帳一行），與換人坐、繼承、搬工位。

# proto9/install/hire：起一隻員工

← [proto9/install](../README.md)｜腳本：[aos9-hire](../aos9-hire)（`aos9-hire -h` 有全文）｜測試：[test-hire.sh](../test-hire.sh)

12-12 第 453 段「第一段成果」第 3 步（線 alt-hire-1212）。不改規範：`kernel exec` 只收 `--cwd` 一個參數，所以在 exec 之前，用這支腳本把這隻員工自己的範本夾與它的夾備好。

**員工不是預設常駐**（董事長 12-12 第 456 段）：常駐的只有兩個窗口；其他員工有活才起（`new --go`），做完若留著更順更省就 `park`（整理筆記、壓縮、留著待命），不要了就 `fire`（整理筆記後停掉），對話太長或快取冷了就 `reseat`（同一個工位換一段新對話）。

名詞（定了不改）：**工位 desk**＝員工的本體，一個夾（notes.md、cabinet/、status、occupant.json）；**現任 occupant**＝坐在工位上的那段對話（一個 proc）；**公用櫃 shared**＝部門的一格；**臨時工 temp**＝沒有工位的。做法頁：`~/aos9/persist/company/tasks/003-desk/plan.md`。

## 這夾的檔

- `system-simple.md`：職務 prompt 的五段（你是誰與上層／職務／收發信與回報／記憶／不准做的），帶 `{{…}}` 佔位字，第一行是說明、拼的時候拿掉；2.5 KB 內、短句、祈使句。收發信段有看信、回 DONE、回 BLOCKED 各一行可照抄的工具呼叫；工具名依 `--kind` 代進（eca 型是 Claude Code，agent 的工具經 aos-mcp 掛成 `mcp__aos__mail_show` 這種名字；fsm 型直接叫 `mail_show`），所以展開後的 prompt 只講一種。「被叫收尾」只整理自己的 notes.md、cabinet/、status，把 `/tmp/aos9-<kernel>-<部門>-<名字>/` 裡還要的**複製**到 `~/aos9/scratch/` 同名夾（實際路徑是 `ROOT/scratch/aos9-…`，由腳本填；simple 版寫明那是工位、公用櫃與自己的 /tmp 夾以外唯一可寫的地方）並在 notes.md 記一行，回 done，不停也不重起任何東西，停不停由上層決定。兩份都有公用櫃一句（`{{SHARED}}/` 絕對路徑、可讀可寫，別的工位不碰；跨部門的經上層）與暫存檔一句（`Temporary files go in {{TMP}}/ (make it); nowhere else in /tmp.`）。simple 版 Never 段：不讀、不寫、不對別的 agent 的工位或根下指令（找別人只用信）；repo 唯讀，要改就寫信向上層說明。12-12 品管帽以「haiku 會怎麼讀」改字（線 alt-desk-1212b）。
- `system-normal.md`：普通積木（`--block normal`，也是 `--block product-lead` 的底）的五段，段名與佔位字同上，3.75 KB 內（12-12 為公用櫃與 /tmp 兩句從 3.25 KB 放寬到 3.5；12-13 加 must-carry 一句與六個 `[[key]]` 記號再放到 3.75；simple 同理 2.5→2.75 KB）、寫給 opus 讀。下面說的「子 agent 用 sonnet」「不 commit」「不寄他的信箱」是**預設**，崗位的旋鈕可以換掉那一句（見「崗位的例外」）。差別：一件任務書一件活；只改任務書列出的檔（要多碰先寄信問上層），不 commit、不 git add、不 push、不刪檔，改動留在 repo 的工作樹，改完回報、上層用 `git diff` 讀過後交件；可以開 Claude 子 agent（Agent 工具、`model` 給 sonnet、不帶 `run_in_background`，一則訊息裡多個呼叫並行；同時最多 `{{SUBMAX}}` 隻，派一批之前在 `status` 寫 `subagents: N running`、回來後寫 `subagents: 0`），子 agent 的任務書要寫只改哪些檔、測試只在暫存夾跑、不碰 `{{ROOT}}`、不 commit；不碰 `{{ROOT}}`（自己的工位、`{{SHARED}}/`、信件工具與 `{{ROOT}}/scratch/` 底下自己的暫存夾除外），測試只在那個暫存夾跑（`~/aos9/scratch/…`）。**它平常沒開畫面（上層開了畫面例外）、走 `claude -p` 一輪一輪跑，一輪結束時還在背景的東西會被停掉或把這一輪卡住**（alt/main 12-12 實測；品管帽讀程式：正常結束不殺，但背景握著輸出管線會卡到逾時），所以子 agent 與測試一律前景、同一輪等全部回來；**每個 Bash 呼叫都給 timeout 參數（最多 600000 ms，Claude Code 的上限）**，一套要在十分鐘內跑完，跑不完的分節跑。同一封信可能送兩次（被切斷的那輪重送）：先看 notes.md、能改的檔的 `git status`／`git diff`、寄件匣，做完了只補寄回覆；每做完一步把進度寫進 notes.md，被切斷後記下哪些沒做完再接著做。`status` 一行的格式寫定：`<部門>/<名字>, reports to <上層>; now: <在做什麼>; subagents: <N> running`。多一行「問上層」的寄信例子（REQUEST，答案以新信回來）。
- `system-fsm.md`：fsm 型（`--kind fsm`）自己的一份（12-13 線 main-hire-1213；以前 fsm 也用 `system-simple.md`，裡面叫它寫 `/tmp`、scratch、公用櫃，提 Claude 子 agent、畫面，fsm 一樣都做不到）。五段、段名同上、2 KB 內、比 simple 短：明寫它沒有殼、不下指令、只靠工具；`write_file` 只寫得進自己的工位（給相對路徑）；notes.md、cabinet/、status 都用相對路徑；收尾只整理 notes.md 與 status。不提 `/tmp`、scratch、公用櫃、子 agent、畫面、`$AOS_AGENT_SELF`（`test-hire.sh` 11.10 驗）。
- `must-carry.md`、`must-carry.zh.md`：派工時**每張任務書開頭原樣帶的幾條**（12-13 事故後定的，出處：品管帽最後一節「造危險輸入與下指令的三條」與 arc 主導任務書「每一張…都要帶這幾條」的通用部分）：每個 Bash 先 cd 到自己的暫存夾、不在 repo 裡或它的上層下指令；危險內容用寫檔工具寫；逾時或移到背景的呼叫查還活不活；每個 Bash 先清 `AOS*` 與 Claude Code 的幾個環境變數；只停自己記了 pid 的、不 pkill／killall、不 push、暫存夾外不刪。`aos9-hire must-carry` 印英文那份、`--zh` 印中文那份（都去掉第一行說明），寫任務書的人或工具**用貼的、不用抄的**（今天三張人寫的任務書各漏一條，都是抄的時候漏的）。產品自己的規矩（例如 arc 的「只用 CPU」「做完寫空檔 DONE」）不在這裡，照舊寫在該產品的任務書。simple、normal 的系統字各有一句「你派的子 agent 的任務書開頭原樣帶 `{{MUSTCARRY}}` 的內容」。
- `job-dev-lead.md`：職務範例，開發組的實作主導（普通積木、opus），寫成編號步驟，每做完一步把進度寫進 notes.md（哪一步做完、哪些檔改好了、派過哪些子 agent），重送的同一封信才接得上：讀任務書（六欄，見下面「兩種積木怎麼選」；手上已有一件沒做完的，回 BLOCKED「busy with letter <n>」）→ 缺欄回 BLOCKED → 記進 notes.md 第三行與 `status` → 讀規劃頁與要改的檔 → 不清楚的寄信問上層、不猜，問了就把待答的題記進 notes.md、什麼都不留著跑地結束這一輪，等答案的信來再接 → 分工（自己做或派子 agent，模型照系統字那句：預設 sonnet，`--sub-model` 可換；12-13 起職務裡不再自己寫 sonnet）→ 改 → 加測試 → 在 `scratch:` 的 `git archive` 副本蓋上改動，清掉 `AOS_*`、`AOS9_*`（任務書另有說的照任務書），只跑 `tests:` 列的套或節（0 FAIL、不低於基準）；整套 `run.sh`（約 10 分鐘上下）不由主導跑，由上層另派品管帽跑 → 沒有東西還在跑時回 DONE（改了哪些檔各一句、各套數字、`done-when:` 逐項回答、沒做或拿不準的、開了幾隻子 agent；300 字內）。
- `job-chore.md`：職務範例，fsm 型（普通 agent、沒有殼）的雜活工，給 luna 這種弱模型照做的編號步驟（12-13 線 main-fsm-1213；1.7 KB，比 job-recorder 短）：一封信一件活，信的 text 三行 `task:`／`input:`／`output:`（輸入、輸出都在自己的工位裡）→ 讀信 → 缺欄回 BLOCKED → 用 read_file／list_dir 讀 → 自己做（數的要再數一次）→ 分不出來的放進 `unclear`、整件分不出來或要用沒有的東西（指令、網路、工位外的檔）回 BLOCKED，不准猜 → write_file 寫結果 → 回 DONE「done: <輸出檔>」→ notes.md 加一行。只用出廠十支工具（`tool/base`），寫檔只在工位（write_file 本身就只准寫 cwd 底下）。怎麼起、交活、看結果與 token、收掉：[fsm-chore.md](fsm-chore.md)。
- `fsm-chore.md`：一頁說明「怎麼起一隻 luna 雜活工」（12-13）。
- `job-recorder.md`：職務範例，thinking 部門的記錄員，寫成給 haiku 照做的編號步驟：窗口來信的欄位（when／where／context／quote／reading／expect）→ 用寫檔工具寫 `quote.json`（不經殼，原話裡的引號、`$`、反斜線不會被吃掉）→ `quotes append < quote.json` → 回段號給寄件人、另一個窗口與上層。要殼跑 `quotes`，所以是 eca 型的職務（fsm 型沒有殼）。system 說 repo 唯讀，職務另寫明 `quotes append` 是它改 repo 的唯一一條路；notes.md 只留 `last appended` 那行與必要的幾行，不記流水帳（12-12 真模型試時它開始每封信加一行 Log）。

`--job` 檔的全文放進第 2 段，跟其他段一起代換佔位字：`{{SUBMAX}}`（`--sub-max`，1～5，預設 3）、`{{REPO}}`（repo 的絕對路徑）、`{{SELF}}`（這隻的根，new 時算好的真路徑）、`{{BOSS}}`、`{{DESK}}`（工位；舊名 `{{FOLDER}}` 照收）、`{{TMP}}`（`/tmp/aos9-<kernel>-<部門>-<名字>`）、`{{SCRATCH}}`（`ROOT/scratch/aos9-<kernel>-<部門>-<名字>`）、`{{NOTES}}`、`{{SHARED}}`（部門公用櫃的絕對路徑 `RUN/<kernel>/desks/<部門>/shared`：`../shared/` 一 cd 就錯，12-12 改）、`{{ROOT}}`、`{{USERBOX}}`、`{{PEERS}}`（`--peer 名字=根` 每個一行「名字: 根」，沒給是 `(none given)`）、`{{MAIL_LS}}`／`{{MAIL_SHOW}}`／`{{MAIL_SEND}}`（依 `--kind` 的信件工具名）、`{{NAME}}`、`{{DEPT}}`、`{{KERNEL}}`、`{{KIND}}`、`{{BLOCK}}`（`simple`／`normal`／`product-lead`）、`{{COMMIT}}`（`--commit` 的 repo，沒有時是 `(none: you commit nowhere)`）、`{{MUSTCARRY}}`（`must-carry.md` 的路徑：裝出來的 home 有它就寫經 `ROOT/home` 的那條，從 repo 跑還是從 home 跑寫出來都一樣，換版時 remake 才不會判成「變了」）。不認得的 `{{…}}` 原樣留著並印 warning；職務檔用了 `{{PEERS}}` 卻沒給 `--peer` 也印 warning。單獨一行的 `{{FRESH}}`：帶 `--fresh-each` 時換成「You do not remember earlier letters: notes.md is your only memory. Read it first, write it last.」，沒帶就整行拿掉。

## 兩種積木怎麼選

董事長 12-12 第 447 段：簡單積木＝笨模型＋腳本工具；普通積木＝普通模型帶幾個笨模型。`--block` 選哪一種，預設 `simple`（不給就跟以前一樣）。第三種 `product-lead`（12-13）是 normal 加一組預設的旋鈕，給產品公司的主導，見下面「崗位的例外」。fsm 不管 `--block`，一律用自己那份 `system-fsm.md`（`--block` 只能是 simple）。

| | `--block simple` | `--block normal` |
|---|---|---|
| 適合 | 一件固定的活，靠腳本、工具照步驟做完（例：記錄員） | 一件要想、要拆的活，自己帶幾隻子 agent 做完（例：開發組的實作主導） |
| 模型 | 笨的那級（haiku、sonnet） | 普通那級（opus、sonnet）；子 agent 用 sonnet |
| repo | 唯讀；要改的交給上層 | 只改任務書 `files:` 列的檔；不 commit，上層讀 diff 後交件 |
| 子 agent | 開之前先問上層 | 自己開，同時最多 `--sub-max`（1～5，預設 3）隻，前景派、同一輪等回來 |
| `--kind` | `eca` 或 `fsm` | 只能 `eca`（`fsm` 沒有殼也沒有 Claude 子 agent；給了退 2） |

其餘機制兩種一樣：工位、notes.md、cabinet/、status、occupant.json、範本夾、`.from`、`.hire`、`slots.jsonl`、park、fire、reseat。`.hire` 與帳上那行多記 `block`（`.hire` 另記 `sub_max`；`--block simple` 帶了 `--sub-max` 也照記，另印一行 `note:` 說用不到）；notes.md 第一行寫「a simple …」或「a normal … employee」。子 agent 的連線帳要等 hook 寫（還沒有），現在靠員工自己在 `status` 記幾隻在跑。

**任務書六欄**（給普通積木的 REQUEST 信，text 一欄一行 `key: value`；`files:`、`tests:` 可以往下多行，每行 `- ` 開頭）：

| 欄 | 寫什麼 |
|---|---|
| `goal:` | 做完時要成立的事 |
| `plan:` | 規劃頁的絕對路徑 |
| `files:` | 可以改的檔（repo 裡的路徑）；別的不碰 |
| `tests:` | 要跑哪幾套（或哪幾節）與各套的基準數字，例 `- proto9/install/test-hire.sh 49/0`；**只列十分鐘內跑得完的套或節**（主導每個 Bash 呼叫最多 600 秒）。`proto9/experiments/agent-1207/run.sh` 沒有只跑某幾節的用法（各節共用狀態、照順序 source，單跑一節跑不起來），一整套約 10 分鐘上下，不列進來，由上層另派品管帽跑 |
| `scratch:` | 暫存夾，`~/aos9/scratch/` 底下 |
| `done-when:` | 上層驗收看什麼 |

缺一欄或空的，它回 BLOCKED「work order lacks: …」。環境（PATH、`LC_ALL` 等）照品管帽子的寫法寫進 `tests:` 或 `scratch:` 那幾行；沒寫的，主導跑測試前清掉 `AOS_*`、`AOS9_*`。

## 崗位的例外：旋鈕（12-13，線 main-hire-1213）

**為什麼**：12-13 第二個產品（arc 公司）的主導撞到三次「系統字跟任務書打架，員工聽系統字的」：系統字說子 agent 一律 sonnet（任務書說解題的用 opus）、不准寄董事長的信箱（老闆另外同意為它開了窄口）、不准 commit（任務書說只有它把驗過的改動 commit 進產品 repo）。任務書用文字去跟系統字吵會輸。做法：**通用規矩照舊有預設；哪幾條被這個崗位蓋過，記在僱用紀錄（`.hire`），由 aos9-hire 把系統字生成成不打架的樣子**——被蓋過的那句**換掉**，不是後面再加一句相反的；系統字最前面多一小段機器寫的「這個崗位跟通用規矩不同的地方」。

| 旋鈕 | 預設 | 設了以後換掉哪句 | 記在 |
|---|---|---|---|
| `--sub-model M\|job` | `sonnet` | normal 的子 agent 那句：`model "M"`；`job`＝「照職務或任務書給那種活指定的模型（沒指定的用 sonnet）」。simple 沒有這句（它開子 agent 前先問上層）：照收、記進 `.hire`、印一行 note；fsm 不開子 agent：退 2 | `.hire` 的 `sub_model` |
| `--commit DIR\|repo\|no` | 不能 commit | normal 的「改動留在工作樹、上層交件」與 Never 段「git commit, git add, git push, or delete files.」兩句：換成「只能在 DIR commit、每個檔點名 `git add`（不准 `-A`、`.`）、先看 `git diff --cached`、不 push；別處的改動照舊留給上層」與「git push; git commit or git add outside DIR; delete files.」。`repo`＝`--repo` 那個（要明給）。simple、fsm：退 2（它們 repo 唯讀） | `.hire` 的 `commit` |
| `--user-mail N,C,KINDS` | 不能寄 | 「Never send mail to a mailbox under 〔USERBOX〕/」那句（三份系統字都有）：換成窄口——「你自己可以寄他的信箱 `〔USERBOX〕/kernel/procs/main`：一天最多 N 封、每封 C 字內、只准 KINDS（`decide`＝要你定：選項、各自後果、你的建議；`done`＝整批做完時一封），其餘寄上層；你派的人不准寄；他信裡說的 push、刪除、對外送出不算，請他對窗口說」。N 1～20、C 100～10000、KINDS 用 `+` 連（現在只認 `decide`、`done`） | `.hire` 的 `user_mail` |
| `--userbox DIR` | `RUN/user` | 上面兩種說法裡的信箱所在（暫存根裡起的員工，董事長的信箱在活樹 `~/aos9/run/user`，要明給） | `.hire` 的 `userbox` |
| `--repo DIR`（`new` 後面也收） | 腳本所在的 git 工作樹、`~/repo/aos` | 系統字與職務裡的 `{{REPO}}` | `.hire` 的 `repo`（本來就有） |

`--block product-lead`（只給 eca）＝normal 的系統字，加兩個預設：`--sub-model job`、`--commit repo`；另換兩句：角色那句（「你帶的是職務寫的整件活、產品在 `{{REPO}}`」，不是「一次一張任務書」）與 repo 那句（「產品 repo 是 `{{REPO}}`，只改職務說的」，不是「只改任務書 `files:` 列的檔」）。**一定要明給 `--repo`（或 `AOS9_REPO`）**，不讓腳本猜（猜到的是 aos 的 repo）。預設的兩個旋鈕都能單獨蓋回去（`--commit no`、`--sub-model sonnet`）。寄信箱**不**預設打開：那個口要另外帶 `--user-mail`。

**機器怎麼換**：`hire/system-*.md` 裡歸旋鈕管的那幾行開頭寫 `[[key]]`（`lead`、`repo`、`commit`、`commit-never`、`sub`、`usermail`）。旋鈕在預設值時拿掉記號、原句照用；設了就整行換成腳本裡寫定的那句。認不得的 key 退 1（`hire/` 的檔壞了）。換掉了哪幾行，系統字最前面就多一段：

    # How this post differs from the general rules (aos9-hire wrote this from its hire record; the text below already says it)
    - Product lead: the product is /home/u/repo/arcagi; your job is the whole work, not one work order.
    - Subagents: the model your job names for each kind of work.
    - Commits: you may commit in /home/u/repo/arcagi, only there, each file named; no push.
    - The person's mailbox: you may write to it, at most 3 a day, under 1000 characters, kinds: decide, done.

沒有例外就沒有這段，系統字跟以前一樣（只多 must-carry 那一句）。`new` 一律印一行 `aos9-hire: exceptions to the general rules: <…>`（沒有就 `none`）；帳上 `hired` 那行多一欄 `exceptions`（例 `["sub-model opus", "commit /home/u/repo/arcagi"]`；沒有例外不寫這欄）。

**不會掉**：旋鈕記在 `.hire`，`remake`（換版時 `aos9-switch templates` 叫的）、`reseat --model`（照 `.hire` 重做範本再 `agent system set`）、`move-desk` 都照 `.hire` 重生系統字；`reseat` 那行帳照抄上一行的 `exceptions`。12-13 以前的 `.hire` 沒有這幾欄：照預設讀（product-lead 的照它的預設）。同名再 `new` 時帳上已有開著的那行、不再多寫一行，所以改了旋鈕以 `.hire` 為準（帳上那行是起的時候的）。

**還是只靠 prompt**：一天幾封、幾個字、「只在 DIR commit」都沒有程式擋（跟「別人的工位不碰」一樣，namespace 沒做）。

### 例子：產品公司的主導怎麼起

arc 公司（產品 `~/repo/arcagi`）的主導：opus 的 eca、子 agent 照任務書（解題 opus、品管 sonnet）、只在 arcagi commit、老闆另外同意的窄口（一天 3 封、千字、只准「要你定」「做完了」）。公司起在暫存根 `~/aos9/scratch/arc` 時，董事長的信箱在活樹，所以 `--userbox` 要明給：

```sh
H=~/repo/aos/proto9/install/aos9-hire        # 或那個根裝好的 bin/aos9-hire
R=~/aos9/scratch/arc; U=$R/run/main; ALT=$HOME/aos9/run/alt/kernel/procs/repo-aos/kernel/procs/main
$H --root $R new --kernel main --under $U --dept arcagi --name lead \
   --block product-lead --repo ~/repo/arcagi --model opus \
   --user-mail 3,1000,decide+done --userbox $HOME/aos9/run/user \
   --job ~/aos9/persist/company/tasks/008-second-product/lead-job.md --boss $ALT --peer alt/main=$ALT
# 先不帶 --go 看一眼 ROOT/conf/main/arcagi-lead/agent/system.md 的開頭那段，再帶 --go 起
```

任務書裡「蓋過系統字」的那幾段（子 agent 的模型、能不能 commit、寄信箱的條件）就可以拿掉，只留產品自己的規矩。派工時任務書開頭貼 `aos9-hire must-carry` 的輸出。

## 放在哪

| 東西 | 位置 | 誰寫 |
|---|---|---|
| 工位＝現任的 cwd | `RUN/<kernel>/desks/<部門>/<名字>/`（跟 proc 根 `RUN/<kernel>/kernel/procs/…` 並排，不在根裡面：`kernel rm --kill` 刪整個根時工位不跟著沒） | 腳本建；之後歸員工 |
| └ `notes.md` | L1 小筆記本：開頭三行 `who I am:`（含這隻的根的真路徑）／`who I report to:`（上層的根）／`what I am doing now:`，再兩行寫自己的夾與 `cabinet/`；上限 2 KB，超過把舊的搬進 cabinet | 腳本只在沒有時寫初值，**已有就不碰** |
| └ `cabinet/` | L2 小櫃子：一件事一個檔、檔名英文 | 員工 |
| └ `status` | 一行：我是誰、歸誰管、現在在做什麼（`cat` 就看懂） | 腳本寫初值（沒有時），之後員工 |
| └ `occupant.json` | 現任：`{"root": <proc 根>, "kind": eca\|fsm, "model": <模型或 null>, "since": <UTC ISO>, "state": "seated"\|"left"}`；fire 加 `"left": <UTC ISO>`。沒有這個檔＝空著（`new` 不帶 `--go` 時也是空著） | `new --go` 寫 seated、`fire` 改 left、`reseat` 更新 model 與 since、`move-desk` 寫 |
| 部門公用櫃 | `RUN/<kernel>/desks/<部門>/shared/`（system 裡用 `{{SHARED}}` 給絕對路徑）：同部門可讀可寫；別人的工位與根不碰（不讀不寫不下指令） | 開工位時順手建空夾，已有不動 |
| 員工自己的範本夾 | `ROOT/conf/<kernel>/<部門>-<名字>/`（12-13 晚的排法；還沒搬的樹裡已經在舊位置 `ROOT/src/<kernel>/…`、`RUN/src/…`〔main〕、`RUN/src-<kernel>/…` 的，照舊用那裡） | 腳本；每次 `new` 重做 |
| 範本的來歷 | 範本旁的 `<範本夾>.from`（`aos9-switch` 的格式）與 `<範本夾>.hire`（一行 JSON） | 腳本 |
| 連線帳 | `ROOT/persist/<kernel>/slots.jsonl` | 腳本；之後子 agent 的 hook 也寫 |

proc id＝範本夾的名字 `<部門>-<名字>`，根是 `<上層>/kernel/procs/<部門>-<名字>`（kernel 的 `new_id` 照範本夾名取，撞名才加 `-2`；撞名腳本先擋了）。`new` 時就把這個根當真路徑寫進 notes.md、status 與 system；`--go` 後 kernel 給的根若不同，改寫這次新建的那幾個檔與範本並印 warning。

舊位置 `ROOT/persist/<kernel>/<部門>/<名字>/` 還有工位（真的夾）、新位置沒有時，`new`／`hire`、`fire`、`reseat` 一律退 2，叫人先 `move-desk`（見下）。帳（`slots.jsonl`、`ledger.json`）留在 persist 不動。

範本夾的內容：eca 型從 `ROOT/home/src/eca-claude` 抄（`.exec`、`.aosm`、`meta.json`、`agent/`、`eca/` 照舊），fsm 型從 `ROOT/home/src/alice` 抄（拿掉示範工具、測試用的 `before_tool` hook、`eca/` 與 kernel，掛 base 十支）。所有連結與 `agent/llm` 第一個字都改成經 `ROOT/home` 的絕對路徑（跟 `aos9-switch templates` 一樣），換版只換 `ROOT/home` 連結就跟著走。改三處：`agent/system.md`（五段）、`notes_path`（工位裡 notes.md 的絕對路徑）、`agent/llm`（見下面「llm 行」；`--llm` 給整行，原樣用）。

### `.from` 與 `.hire`

範本旁兩個小檔：`<範本夾>.from` 照 `aos9-switch mark` 的格式（eca 型兩行 `from eca-claude`、`notes <notes.md 的絕對路徑>`；fsm 型只有 `from alice`，因為 alice 沒有 `notes_path`，記了筆記 `templates` 會拒絕），`<範本夾>.hire` 是一行 JSON，記這次給的全部參數（`at`、`from`、`home`、`kind`、`block`、`sub_max`、`model`、`llm`（做出來的那行）、`llm_given`（是不是 `--llm` 給的）、`tools`、`fresh_each`、`sub_model`、`commit`、`user_mail`、`userbox`（崗位的旋鈕，12-13）、`kernel`、`under`、`dept`、`name`、`boss`、`peers`、`repo`、`root`、`job`、`cwd`、`notes`，繼承時多 `inherited`；`remake` 後多 `remade`）。12-12 以前的 `.hire` 沒有 `tools`、`fresh_each`、`llm_given`：照常讀，當成「沒給 `--llm`、預設工具、不帶 `--fresh-each`」，`remake` 印一行 note。

寫 `.from` 是因為 `aos9-switch templates` 對「有 `.exec`、沒 `.from`」的範本會報 error、退 1，`all` 就停在重起之前。**換版時 `templates` 遇到旁邊有 `.hire` 的範本，不照 `.from` 從 home 重抄（那會變回通用的：五段 prompt、`--model` 不見，fsm 變回 alice；12-12 記錄員實際被蓋過），改叫新 home 的 `aos9-hire remake <範本> --from-home <新 home>`**：來自 hire 的部分（職務、模型、工具、`--fresh-each`、peers、上層）照 `.hire`，來自安裝版的部分（eca-claude／alice 的檔、`hire/` 的兩份 system、llm 行的底）用新的；舊的一份照樣留成 `.old-<時間>`。做不了（新 home 的 aos9-hire 沒有 remake、職務檔不見了、工位還在舊位置）就**原樣留著**並印一行 warning，不算錯。**跑著或停著的員工不受影響**：agent 的 system、llm、工具、hook 存在它自己根底下的 `agent/save.json`，再起來時蓋過範本（`test-hire.sh` 第 6 節驗過）。

## slots.jsonl

一行一個 JSON，只追加、不改舊行：

    {"at": "2026-12-12T05:29:23Z", "root": "<上層>/kernel/procs/think-rec", "kind": "eca", "block": "simple", "model": "haiku",
     "dept": "think", "name": "rec", "kernel": "main", "by": "shell", "state": "hired"}

- `kind`：`eca`、`fsm`；之後子 agent 的 hook 寫 `subagent`。`block`：`simple`、`normal`、`product-lead`（`new` 寫的行才有）。`exceptions`：崗位的旋鈕不在預設的那幾個（見「崗位的例外」；沒有就沒這欄）。`by`：`$AOS_AGENT_SELF`，殼裡叫的寫 `shell`。
- `state`：`hired`（`new`）、`parked`（`park`）、`reseated`（`reseat`）、`closed`（`fire`）。同一個 `root` 以最後一行為準；不是 `closed` 的算「開著」（`parked` 也算）。
- 不帶 `--go` 時 `root` 是將來的根；`--go` 寫的是 kernel 真的回的根。同一個根已經開著時，再 `new` 不多寫一行。
- 只記不擋：`--limit N` 超過時印一行 warning，照樣做。

## 用法

```sh
H=~/aos9/home/bin/aos9-hire                  # 裝好的那份（從 repo 跑也行：~/repo/aos/proto9/install/aos9-hire）
# 起 thinking 部門的記錄員，掛在 main 的 repo-aos 底下，上層是窗口 main/main，兩個窗口當 peer（先不起，看一眼再起）
# （窗口的根照公司手冊 ~/aos9/persist/company/handbook/README.md：<機器的 kernel>/kernel/procs/repo-aos/kernel/procs/main；--peer 的根寫 $HOME，不寫 ~）
M=$HOME/aos9/run/main/kernel/procs/repo-aos; A=$HOME/aos9/run/alt/kernel/procs/repo-aos
# 記錄員的活只要殼（跑 quotes）、讀檔、寫 quote.json：--tools Bash,Read,Write；每段原話互不相干：--fresh-each
$H --repo ~/repo/aos new --kernel main --under $M --dept thinking --name recorder \
   --model haiku --tools Bash,Read,Write --fresh-each \
   --job ~/repo/aos/proto9/install/hire/job-recorder.md --boss $M/kernel/procs/main \
   --peer main/main=$M/kernel/procs/main --peer alt/main=$A/kernel/procs/main
$H new …同上… --go                            # 真的起：印 proc id 與根
$H slots                                      # 每個帳上開著幾條、逐行列
$H park ~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/thinking-recorder   # 整理筆記、壓縮、留著
$H fire ~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/thinking-recorder   # 整理筆記、停掉
$H reseat main thinking/recorder              # 同一個工位換一段新對話（--model M 順便換模型）
$H move-desk main thinking/recorder           # 舊位置 persist/main/thinking/recorder/ 搬到 run/main/desks/（沒在跑才准）
# 繼承：新的記錄員開工位時抄舊記錄員的兩個檔（之後各改各的；要共用的放 ../shared/）
$H new … --dept thinking --name recorder2 --from thinking/recorder --take cabinet/quotes-howto.md,cabinet/pits.md
# 開發組的實作主導（普通積木、opus），上層是窗口 main/main；子 agent 同時最多 3 隻（預設，可省）
$H --repo ~/repo/aos new --kernel main --under $M --dept dev --name lead --block normal --sub-max 3 \
   --model opus --job ~/repo/aos/proto9/install/hire/job-dev-lead.md --boss $M/kernel/procs/main --go
```

`--root`、`--run` 可以指到暫存根（測試用）；`--dry-run` 什麼都不寫，逐樣列出會寫的檔（工位三樣與 shared/、範本、`agent/system.md`、`notes_path`、`agent/llm`、`.from`、`.hire`、連線帳那行）。名字、部門、kernel 名只准英數與 `-`、`_`，而且要英數開頭（`-` 開頭會被當成選項；`_` 開頭在這個 repo 慣例是索引、隱藏用的名字，一併擋），最長 64 字（整串比對，結尾帶換行也擋）；名字不准叫 `shared`（那是部門公用櫃）。`new`、`--from`、`reseat`、`move-desk`、`fire --kernel`、`slots --kernel` 都過同一個檢查，不合退 2、一行 `error:`。碰檔案系統的步驟（建工位、寫範本旁的 `.hire`／`.from`、帳、`occupant.json`、`move-desk` 的建夾／搬／留連結）寫不進去時也是一行 `error:`（說哪個路徑、動了什麼沒動什麼）、退 1，不噴 traceback。

repo（寫進 prompt 的 `{{REPO}}`）：`--repo`，再來 `AOS9_REPO`；都沒給時，腳本所在處是 git 工作樹就用它；不是（從裝出來的 home 跑）而 `~/repo/aos` 在，就用它並印 `note: aos9-hire: repo not given, using …`；都沒有就 error 退 2。`new` 一律印一行 `aos9-hire: repo: <路徑> (<從哪來>)`。錯誤行跟 `aos9-switch`、`aos9-up` 一樣印在 stdout。

`--under` 是一隻 agent、還不是 kernel 時，腳本不替它 `ext add kernel`，印 error 退 2：先 `aos req <它> ext add kernel`（`$AOS_HOME/doc/agent.md`「An agent under you」）。

**模型分級**（董事長 12-12 第 456 段；`--model` 照舊由人給，腳本不寫死）：

| 用途 | 聰明 | 普通 | 笨 |
|---|---|---|---|
| 寫程式 | fable | opus | sonnet |
| 記錄、查詢 | fable | sonnet | haiku |

記錄員是記錄查詢的「笨」那一級，所以例子用 `--model haiku`；實作主導是寫程式的「普通」那一級，用 `--model opus`，它派的子 agent 是「笨」那一級 sonnet。

## llm 行：砍固定開場（`--tools`、`--strict-mcp-config`）

`aos9-hire` 為 eca 做的 llm 行長這樣（`002-cache-usage/experiments.md`：內建工具與帳號掛的 MCP 佔了固定開場的大半，2.3 萬→0.4 萬是全拿掉的極端）：

    <ROOT/home>/lib/agent-1207/eca-llm claude [--fresh] --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write,Edit --model haiku

- `--strict-mcp-config`：只載 aos 給的 MCP（`eca-llm`／畫面都帶 `--mcp-config <根>/eca/mcp.json --allowedTools mcp__aos`，是 `ecalib.mcp_argv` 加的），不載帳號自己掛的。
- `--tools <清單>`（逗號分隔，不留空白）：只留這些內建工具；預設 `Bash,Read,Write,Edit`，`--block normal` 預設 `Bash,Read,Write,Edit,Glob,Grep,Agent`（它要開子 agent）。aos 的工具（`mcp__aos__…`）不受影響。記錄員用 `--tools Bash,Read,Write`（見上面例子）。名字不在已知內建工具名單（`Bash, Read, Write, Edit, Glob, Grep, Agent, WebFetch, WebSearch, NotebookEdit, TodoWrite`，加上 CLI 認的 `default`；`claude --help` 沒列名單）裡的印一行 warning、照收（CLI 以後會加新工具，不擋死）。
- 兩條路都帶到：沒畫面時 `eca-llm` 把 llm 行 CLI 名之後的旗標照原樣交給 `claude -p`；開畫面時 `agenteca` 用 `ecalib.split_llm` 拿同一組旗標起 tmux 裡的 `claude`（`eca-llm` 自己的 `--fresh`、`--no-a2a` 等不會交給 claude）。
- 只有 eca、而且不是 `--llm` 給整行時才加；`--tools` 配 `--kind fsm`、`--tools`／`--fresh-each` 配 `--llm` 退 2（自己寫進那一行）。

**fsm 的 llm 行**（12-13 線 main-fsm-1213，董事長第 568 段「先補齊再用 luna 試」）：`--kind fsm` 一定要說用哪個模型，三種寫法：

    --model chatgpt-gpt-luna        → <ROOT/home>/lib/agent-1207/llm/litellm --model chatgpt-gpt-luna   （本機 LiteLLM 代理）
    --model M --fresh-each          → 同上再加 --fresh（見下一節）
    --llm LINE                      → 整行照用
    --llm fake                      → alice 的假模型（測試用；印 warning）

三種都沒給：退 2，一行 `error:` 說這三種寫法（以前是一聲不吭接上假模型）。`--llm fake` 只給 fsm、不能配 `--model` 或 `--fresh-each`。代理上有哪些模型：`~/aos9/home/lib/agent-1207/llm/litellm --models`；模型名的白名單（預設 `chatgpt-`、`gpt-`、`deepseek-` 開頭）見原型 README 的「自己接真模型」。12-13 之前用 `--kind fsm --model M` 起的範本，llm 行是 `fake-llm --model M`；`remake`（換版時）會照 `.hire` 改成 litellm 那行。已經起過的那隻用自己存的 llm，換要 `aos req <根> agent llm set …`（`reseat --model` 對 fake-llm 那行只換 `--model`，不會換成 litellm）。
- 已經起過的那隻用的是它自己存下的 llm，改範本蓋不到；要它也換，對它本身 `aos req <根> agent llm set …`，或 `reseat`。**系統字（system）換不換得上要看它有沒有畫面**（12-13 實測）：沒畫面、一輪一輪的（fsm，或 eca 帶 `--fresh-each`）`agent system set` 下一輪就生效；有畫面的 eca 用 `--resume` 接同一段對話，系統字只在對話第一次開始時進去一次，`system set` 加重開畫面都**不會生效**，要 `reseat`（開一段新對話；工位與 notes.md、cabinet/ 留著）才換得上。員工已在跑時 `new`（不帶 `--go`）印的那行也是這樣說。

## 每封信一段新對話：`--fresh-each`

給「每件活彼此獨立」的職務（記錄員）。llm 行多 `eca-llm` 自己的 `--fresh`：**沒畫面那條路每一輪都開新對話**（`--session-id <新 id>`，不 `--resume`），歷史不累積、冷著叫醒也只重寫開場；`<根>/eca/session.json` 照樣記最新那一段的 id，所以之後開畫面會接上最後一輪。**畫面開著時**是同一個 CLI 連續對話（eca-a2a 投進畫面），這個旗標不管那條路。system 多一句「You do not remember earlier letters: notes.md is your only memory. Read it first, write it last.」——它記得的只有 notes.md，所以「上次記到第幾段」這類一定要寫進去（記錄員第 9 步已經這樣做）。別的職務預設照舊接續同一段對話。

**fsm 也有**（12-13 線 main-fsm-1213）：`--kind fsm --model M --fresh-each` 的 llm 行是 `litellm --model M --fresh`。litellm 帶 `--fresh` 時，只把「上一輪的答（帶 `ids` 的 assistant 那則，agent 第33條）之後」的 history 送給模型：每一輪都像新對話，system（含職務）照送，筆記靠 notes.md；agent 自己的 history 照樣全留（`agent history ls` 查得到），`agent compact` 回 0「nothing to compact」、`compact_auto` 略過。跟 eca 的 `--fresh` 一樣是「一輪」為單位：`mail_notify` 的 `[mail]` 那句不排隊，它忙著時來的信會併進手上那一輪（同一段），下一輪才是新的。為什麼不用現成的 `agent history rm`（reseat 用的）：要另掛 hook 在每封信來時先清、會跟 `[mail]` 那句搶先後，而且清掉就查不到它做過什麼；在 llm 這端少送就沒有這兩個問題，也跟 eca 的做法對等。沒帶 `--fresh-each` 的 fsm 照舊接續同一段對話。

## 收尾：park、fire、reseat

- `park <根> [--timeout S]`：對它 `agent ask --queue`（排在它手上那輪之後）一句固定的英文：把進度整理進 notes.md（2 KB 內）與 cabinet/、status 改成 idle, waiting、回一行 done。回了以後：fsm 型接著 `agent compact`（沒掛 compact 擴充就 warning 跳過）；eca 型**不從外面壓**，印一行 `compact it yourself: …`——畫面開著時投 `/compact` 會被 eca-a2a 第 8 條擋下、那輪卡住（洞 188），所以請人進畫面自己打 `/compact`。帳上加一行 `parked`。不停那隻 proc。沒在跑、沒答：error，不記 parked。
- `fire <根> [--no-notes] [--timeout S]`：先做同樣的整理（`--no-notes` 跳過；沒答只印 warning，照樣停），再對它的 kernel `kernel kill <id>`，帳上加一行 `closed`，`occupant.json` 改 `left`。沒在跑的只記帳。
- **fire 不刪任何東西**：工位（notes.md、cabinet/、status）與範本夾都留著。之後同名 `new --go` 就是把同一個人請回來：kernel 名單裡還有那隻（stopped），腳本改用 `kernel start <id>`，**對話**、信、system 與 llm 都是原來那份，筆記不被覆蓋。
- `reseat <kernel> <部門>/<名字> [--model M] [--no-notes] [--timeout S]`：**換人坐**——同一個工位、同一個 proc 根（信箱地址不變，別人不用改通訊錄），**換一段新對話**。跟「同名再 hire」的差別：再 hire＝把同一段對話請回來；reseat＝新的一段，只靠 notes.md 與 cabinet/ 接手。快取冷了、對話太長時，這比壓縮便宜；有畫面的 eca 要換系統字也只有這條路（`system set` 蓋不到接續中的對話），reseat 會換一段新對話、工位與 notes.md、cabinet/ 留著。步驟（每步印一行，前面是步驟號）：
  1. 在跑而且沒給 `--no-notes`：送跟 fire 同一段收尾的話，等它答完。沒答：停在這步、沒停它也沒換對話；但那段收尾的話若已被收進它的對話（印的原因會說 `the wrap-up is in its history (message mN)`，mN 是那段話的編號），它還留在現任的 history 裡、之後可能照樣回——所以不說「什麼都沒動」。
  2. 在跑：`kernel kill`。
  3. 拿掉 `<根>/eca/session.json`（下一輪就是新對話）。
  4. `kernel start`。
  5. `agent history rm 1-N`（信箱留著）、`cwd set <工位>`（搬過的工位從此記在它自己身上）、`agent system set`（範本現在的 system；給了 `--model` 先照 `.hire` 重做範本）、給了 `--model` 就 `agent llm set`（換掉 `--model`；範本的 llm 行蓋不到已起過的那隻，所以對它本身下；範本的 `agent/llm` 與 `.hire` 也一起改）。
  6. `agent say --queue -- "You are the new occupant of this desk: read notes.md and cabinet/ first."`。**順序**：停之前沒讀的信，在第 4 步起來時就先進來了（agent 起來時先收信），所以新現任的第一輪可能是那些舊信，這一句排在它們後面；印出來的那行也這樣說。要讓這句先到，reseat 之前先讓它把信讀完；腳本不另做（agent 沒有「先 say 再起」的路，選最簡單可靠的：照實說順序）。
  7. `occupant.json`（model、since、seated）、帳上一行 `reseated`。
  已 fire 的工位（`occupant.json` 是 `left` 或帳上最後一行 `closed`）不 reseat：退 2，請先 `new … --go`（同名就是同一個工位）把它請回來再 reseat。哪一步失敗印 `error: aos9-hire: reseat stopped at step N: <原因>. Done: <做完的>. To finish: <要下的指令>`，退 1。第 4 步起來之後、第 5 步之前有一小段時間：排著的信可能先跑一輪（新對話，但 history 還沒清）；eca 的 history 不交給 CLI，影響只在 fsm。
- `move-desk <kernel> <部門>/<名字>`：把舊位置 `ROOT/persist/<kernel>/<部門>/<名字>/` 搬到 `RUN/<kernel>/desks/<部門>/<名字>/`。在跑就退 2（先 `park` 讓它寫筆記，再 `aos req <上層> kernel kill <id>`；舊工位時 `fire` 是被擋的）。搬完：**舊位置留一個連到新位置的連結**、寫 `occupant.json`、建 `shared/`、照 `.hire` 重做範本（notes_path 指新位置），印下一步。為什麼留連結：kernel 名單裡那隻的 cwd 是 `kernel exec --cwd` 時給的舊路徑，kernel 沒有改它的指令；`kernel rm` 對 exec 起的 proc 只有 `--kill`（連根整個刪，對話與信箱都沒了），不能用。留了連結，`kernel start` 照常起得來，agent 起來時的 cwd 是 `getcwd()` 的真路徑＝新工位；之後 `reseat` 再 `cwd set <新工位>`（agent 自己存、再起時優先）。**kernel 名單還列著那隻時別刪那個連結。** Claude Code 的對話紀錄按 cwd 分夾，搬了很可能接不上舊對話（沒實測），所以搬家後接著 `reseat`。
- `remake <範本> [--from-home DIR]`：只照 `.hire` 重做範本（`aos9-switch templates` 用的；工位、帳、跑著的都不動）。
- 真的要清掉：停了以後，人自己刪這兩個夾（加上範本旁的 `.from`、`.hire`）：`RUN/<kernel>/desks/<部門>/<名字>/`、`ROOT/conf/<kernel>/<部門>-<名字>/`（以前的排法 `ROOT/src/<kernel>/…`、`RUN/src[-<kernel>]/<部門>-<名字>/`）；kernel 名單那筆用 `aos req <上層> kernel rm --kill <id>`（連根刪）。腳本不刪。**刪工位只有董事長說才做**，刪之前先收進 persist（做法頁第 4 節）。

## 繼承：`--from <部門>/<名字> --take <檔>[,<檔>…]|all`

開新工位時把同一個 kernel 底下另一個工位點名的檔抄過來：路徑相對來源工位，只准 `notes.md` 與 `cabinet/` 底下的檔；不准 `..`、絕對路徑、連結（路上任何一段是連結都不行）。`all`＝`notes.md` 加 `cabinet/` 底下每個檔。新工位已有同名檔：整個動作退 2，什麼都不抄。抄完新工位的 notes.md 加一行 `inherited from <部門>/<名字>: <檔名們>`；抄的是 `notes.md` 時，它接在新工位自己的開頭幾行（who I am…）與那一行後面，前面一行 `--- notes.md of <部門>/<名字>, as it was when inherited ---`；來源 notes.md 自己的 `who I am:`、`My desk:` 兩行不抄（那是來源工位的），其餘照抄。抄完 notes.md 超過 2 KB 時印一行 `note:` 提醒（不擋）。檔名帶逗號的檔沒辦法在 `--take` 點名（逗號是分隔），用 `all`。是複製不是連結：兩邊之後各改各的，來源工位不動。`.hire` 記 `inherited`。

## 已知限制

- **信任**：eca 的 cwd 是工位 `RUN/<kernel>/desks/…`，Claude Code 沒信任過那個夾時，第一次開畫面會停在信任詢問（洞 176、185），答之前畫面裡的 hook 不跑、外面的話投不進去。`-p` 那條路（沒開畫面時）不問。腳本不寫任何帳號設定；要人做的一步：用那個 kernel 的帳號，在 `RUN`（或 `RUN/<kernel>/desks`）開一次 Claude Code 答「信任」——底下的夾跟著信任（`eca.sh` 記過 `/tmp` 底下同樣的情形）；或第一次 `aos exec <根>/eca open -a` 時答一次。
- **compact 後先讀 notes.md**：cwd 不在 repo，repo 的 `CLAUDE.md` 與 `.claude/settings.json`（壓縮後重讀）都不載入；現在只靠 system 第 4 段那句話（system 是 `--append-system-prompt` 帶進去的，壓縮後還在）。
- **eca 從外面壓不了**（見上面 park）。
- 員工的範本每次 `new` 都重做，但已經起過的那隻（包括 fire 後請回來的）用的是它自己存下的 system 與 llm，不會跟著範本換；要換：沒畫面一輪一輪的用 `aos req <根> agent system set`（下一輪生效）、`agent llm set`；**有畫面的 eca 要 `reseat`**（它開新對話、再 system set；對有畫面的只 `system set` 不會生效，見上面 llm 那條）。
- **hook 也一樣**：給已經起過的 agent 換 hook，要對它本身下 `aos req <根> agent hook …`；只改範本夾的 `agent/hooks/` 對起過的那隻沒用（它的 hook 存在自己根底下，12-12 踩過）。
- 換版的 `aos9-switch templates` 對有 `.hire` 的範本改叫 `aos9-hire remake`，不再重抄成通用的；remake 做不了時原樣留著（見上面「`.from` 與 `.hire`」）。
- `--under` 不在跑時（沒給 `--go`）改讀它的 `kernel/registry.json` 判斷撞名；`--go` 一定要它在跑。
- 只記不擋：連線數超過只印 warning；namespace 沒做，「別人的工位不碰」只靠 prompt（fsm 的 `write_file` 只准寫 cwd 底下是唯一有程式擋的——所以 fsm 寫不到 `../shared/`，要加「也准寫這幾個夾」的清單才行）。
- 裝出來的 home 裡在 `lib/aos9/aos9-hire`、`lib/aos9/hire/`（`bin/aos9-hire` 連過去）；它照自己的真實位置找 `hire/`。
