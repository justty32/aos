# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 早（公司 WSL，eca-aos，Fable 5.2）——呼叫格式 v0.0.8 定了基礎、kernel／proc 規範疊上去的草稿交給使用者整理；下一個題目是 agent 介面

**狀態**：使用者 09:2x「都弄好後跟我說，我要compact，之後再來討論agent介面」。**沒有子 agent 在跑**，沒有殘留行程。本機領先 origin 幾個 commit，16:50 例行 push（16:45～17:00 不交件）。活樹與 proto8 沒碰（使用者「別管proto8了」）。eca-aos 自己的細節在 [wf/ws/eca-aos/notes.md](ws/eca-aos/notes.md) 的「2026-12-07 早上」段。

**session 內授權**：照舊——他講想法就逐字記進 thinking（今天的檔 [呼叫格式-1207](../proto8/thinking/2026-12/07/呼叫格式-1207.md)，到第 6 段；討論 agent 介面時另開一份或續記）；大題一次一題；**小細節不要拿來問**（今天他對這類一律答「自己處理」「我們不管」）；KISS。Argon 可以叫來潤色或給第二意見（這台的叫法：`/mnt/c/Users/WG-Guanyu/AppData/Local/agy/bin/agy.exe -p … --model "Orchestrator (Argon)" --mode plan --print-timeout 840s`，**cwd 要在 /mnt/c 那側**，在 WSL 的 /tmp 或 repo 會一直要求登入）。

**今天早上定的（原話第 1～6 段，都在 [呼叫格式-1207](../proto8/thinking/2026-12/07/呼叫格式-1207.md)）**
- **呼叫格式 v0.0.8 是基礎**：一次呼叫＝根基＋argv（子領域、子指令、參數與修正）＋stdin → stdout/err＋返回碼；自己執行（可執行檔 N，或資料夾的 `N/.exec`）或交給對方執行（sock：檔案就是 N 本身、資料夾是 `N/.sock`；或 `N/.in`＋`N/.out`；第一行寫 argv、之後是 stdin），同一個格式。根基可以先提供子領域（`X/kernel.sock` ≡ `X/kernel/.sock`，寫入時省略 `kernel`）。**sock 帶點**。
- **一律「自己處理」**：返回碼只說「原則上0就是一切正常」；stderr 預設混在 stdout；帶空白的參數傳不了；env 不默認支援；路徑照執行那方的 cwd；`.in` 何時結束；對方執行時 exec 失敗分不出來。「等以後愈用愈熟，就自然會長出規範…但目前這些基礎規範就是這些。」
- 參數與修正是同一種東西，以 python argparse 為準；一秒從發起端算；`kill` 成功不輸出、失敗才 stderr；`rm` 只移出管理、要砍用 `rm --kill`；`state` 是單純的可讀檔案、跟呼叫無關；`status` 視同 `state`。
- `.aosm` 保持至高、只當入口指路、不管零散的；`kernel/meta` 留著位子、現在不需要。

**產出**
- 草稿（呼叫格式 v0.0.8 八條＋kernel v0.1.0～0.1.2＋proc v0.1.0）：**[proto9/user-advice/20261207-aos呼叫格式.md](../proto9/user-advice/20261207-aos呼叫格式.md)**（使用者「把東西寫到proto9/user-advice，我之後整理」；AI 擬、Argon 潤色、照第 4 段改過；檔尾列了 AI 自己加的五處與逐字原話）。**定稿由他自己整理**，別替他改正文。
- 過程：[規範草稿-v008-1207](../proto8/thinking/2026-12/07/規範草稿-v008-1207.md)（初稿、Argon 潤色版與八處歧義、改過的版本）。
- 沒改任何程式與 `proto9/spec/`。

**下一步：討論 agent 介面**（他 compact 後要談；他還沒說從哪裡談起）。手邊的材料：12-04 的 [agent介面pseudo](../proto8/thinking/2026-12/04/agent介面pseudo-1204.md)／[簽章](../proto8/thinking/2026-12/04/agent介面簽章-1204.md)／[規劃](../proto8/thinking/2026-12/04/agent介面規劃-1204.md)（當時三題沒裁）、原型 `proto9/experiments/agent-first-1204/`、12-06 的四合一 `proto9/experiments/quad-1206/`（agent＋proc＋tool＋kernel）、`proto9/spec/tool.md`；他過去的 pseudo code 在 `wf/user/advice/20261106.md`、`20261027.md`。今天的呼叫格式會直接影響 agent 介面怎麼寫（ask／say 是呼叫、state 是可讀檔案、env 不傳所以呼叫鏈要走 argv）——這是 eca-aos 的讀法，沒跟他談過。

**先放著的（他說的）**
- 12-06 晚題單頁 12 題（https://claude.ai/artifact/RMJ35sgQaJV8HWSjwEhe8Z ，`proto9/docs/pages/decide-1206/`）：「先等等，我想先把agent介面討論好」。其中幾題的前提可能被呼叫格式改掉（例如 env 不默認支援碰到 B1 金鑰被繼承），答之前要先對一遍。
- `quad-1206` 照新規範要改哪些：「先不用派工改」（也還沒列）。
- proto8：這台活樹的 `proto8/lib` 還是 12-04 13:51 裝的，缺 `b615210e2`、`3da53d91f`；這台 `/bin/sh` 是 dash，裝之前先跑 `proto8/py/tests/test_install_swap.py`。家機 12-04 請公司做的五項（`17b5e67b9` 的 HANDOFF）只查了第 2 項前半（12-04 那次安裝沒有弄停任何 proc）。他說「別管proto8了」，不催。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗；12-06 fable 報告的六題快答（多數已被今天的呼叫格式答掉或改掉前提，沒逐題對）。
