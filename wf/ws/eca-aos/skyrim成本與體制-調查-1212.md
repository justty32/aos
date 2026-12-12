調查：`~/repo/moddings/skyrim` 那邊怎麼算成本、公司體制怎麼寫，哪些找得到、哪些找不到（12-12，alt 的 eca-claude 寫，只報不選）。

# skyrim 的成本與體制——調查（2026-12-12）

← [eca-aos 地盤](README.md)｜起因：main 的 eca-claude 12-12 10:24 來信，轉使用者的話「對了，讓alt去調查~/repo/modding/skyrim吧，我記得那邊應該有...」；前情是原話第 428～430 段（`proto9/spec/aos-原話/第423段起.md:14`、`:16`、`:18`）。

- 下面的路徑都從 `~/repo/moddings/skyrim/` 算。母 repo 在 `799c77e`；`agentctl` 這個 submodule 簽出的版本比母 repo 記的新（`136426b`）。全程唯讀。
- 每條標三種之一：**原話**＝使用者自己的字，照抄；**定案**＝文件寫明他拍板的；**agent**＝agent 的提案、分析或教訓。
- 行號我親手核對過的不另標；只由唯讀子 agent 回報、我沒逐行核對的標「（未核）」。

## 結論

- **有一張「模型貴不貴」的表，沒有一張「預算」表。** 他記得的應該是 `agentctl/docs/team-model.md` 第三、四節：模型的 token 消耗速度分級與六項選人判準。它講的是哪種模型貴、該派誰，沒有講一件工作或一個部門可以花多少。
- **Claude 的五小時、每週額度：沒有任何規矩。** 只找到兩次事件（額度剩 3% 時改派、跑到一半額度用完中止）與一句備援原則。GPT 那邊有手記的額度流水帳，沒有程式。
- **同時幾隻有數字**，而且都是他親口給的：每份交接書寫死子 agent 上限、往下不倍增；sol 全樹最多 6 隻；kernel 同時 8 格。
- **機器資源有數字**：CPU 八成是上限、記憶體 6 GB 上限、公司網路節制。都是他提醒之後寫下來的。
- **人的成本沒有量法，只有事先訂的上限**：一封信最多 7 題、一頁最多 8 KB、清單最多 5 條、只經一個窗口。
- **體制很完整**：四個部門、座位卡、九個選擇、兩個場地共用一個組織、回家單、每天定時推。兩地是照星期輪流，不是同時；「兩邊同時改了怎麼辦」沒有寫。
- **「本體／資產庫／工作地方」那邊沒有這三個詞**，最接近的是 `wf/org/places.md` 的「東西放哪」。

## 1. 成本、預算、額度

### 1.1 模型貴不貴（最像成本表的地方）

`agentctl/docs/team-model.md`，檔頭引他的話（原話，2026-08-30，`:3`）：「我已經重複這樣做過很多次了，也就是根據用途去分配團隊和角色。」

- `:45`～`:58`「三、token 消耗速度分級」（定案寫法，表是 agent 推導）：
  - `:49`「**Claude 系列**：消耗速度基本**與聰明度成正比**（越聰明越貴）。」
  - `:50`「**GPT 系列**：整體**往下移兩級**。」
  - `:56` gpt-6-astra、gpt-6-sol 聰明度 A、消耗 C，寫「**性價比之神**」；`:57` terra、luna「便宜到掉出 Claude 的表」。
- `:60`～`:70`「四、選人判準」六項，照順序：任務難度、使用者給的 headcount（`:65`「這是外生的上限，不自己加碼」）、token 消耗速度（`:66`「所以工人層大量用便宜 AI；貴的留給真的需要的那幾件」）、溝通方便與否（`:67`「跨體系（GPT ↔ Claude）即使有 inbox 仍有成本」）、管理上限（`:68`「開太多領導也不好管」）、時程。
- `:74`～`:78`「五、方案與時間軸」：「**隨每月帳單與錢包變動**」。細節在 `agentctl/docs/team-model/plans.md`：`:5`「Claude、GPT 各買一個月 200 美元方案」（2026-08-30）；`:28`「headcount 照舊逐次由使用者給，沒有固定上限或無上限這種常設規則。」
- `agentctl/aos/fsm-gpt/RUNBOOK.md:90`（agent）：「`kernel.json` 四包的 `cost` 都寫 `high`，沒有細到價錢；誰比較便宜只有 `astra`「約 sol 3 倍」是明寫的。」

