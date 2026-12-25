# WORKFLOWS — 工作流派發器

← [AGENTS.md](../../../../AGENTS.md)｜結構 [STRUCTURE](../../../../AGENTS/structure.md)

你（使用者）說要做某件事 → **從這張表選對應工作流 → 讀它的「入口檔」→ 就知道要做什麼**。每個工作流的細節都在它自己的入口檔，不在這裡。

**可以跳流程**：單行或小範圍、低風險、不跨 session 的修正；純查詢或一次性回答，不留 durable 知識；使用者明確要求快速處理；既有工作流只會增加同步成本而不降低風險。跳流程不等於跳過工程規矩——仍要讀必要上下文、不破壞使用者改動、改完 build 得過。

## 你想做什麼 → 用哪個工作流

### 開發 flavor

碰原始碼的工作流共用 [common/conventions](../../../../AGENTS/notes/dev/conventions.md)（程式碼慣例）。

| 觸發（你說…）| 工作流 | 入口檔（先讀這個）|
|--------------|--------|-------------------|
| 「我想開發 / 修改某個功能」「**修 bug**」 | **feature-dev** | [workflows/feature-dev/README.md](../../../../AGENTS/skills/feature-dev/SKILL.md) |
| 「跑測試 / 驗證」「這樣改有沒有壞」 | **testing** | [workflows/testing.md](../../../../AGENTS/skills/testing/SKILL.md) |
| 「重構 / 拆檔 / 整理程式結構」（行為不變）| **refactor** | [workflows/refactor/README.md](../../../../AGENTS/skills/refactor/SKILL.md) |
| 「搬檔案 / 改目錄名 / 拆 repo」 | **refactor**（搬移專章）| [workflows/refactor/moving-things.md](../../../../AGENTS/skills/refactor/moving.md) |
| 「環境怎麼裝」「fresh clone 後要做什麼」「指令是什麼」 | **dev-env** | [workflows/dev-env.md](../../../../AGENTS/notes/deploy/index.md) |

**已停用、沒有入口的**（不留指標頁，使用者 11-17 待裁網頁 wf-4 a）：
- ideas、spec（使用者 11-14「oldentry:archive」）→ 構想寫 [proto8/docs/CONCEPTS.md](../../../../proto8/docs/CONCEPTS.md)，規格寫 [NORMS](../../../../proto8/docs/NORMS.md)／[CONVENTION](../../../../proto8/docs/CONVENTION.md)，討論紀錄寫 [thinking/](../../../README.md)。
- roadmap →「接下來做什麼」看 [progress.json](../../../../AGENTS/progress.json)（open 進度與下一步）。
- workshop、hackathon → 要再辦得照現在的隊形（[dispatch](../../../../AGENTS/skills/dispatch/SKILL.md)）重寫。
- experiments、investigation、digest → 要驗假設就直接跑、只讀就直接查，紀錄與筆記寫進 thinking。
- decide-page → 要使用者裁的題當場問他，他不在就只記進度，見 [dispatch/aos-teams](../../../../AGENTS/skills/dispatch/team-card.md) 第 2 件。

### kernel 內建

