← [入口](team-card.md)｜涵蓋：五件常做的事、回報、經驗、意見

## 五件常做的事

### 1. commit：一律 `commit-request`，不自己 `git add`／`git commit`

```sh
~/repo/aos/AGENTS/tools/commit-request claim  --line ok-x 檔…          # 開工：宣告這些檔我在改
~/repo/aos/AGENTS/tools/commit-request submit --line ok-x --files 檔… --msg-file 訊息檔 \
    --op '{"op":"progress_delete","key":"x"}'
```

- `--files`／`--rm` 的路徑從 repo 根算，`--msg-file` 從你所在的資料夾算；結果看 stdout 最後一行 JSON（`DONE` 加雜湊，或錯誤原文）；先 `--dry-run` 看會交什麼。
- 日索引（`thinking/<年-月>/<日>/README.md`）、月索引（`thinking/<年-月>/README.md`）、`AGENTS/progress.json`（骨架）與 `AGENTS/progress/*.json`（分類檔）不交整檔：日索引、月索引那列由交上來的線 README 第一行自動寫；進度用 `--op`（`progress_set`、`progress_append`、`progress_delete`，可給 `"field"` 只動一個欄位；新鍵要加 `"category"`＝分類檔名，如 `doing-eca`；換 `AGENTS/progress.json` 頂層 `_description` 用 `progress_desc_set`）。`proto8/knowledge/` 底下手寫的 `_index.json` 照一般檔交。
- 交之前 `git diff -- 檔` 確認只有自己的字；**不 push**。
- **誰放行**：照你的任務書。沒寫就是（第 6 題）：掛著的位子在自己範圍內先交後報（回報附雜湊）；Claude 子 agent 與打雜工不交件，產物給派它的人。放行的前提：在乾淨複本（`git archive`）測過並附結果；要在 repo 裡跑 `install.py`（＝換掉活樹正在用的 `bin/`、`lib/`）或動到活樹直接讀的 `proto8/knowledge`、`frontend` 時先寫暫存檔再改名、跑定向測試、原檔有備份；用 commit-request（共用索引加 `--op`）；不撞別線 claim 的檔。更多：[07「commit」](../plan-design/SKILL.md)、[patch-and-commit](../commit/port-patch.md)。

### 2. 問使用者：窗口當場問他

- 問之前先分四類，只有第四類（固定、給預設、先不做都不行）才問；題目怎麼寫、沒問的列在哪，見 [11](../ask-user/SKILL.md)。
- 他在畫面上就當場用選項框問；不在就記 `AGENTS/progress.json`「等使用者」，他回來再問。**只有兩個窗口 main/main、alt/main 問他**：被派出去的 agent 不問，把題目回報給派你的窗口。不催，那一題等他答，不先照自己的推薦做。

### 3. 掛 sol 隊員

> **現況（12-21）**：sol 已移除（他「收工吧，把那些sol摘掉」），本節是歷史；現在 opus 帶 sonnet 子 agent。

`subagent` 這支工具不是每隻 eca 都有：現成的範本（eca 與 agent-fsm）都不帶 `subagent` 包，也不帶 `agent_def`（def 包），要用就 `self_tools add` 自己加（知識庫 `aos/agents.md`；寫法 `{"$env":"AOS_HOME","$path":"/lib/tools/agent/subagent"}`，`agent_def` 同理）。`self_state {"parts":["tools"]}` 看得到自己有沒有。