哪種工作用哪個模型（定案，原話在 `wf/org/decisions.md`、`decisions-2026-11b.md`）：

- `wf/org/decisions.md:15`（原話）：「管理部門盡量小巧，並且要最聰明。然後主管級別的人物請使用eca claude opus high。fable僅在開發中的規劃階段短暫使用，並且需要向管理部門申請。」→ D5～D7（`:62`～`:64`）。
- `wf/org/decisions.md:23`（原話）：「事情都盡量交給agent做，普通工作交給opus，簡單工作與雜活交給sonnet。除了簡單工作與雜活外，agent做事前都要讀過wf/規矩。agent可以再派agent做事，模型隨意。可以隨意push。」
- `wf/org/decisions.md:19`（原話）：「都先用opus。窗口這塊我會直接用claude code cli操作，有需要的時候我會自己將其提升爲fable」→ D9（`:66`）。
- `wf/org/decisions-2026-11b.md:11`（原話）：「這兩個sol的任務分配都可以，通常是建議普通工作，至於量大呆板的，則看難易度，簡單一點的可以交給terra。」→ D29（`:25`）。
- 省 token 的原話散在教訓裡：`wf/lessons/dispatch-roles.md:47`「你是 fable，耗 token 很快。那些 codex 回報的時候是走 inbox，你會被喚醒去讀信。」；`wf/lessons/user-preferences.md:20`「沒事不要跟 notes agent 太頻繁的交流，省點 token」。

### 1.2 額度（token／訂閱額度）

Claude：

- `wf/workflows/common/user.md:34`（定案，2026-11-07，只管那一場）：「Claude 額度剩 3%（16:00 重置），本場事情盡量交給 codex `gpt-6.1-sol`」。
- `wf/user/2026-11-22-waituser-runtime.md:3`（agent 寫給他的報告）：「第 5 場（S4）剛開就因額度到上限中止；S4–S7 沒跑。」
- `agentctl/docs/team-model.md:30`～`:31`（定案寫法）：「額度或 API 不穩時，Claude 系與 fsm gpt 按能力互為備援；把已完成、證據與剩餘任務寫檔接力，不擴大沙箱或降驗收來求完成。」
- `agentctl/aos/RUNBOOK-seats.md:34`（agent）：收工用 stop 的理由是「daemon 重起時 sleeping 的列會自己醒、讀信、花額度，沒人看著；stopped 的不會」。
- `wf/org/decisions-2026-11b.md:63`（原話，2026-11-25）：「之所以這樣，是因為台灣白天時間使用AI，能避開美國高峰時間，所以能在公司做的就盡量做。」→ D38（`:65`）。這是唯一一條把「什麼時候用」當成本講的。

GPT：

- `agentctl/handoffs/home-2026-11-29/STATE-home.md:41`、`:43`（原話，11-29 晚）：「目標是下週二至少消耗掉200%」「sol消耗的太慢了，得用astra」「總之，目標是盡量燒gpt的額度。」「請每隔半小時，透過codex的/status指令檢查額度，如果0%了…就用/usage指令，選redeem reset，然後選擇12/1號到期的那次reset。」
- `agentctl/handoffs/home-2026-11-29/MORNING-2026-11-30.md:47`（agent 回報）：「GPT 額度 04:48 用到 0%，照你的指示做了 Redeem reset，用掉 12/1 到期的那次，04:49 回到 100%。06:19 剩 91%，還有 3 次 reset 可用。」
- `agentctl/handoffs/home-2026-12-04/STATE-home.md:23`～`:27`（agent 手記）：「## codex 額度」一節，`:25`「tmux `codex-quota` 12-04 晚重開。」後面是手打的百分比（`:26`、`:27` 未核）。
- `wf/workflows/aos.md:78`（原話，2026-11-28 晚）：「需要操作/審視3d物件的情況，其實astra會比較舒服，反正額度夠，就盡量用」。

所以那邊對額度的做法是兩種相反的情形：Claude 緊的時候改派 GPT；GPT 額度會過期的時候叫 agent 盡量用掉。

### 1.3 同時幾隻、每線配額

