# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-04 下午（公司，eca-aos，Fable 5.2）——第一版介面與行為做完、一頁給使用者看；ops 報的 resume 空 result bug 修好已裝；使用者在忙公司的事

**session 內授權**：
- 使用者（逐字）：「我還在忙公司的事情，我會慢慢看這些。不過我偶爾會有一些想法，就請你記錄起來，累積一段後派fable去想想。」「我要先忙公司的事情，我慢慢看。你想先做就先做」「沒意見，總之先做，做完最後我就看他的界面和他的相關行為」「**重點在於極輕量、單純，KISS原則**」（每份派工書都寫進去）「我現在沒空，你先忙」。他講想法→逐字續記進 [aos底下與元表-1204](../proto8/thinking/2026-12/04/aos底下與元表-1204.md)（現在到第 23 段，下一段第 24），只記不評。
- push 照舊 16:50（16:45～17:00 不交件）。寫時間先 `date`。題目給法：大題一次一題、小【擬】三條一批；他很忙，不催。

**今天定的（原話在上面那個檔，檔尾有逐條清單）**
- 早上（第 5、7、8 段）：`.aos/decl` 當 meta 宣告檔；查找先 `X/.aos/<介面>`、再物件、最後 `.meta/index`；`ctl`／`state` 歸 aos proc；過去的東西會整個重寫。
- 第 10、12、13 段：call＝類似 fork（用自己頭上的 kernel 與環境起另一個 proc）；直接 call 出來的算呼叫者的一部分；資料夾被 call 只看 `X/.aos/.meta/call`；kernel 的 `exec` 是正規的起 proc 方式、`procs_ctl add` 把有 aos proc 介面的東西納入管理。
- 第 14、15、17 段：停／繼續、整棵搬走＝後續；kernel 必須只有 `exec`；名冊只有活著的（沒有 `forget`、不記結束碼）；被 `add` 就是同意被 kill。
- 第 19、20 段：直接 call 不在資料夾留東西，選乙＝預設不留、明講才擺；「相關資訊就留在aos那邊，跑的時候依據cwd」；「可以學./.claude，留一些東西」。
- 第 21 段「都按照推薦」：kill 一個 kernel＝底下一整棵、連同直接 call 出來的全部跟著死（圈法是 kernel 實作的自由）；判一格算不算數加「而且不是殭屍」；`procs_ctl` 改成一支用 call 的小程式（取代 11-25「一行一道，寫進去不等」）。第 22 段：兩小條沒意見（最上層 kernel 建議圈不強制；被 add 的在 kernel 死時只消失連結）——仍標【擬】。

**產出**
- **給使用者看的一頁**「aos 第一版：介面與行為」https://claude.ai/artifact/AyGSRm2zPWAnfGsZy5Mx83 （14:25 發佈；源檔 `proto9/docs/pages/iface-1204/`）。腦力激盪頁（早上、第 3 版）https://claude.ai/artifact/Fdju6cypoXPkJM5srhHGaY 沒再更新。發佈用 tmux `alt-ideas`（cwd `~/.aos/scratch/ideas-1204/html/`）：改那裡的檔 → send-keys 請它發（先 `C-u` 清輸入列；送完看有沒有真的送出）→ 等它 touch 的記號檔 → 抄回 repo。
- 規格 [kernel與proc第一版-1204](../proto8/thinking/2026-12/04/kernel與proc第一版-1204.md)（午後照第 21、22 段改；第 8 節「相關行為」十條；第 7 節尾記了原型與條文不完全一樣的 5 處）、[待定](../proto8/thinking/2026-12/04/kernel與proc第一版待定-1204.md)（小【擬】1～25）、[kernel被kill之後](../proto8/thinking/2026-12/04/kernel被kill之後-1204.md)（三題選項與實測，已裁）、[依cwd找](../proto8/thinking/2026-12/04/依cwd找-1204.md)（記帳版的實測與三題；頂端有我照 KISS 收成「不記帳」的註）。
- 原型：[kernel-first-1204](../proto9/experiments/kernel-first-1204/README.md)（`aos-call` 55、`aos-kernel` 248、`aos-kclient` 43；cgroup v2 一種圈法；73 項）、[agent-first-1204](../proto9/experiments/agent-first-1204/README.md)（對外六樣＋`aos-here` 49 行依 cwd 找；三題開關與 demo-q1～q3；76 項）、[kernel-kill-1204](../proto9/experiments/kernel-kill-1204/README.md)（各種圈法的實驗，留著當依據）。
- agent 介面三份（[pseudo](../proto8/thinking/2026-12/04/agent介面pseudo-1204.md)、[簽章](../proto8/thinking/2026-12/04/agent介面簽章-1204.md)、[規劃](../proto8/thinking/2026-12/04/agent介面規劃-1204.md)）沒動，仍未裁。
- **ops 報的 bug**（eca-claude `--resume` 先吐的 task-notification 空 result 被當成回答）：core `3dd6edaf2`、範本 `1456e74ec`，`install.py` 13:51 跑過（使用者點頭），已回 ops 兩封 DONE。沒做：知識庫 `troubleshooting.md:25`、`clock.md:58` 的措辭；`type: result` 沒有 `result` 鍵的錯誤 result 歸類。

**還開著（等使用者，他說會慢慢看）**
1. 他看那一頁之後的意見。頁上「已知的洞」7 條（add 進來的 kernel 沒被圈、同帳號的 proc 自己寫上層 `cgroup.procs` 就逃出圈、從殼起的最上層被 `kill -9` 底下照活、每次 `exec` 多約 33～38 ms、起不來時那格先出現幾 ms、`aos-here` 不防 PID 重用、圈不了時 `kill` 一律回 1）。
2. agent 三題（各有 demo）：題 1 插話（已問，沒回；推薦照他 pseudo code 的順序）、題 2 `prompts` 怎麼露、題 3 call 一個 agent 的夾是什麼；小【擬】19。
3. 依 cwd 找的三題（我先照推薦做了，【擬】）：只記活著的還是也存硬碟下次接著跑（他說「依據cwd決定要繼續哪個sessoin」，偏後者；現在只做活著的）；`./.aos/` 可以留哪一類（現在：人明講才寫）；經 kernel 起的要不要也依 cwd 找得到（現在：不，從 kernel 的名冊找）。
4. kernel 與 proc 小【擬】25 條；早上那批（題 5、題 4 後半、調查題 A namespace 升必須？〔讀成不升【擬】〕、調查題 B 宣告檔寫法、小【擬】1～11）。

**仍開著（照舊，見 git 歷史 12-03 那條）**
- 第十一輪 agent-sock-1202 剩的、改名 7 條【擬】、core 的兩題、家機要跑的幾套、12-01 thinking 的 16 處 spec 改動、`proto8/kernels/README.md:12` 的舊名——使用者說過去的會整個重寫，先不追。
- 信箱沒有欠的信（ops 那封已回 DONE）。背景沒有還在跑的子 agent。
