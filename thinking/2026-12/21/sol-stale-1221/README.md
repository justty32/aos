線 sol-stale-1221：把 wf 與 AGENTS.md 裡還當成「現在要用 sol」的句子標成歷史或改成 opus 帶 sonnet，並修 AGENTS.md 的 spec-zh 說明與 HANDOFF 第 3 行的失效連結。

# sol-stale-1221

依據：他 12-21「收工吧，把那些sol摘掉」（選整個移除）；user.md 已在 933a93c2a 改好，這條線只清其他文件裡還像現行指示的 sol。現行規矩以 [user.md「派工的模型」](../../../../wf/workflows/common/user.md#其他偏好) 為準：opus 帶隊、sonnet 做事；sol 要用得重新 exec、先問他。沒有新增任何政策。

改了什麼（每檔最小改動：前綴「12-21 前」、一行現況、或換成 sonnet）：
- `AGENTS.md`：spec-zh 那條改成預設走 llm-proxy 的 sol 模型（不是 sol agent）、`--model sonnet|haiku` 走 Claude CLI、`--via <根>` 給 spec-translator；原話「乾脆上fsm sol好了」留著。
- `wf/HANDOFF.md` 第 3 行：連結改指 `user.md#compact-與收工`，只動這一處。
- `wf/workflows/dispatch/aos-teams/`：08（打雜工、隊員、codex 那段、正統流程蒐集；子 agent 模型連結改「派工的模型」）、02、09（§3 加現況）、07 現況加「12-21 已整個移除」、07/01、07/02（加現況）、07/03。
- `wf/workflows/dispatch/README.md` 三處改成「隊員是 Claude 子 agent」，檔案變小（7516→7438）。
- `wf/workflows/team-model/`：01、02、plans、grades 的「本專案現況」句。
- `wf/workflows/feature-dev/README.md`、`wf/workflows/tidy/manager-brief.md`：例子改 sonnet。
- `wf/public/sol-crew.md`、`wf/public/recipes.md`：開頭各加一行現況（兩檔是歷史）。

沒改的：
- 有日期的紀錄與原話（03-使用者原話、conventions 的「sol 審查 #32」等）、HANDOFF 其他行。
- `wf/progress/*.json`、`wf/tools/*`、`wf/public/tools/*` 的程式。
- llm-proxy 的 `sol` 模型與 `gpt-6.1-sol` 級別（仍在）；grades 的級別列、spec-zh 預設。
- 只連到 sol-crew 的導覽行（wf/public 其他檔）、wf/public/README.md、aos-teams.md 表格、01-公司WSL.md（描述性）。

怎麼驗：`wc -c` 都在上限內；`wf/tools/end-check` 只報 dispatch/README.md（7438）與 feature-dev/README.md（5324）超過 README 4096，兩檔本來就超、這次都變小；opus 審 diff 時把 08 第 7 行「掛不起來才由 sonnet 補位」也標成 12-21 前；改過的連結目標都 `ls` 過；`git diff` 的 `-` 與 `+` 兩邊「」原話比對沒少；用 `grep -rnP` 掃 sol 剩下的都是歷史、描述或 sol 模型。