- `agentctl/docs/team-model.md:23`（定案）：「每線交接書必寫**子 agent 數量上限**（可填 0），往下派須分配並傳遞本線總配額，不逐層倍增」。範本強制：`agentctl/templates/BRIEF.md:10`「本線子 agent 數量上限：**<N> 個（必填，可填 0）**；往下派須分配並傳遞本線總配額，不逐層倍增。」出處是 `wf/workflows/common/user.md:34`「每線 BRIEF 必寫子 agent 數量上限，取代同日稍早的無上限寫法」。
- `wf/workflows/aos.md:74`（定案）：「sol 槽｜全樹同時最多 6 隻，依需求開」；原話在 `:78`：「可以開到最多6隻，依據你需求」（原本是 1 隻）。
- `wf/workflows/aos.md:76`（定案）：kernel 並行「`slots 8`、`reserved high 1`（一般 7 個同時）」，原話「調寬通道」。
- `wf/workflows/aos.md:75`（定案）：「codex 全樹同時只開 1 個（吃 CPU／記憶體）」，原話「codex…一次請只開一個」。
- `wf/org/decisions.md:35`（原話）：「假如未來agent數量膨脹到五十個以上，就要來考慮這塊了，那天可能不遠。」→ D13（`:76`）。
- `wf/org/helper/README.md:56`（agent 寫的卡）：短工「一份交接書一隻」。
- `wf/lessons/dispatch-roles.md:52`（原話，2026-09-05，一次性的）：「我允許你帶領十個團隊，每個團隊由 opus 領導，組員可以有兩個 opus，兩個 gpt-sol，兩個 sonnet」。
- Claude（opus、sonnet）全樹同時幾隻：沒有上限，只有每線交接書的上限。

### 1.4 機器資源與獨佔的東西

- 鎖（`agentctl/docs/resource-locks.md:19`～`:21`）：螢幕鍵盤滑鼠一把（`~/shared_agent_locks/desktop.lock`）、跑著的遊戲與 MO2 一把（`agentctl/.lock/game.lock`）、CPU「不用鎖，用限流」。誰發見 `wf/org/places.md:62`～`:68`：遊戲鎖實體發、桌面鎖管理發（定案 D4，`wf/org/decisions.md:58`）；`:68`「CPU、記憶體｜不鎖，限流；只限我方的線」。取放用 `agentctl/tools/lock.sh`，先桌面後遊戲（`wf/org/places.md:74`）。
- CPU（`agentctl/docs/resource-locks.md:109`、`:112`，定案寫法）：`nice -n 19 taskset -c 0-5`；「**限流的理由是「別操使用者的電腦」**：這是他自己的家用機，不是機房。……**CPU 用到 ~80% 是上限不是目標**」。
- 記憶體（`agentctl/handoffs/home-2026-11-29/COMMON.md:33`，agent 在他抱怨後訂的）：吃超過 1 GB 的行程一律包 `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 nice -n 19`；「同一時間本線最多一個這種行程；並行度 ≤ 3」；「每撞上限一次使用者桌面就跳記憶體不足通知」。起因的原話在 `STATE-home.md:41`「一直跳出memory shortage」、`:43`「擔心你把電腦搞爆」。另有看門程式 `agentctl/tools/memguard/memguard.sh`（門檻數字未核）。
- `wf/workflows/common/user.md:36`（原話，2026-11-22）：「我出門在外，你自己持續做，可以開遊戲/mo2做事。注意cpu/mem。」
- 網路（`wf/org/sites.md:18`，原話 2026-11-26）：「我現在人在公司，網路用量節制一點」；寫成規矩是「派線的交接書寫明只讀必要網頁、不下載模型或大檔；大量網路調查排回家」。
- 磁碟：暫存三分法（定案 D11，`wf/org/CHOICES.md:62`～`:66`），`/tmp` 是記憶體碟所以只放小於約 100 MB 的；每場進版控的非 md 資料合計 ≤ 2 MiB（`agentctl/handoffs/README.md:15`）。`agentctl/handoffs/home-2026-11-29/l117-session-budget/` 這條線名字有 budget，其實是在盤這個 2 MiB 上限，跟 token 無關。

### 1.5 量用量的工具與帳

