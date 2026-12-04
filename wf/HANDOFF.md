# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-04 午（公司，eca-aos，Fable 5.2）——call＝類似 fork、kernel 與 proc 第一版（已裁＋原型）、agent 介面（三題待裁）；使用者在忙公司的事

**session 內授權**：
- 使用者（逐字）：「我還在忙公司的事情，我會慢慢看這些。不過我偶爾會有一些想法，就請你記錄起來，累積一段後派fable去想想。」「A.甲。B.甲。接下來我要忙，你能做的先做」。他講想法→逐字續記進 [aos底下與元表-1204](../proto8/thinking/2026-12/04/aos底下與元表-1204.md)（現在到第 17 段，下一段是第 18 段），只記不評；累積一段或他說「派」再派 fable（產出先放 `~/.aos/scratch/ideas-1204/`，回來抄進 thinking、交件、報他）。
- push 照舊 16:50（16:45～17:00 不交件）；本機領先遠端十幾個 commit。寫時間先 `date`（今天估錯過）。
- 題目給法：大題一次一題、小【擬】三條一批；他很忙，不催。

**今天定的（全在 `proto8/thinking/2026-12/04/`，原話第 5、7、8、12、13、15、17 段）**
- 早上：`.aos/decl` 當 meta 宣告檔（格式待設計）；查找先 `X/.aos/<介面>`、再物件、最後 `.meta/index`；純 aos 物件擺 `.aos/agent` 允許不要求；`ctl`／`state` 歸 aos proc；舊「`decl/xxx` 在＝有」丟棄；過去的東西會整個重寫。
- call（第 10 段）：aoslua 的 call＝類似 fork，用自己頭上的 kernel、自己所處的環境起另一個 proc；目標是檔案＝exec。
- 第 12 段：直接 call 出來的算呼叫者的一部分，名冊不多一格。第 13 段：資料夾被 call 只看 `X/.aos/.meta/call`；kernel 的 `exec`「幾乎算是語法糖，又或者說是正規的起proc方式」；`procs_ctl add`「用於將具有aos proc介面的東西納入管理」。
- 第 14、15 段：停與繼續、再起、整棵搬走＝後續（「普通人只要知道我能起、能kill，就這樣」）；kernel **必須的只有 `exec`，其餘全部可選**。
- 第 17 段：名冊只有活著的（kill、自己結束、當掉都當場沒了；沒有 `forget`；不記結束碼與死因——取代 11-26「forget 才消失」、11-25 死因留表）；被 `add` 就是同意被 kill。

**產出**
- kernel 與 proc：[kernel與proc第一版-1204](../proto8/thinking/2026-12/04/kernel與proc第一版-1204.md)（第 3 版，現行）、[第一版待定](../proto8/thinking/2026-12/04/kernel與proc第一版待定-1204.md)（頂端已裁框；小【擬】15 條沒問）；第 2 版 [重想](../proto8/thinking/2026-12/04/kernel與proc重想-1204.md)、[待定](../proto8/thinking/2026-12/04/kernel與proc待定-1204.md)（題 1 甲、2 甲、3 延後、4 乙）留著對照。
- 原型 [proto9/experiments/kernel-first-1204](../proto9/experiments/kernel-first-1204/README.md)（`aos-call`、`aos-kernel`、`aos-kexec`，43 項全過；照沒裁的 15 條小【擬】做）。
- agent 介面（第 16 段「先設計pseudo code，然後提取函數簽章，再來規劃相關的」）：[pseudo](../proto8/thinking/2026-12/04/agent介面pseudo-1204.md)（引使用者 11-06 `func agent(llm, prompts, tools)`、10-27 `one_round`）、[簽章](../proto8/thinking/2026-12/04/agent介面簽章-1204.md)、[規劃](../proto8/thinking/2026-12/04/agent介面規劃-1204.md)。
- 腦力激盪頁第 3 版 https://claude.ai/artifact/Fdju6cypoXPkJM5srhHGaY （11:48 重發；源檔 `proto9/docs/pages/ideas-1204/`；發佈用 tmux `alt-ideas`：改 `~/.aos/scratch/ideas-1204/html/brainstorm.html` → `rm DONE` → send-keys 請它同網址重發（送完看一下有沒有真的送出，沒有就再補一個 Enter）→ 等 DONE → 抄回 repo）。

**還開著（等使用者，他說會慢慢看）**
1. agent 題 1（已問，還沒回）：一輪做到一半有人插話／兩人同時說話，話什麼時候進去、回答算誰的（推薦照他 pseudo code 的順序）。之後題 2（`prompts` 怎麼露，對上 12-02「預設什麼檔都不寫」）、題 3（call 一個 agent 的夾是什麼）；小【擬】19。
2. 原型發現的三個規格問題（已報，沒改規格）：①kill 一個 kernel，底下的變孤兒、格跟著被刪（最大）②殭屍時 `.aos/proc` 還走得進去，要補「不是殭屍」③kernel 死後寫 `procs_ctl` 會卡住。
3. kernel 與 proc 小【擬】15 條（第 1 條＝直接 call 出來想被管的自己擺夾再 `add`、呼叫者不開 `procs/`，是 eca-aos 的讀法，他沒單獨回）。
4. 早上那批：題 5（三個操作與 11-26 八個並存，推薦兩邊都留）、題 4 後半、調查題 A（namespace 升 kernel 必須？照第 15 段讀起來已是不升【擬】，等他點頭）、調查題 B（宣告檔寫法：agent 簽章那份有三種候選）、小【擬】1～11。

**仍開著（照舊，見 git 歷史 12-03 那條）**
- 第十一輪 agent-sock-1202 剩的、改名 7 條【擬】、core 的兩題、家機要跑的幾套、12-01 thinking 的 16 處 spec 改動、`proto8/kernels/README.md:12` 的舊名——使用者說過去的會整個重寫，先不追。
- 信箱沒有欠的信。背景沒有還在跑的子 agent。
