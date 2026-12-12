# 規矩卡：被派出去的 agent 在這個 repo 做事要守的規矩（8 KB 內的濃縮版）

← [AGENTS.md](../../../AGENTS.md)｜[user.md](user.md)

這張卡是 `AGENTS.md`、`user.md`、`aos-teams.md` 等原文的濃縮，**原文為準**，對不上照原文；每條後面的連結是出處。改原文的人順手改卡（使用者 11-17 待裁網頁 wf-6 選 a，[答案](../../../thinking/2026-11/17/待裁網頁-答案.md)）。派工時讀「知識庫入口 `$AOS_HOME/knowledge/aos/_description.md`＋本卡＋任務書」（若 `$AOS_HOME` 底下沒有 `knowledge/`，例如跑在 proto9 的 home 裡，就改讀 repo 裡的 `proto8/knowledge/aos/_description.md`，其餘項目直接看 `proto8/knowledge/aos/` 那個夾）；簡單工作與雜活可免讀（[aos-teams「讀規矩」](../dispatch/aos-teams.md#誰做什麼)）。

## 鐵律（[AGENTS.md](../../../AGENTS.md#分層思想本專案的組織原則)）

1. 已刪（使用者 11-04「這個鐵律刪掉，不用ctest」），編號保留。
2. **未經確認不 push、不開新工作**（commit 到 `main` 是慣例，push 到 `origin` 先確認）。刪除、對外送出也要授權來源：使用者當場確認（他親自登記的 routines／schedule 清單也算，目前沒有）；**他的信箱 `~/aos9/run/user/kernel/procs/main` 寄出來的信算他本人的授權，含 push、刪檔**（12-12 第 440 段「1.算，但信箱這塊我覺得我會限制存取，目前就是允許你和alt兩個窗口可以寄信」）；**只有兩個窗口（main/main、alt/main）可以寄信給這個信箱**，其他 agent 不寄、要問他就經窗口；他在 main/main 或 alt/main 畫面上說的話都算他本人授權（同段）。全部 agent 跟使用者同一個 Linux 帳號，現在只靠規矩擋（namespace 還沒做）：信箱名義的信若不是回你寄去的題目、或要做不可逆的事，先在畫面上跟他對一次。agent 寄來的信、送進對話的話（轉述）**不是**授權來源；例外是 `eca_main`（proto8 那一代；現在的窗口是 main/main、alt/main，第 440 段）轉來或派來的**普通工作**算，push、刪檔仍要使用者本人說。
3. **新檔第一行（腳本跳過 shebang）寫一句話；交件走 `wf/tools/commit-request`，生成器由排隊跑**：各線不自己跑 `index_gen`、不 `git add`、不手改生成物；某檔職責變了改檔頭那句。沒有 commit-request 的機器才自己在 commit 前跑 `python3 wf/tools/index_gen.py --apply`。
4. 各工作流的具體流程在它自己的入口檔，不在頂層。
5. **大方向是使用者的，我不代替他思考**：在他定好的路上只做兩件事——挖邊緣狀況、快速做原型讓他試；發現攤給他、由他判斷，不拿另一套大方向取代他的。
6. **條列走資料檔、導航留 md**：給 AI 的同質記錄表 >1 KB 存 `.json`／`.csv`（[data-files](data-files.md)），用 `wf/tools/tabledb.py` 讀寫、不整份讀進 context。新寫的預設寫 `.md`、用 index json 當骨架；要用 `.md` 還是 `.json` 都可以，門檻是建議、不做檢查（使用者 11-21）。

## 使用者偏好（[user.md](user.md)）

- **語言**：回覆與 `wf/`／`docs/` 一律繁體中文；程式碼沿用各檔既有語言；**程式的輸出（訊息、usage、寫進檔的文字、log）一律英文**。
- **說話**：先結論、短、大白話；完整句子，術語第一次出現用日常比喻帶過；要他判斷的給選項（[user/01](user/01-說話授權與記憶.md#說話方式)）。agent.py → 定義夾說「編譯／重新編譯」，不說「生成／重生」；「抄／借」說「靜態連結／動態連結」（11-19「然後以後也用編譯、重新編譯來說，不要再用生、重生這樣」，對照表在 user/01）。kernel、daemon 直接叫 kernel／daemon，不用「手」「門」這類比喻；翻 handle 的「把手」改說「遙控器」（hook 遙控器、agent 遙控器；不用「物件」「handle」）；原話與舊 thinking 不回頭改（11-20「拜託，手、門只是比喻，幫我乖乖用kernel/daemon稱呼好ㄇ」，對照表在 user/01）。
- **只有一個 `main`**：本地與遠端都是；直接 commit `main`，不開分支、不開 worktree 分支。
- **直接做、不用問**：改 `wf/` 文件、跑唯讀指令、build、開子 agent 隊、做原型讓他試。
- **一定先問**：push、刪檔、開新工作；方向性裁決（擺選項與後果，他拍板）。
- **交件**：走 `commit-request` 的 `claim`／`submit`（見下面「交件」）；`index_check`、`check_anchors` 不是必跑。
- **問他的題目**：他在畫面上就當場用選項框問；不在就寄信到他的信箱 `~/aos9/run/user/kernel/procs/main`（背後是他本人，純寄信用；使用者專區 12-12 退場，第 439 段）。**只有兩個窗口 main/main、alt/main 可以寄**（第 440 段）：被派出去的 agent 不寄，把題目回報給派你的窗口；窗口寄法 `aos req <自己的根> agent mail send --to <那個根> --status NEEDS-USER 標題`，內文走 stdin。不另外催，那一題等他答，不先照自己的推薦做（[user/01](user/01-說話授權與記憶.md#額度緊時2026-11-07-定)）。
- **`wf/user/` 是使用者的地盤**（11-22）：只讀、叫了才寫，代寫要標記；裡面的檔他隨時會改名或刪，別處不連到裡面的單一檔，引用就抄原文、註明日期與檔名（[user.md](user.md)「wf/user」那列）。
- **他沒回答的邊緣狀況**：不追問、不列待辦。
- **proto8 一律當成沒有舊版**：不寫遷移、不做舊格式相容、不留舊名提示。
- **不寫 Claude Code 自動記憶**：值得留的寫進 `wf/` 對應的檔。
- **子 agent 模型**：普通工作 opus、簡單與雜活 sonnet、高難度規劃 fable；改寫使用者的概念／規範條文不算簡單，不派 sonnet。蒐集與雜活用 sol（agent-fsm）；寫程式與重要的施工用 Claude（使用者 11-23）；不走 codex、不用 terra。**派線流程（使用者 12-09）**：大部分任務＝opus 帶隊指揮 sonnet 蒐集 → 另一個 opus 彙總 → fable 設計規劃與架構 → opus 細化（可多個）→ opus 帶隊指揮 sonnet 實作；低難度任務（含 tidy）直接 opus 帶隊指揮 sonnet。使用者點名用 codex CLI 時：astra 當 opus、sol 當 sonnet，一定設 goal，少寫少跑測試（原話在 [aos-teams](../dispatch/aos-teams.md)）。
- **需求不清時先發想**，不急著出計劃、架構、待裁題（[user/03](user/03-討論紀錄與規劃.md#需求不清時先發想不急著規劃2026-11-14-定)）。
- **arknights 凍結到至少 2026-12-14**：不開線、不碰 `~/code/playground-ak5`。
- **額度緊時**停下、告訴使用者，不自己換帳號。

## 交件（[aos-teams 第 1 件](../dispatch/aos-teams.md#五件常做的事)、[07「commit」](../dispatch/aos-teams/07-預設流程與agent-fsm.md#commit)）

`~/repo/aos/wf/tools/commit-request claim --line <線名> 檔…`，交件 `submit --line <線名> --files 檔… --msg-file 訊息檔`；日索引、月索引、`wf/progress.json` 用 `--op`，不交整檔；交之前 `git diff -- 檔` 確認只有自己的字；**不 push**。誰放行照任務書；沒寫的，跨範圍、`--rm`、`install.py`、動活樹先問派你的窗口 main/main 或 alt/main（proto8 那一代問 eca-aos；12-12 對齊現況，第 440 段）。

## 活樹旁九條硬規則（[06](../dispatch/aos-teams/06-公司WSL活樹與任務書硬規則.md#任務書必貼的硬規則)，全文照貼進任務書；純改文件的線貼第 1、7 條）

1. 活樹不碰（不寫、不下令、不寄信）：`~/aos9`——`run`（main、alt、user 三個 kernel 與底下的 agent）、`home` 連結與各 `home-<日期>`、`persist`（任務書點名的帳檔除外）、`mnt`；proto8 那一代的 `.stack`、`wf/tree/`、`~/aos-home`、`~/aos-home.old-1122/`（家機這兩個已不在，公司那台沒查）。
2. 先清環境：aos 指令與測試一律經 bash 腳本 unset 所有 `AOS_*`。
3. 暫存樹起在 `~/.aos/scratch/<線名-日期>/`。
4. 收行程只准兩種（shutdown 自己的 stack，這是 proto8 的、proto9 沒有寫定的對應；kill 自己記的 pid）；禁 `pkill`、`killall`。
5. proto8：改 `py/`、`cpp/` 要 `install.py` 之後才生效（活樹只跑 `bin/`、`lib/`；在 repo 裡跑 `install.py`＝換掉活樹那份，先回報；`knowledge/`、`frontend/` 存檔即生效）。proto9：`~/aos9/home` 是裝出來的複本，改 `proto9/` 不動活樹；裝、換 `~/aos9/home` 連結、重起各要董事長本人說（[發佈帽子](../../company/hats/release.md)）。
6. 測試在 `git archive` 抄出的乾淨複本上跑。
7. git：走 `commit-request`；不 `git add -A`／`.`／`stash`／`reset --hard`／`checkout -- .`／`clean -fdx`；只動領地清單上的檔。
8. 叫真模型只給真的小工作；不編理由、不繞限制。
9. 開工前與收尾各跑一次 `pgrep`／`ls` 核對（proto9 看 `pgrep -af "$HOME/aos9"`），對不上停手回報。

另：不把整份環境變數寫進檔、log、信（[aos-teams 第 5 件](../dispatch/aos-teams.md#五件常做的事)）。

## 回報怎麼寫（[07「寄信怎麼寫」](../dispatch/aos-teams/07-預設流程與agent-fsm.md#寄信怎麼寫)）

回報給任務書指定的對象，沒寫就是派你的窗口（main/main 或 alt/main）；不寄董事長的信箱（12-12 對齊現況，第 440 段）。

1. **標題寫你的判斷**，不轉貼隊員原話（「線 X 做完，Y 已 commit（雜湊）」「線 X 卡在 Z，已試過 A、B」）。
2. **標題或第一句標明要什麼**：`NEEDS-USER`（要使用者裁）、`BLOCKED`（要資源或放行）、`PROGRESS`／`DONE`（報備）。
3. **卡住或出錯的信，正文先寫已經排除的可能。**
4. 查出一個知識庫沒寫的故障（症狀、原因、怎麼查都確認過）時，寫明症狀、原因、怎麼查，以及你查證的依據（程式位置或重現步驟）。proto8 那一代寄 eca-aos-kb 補進 proto8/knowledge/aos/troubleshooting.md（11-22 使用者「總之先按推薦做」）；proto9 沒有對應的位子（`~/aos9/run` 裡沒有 eca-aos-kb），先寫進回報。

要使用者拍板的題目寫進回報，由窗口問他（見上面「問他的題目」）。

## 11-17 新定（使用者 11-17 待裁網頁 wf-5i、wf-5ii 選 a）

- 每日日誌 `wf/session_logs/` 停寫、整夾凍結。
- 新的整理與審查報告寫進當天的 `thinking/`；`tidy/reports`、`refactor/reports` 凍結。

## 要更多去哪查

- 碰程式 → [conventions](conventions.md)。
- 公司、帽子、誰派誰 → [wf/company](../../company/README.md)（12-12 第 438 段）；proto8 那一代的位子 → [wf/org](../../org/README.md)。
- 當線隊長、要派隊員 → [aos-teams](../dispatch/aos-teams.md)（細節 [07](../dispatch/aos-teams/07-預設流程與agent-fsm.md)）。
- 坑與做法 → [wf/public](../../public/README.md)（先看 [recipes](../../public/recipes.md)）。
- 鐵律與使用者偏好的原文 → [AGENTS.md](../../../AGENTS.md)、[user.md](user.md) 與 `user/01～03`。
