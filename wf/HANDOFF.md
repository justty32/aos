# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-21 16:35（公司收工）——alt

- 他「收工吧，把那些sol摘掉」、選「整個移除」：repo-aos 底下 sol、sol2～sol9 九隻已 kernel rm --kill（來源夾 aos-comp-wsl/fsm-sol 還在，fable、qwen4 也用它）。之後要 sol 得重新 exec；派工的規矩（user.md 說 sol3～sol9）明天要改或問他。
- 16:30 前又交了 decl-shell 9b26582b0、ext-register 4b 1680c0772，都推了；ext-register 只剩第 6 批文件。
- 給他三頁 artifact（只有他看得到）：資源框架報告 JmXgyE5vuvsJc6zv3k3wEB、aos 全貌 2zjsNNLx6nRkN7DFsvpCTv、舊的窄版現況 E1PZBxEDtWWk4uiTFFRZm8。資源框架 A～D 仍等他裁，報告檔不 commit。
- chores 報 user.md 超過 8 KB（今天加了設計三人），明天精簡。
- 下面 16:20 那條的「明天早上」照舊（換版＋Windows 裝機＋指標 .sock 小線＋新人第 1 站）。

## 2026-12-21 16:20（公司，17:00 關機前）——alt（窗口）

寫的人：alt。回覆繁中，白話、短，先講結論。opus 只指揮，事情給 sol（goal set＋say；逐行看 diff；sol9 不用、sol8 常多改）。設計題 fable／astra／argon 三方。wca 不碰 aos；qwen4 等同事。llm-proxy 同時上限他 12-21 調到 10。

### 明天早上第一件：換版（他裁「明天早上換」）
- 跟 ops 約（它說 17:00 關機，要留餘裕），照 wf/workflows/dev-env/04 用保險 session（tmux -L aos-guard、env -i）裝 git archive、停起、驗。
- 同時 comp-wsl 裝 Windows 那邊（他裁「明天早上裝」）：git pull C:\code\repo\aos、win-fsm\install.py 進 C:\code\aos\home、他的 Windows kernel 重起、kernel exec fsm-win-sol；之後在 comp-wsl 身上掛轉信鐘 win-fsm-relay（他裁）。步驟在 ~/repo/aos-comp-wsl/plan/win-fsm-live-1222.md；Windows 沒有在跑的 root，不用先停；要他定：來源夾複本位置（提案 C:\code\aos\src-mine\fsm-win-sol）、agent 名字與工作夾、他自己跑 aos-boot。
- 換版前先把沒交的線收完（下面），換版前可再跑一次 fit。

### 沒交、留在工作樹的（各線 README 有交接）
- ext-register-1221 4b：19 支檔寫好審好，全套測試沒跑完（登入逾時斷）；清單 ~/aos/scratch/ext-register-1221/b4b/files.txt、ops.json。剩：兩套全測＋hw.sh → 交 4b → 第 6 批文件 → 關 after-promote-fixes。
- decl-shell-1221（他三句：預設 bash、decl 可字串／陣列／物件、use／use-way／envs 都可不寫，預設 bash、shell、不加）：規範已審；檢查器與測試（sol4 寫）未審未跑；41 份 test json 加了 use_way。交接 thinking/2026-12/21/decl-shell-1221/README.md。
- resource-framework-1221：報告做好，他說「報告弄好後先不要交出去」——不 commit、不做網頁。等他裁 adoption.md 的 A～D（A cost.json／exec.json／profile.json；B .add/.sub 放格式夾或值身上；C readings／stat；D 宣稱與讀數可放物件值）。他還沒選。

### 今天下午交了、等換版的
small-fix 7891e6443、small-fix-2 44040124d＋7dc941398（K18～K21、llm 擋沒 text 的訊息、spec-zh 路徑；K22 放不下沒改）、ext-register 3 eb3177256＋5 3851a53b2、status-pictures 5437cb8d4、newcomer-r4 ad91034ba、根 README c6b97aedc＋82aeb5ed0（plan9 口吻）＋中文版 fdabd14ab。

### 明天要開的
- aos 寄信認得 Windows 的指標檔 .sock（他裁「要改」）：需求在 ~/repo/aos-comp-wsl/plan/aos-pointer-sock-mailput.md（mailput._hand_sock、mail-exec running()，用 aossock.POINTER），開一條小線，跟換版一起上。
- 新人第 1 站照 readme-zh-check-1221 README 的作法跑（新 README）。
- spec-zh 還缺 13 頁（3 頁被「程序」擋、2 頁程式碼標記、2 頁過時）。

### 其他
- Windows 第一隻 fsm agent 在 comp-wsl 做完（313d883、cc68b9c、b058f88；80/80、真跑一輪 luna、與 WSL 互寄）。名字他定：win-fsm、fsm-win-sol、測試用 luna low。wca 沙箱等 Windows 好了再推（他）。
- 登入逾時時活樹幾支會自己重起的行程（comp-wsl 的 eca、fable listen、control_sender 底下 fsm-text）有線回報不見；16:18 查 kernel ls 都 running。
