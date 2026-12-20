# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-20 晚 20:30（家機）——main（窗口），收工

寫的人：家機的 main。回覆繁中，白話、短，先講結論。他要「事情盡量交給 agent 做，你就負責跟我交流」：opus 帶隊、sonnet 做事；fable 只給架構。照慣例能定的別問；要他裁的用選項框。派工量：同時最多兩條線、一條一次一個 sonnet（16:30 記憶體爆過）。

### 今晚發生的
- 傍晚到晚上交的：新人第二輪（9b34b2f6a：K1 過；K7 卡在 eca 不肯，他裁 K11「照做」，明天改 install/system.md 或手冊並重跑第 7 站）；small-fix-b（c03fbf029、2a4b9b621：wl-copy 等不擋停樹、停樹時 webchat 送話中印警告、替身夾規範 base/real.md、舊條號、新人 K12–K16 文件）；audit-tails（d35774325、592939edb：他傍晚五裁決＋outbox.json 讀不懂就不起＋ledger 4096）；mnt-eca（0a18dd961：portable 的 stub 讓從 ~/aos/mnt 打 aos call eca 找錯 agent，修在 aosmt.obj_of_self，加 stub-view 測試）。
- 換了兩次版：19:48 他打（592939edb；舊 aos-shutdown 又被 wl-copy 擋，他再打一次）；20:07 樹外保險 session 換（b29c41496），20:16 用他平常環境重起（env -i 起的樹 PATH 沒 claude）。現在從 mnt 開 eca 好了。
- 他罵「低級錯誤」：測試全綠卻是他撞到。已改規矩：**他平常從 ~/aos/mnt 進活樹**（user.md）；換版關卡在 [dev-env/04](workflows/dev-env/04-DoneWhen與proto9.md) 換版那節第 0～3 步（樹外一次性保險 session、在 scratch 掛載照他的用法實走、碰路徑跑 testing/03 整套驗法、想清楚每段跑哪一版、換完當場驗）與當晚學到的五條。**下次換版照那節做。**

### 明天（家機剩的，或公司）
1. **tg 起不來**（從 19:48 起）：aos-private/tg/tgproc.py:98 還叫 self.declare（decl-v2 拿掉了），手機那條不通。第一件修。
2. next-reinstall 剩的「換完看」：eca-kernel 上限（claude code 10、agy 3）與各 eca llm 行加 --eca-kernel；六隻拿掉 --from；aos-private 的 spec-translator、butler、opus .exec 改 meta.json mapping（他授權過）；套 ~/aos/scratch/main/aos-private-mail-v2.patch；刪舊 X/.decl；peek a2a、timer、peer。
3. **公司**：他說明天去公司先 git pull、自己 rm -rf home 重裝再 boot。boot 前公司窗口要先把 aos-comp-wsl 的 maigpt-page 分頁腳本改成讀 W/webchat/token 放 X-Aos-Bridge，不然分頁全 403。公司是舊版時家機寄過去的信沒 status 會被拒，他裁「等公司換版」。公司的活樹也要照 next-reinstall 那類項目查（hook 的 --status 等）。
4. 接著派（兩條兩條）：K11 改提示並重跑第 7 站；audit-tails 剩的小尾巴（ns hide 改名、abstract socket、setsid、aospath .pyc、timer 輸出上限）；chores 搬進 aos-private/chores-home；decl 第 2、3 波等他說；aosargs、ext-register；compact 偶爾卡住查原因。
5. 掛著不急：switch-holes 已收；替身夾的程式；生圖兩隻；#13 Windows（下週）。

### 收工後他聊的（都記在 thinking/2026-12/20/decl-trust-view-1220/）
decl＝降低適配成本；信任、視角是以後的 kernel 與標準；招牌改成「基於unix哲學的，AI agent時代的奇異作業系統框架」（進度 slogan-1220，英文措辭要他點頭）；想 2027/01/01 發佈（窗口建議 v0.1 預覽、12-27 凍結、末幾天跑新人全站；卡公司政策）；看了 orca（收編 CLI 那點撞了，aos 站「agent 住的作業系統」）；他提 kernel 管資源的通用框架（進度 resource-framework，要做時請 fable）。原話要搬進 thinking/quotes（他說明天讓 agent 搬）。

### 狀況
- alt（~/.claude-alt）本週額度用完，凌晨 4 點重置；任務信叫它用 --status 回，要改成新格式。
- 保險 session 他在自己的 ghostty 裡 --resume 過，一次性的，他關掉即可。
- 23:00 例行 push：今晚收工已 push。aos-private 他 12-20 晚叫開了私人遠端 github.com/justty32/aos-private 並 push（之後照常推）；家機 ~/repo/aos-comp-wsl 原本是空的，已 pull 到 85cf5db，有 maigpt-page，帶 token 那件可在家機改好推上去。