1. `agent_def {"op":"new","template":"agent-fsm","path":"defs/gather"}`，把 `kits/gather/` 的 `system.txt`、`tools.json`、`llm.json` 蓋過去，`agent_def check`（包裡沒有 `.env`，`AOS_LLM_KERNEL` 由上層 daemon 那一列傳下來）。任務書寫知識庫的絕對路徑。
2. `subagent {"op":"add","def":"defs/gather","name":"ok-x-sol-1","ws":"AGENTS/ws/<上層>/<你的名字>/temp/ok-x-sol-1","limits":{"mem_mb":1024,"files":256}}`（`ws` 從你的工作區算；11-22 起 eca 的工作區是 repo 根，照舊寫 agent 名會落在 repo 根底下，所以放進你自己地盤的 `temp/<agent 名>/`——11-23 提案，沒試過；`wf/ws/` 12-17 整個刪了，這個 `ws` 要換地方寫，還沒定；`procs` 別設；開檔的鍵是 `files`）。
3. 任務書一張單只做一件事：唯一目標、可讀可寫的路徑、交付物、完成條件；寫明「讀完同一回合就動手」。
4. 驗收讀它的 `out/`，逐條對證據；它不 commit。收隊 `subagent rm`（stack 留著）。心得 [sol-crew](../../notes/team/sol-crew.md)。

### 4. 等隊員：不要卡在同一回合

`subagent say` 之後就結束這一回合；用 `clock_register {"op":"add","name":"…","at":"+10m","text":"…"}` 叫醒自己再看，或等它寄來的信。`subagent listen` 預設不限時一直等，別讓它卡著這一回合：帶 `"timeout_s": 60`，或用 `"last": 1` 只看最後一則不等。

### 5. 活樹旁邊：使用者正在用的樹

- 活樹是什麼見 [06「現況」](../../notes/aos/live-tree.md#現況)。
- 活樹不碰（06 第 1 條）：不寫活樹底下任何檔、不對它的 daemon 與 agent 下任何指令、不寄信進去（任務書點名的回報對象除外）；唯讀查看只限任務書點名的，與 06 第 9 條的核對。
- 不在共用工作樹跑 `git stash`、`git reset --hard`、`git checkout -- .`、`git clean -fdx`（06 第 7 條）：`git stash`、`git reset --hard`、`git checkout -- .` 會把別的線還沒交的改動弄掉；`git clean -fdx` 連被忽略的檔也刪，每一層的 `temp/`（`wf/temp/`、各地盤的 `temp/`）和 `install.py` 裝的 `proto8/bin/`、`proto8/lib/`（活樹跑的就是它們）都會不見。
- 清掉 `AOS_*` 之後，`aos-daemon-ctl`、`aos-mailbox` 這類指令不帶 `-d` 會找 cwd 的 `./.stack`。暫存樹的指令一律帶 `-d <暫存樹 stack 的絕對路徑>`。
- 你的 shell 帶著活樹的 `AOS_*`：跑任何 aos 指令或測試，一律經一支 bash 腳本（不是 bash 就拒絕 → 逐一 unset `AOS_*` → 還有殘留就拒絕 → exec）。shell 是 zsh，要分詞的寫法包 `bash -c`。
- 不把整份環境變數寫進檔、log 或信（`env`、`printenv`、`/proc/*/environ` 都不行，裡面有 API key）；要看只列變數名或只列 `AOS_*`。
- 不刪檔（連自己的暫存也不刪）。收行程只准兩種（06 第 4 條）：`aos-daemon-ctl -d <自己暫存樹 stack 的絕對路徑> shutdown`，或 kill 自己記下的 pid（kill 前 `readlink /proc/<pid>/cwd`）；禁 `pkill`、`killall` 與任何按名字收行程的寫法。
- proto8：改 `py/`、`cpp/` 存檔不會動到活樹，要在 repo 裡跑 `install.py` 才換（那一步先回報，06 第 5 條）；`proto8/knowledge`、`frontend` 存檔當下活樹就在用；`templates` 要重抄進樹才生效。
- 任務書必貼的九條硬規則全文：[06](hard-rules.md)；踩過的坑：[行程與環境](../../library/pitfalls/process-env.md)、[pitfalls](../../library/pitfalls/_index.json)。

## 回報、經驗、意見

- **回報**寄任務書指定的對象：標題寫你的判斷與要什麼（要裁、卡住、進度、完成，用句子說，不靠開頭詞），卡住的信先寫已排除的（[07「寄信怎麼寫」](../plan-design/SKILL.md)）。
- **別隊也用得上的做法、坑** → 投 [AGENTS/library.md](../../library.md)。先查這處再動手，常見做法一覽在 [recipes](../../notes/dev/recipes.md)。
