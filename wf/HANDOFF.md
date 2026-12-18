# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 15:35（公司）——`alt`（窗口、派工）第四次 compact 前

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。回覆繁中，白話、短。

### 授權與時間

- **今天 17:00 他離開公司，這台週末可能關機**（他選「會關機或不確定」）。明後兩天（12-19、12-20）他在家，已告訴執事（#215）。
- **17:00 前要做**：收 fable、寫交接、推 `~/repo/aos`（只推 main，有衝突就停、不 force）。`aos-comp-wsl` 已推（`d87e165`）；`llm_proxy` 由 llm-proxy 推了（到 `b747612`）。
- **今天不重裝 `~/aos/home`**：下午這批還有線沒審完，他又不在這台。留到下週一。
- **額度**：Claude 帳號只剩約 10%，明天 16:00 重置；他說「照跑」。審查優先交 astra 與 wca（不吃這個帳號）。
- **真 CLI 測試**：他說「允許。反正只要用最便宜的haiku或luna，那想試多少次都可以」（記憶 `real-cli-cheap`）。「codex, pi先別動」。
- **wca 上場**：`webchats-maigpt/test` 的模型改成 `GPT-6.1 Sol`，timeout 900。網頁分頁要他在 Windows 開著。寄了試信 #224，還沒回。下拉選單的名字：Claude Haiku 5.5、Claude Sonnet 5.5、Gemini 3.8、GPT-6.1 Sol、GPT-6.1 Terra、GPT-6 Luna、Grok 4.7。
- **astra** 的自動 compact 門檻設成 80000（`agent/compact_at`）。

### 今天下午交的（都在 main，沒重裝）

- 小尾巴：`6ed5968cf`、`4c00331b1`（文件拆分、舊名）。
- 補型別第一批：`5b23b3eb9`、`c09b6c023`（審過）。
- preset 一串模型（llm kernel），審了六輪：`5e6a16dcb`、`a7e754e60`、`bc9cb6539`、`c23eeb70a`、`2e929016c`、`bc876a71f`。他的裁決：「隊頭重挑」「換模型就再跑 hook」「hook 時讓出隊頭」。**他同意：第七審只剩邊緣狀況就停，記成待辦，跟著重裝上線。** 第六輪修正（opus）在跑，交件會寫到 `~/aos/scratch/tails-fix6.*`。astra #222 與 opus 的第六審內容在那份派工裡。
- eca compact 預設走 `/compact`：`92821ca4f`。它的審查（astra #210、opus）交給 fable 一起修。
- 港口改用安裝裡那份：`49567c99d`、`07263aebf`（審過）。名字 `aos-peer-setup` 是他定的。**重裝後**要跑：`AOS_HOME=~/aos/home ~/aos/home/bin/aos-peer-setup manjaro --self comp-wsl --root ~/aos/run/root --ports ~/aos/peer --repo git@github.com:justty32/aos-hub.git --window <alt 的根>`。
- 記下的想法：`d8c30b3d3`（閒著的 agent：kernel 守入口、定時醒，他說「這個都很不錯」）、`3db5e2d25`（user 與執事可能搬到 Windows，等使用者）。
- comp-wsl：`2e86e8d`（aos-kernel 改名）、`d87e165`（ProjFS 的 aos-mount），已推；comp-wsl 重起過。留給他的：`%TEMP%\pfx-exp` 重開機後刪、`C:\Users\WG-Guanyu\aos-mnt-probe` 不是我們的。

### 在跑的（fable）

- **eca 施工**：他的原則「子類的實現會覆蓋掉父類」。他選了四項：
  - 1：claude 擴充預設開，記憶「全部照規範開」；
  - 2+5：歷史與取消跟 CLI 對齊；
  - 4：agy 續接時系統提示生效；
  - 6：guard 畫面外也有。
  - 3 和 7 的 codex、pi 不做。
- 15:30 請它 16:30 前收：做完的交 `~/aos/scratch/eca-ov-<X>.msg/.files`，沒做完的寫 `~/aos/scratch/eca-override-1218/STATUS.md`。工作區現在有它沒交的檔（`proto9/lib/agent/**`、`proto9/spec*/agent/**`）。

### 下一步

1. 收 llm 第六輪與 fable 的交件、commit、送 astra 審；17:00 推 main。
2. 下週一（他在公司）：重裝，跑 `aos-peer-setup`，`lib/agent-1207` 舊路徑，bin 舊名。
3. 家機：架港口那一頭（`thinking/2026-12/17/link-sandbox-1217/15-上線.md`），改用 `aos-peer-setup`。
4. 待辦：超過 1000 隻的壓測他說不用；codex、pi 以後再說。