| 觸發（你說…）| 工作流 | 入口檔 |
|--------------|--------|--------|
| 「**記 / 查踩坑**」「這件事有沒有現成做法」「投稿一個做法」 | **public**（公用知識庫；坑只留這一處，使用者 11-17 待裁網頁 wf-7 a） | [public/README.md](public/README.md#主題) |
| 「整理 X」「封存過時的」「檔案太多／太雜」「太大要拆」「只留結論」（文件層）| **tidy** | [workflows/tidy/README.md](../../../../AGENTS/skills/tidy/SKILL.md) |
| 「記個想法」「以後要做」「排進 roadmap」「幫我規劃」 | **planning** → 本專案落點是 [proto8/docs/CONCEPTS](../../../../proto8/docs/CONCEPTS.md)／[thinking](../../../README.md)／[progress.json](../../../../AGENTS/progress.json) | [workflows/planning.md](../../../../AGENTS/notes/dev/planning.md) |
| 「記個決定」「為什麼選 A 不選 B」 | **decisions** → 本專案落點是 [thinking](../../../README.md) 的決定與結論 | [workflows/decisions.json](../../../../AGENTS/skills/decisions/node.json)（json 節點：通用版＋本地差異，可用 `index_view`／`json_get` 讀） |
| 「我的偏好是…」「以後直接做 / 先問」 | **user** | [workflows/common/user.md](../../../../AGENTS/user.md) |
| 「交件」「commit」 | **commit-request**（交件排隊，鐵律 3） | [aos-teams/07](../../../../AGENTS/skills/plan-design/SKILL.md)（`wf/tools/commit-request` 的 claim／submit） |
| 「要問使用者」「這題要他拍板」 | **問使用者**（他在畫面上就當場用選項框問；不在就只記進度（「等使用者」）） | 先分四類：[aos-teams/11](../../../../AGENTS/skills/ask-user/SKILL.md)；再看 [common/user.md「什麼要先問他」](../../../../AGENTS/user.md#什麼要先問他) |

### multi-agent flavor

| 觸發（你說…）| 工作流 | 入口檔（先讀這個）|
|--------------|--------|-------------------|
| 「看看信箱」「處理 inbox」 | **inbox（收信）** | [workflows/inbox.json](../../../../AGENTS/skills/inbox/node.json) |
| 「寄信給 X」「請別資料夾的 agent 做 Y」「回報做完了 / 卡住了」 | **inbox（寄信）** | [workflows/inbox.json](../../../../AGENTS/skills/inbox/node.json)（信的格式與 STATUS 在它的 `local/letter_format`）|
| 「把這件事切成幾條線派出去」「開一隊去做」「寫交接書」「收線」 | **dispatch** | [workflows/dispatch/README.md](../../../../AGENTS/skills/dispatch/SKILL.md) |
| 「派 agent 時要它讀什麼規矩」 | **user.md**（偏好與規矩合成一份；原本的規矩卡 12-17 併進去了） | [workflows/common/user.md](../../../../AGENTS/user.md) |
| 「要開團隊」「這層派哪級模型」「怎麼分角色」 | **team-model** | [workflows/team-model.md](../../../../AGENTS/notes/team/index.md) |
| 「我要用螢幕 / 鍵鼠」「誰在佔著主工作樹」「誰在佔資源」 | **resources** | [workflows/resources.md](../../../../AGENTS/notes/team/resources.md) |

**都不符** → repo 頂層各放什麼看 [AGENTS.md](../../../../AGENTS.md) 第一段與 [proto8/README](../../../../proto8/README.md)，`wf/` 頂層一覽直接看那個夾（`wf/_index.json` 12-14 晚刪掉）。新開工作流 → 複製 [workflows/TEMPLATE.workflow.md](../../../../AGENTS/structure.md) 從單檔長起，並在上表加一列；不要預先建空檔。

## 工作流的統一形式（規範）

檔名規範、入口檔段落、資料夾型／單檔型的規範，唯一出處在 [STRUCTURE「工作流的統一形式」](STRUCTURE.md#工作流的統一形式)（檔名規範見同檔「分層原則」第 2 條）。

## 跨工作流的活狀態（只列 open，完成即刪）

兩軸：信、進度（每軸一處，使用者 11-17 待裁網頁 wf-2 a；等使用者的併進進度，11-18 選項框「併進進度檔後退場 (Recommended)」）：

| 在等誰 | 記哪裡 |
|--------|--------|
| 等**使用者**做 / 驗證 / 決定 | [progress.json](../../../../AGENTS/progress.json) 一條、status 寫「等使用者」；新題當場問他，不在就只記進度（見 [common/user.md](../../../../AGENTS/user.md)） |
| 等**同 repo 另一個 session / fork**、或我自己還沒做完的 | [progress.json](../../../../AGENTS/progress.json) 一條 open（使用者 11-17 待裁網頁 wf-3、wf-3b a） |
| 等**別資料夾的 agent** | 信件軸：樹內走 aos 信箱，樹外專案的放信處 [`wf/inbox/`](../../../../AGENTS/inbox/)，使用方式 [workflows/inbox.json](../../../../AGENTS/skills/inbox/node.json) |

導覽：[thinking](../../../README.md)、[CONCEPTS](../../../../proto8/docs/CONCEPTS.md)、[NORMS](../../../../proto8/docs/NORMS.md)；停在半路的見 [restart](../../../2026-10/11/restart/README.md) §4。