- 唯一逐次記 token 的地方在 repo 外：`agentctl/aos/fsm-gpt/RUNBOOK.md:62`（agent）：「`$D/procs/$N/observed.jsonl` 的 `think` 行有 `usage`；這次 7 次問腦、合計 63,611 tokens……kernel 的 `$K/ledger.jsonl` 同一筆」。這是 aos llm kernel 的帳本，只記經 kernel 的 GPT，不記 Claude。
- GPT 訂閱額度：只有 STATE 檔裡手打的流水帳（1.2）；`codex-quota` 是一個 tmux 視窗名，repo 裡沒有它的程式。
- 沒有找到：讀 Claude 額度的程式、彙總用量的表、每個部門或每條線花了多少的帳。`agentctl/status/` 只剩 `__pycache__` 與 `tests`；工具索引裡沒有 quota、budget、usage、token 這類工具（子 agent 查的，未核）。

## 2. 人的成本

沒有任何一處量過他花了多少時間或注意力。有的是事先訂的上限與通道：

- **只經一個窗口**。`wf/org/decisions.md:39`（原話）：「對，就統一成窗口，不過在一些情況下，也可以是向管理/窗口申請權限，申請過了就可以寄信到我的專區，一些情況下我也會直接寄信給部門主管，比如遊戲crash/某些遊戲中的問題之類。」→ D18、D19（`:86`、`:87`）。寫成流程是 `wf/org/README.md:61`「方向題從誰手上冒出來，都以 `NEEDS-USER` 交給 lead。沒有人替使用者選。」申請直寄的流程在 `wf/org/letters.md:63`～`:75`（定案 D23）。
- **一次最多 7 題、集中問**。`wf/org/lead/README.md:15`「把只有使用者能答的題集中起來一起問，每次最多 7 題」；`wf/workflows/aos.md:84`「寄使用者專區（全景頁），每封最多 7 題」。
- **要他親手做的另記一張單**。`WAIT_USER.md:3`「只列需要使用者親自操作、實機驗收、外部環境或素材才能繼續的 open 項」，總表只放數量、細項在 `wait-user/` 子檔、結案就刪；`wf/workflows/aos.md:85`「只把「要他裁的」搬去專區；要實機驗的，留在 WAIT_USER.md」。
- **給他看的頁有大小上限**。`wf/user/README.md:3`「這裡放**濃縮結果**：開玩前清單、審批頁、裁示單——使用者要親自讀、親自裁示的東西。」`:8`「單頁 ≤ 8 KB」。範本 `agentctl/templates/user-runtime-checklist.md`（每項只寫做什麼、該看到什麼、不對回報什麼；未核）。
- **回覆格式**。`wf/workflows/common/reply-style.md:9`～`:19` 九條（先講結論、清單上限五條、不開場白不總結等；`:14` 核過，其餘未核）。`wf/workflows/common/user.md` 回覆風格那格：「使用者問「**要不要**」時不要只回「不必」，附上可執行的判準（門檻數字）與後果，讓他能改數字」。
- **不要讓他來回切換**。`wf/lessons/user-intent-and-pacing.md:35`（原話，2026-08-27）：「先調查完各類 mod、並總結出需要安裝的東西後，再來開始。不然每調查完一個小 mod 就開始安裝測試，那個上下文切換很麻煩。」（後半句在 `:36` 起，未核）
- **要不要翻成白話**。`wf/lessons/user-preferences.md:72`（原話，2026-08-30）：「使用者也挺聰明，除非他說今天很累不想動腦，不然也不需要翻譯。但私心啦，能順便翻譯成白話還是最好。」
- **技術題不問他**。`wf/workflows/common/user.md:36`（原話）：「反正這些都是技術問題，該怎麼做就怎麼做」。
- **替他先分好類的報告**。`wf/user/2026-11-22-waituser-runtime.md` 是一個實例：已替你結案／請看一眼／有問題／仍要你本人（agent 寫的，節名未核）。

## 3. 公司體制

### 部門與座位

- 他的原話一整段在 `wf/org/decisions.md:11`：四大塊——管遊戲實體、管 mod 儲藏、開發部門、管理部門（「同時也是負責對接我這個使用者的窗口」）。→ D1～D4（`:55`～`:58`）。
- 座位表在 `wf/org/README.md:30`～`:36`：lead、instance、library、dev、review。座位＝一張卡加它管的地盤（`:38`）；卡四節：職責、讀寫範圍、交接、模型（`:89`）；空白卡 `wf/org/seat/README.md` 當樣板。
- 一次性的雜活給短工，不佔座位、沒有地盤、不留筆記（`wf/org/helper/README.md:7`）。
- 標準流程圖在 `wf/org/README.md:46`～`:57`；「看證據，不看宣稱」（`:67`）。

