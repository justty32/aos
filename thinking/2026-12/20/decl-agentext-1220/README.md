線 decl-agentext-1220（decl-all 第 1 波第三批）把 attention、compact、tools-call、image、llm-self、aos-mcp、wca 七夾的唯讀 decl 寫在散文旁（50 條）、fixture 加五檔 tree-agentext*；實作不合 0 處；這些檔被 decl-eca 的 b4197fc54 誤交，eca 物件那幾列還沒交。

# decl-agentext-1220

← [12-20](../README.md)｜任務書 [wave1.md §6](../decl-fit0-1220/wave1.md)｜指南 [writing-decl.md](../../../../proto9/spec/spec/writing-decl.md)

依據：他 12-20「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」。opus 帶隊，五隻 sonnet 各一份，opus 逐檔看過、對齊交叉表。

## 做了什麼

| spec | 檔 | require | 探針 | 合的物件（本線） |
|---|---|---|---|---|
| agent/attention | `decl/main.json`、`standard.json`、`main-user.json`、`as-attention.json` | 11＋10＋3＋3 | 節點 `ext ls` 有 attention 且 `attention status` 答 | agent-att、agent-att-q |
| agent/compact | `decl.json` | 2 | `agent ext ls` 有 compact | 所有 fsm-text agent |
| agent/tools-call | `decl.json` | 3 | 同上 tools-call | 所有 fsm-text agent |
| agent/image | `decl.json` | 4 | 有 image 且 `history ls -a -j` 答 | agent-image |
| agent/llm-self | `decl.json` | 2 | 有 llm-self | 所有 fsm-text agent |
| agent/aos-mcp | `decl.json` | 6 | 有 aos-mcp 且 `tools ls -j` 答 | agent-mcp |
| agent/wca | `decl.json` | 6 | 節點 `ext ls` 有 wca 且 `wca ext ls`、`wca session` 答 | agent-wca |

- attention 主力是 `check ask|notify`（散文說只判不收）：每條比對 `ls --state all -j` 與 `readings` 前後不變；七種 `bad format` 各一條。
- aos-mcp：真的跟 `aos-mcp X` 走一次 MCP（initialize、tools/list），工具名、description、inputSchema 要和 `tools ls -j` 一樣；沒 X 也沒 `AOS_AGENT_SELF` 要非 0。
- image：歷史裡 `"media"` 的形狀、複本在 `X/agent/` 下且檔頭對得上、`history ls` 的 `[image …]` 標記；沒圖時空過（可選項，agent-image 是正控）。
- wca 離線就能帶（`X ext add wca` 不用頁面）；只查存在與檔案。
- fixture：`tree-agentext.sh`（反例 agent-bare：拿掉 compact、tools-call、llm-self）與 `tree-agentext-{attention,image,mcp,wca}.sh`、表 `kinds-agentext*.tsv`。fsm-text 預設帶那三個，核心與別線的 fsm-text agent 都合那三夾。
- 散文沒動；五夾 readme 表各加 decl 一列（llm-self、aos-mcp 沒檔表）。

## 驗了什麼

- 私有複本（51378f7cf＋本線檔，即 b4197fc54 的內容）`proto9/test/run`：1346 過 0 不過（fit 1027、fit-test 152）；fit 24 spec × 37 物件 44–57 s。
- folder、stopped、root、kernel、proc、核心 agent、agent-bare 都不合；attention 最慢 417 ms。

## 實作不合

沒有。

## 留給窗口

- **誤交**：decl-eca 的 b4197fc54 交的是本線 26 檔（與工作樹一字不差），eca 自己的 decl、tree-eca*、kinds-eca* 還沒進 repo。
- **kinds-agentext-eca.tsv 沒交**：eca 的四個物件（eca、eca-noa2a、eca-codex、eca-claude-mem）合本線五夾；物件進 HEAD 前交會報「不認得的物件」，放工作樹，跟 eca 的檔一起交。
- `tree-agent-timer.sh`（timer-src-1220）有競態：最後一次 restart 後只等 `agent status`，就讀 `timer ls -j`；負載高時 4 條 need 不過（一次見到，兩次重跑都過）。
- `proto9/test/fit/README.md` 沒列各線 tree-*、kinds-*（同前幾條線）。
- 散文沒說清：aos-mcp 該不該拒沒帶 aos-mcp 的 X（現在照樣服務）、叫不存在的工具回什麼（現在只送 `list_changed`）；`wca session -j` 沒會話時印什麼；attention `status` 第 2、3 行字樣沒定；`agent compact`、`tools call` 用法錯的碼沒定（實作都是 2）。
- 第 2 波候選：attention 的 ask／notify／next、compact 本身、跑真工具、image 的 `--image` 拒收（門在 say）、`ext rm`、aos-mcp tools/call、llm-self 的環境變數、`wca new`。

## 檔

| 檔 | 是什麼 |
|---|---|
| [README.md](README.md) | 本檔 |
