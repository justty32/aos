# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-20 下午 14:30（家機）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論。他要「事情盡量交給 agent 做，你就負責跟我交流」：每件派 opus 帶隊、sonnet 做事；fable 只給架構（他今天兩次覺得不必要：kernel 一族那份被他罵「太蠢」，進度簡化他說「也不需要fable簡化了」）。他今天火氣大，別問照慣例能定的事。

### 授權與狀況
- 不 push（家機 23:00 例行照舊；本機比遠端多 60 多個 commit）。
- 他當場授權刪的都刪了：cost 整套、call-abi-rest、11-14「wf/temp/xxx」那句、Claude Code 樹外雜物（newcomer、notify-miss 對話夾、四筆舊信任紀錄）。
- 活樹我做的：repo-aos 底下起了 `chores`（human，三個鐘＋timer_failed hook，頁寫在 chores/logs/timer/），起了 `alt`（eca-claude，CLAUDE_CONFIG_DIR=~/.claude-alt，他要「把它的每週額度消耗完」：派了稽核 alt-audit-1220，只寫 thinking/2026-12/20/alt-audit-1220/，做完寄信給 main）。
- 活樹舊 X/.decl/*.json（16 個）：他說「沒人讀沒人寫的就刪掉」，但現裝版還在讀寫，**換版後刪**。

### 換版（等他說換；帶的東西在進度 next-reinstall）
換版後要做：套 ~/aos/scratch/main/aos-private-mail-v2.patch 到 ~/repo/aos-private（管家、tg 的 mail 新格式，不 commit）；chores 的 timer_failed hook 重掛（拿掉 --status，見 03-換機）；alt 的任務信叫它用 --status 回信（換版後會退 2）；eca-kernel 上限 claude code 10、agy 3，所有 eca 的 llm 行加 `--eca-kernel <活樹 eca-kernel>`；llm 行拿掉 --from（llm-from-1220 會列清單）；刪舊 .decl；spec-translator .exec 改回連結；看 peek a2a、收信、timer。換版前 chores 的信會被舊 mail send 拒（頁照寫）。

### 他今天的裁決（細節在各線 README）
- decl v2：{envs, requires, use, use_way}；use_way shell 時每條是字串或字串陣列、`<use> -c`；**全部 require 退 0 才通過**，不加任何例外；說明與檢查共存，查不了看說明；傳輸格式 decl 不管。v1、cost 整套退場。
- kernel 一族：fable 那套作廢。eca agent 的 llm 行跑 eca-llm，`--eca-kernel K` 寫在行裡，K 有名額回 0，聽不聽是對方的事（eca-slot-1220 做完）。
- mail：必填只剩 id、from、to、title，status 刪掉，JSON 想加啥都行（mail-v2-1220 做完）；attention 靠標題首字或 JSON key 都行（他：「隨意」）。
- 點子清單照推薦：portable 用檢查；日常雜事已上線；tree-draw、pictures.md 做完；newcomer 第一輪跑完（卡點 K1 信任對話框等，待修）。
- 檔案大小：給人看的嚴守，人不看的放寬三倍（size-rule-1220 在做）。中文 spec 頁不進 repo，要時產生並同步（**還沒派**，等 mail/timer/llm 線交完）。timer 寫進 src（timer-src-1220 在做）。進度檔：內容想寫啥都行、日期可不寫、分檔結構保留、做 progress-view／progress-view freeze、線 README 為唯一紀錄（book-simple-1220 在做，不用 fable）。

### 在跑的線（背景 agent，compact 後通知照樣會來）
alt（活樹 eca）、book-simple-1220、size-rule-1220、timer-src-1220、llm-from-1220。

### 接著要派
- decl 第二波第二批 decl-agent-1220、decl-llm-1220（等 timer-src、llm-from 交）；第三批 decl-agentext、decl-eca。簡報在 thinking/2026-12/20/decl-fit0-1220/wave1.md。我已照慣例定：唯讀 require 可以自開暫存夾當樣本（decl-cmd 問的）；14 條傳輸格式留說明。每批後原本要跑 spec-zh gen，中文頁出 repo 後就免了。
- 修程式：decl 各線查到的不合規（bin/ 8 個別名、proc 沒寫 X/state、proc hook 沒擋 -b、aos stat 無路徑）、newcomer K1/K3–K6、llm 第三個洞（llmkpart RecursionError）、eca-kernel 兩個小毛病、spec-zh 標題對照 bug、scratch down 自己殼誤算。
- 第二波舊單：aosargs、ext-register 往上 import、aos_xxx 改名（最後做）。
- 中文 spec 頁出 repo（spec-zh 改成要時產生並同步）。
- 還沒問他的：limits-live（llm-proxy 上限多少）、#13 Windows（下週）。