### 九個選擇（`wf/org/CHOICES.md`）

每個組織只在九處不同（`:7`），每題列選項、適合什麼情況、他們的答案與答案是誰定的。跟「四間一人公司」直接相關的幾題：

- 第 2 題座位一直掛著嗎（`:16`～`:22`）：有工作才掛、沒事 sleep、收工 stop（定案 D12、D17）。
- 第 3 題座位怎麼切（`:24`～`:29`）：按能寫什麼切，「兩個座位不寫同一個檔」（定案 D1～D3）。
- 第 4 題誰 commit（`:31`～`:37`）：各部門在自己的 submodule 內 commit；push 由 lead 統一做。
- 第 5 題誰檢查（`:39`～`:45`）：窗口看證據；「同一處檢查來回 3 輪還不過就停下問使用者」（提案）。
- 第 6 題遇到不是你做的改動（`:47`～`:52`）：地盤內出現陌生改動就停下問（提案）。
- 第 8 題能不能開下屬（`:75`～`:80`）：可以，交接書寫死上限、配額往下不倍增。

### 兩個場地共用一個組織（`wf/org/sites.md`）

- 原話（`wf/org/decisions-2026-11b.md:35`、`:37`）：「現有的wf/org是家裡的，當然可以用。現在在公司，你可以擴充一些只有在公司才有的。」「兩者可以合一，能共用的就共用」→ D30（`:41`）。
- 寫法：座位、卡、信、流程兩地共用，「這一頁只寫兩地不一樣的地方」（`wf/org/sites.md:7`）。開場用一行指令判斷在哪台（`:25`～`:27`）；差別一張表（`:31`～`:37`）。
- 路徑不寫死：「checkout 的路徑兩地不同。共用的檔不寫絕對路徑，寫 `S`（`git rev-parse --show-toplevel`）」（`:40`）。
- 公司的「做完」只到靜態，寫「靜態通過，待回家驗」（`:76`，定案 D35）。
- 公司專屬的審查座位（定案 D33）；公司空檔拿來做改進，「一場一個座位最多一項」（`:108`，定案 D36）。

### 交接

- **回家單**（`wf/org/sites.md:78`～`:87`，定案 D34，放哪是提案）：公司做不了的步驟寫成給家裡座位的 `REQUEST` 存成檔；除了一般請求的欄位再加三樣（要哪些只有家裡有的東西、公司已驗到哪一關、哪幾步要他當場說）；「家裡接手的人照單就能做，不必回頭問公司場做了什麼」（`:84`）；「回家單是 agent 寫的，跟信一樣不是授權」（`:85`）；`NEXT-SESSION.md` 每張記一行，做完刪那行（`:86`）。目前沒有找到實際填過的回家單（子 agent 查的，未核）。
- **場次夾**（`agentctl/handoffs/README.md:15`～`:18`）：`home-{日期}/` 一場一夾，裡面 `STATE.md`（≤ 8 KB、只寫本場）加各線的 `BRIEF.md`、`REPORT.md`；續行點只在 `NEXT-SESSION.md`（≤ 4 KB）；`SESSION-LOG.md` ≤ 2 KB 只列 open。
- **活狀態只有 lead 寫**（`wf/org/lead/README.md:23`）。
- **交接書範本** `agentctl/templates/BRIEF.md`：子 agent 上限必填（`:10`），缺了過不了 commit 前的檢查（子 agent 回報，未核）。信的範本 `LETTER.md`、需求變更用 `ADDENDUM.md`（要照抄使用者原話；未核）。

### 兩地怎麼共用一份 git

