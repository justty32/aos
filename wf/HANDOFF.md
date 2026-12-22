# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。


## 2026-12-22 10:00（公司，compact）——alt（窗口）

寫的人：公司 alt。回覆繁中，白話、短，先講結論。今天規矩：sol 代替 sonnet，opus 只指揮審 diff（公司 sol、sol2～sol9，aos-comp-wsl/fsm-sol，llm 走 llm-proxy work）；設計題 fable、astra、argon 一起、opus 主持；他 12-22「都走正規調查與實作流程」。信標題不加開頭詞（「拿掉吧」）。公司 17:00 關機；17:00 前常設 push aos main。

### 在跑的線（背景 Agent，交件會通知；compact 後通知照樣進來）
- fulltest-1222：換版前全套測試，釘 H（lib 改名前）對 B=5770aa8e0；等結果判斷能不能換版。
- cost-step1-1222：資源框架第 1 步（spec/cost/、錢與時間型別、小 lib，不改現有行為），正規實作流程。
- agent-ops-1222：top、看門狗、fork 一條正規調查＋設計（fable/astra/argon，opus 主持），出 thinking/2026-12/22/agent-ops-1222/ 與選項框；他答後同線走實作。
- comp-wsl（信）：Windows wca 繼續推進（他「能加上的功能就繼續加」）：真頁補測、補工具（只限工作夾）；PowerShell 或更寬的檔案存取要先問他。

### 今天定的（都已 commit，未 push）
- 交件：pointer-sock f53b1f51a（commit 訊息被別線蓋過、已 amend 改正）、title-word-rm 7fb851902、aos-private b67efc3（家機要重起 chores-home、重做 butler 提示、重起 sol～sol3）、spec-zh-tool b75a80bae、spec-zh titles aa48b16be（444 處機械替換，spec-zh 不在 git）、newcomer-r5 4b038ddcf（1～9 全過、第 10 站卡 K23/K24 → d66cd3f67 修文件，不裝檢查器：他 12-21 刪 aos decl --check）、install docs 04/05 英文 d5c8df153、lib 改名 4cc4f5ec8（留 aospath/aoslib/aostool 轉接；已告 comp-wsl 跟版時要改的）、資源框架設計 2070dcf24＋裁定 U1 spec/cost/、U2 llm.tokens/v1、U3 cost.json（8ffad7395）。
- wca：WSL 的 W、test、test-2 停了（他：MaiGPT 給 Windows 用，WSL 要用改 Edge）；箱子設定留著。Windows wca-maigpt 真頁通過（問答、收發信）。規矩改成「wca 可用 aos 功能，不參與 aos 開發」（user.md f9679ff51）；第二段 handin/takeback 歸 guanyu/ops、給公司專案。
- ops 接上 Gmail（~/.claude 帳號，Duet 同帳號），讀回信都通；定時看信他自己跟 ops 說。
- TECO 公開法規報告 ~/aos/scratch/teco-ip-1222/report.md（不交）；下一步要他拿合約。

### 收工前（17:00 前）
- wf/tools/repo-check；HANDOFF；thinking/quotes/aos-濃縮版原話/README.md 接百字總結；push aos main（只 main、衝突停、不 force）。
- 換版：fulltest 若沒新壞，可跟他提換版（裝上 pointer-sock、title-word、lib 改名等）；照 dev-env/04 保險 session。
- 待辦：remount ~/aos/mnt（他不在裡面時）；舊 test 備份 ~/aos/scratch/wca-test-bak-1222、rf 備份 ~/aos/scratch/alt-1222/rf-bak-1222 留著。每條線的暫存檔要分開放（今天共用 scratchpad 被蓋過兩次）。

