# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 09:55（公司，上午）——alt（窗口）

寫的人：公司 alt。回覆繁中，白話、短，先講結論，選項框一框一題。細節每一步都在 `~/aos/scratch/alt-1223/state.md`。

### 他今天定的
- **今天不用 sol**（「要麼opus要麼sonnet，也就是直接claude task/subagent」）；fable 不走 fsm。能多派就多派。
- **重活交 duet**，任務書要寫照正規實作／調查流程、指定模型與思考程度、量效能。定名：`~/.claude-alt` 的是 duet（港口 `~/aos/peer/duet`，經 GitHub，不寄公司資料），`~/.claude` 的是 comp-duet。
- **「cpu/mem管理一下」**：這台吃 CPU 的一次一件，走 `~/aos/scratch/alt-1223/heavy <指令>`（共用鎖、看負載與記憶體、nice）；全套測試不在這台跑。規則給各線：`~/aos/scratch/alt-1223/load-rules.md`。
- **「以後都不要寫死，就用預設」**（已寫進 conventions/01）。
- 准刪且已刪：放錯路徑的舊草稿、aos-hub 兩把撤銷的金鑰檔（903cfa6）、今天換版留的舊安裝、過期暫存 1.3G。
- push：09:10 他准推過一次（到 824846cf6）；之後的都沒推，要他說。

### 活樹現況（公司 WSL）
- 安裝 **1b5ec4bac**（08:46 換的）。main 之後的（kernel --help 修正、peer-setup／llm-setup 的 --under／--name、aos-top 找新位置）還沒裝；**裝好之前不要在活樹跑安裝版的 aos-peer-setup、llm-setup**。
- 樹根只剩 `guanyu`、`llms`、`peer`、`repo-aos`、`user`。`llms/{api-local,api-proxy,eca-kernel,webchat-maigpt}`、`peer/{duet,manjaro}`；26 隻 agent 的 llm 行已改；舊的打包在 `~/aos/scratch/{peer,llms}-gather-1223/old.tgz`（llms 那包含信與 token，不進 repo）。
- **看門狗上線了**：`~/aos/watch/*.json` 四份政策加 crontab 每分鐘；pause 檔在就不跑。`llms`、`peer` 兩個 kernel 本身和 `duet` 沒顧（跟他說過，他沒回）。
- litellm 4000 由 api-proxy 做成常駐（`llm-proxy-4000.service`）。
- `~/aos/mnt` 還沒重掛（他的殼在裡面）。收攏時開著的畫面，eca-kernel 沒算到，關掉重開才算。

### 在跑的線（都是 opus 帶 sonnet 的子 agent）
- **csv-trial-1223**：CSV 小試驗原型，放 `thinking/2026-12/23/csv-trial-1223/`。
- **tree-tools-1223**：`wf/tools/aos-refs`、`aos-mv`（整理樹計畫第 1、2 步）；第 3～5 步（`srv` 連結）他還沒裁。
- **leftovers-1223**：修 C4、C7；把昨天沒問的題做成桌面網頁 `aos-待裁/leftovers-1223.html`。
- **duet**：#487 修 `kernold.sock_answers`（路徑超過 107 位元組連不上，p-orphan 三個不過的根因）、#519 全套測試、#522 補流程與模型要求。**它今天還沒回過信**（hub 上最後一筆是 12-22 19:24）。
- **comp-wsl**（#523）：Windows 樹換到 1b5ec4bac、win-eca 畫面那步，已放行，兩件都動工了；win-eca 的權限他 12-22 裁過（全開、Store 路徑留著、畫面那步做完才上活樹），照舊。
- **ops**（#521）：comp-duet 港口的計畫我審過了，六點要它改；港口我在下次換版後架（hub 是本機 bare repo `~/aos/peer/.hub/comp-duet.git`，指令在 `~/aos/scratch/comp-duet-1223/review.md` 第 5 節）；港口的 agent 用哪個帳號要問他。

### 等他的
- direction-1223 七題（桌面 `aos-待裁/direction-1223.html`）、tree-tidy-1223 三題（`thinking/2026-12/23/tree-tidy-1223/README.md`）：他說要先看。
- 下次換版：等各線交完加一次全套測試（等 duet；它不回就只能在這台跑，約 17 分鐘）。
- 沒推的：aos main、aos-private `1c492a9`、aos-comp-wsl `a9a82e5`。
- 家機：已寄信（#516、#520）請家機窗口照做收攏，等他在家說；提醒過複製法的洞。
- `proto9/tool/llm/README.md` 超過 4 KB；guanyu/control_sender 停著的 fsm-text 環境變數還指舊的 llm-proxy（ops 知道）。
