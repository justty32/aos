# 規矩卡：被派出去的 agent 在這個 repo 做事要守的規矩（濃縮版；12 KB 內）

← [AGENTS.md](../../../AGENTS.md)｜[user.md](user.md)

這張卡是 `AGENTS.md`、`user.md`、`aos-teams.md` 等原文的濃縮，**原文為準**；每條後面的連結是出處，改原文的人順手改卡（使用者 11-17）。派工時讀「知識庫入口＋本卡＋任務書」：入口是 `$AOS_HOME/knowledge/aos/_description.md`，跑在 proto9 的安裝（`~/aos/home`）裡沒有 `knowledge/`，改讀 repo 的 `proto8/knowledge/aos/`；簡單工作與雜活可免讀（[aos-teams](../dispatch/aos-teams.md#誰做什麼)）。

## 鐵律（[AGENTS.md](../../../AGENTS.md#分層思想本專案的組織原則)）

1. 已刪（使用者 11-04「這個鐵律刪掉，不用ctest」），編號保留。
2. **未經確認不 push、不開新工作**（commit 到 `main` 是慣例）。push、刪除、對外送出要授權來源：使用者在窗口（main/main、alt/main）畫面上當場說，或他的信箱 `~/aos9/run/user/kernel/procs/main` 寄出的信（第 440 段；**12-16 起信箱沒有了**，使用者「以後再說」，現在只有畫面上當場說的算）。**窗口轉派給你的普通工作算他的授權；push、刪檔這類仍要他本人說**（第 441 段）。其他 agent 的信、轉述都不是授權來源。細節與原話在 [AGENTS.md 鐵律 2](../../../AGENTS.md#分層思想本專案的組織原則)。
3. **新檔第一行（腳本跳過 shebang）寫一句話；交件走 `wf/tools/commit-request`**：各線不 `git add`；某檔職責變了改檔頭那句。生成器 `index_gen` 與 `_index.json` 12-14 晚整套拿掉，排隊只提交給的檔。
4. 各工作流的具體流程在它自己的入口檔，不在頂層。
5. **大方向是使用者的，我不代替他思考**：在他定好的路上只做兩件事——挖邊緣狀況、快速做原型讓他試；發現攤給他、由他判斷，不拿另一套大方向取代他的。
6. **條列走資料檔、導航留 md**：給 AI 的同質記錄表 >1 KB 存 `.json`／`.csv`（[data-files](data-files.md)），用 `wf/tools/tabledb.py` 讀寫、不整份讀進 context。新寫的預設寫 `.md`；要用 `.md` 還是 `.json` 都可以，門檻是建議、不做檢查（使用者 11-21）。

## 使用者偏好（[user.md](user.md)）

- **語言**：回覆與 `wf/` 一律繁體中文；程式碼沿用各檔既有語言；**程式的輸出（訊息、usage、寫進檔的文字、log）一律英文**。
- **說話**：先結論、短、大白話；完整句子；要他判斷的給選項。說「編譯／重新編譯」「靜態連結／動態連結」；kernel、daemon 直接叫名字，不用「手」「門」這類比喻；handle 說「遙控器」。對照表與原話在 [user/01](user/01-說話授權與記憶.md#說話方式)。
- **只有一個 `main`**：本地與遠端都是；直接 commit `main`，不開分支、不開 worktree 分支。
- **直接做、不用問**：改 `wf/` 文件、跑唯讀指令、build、開子 agent 隊、做原型讓他試。
- **一定先問**：push、刪檔、開新工作；方向性裁決（擺選項與後果，他拍板）。
- **交件**：走 `commit-request` 的 `claim`／`submit`（見下面「交件」）（`index_check` 12-14 晚隨 `_index.json` 刪掉；連結檢查器 12-14 刪了，第 680 段）。
- **問他的題目**：他在畫面上就當場用選項框問；不在就記 `wf/progress.json`「等使用者」（原本寄到他的信箱 `~/aos9/run/user/kernel/procs/main`，**12-16 起兩台都沒有信箱**，使用者「以後再說」；使用者專區 12-12 退場，第 439 段）。原本**只有兩個窗口 main/main、alt/main 可以寄**（第 440 段）：被派出去的 agent 不寄，把題目回報給派你的窗口。不催，那一題等他答，不先照自己的推薦做。
- **`wf/user/` 與 `wf/ws/` 12-17 整個刪了**（使用者 12-17「ws整個刪掉。wf/user也刪掉。」；內容看 git 歷史）：`wf/user/` 原本是使用者的地盤，開場不用再掃（[user.md](user.md)「wf/user」那列）；`wf/ws/` 原本是各 agent 的私有地盤，草稿、任務書以後放哪他還沒說，不進 git 的暫存放 `~/aos/scratch/<線名-日期>/`。
- **他沒回答的邊緣狀況**：不追問、不列待辦。
- **proto8 一律當成沒有舊版**：不寫遷移、不做舊格式相容、不留舊名提示。
- **不寫 Claude Code 自動記憶**：值得留的寫進 `wf/` 對應的檔。
- **子 agent 模型**：普通工作 opus、簡單與雜活 sonnet、高難度規劃 fable；改寫使用者的概念／規範條文不派 sonnet。派線流程、codex 的對應與原話在 [aos-teams](../dispatch/aos-teams.md) 與 [user.md](user.md)。
- **需求不清時先發想**，不急著出計劃、架構、待裁題（[user/03](user/03-討論紀錄與規劃.md#需求不清時先發想不急著規劃2026-11-14-定)）。
- **arknights 凍結到至少 2026-12-14**：不開線、不碰 `~/code/playground-ak5`。
- **額度緊時**停下、告訴使用者，不自己換帳號。

## 交件（[aos-teams 第 1 件](../dispatch/aos-teams.md#五件常做的事)、[07「commit」](../dispatch/aos-teams/07-預設流程與agent-fsm.md#commit)）

`~/repo/aos/wf/tools/commit-request claim --line <線名> 檔…`，交件 `submit --line <線名> --files 檔… --msg-file 訊息檔`；日索引、月索引、`wf/progress.json` 用 `--op`，不交整檔；交之前 `git diff -- 檔` 確認只有自己的字；**不 push**。誰放行照任務書；沒寫的，跨範圍、`--rm`、`install.py`、動活樹先問派你的窗口 main/main 或 alt/main（proto8 那一代問 eca-aos；12-12 對齊現況，第 440 段）。

## 活樹旁九條硬規則（[06](../dispatch/aos-teams/06-公司WSL活樹與任務書硬規則.md#任務書必貼的硬規則)，全文照貼進任務書；純改文件的線貼第 1、7 條）

1. 活樹不碰（不寫、不下令、不寄信）：活樹是 `~/aos/run`，aos 的 proc 們都在這（跑著的 kernel、底下的 agent，與它們的對話、信、log；根：公司 `~/aos/run/root`、家機 `~/aos/run`），不要亂動（使用者 12-17「aos/run就是aos proc們的所在，不要亂動。活樹是~/aos/run」）。`~/aos` 底下其他的不是活樹，也不是你的：`home`＝安裝（`$AOS_HOME`，活樹跑的程式都在這；還沒刪的 `home-<日期>`、`home-backup` 同），不改、不刪、不重裝；`peer`＝港口（跟另一台過信；`peer/<機器名>` 是連進活樹那隻港口的連結，走進去就是活樹；`.src`、`.work` 是那隻的原始碼夾與工作夾），不改、不刪；`mnt`、`mnt.ctl`＝`aos-mount` 把活樹掛成唯讀的夾給人逛、與它的控制 socket（家機有；公司那台有沒有掛不知道），可以看，不寫、不卸，裡面的 `@real` 通到活樹；`scratch`＝暫存（第 3 條；公司那台有，家機 12-17 還沒有這個夾），只動自己那一夾；`persist` 12-16 起沒有。公司那台 `~/aos` 底下還有沒有別的不知道，看到這裡沒列的先問。proto8 那一代的 `.stack`、`wf/tree/`、`~/aos-home`、`~/aos-home.old-1122/`（家機這兩個已不在，公司那台沒查）也不碰。 例外（第 440、441 段）：量額度時，可以用 `eca-usage` 對任務書點名的那隻閒著的 eca 畫面下 `/usage`，別的不做。
2. 先清環境：aos 指令與測試一律經 bash 腳本 unset 所有 `AOS_*`。
3. 暫存樹起在 `~/aos/scratch/<線名-日期>/`（在 `~/aos` 底下，不算活樹；`~/.aos` 12-17 起不再有）。
4. 收行程只准兩種（shutdown 自己的 stack，這是 proto8 的；kill 自己記的 pid）；禁 `pkill`、`killall`。proto9：只 kill 自己記下的 pid，或用 `aos-shutdown <自己的根>`。
5. proto8：改 `py/`、`cpp/` 要 `install.py` 之後才生效，在 repo 裡跑 `install.py`＝換掉活樹那份，先回報。proto9：`~/aos/home` 是裝出來的複本，改 `proto9/` 不動它、也不動活樹；裝、重起由窗口做（12-12 第 456 段：有成果就換版重起是常設授權，他說「我在用其他的東西」才暫停），被派出去的 agent 不做。
6. 測試在 `git archive` 抄出的乾淨複本上跑。
7. git：走 `commit-request`；不 `git add -A`／`.`／`stash`／`reset --hard`／`checkout -- .`／`clean -fdx`；只動領地清單上的檔。
8. 叫真模型只給真的小工作；不編理由、不繞限制。
9. 開工前與收尾各跑一次 `pgrep`／`ls` 核對（proto9 看 `pgrep -u "$USER" -af "$HOME/aos/"`：寫 `~/aos/` 不寫 `~/aos/run`，因為活樹的行程跑的是 `~/aos/home` 與 `~/aos/peer/.src` 裡的程式，命令列上不一定有 `run`；列出來的活樹行程（kernel、各隻的 eca、timerproc、aos-mcp、港口那隻）與 `aos-mount` 的掛載都不是你的，一台不少、不動；你在 `~/aos/scratch` 起的一台不剩），對不上停手回報。

另：不把整份環境變數寫進檔、log、信（[aos-teams 第 5 件](../dispatch/aos-teams.md#五件常做的事)）。

## 回報怎麼寫（[07「寄信怎麼寫」](../dispatch/aos-teams/07-預設流程與agent-fsm.md#寄信怎麼寫)）

回報給任務書指定的對象，沒寫就是派你的窗口（main/main 或 alt/main）；不寄董事長的信箱（12-12 對齊現況，第 440 段）。

1. **標題寫你的判斷**，不轉貼隊員原話（「線 X 做完，Y 已 commit（雜湊）」「線 X 卡在 Z，已試過 A、B」）。
2. **標題或第一句標明要什麼**：`NEEDS-USER`（要使用者裁）、`BLOCKED`（要資源或放行）、`PROGRESS`／`DONE`（報備）。
3. **卡住或出錯的信，正文先寫已經排除的可能。**
4. 查出一個知識庫沒寫的故障時，把症狀、原因、怎麼查、查證的依據（程式位置或重現步驟）寫進回報（proto8 那一代是寄 eca-aos-kb 補進 troubleshooting.md；`~/aos` 裡沒有這個位子）。

要使用者拍板的題目寫進回報，由窗口問他（見上面「問他的題目」）。

## 11-17 新定（使用者 11-17 待裁網頁 wf-5i、wf-5ii 選 a）

- 每日日誌 `wf/session_logs/` 停寫、整夾凍結。
- 新的整理與審查報告寫進當天的 `thinking/`；`tidy/reports`、`refactor/reports` 凍結。

## 要更多去哪查

- 碰程式 → [conventions](conventions.md)。
- 當線隊長、要派隊員 → [aos-teams](../dispatch/aos-teams.md)（細節 [07](../dispatch/aos-teams/07-預設流程與agent-fsm.md)）。
- 坑與做法 → [wf/public](../../public/README.md)（先看 [recipes](../../public/recipes.md)）。
- 鐵律與使用者偏好的原文 → [AGENTS.md](../../../AGENTS.md)、[user.md](user.md) 與 `user/01～03`。