- 只有 `main`、定時推：`wf/workflows/common/user.md` 分支慣例那格「直接 commit `main`，不開 branch 走 PR；**遠端只留 `main`**（2026-11-22「我希望遠端只有main」）」。家裡 23:00（原話 `wf/org/decisions-2026-11b.md:11`「push就是晚上十一點統一push。」→ D25）、公司 16:50（原話 `:48`「公司WSL這邊就是每天四點五十統一push。」→ D32）；各線各座位只 commit。
- 開場全部 pull（原話「請先git pull全部」，`wf/org/sites.md:91`），指令 `git pull --ff-only && git submodule foreach --recursive 'git pull --ff-only'`（`:94`）。
- 收工由內往外 pin、用 `agentctl/tools/wrap.sh --push`（`:98`～`:99`）。
- **兩邊同時改了怎麼辦：沒有寫。** 靠的是三件事疊起來：兩地照星期輪流（平日公司、晚上與假日在家，原話 `wf/org/decisions-2026-11b.md:67`「歐歐，這是一到五啦。……」）、pull 只准快轉（`--ff-only`，分岔了會直接失敗）、每天各推一次。沒有 rebase 或 merge 的規矩。

### 哪些跟「四間一人公司、輪流改 repo」對得上（只列對應，不選）

| skyrim 有的 | 對到第 428～430 段的哪句 |
|---|---|
| 交接書寫死子 agent 上限、往下不倍增 | 「公司要開，會有預算」 |
| 額度緊時改派、寫檔接力（`team-model.md:30`） | 「給你的額度就是這個~/.claude的五小時/每週額度的60%」——那邊沒有按百分比給的做法 |
| 一個組織、多個場地，差別只寫一頁 | 「四間公司的體制應該會差不多，但細節之處不同」 |
| 場地照星期輪流、開場 pull、收工定時推 | 「我會盡量讓大家輪流改repo」 |
| 回家單：這邊做不了的寫成檔交給下一棒 | 「有點類似共同開發，交接開發這樣」 |
| 只經窗口、一次最多 7 題、WAIT_USER | 「人類注意力，人類理解所需時間」 |
| 地盤內陌生改動停下問、檢查 3 輪不過問他（提案） | 「撞檔的話就是公司先自己看能不能解決，不能的話就要來詢問人類」 |
| 座位有工作才掛、收工 stop（免得醒來花額度） | 「一開始應該會是一人公司，然後才慢慢去擴充團隊」 |

## 4. 像「本體／資產庫／工作地方」的分法

那邊沒有這三個詞。最接近的是 `wf/org/places.md`（下面的對應是我的讀法，不是那邊寫的）：

- **按「能寫什麼」分地盤**（`wf/org/places.md:15`）：產品在各部門的地盤 `projects/*`、`instance/`、`mod-library/`、`modpack-design/`，每塊是一個 submodule；規矩在 `wf/`；管理的東西在 `agentctl/`（private，母 repo 公開，`wf/org/sites.md:41`）。
- **館藏與實體分開**（定案 D2，`wf/org/decisions.md:56`）：「館藏管「有什麼、想要什麼」，實體管「實際裝了什麼」。」沒裝的 mod 放 repo 外的 `~/skyrim_mods`。這最像「資產庫」與「跑著的東西」之分。
- **暫存三處**（定案 D11，`wf/org/CHOICES.md:62`～`:66`）：`wf/temp/{agent 名}/`、`/tmp/{agent 名}/`、`~/skyrim_mods/_staging-*`。
- **寫入範圍只是約定**（`wf/org/places.md:36`～`:42`，agent）：三層——卡上的文字、工具裡的檢查、作業系統；「這輪沒有任何一條走這層」。
- agent 本身跑在哪（daemon、stack）不在那個 repo 裡，只在座位表寫名字（定案 D13）。所以「公司本體」那一塊那邊沒有對應的夾。

## 找不到的

- Claude 五小時、每週額度的任何規矩、分配法、百分比；換帳號的做法。
- 一張預算表、一份帳、每個部門或每條線花了多少的紀錄。
- 讀 Claude 或 GPT 訂閱額度的程式。
- 每 token 多少錢的表（只有「astra 約 sol 3 倍」）。
- 量他注意力或閱讀時間的數字；一天或一週最多問他幾次的上限。
- 兩地同時改同一份東西時怎麼解衝突。
- 實際填過的回家單。
- GPU、顯示記憶體的限制。

## 沒做的

- 沒跑那邊任何工具，沒起任何東西，沒讀 `agentctl/logs/` 的內容（子 agent 說只有 8 月的三個舊夾）。
- `wf/lessons/` 五十多份只讀了跟派工、使用者偏好、機器有關的幾份。
- 派了兩個唯讀子 agent（sonnet）：一個找額度與工具、一個找人的成本與交接。
