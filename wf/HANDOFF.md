# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-21 14:45（公司）——alt（窗口），compact 前

寫的人：alt。回覆繁中，白話、短，先講結論。opus 只指揮，事情給 sol（goal set＋say；sol 常偷改沒點名的行，一定逐行看 diff；sol9 最常犯，ext-register 已改用 sol8、sol6）。設計題由 fable／astra／argon 三方一起做、互相討論（user.md 已記）。wca 不碰 aos；qwen4 那台變慢就停、以同事為主（現在停著）。

### 他 compact 後要接的：資源框架（resource-framework-1221，opus 帶隊、背景跑）
- 題目：他 12-20 第 749 段的「kernel 管資源的通用框架」：cost 介面、stat 介面、介面的介面（stat 怎麼 add／sub、兩個時間點的 diff），llm kernel、eca-kernel、attention、將來信任 kernel 共用一個 lib。
- 進度：sol 收料完（thinking/2026-12/21/resource-framework-1221/survey/ 五份）；初稿 fable.md、argon.md 已在 drafts/，astra 的還在寫。
- 兩份初稿的共識：stat 是一個時間點的扁平 JSON 讀數；「格式」給每欄一個 kind（counter、gauge、peak…），kind 決定怎麼 sub／add；cost 也是一個 stat（宣稱一次呼叫會造成的差值）；一個小 lib 只做 sub/add/merge，不管政策；不用的 kernel 照樣合法。
- 兩份目前的分岔：stat 叫 `stat` 還是 `readings`（fable 推 readings、argon 推 stat）；cost 檔放 `X/.cost` 還是 `X/cost.json` 或不放檔；cost 一個數還是區間；kind 只用宣告式還是可掛程式；limits 要不要加 min（信任用）。
- **他說「我要補幾句」**：已叫帶隊的三份初稿寫完先停，討論輪等他的話轉過去才開。**他的話一到，SendMessage 給那條線（agent id acdee9f8293a32215）**。
- **他說「報告弄好後先不要交出去」**：不 commit、不做桌面網頁、只回報 alt 等著。

### 其他在跑的（背景 agent）
- ext-register-1221 第四棒（a82c2b899f0fafb5d）：第 5、4b、6 批，sol8、sol6。已交 4a ae91ff102、2 1531960ab、3 eb3177256。
- fit 重跑（a3dc361f2034910eb，sonnet）：負載低時確認 fit 不過都是逾時。
- spec-zh sync（背景殼，log ~/aos/scratch/spec-zh-sync-1221.log；要帶 SPEC_ZH_PROXY=/home/guanyu/aos/run/root/kernel/procs/llm-proxy，工具預設是家機路徑——該修）。

### 今天下午做完的
- 14:00 換版：保險 session 從 git archive 裝 ec67b029b、13:58 停起，全過；舊 home 已刪；ops 確認沒掉信。之後的 commit（small-fix 7891e6443、ext-register 2/3、status-pictures 5437cb8d4、newcomer-r4 ad91034ba 等）等下次換版。
- 新 fsm agent `fable`（repo-aos 底下，llm-proxy anthropic-fable --effort high，按 token 計費）。llm-proxy 登記 `smart-and-can-draw-image`（openai-image-gen、luna low）；llm-local 開 --effort、qwen4 預設 low。peer-manjaro 加 --eca-kernel（其餘早就有）。
- 他今天裁的：decl 放寬（刪 aos decl --check、"optional": true）、第 3 波不做；檔尾換行改測試交修正；attention 頭尾標點不算；~/.claude 痕跡不用清；~/aos/mnt 舊掛載他自己處理。

### 下一步
- 新人第四輪 K18～K22（文件與提示一兩句）派一條小修；llm 訊息用錯鍵（content）時默默送空題目——應報錯，併進去；spec-zh 預設路徑寫死家機也併進去。
- W 與 test 加 --log 要刪掉重建，等 wca 沙箱重建 test 時一起做。
- 17:00 照例推 aos 與 aos-comp-wsl（只 main、有衝突停）。
