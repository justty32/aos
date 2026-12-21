# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。


## 2026-12-21 22:59（家機收工）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論。opus 只指揮審 diff，改檔給 sol（家機 sol、sol2、sol3，aos-private/sol；他「讓sol做吧」「就跟公司那邊一樣」）；要 shell 的給一隻 sonnet。同時最多兩條線。

### 今晚家機做的（都已 push）
- 換版：樹外保險 session 關卡 PASS（test 2904 過），他在保險畫面打「換」，19:11 裝 57bd13459。保險不收窗口轉述的刪檔授權（他說「點名是下屬」也不收，04 已記；下次讓他在保險畫面打一個字）。紀錄 ~/aos/scratch/reinstall-guard-1221/。
- 換完做了：tg 修好重起（aos-private tg-fix-1221）；七隻拿掉 aos_decl、butler 換新提示；eca-kernel claude 10、agy 3；argon、alt、main、llm-proxy 加 --eca-kernel；六隻拿掉 --from；活樹 17 份舊 .decl 刪（備份 ~/aos/scratch/main/old-decl-1221-home.tgz）；chores 改從 aos-private/chores-home 起（三鐘＋timer_failed hook 帶在夾裡）。
- 交的線：user-md-trim（933a93c2a）、sol-stale（410ffd357）、decl-exec（cf583838b：Y/decl 可為可執行檔或資料夾、遞迴，等換版）、ext-register 第 6 批（cbe932887，整條收完）、chores-move（0cd336bb4）。新增 spec 或改 spec 時 decl 改寫成可執行檔（Python 為主）：寫進 writing-decl「Where」與 ws/keep（進度 later/decl-exec-python）。

### 20:10 之後：compact 完閒聊設計（都記進進度，原話第 751～767 段）
- later 新增：cost-types（成本寫成 spec 型別，收斂到錢、時間，函數要純、匯率也是讀數）、aos-c（定義句等他定稿；第一個 release 的樣子）、aos-outcomes（三個主打與各想法的分量）、agent-signals（低）、tree-snapshot（v0.2）。
- doing-code 新增待辦、未開工：agent-top（他「這太重要了」）、watchdog、agent-fork。開線前先問他。

### 公司明天（從 16:20 那條搬來，沒變）
- 早上換版（照 dev-env/04，保險 session；跟 guanyu/ops 約）；同時 comp-wsl 裝 Windows（~/repo/aos-comp-wsl/plan/win-fsm-live-1222.md，位置、名字、aos-boot 要他定）。
- chores 換成 aos-private/chores-wsl：照 thinking/2026-12/21/chores-move-1221/README.md「公司」那段（先 pull 兩個 repo）。
- 開小線：aos 寄信認得 Windows 指標檔 .sock（~/repo/aos-comp-wsl/plan/aos-pointer-sock-mailput.md），跟換版一起上。
- 公司的 sol 是下午 rm 掉的，要用得重 exec（家機的 aos-private/sol 可當範本，llm 那行改公司的）。

### 剩的（家機或公司都可）
- tg：他手機試一次（/who、跟管家一句），他說之後有空。
- 新人第 1 站照新 README 跑；下一輪加一題「你寫的 src 合不合 agent 界面」（進度 newcomer-round1）。
- spec-zh 缺 13 頁（可交 sol）。
- 等他裁：resource-framework A～D（他也說成本想好後可執行 decl 可設成本）、decl 第 3 波、abstract socket 要不要擋、招牌英文。
- user.md 8181 bytes、AGENTS.md 8190：再加規矩前先精簡。
