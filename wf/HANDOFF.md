# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 17:00（公司，收工）——alt（窗口）

寫的人：公司 alt。回覆繁中、白話、短、先講結論。細節與各線代號在 `~/aos/scratch/alt-1223/state.md`（先讀最後幾段）；換版檢查在 `~/aos/scratch/alt-1223/swap-checks.md`。

### 明早第一件事：換版（他 16:30 裁「甲 今天不換，明早換新版」）
- 候選＝收工時推上去的 `main`（見下「收工時的狀態」的 commit）。duet 夜裡跑全套；**先收港口的信看結果**，綠了才換，有新壞的先修或跟他說。
- 他進來、說可以了才動手。動手前約 10 分鐘寫信給 ops（forum 可能在忙）與 comp-wsl；先 `touch /mnt/c/code/aos/autostart/pause`。
- 照 `wf/workflows/dev-env/07-換版.md` 加 swap-checks.md。保險的 scope 名要換新的（`aos-guard-1223` 還住著活樹，不能停）。開機後每隻 eca `src diff`、`src merge`（guanyu 底下的 ops 自己做；repo-aos 與 navbot 的我做）。
- 換完要驗的新東西：`aos call <main> eca open -a` 從外面接得上 navbot 的 main（它關在盒子裡，轉接要 agent 重起過才有）；main 還在盒子裡、上限 2G／2 顆還在；印出來的接法是 `aos call … eca open -a`。
- 換完告訴他：`hu` 併進 `me`（`~/.zshrc` 第 132 行）、大家重開畫面。Windows 不跟著換。

### 他現在在做的事
- 14:05：「aos-C這塊，我們直接上手實操。」；「然後我就要用navbot這塊來印證我的aos-C想法，需要你密切關注」。**我的工作：密切看著 navbot／main**（`aos req <main> eca peek status`；監看腳本 `~/aos/scratch/alt-1223/watch-navbot.sh`，Monitor 每 30 分鐘要續），aos 出毛病馬上處理並跟他說，他講的 aos-C 想法逐字記。**不替 main 定任務、不插手、不猜 aos-C 該長怎樣**。今天下午 main 一直閒著，他還沒對它下話。
- 中午那句仍有效：「aos-C和那個不量化比對，現在的東西都是他媽的垃圾，通通停掉」。舊 aos-C 設計、compare-noq、tree-text 不派、不套；`thinking/2026-12/23/aos-c1-1223/` 沒交的檔留著、不 commit。
- 15:40：「現有的成本、上限那些東西，我都還沒仔細看過，我必須多想想」。**成本、上限、llm 帳、attention 的上限都先不做也不規劃**：上限表（duet 第 5 版稿）、llm-unsent 那條、attention_limit 的後續都扣著，等他看過。他要看時整理一頁給他。

### navbot 現況
- `~/repo/navbot`：`NavBot-EG01`（原作者的，只讀）、`NavBot-EG01-C-Firmware`（他的）、外層本機 git 放規矩（d218227）。沒替 main 寫任務。規矩預設：C repo 可 commit、push 要他開口；燒錄與動伺服馬達要他開口。
- 活樹 `~/aos/run/root/kernel/procs/navbot`（kernel）底下 `main`（eca，opus 5.6，`~/.claude-alt`，他選「乙 先共用」）。整個 kernel 用 `navbot/kernel/ns.json` 關著：`rest: hidden`、`ps: own`、`mem 2G`、`cpu 2`；唯讀清單含我的信箱三條。退回用 `~/aos/scratch/alt-1223/navbot-ns-caps-only.json`。
- main 的畫面我 15:03 替他開了（他說「好，先幫我開起來」）；換版前從外面接要 `tmux -S <main>/ns/tmp/tmux-1000/aos-eca-e2f3e0d82f attach`（離開 `Ctrl-b d`）。`aos req ~/aos/mnt/navbot/main agent ask "…"` 可用。
- main 碰不到自己的 kernel（要它長出別的 agent 得另開權限）、看不到 `~/repo/aos`（要它讀我們的 `wf/` 得開唯讀）、`~/.ssh` 看不到（不能 push）：他提了再處理。

### 「eca open -a」這件事（他 14:40 開罵要的）
- 原話：「我必須要可以用aos call eca open -a來接上」「去想個辦法做mapping」「mapping到特定檔案」「走正規調查路線」「調查好之後再來正規實作」。
- 調查 `thinking/2026-12/23/eca-attach-ns-1223/README.md`（c19cd9cf5）。他裁：長久做法「甲 經 agent 的 .sock 轉接」；做好之前「乙 先不接」（沒做臨時直接接）。
- 實作線 eca-attach-build-1223：甲段 7c68e7615（`aos call X eca open -a` 走得通、不跑盒子裡給的程式、印的字改對）；乙段（轉接 `eca tty`）見下。紀錄 `thinking/2026-12/23/eca-attach-build-1223/README.md`。

### 今天下午另外交進來的（他勾的：小模型補丁、那批小修）
- 小模型補丁（duet 做的 8 個）：見下。
- srv-tail-1223：冷讀 C 的六條（8fc4d5ccd、decd97ba0、c2b5d5475、7d502bb4a、95418e728、42096ca27、add12feb6、2dae8999b；紀錄 ab8444698）。
- me-tail-1223：冷讀 B 的四個 bug（2cb632904、b4ab7824e、6f697cbcd、95558a4b9）。留著沒動的列在它的 README。
- 還沒派：eca-stay-tail（含會偶爾失敗的 `after-end-line` 測試）、只設上限時也要藏 session（`nsbwrap.py:140`）、unfix 清單後面幾項（5、7、6、8、9，其中碰上限的扣著）。

### 其他狀態
- 重活閘門 `~/aos/scratch/alt-1223/heavy`：他 16:27 要我放寬到四個（負載上限 7）。明天視情況調回。
- qwen4：同事那台 8080 連上就斷，等同事。CSV 試驗有一題等他自己跑 `./csv-decider show`。`guanyu/firmware` 那隻等他按信任。
- 15:48～15:56 `guanyu` 底下幾隻的畫面被關過又開（ops、model-entry-se、smr、smr_ht）：eca-kernel 紀錄只有正常開畫面，不是我們的線；已跟他說。
- 進度檔要用 `commit-request submit --ops-file`（`progress_set`），不能 `--files`。

### 收工時的狀態
- 四條線都交了，沒有子 agent 在跑。候選＝`main` 的 5a07813d9 之後這筆交接（收工時已推）。安裝仍是 1b5ec4bac。
- eca-attach-build-1223：甲段 7c68e7615、乙段 5a07813d9。真的 haiku 試過（關著、關著又斷網、沒關：接得上、`Ctrl-] d` 離得開；中文、貼 1500 行、改大小）。惡意審查找到一個嚴重的（盒子裡能讓 `Ctrl-] d` 失效），修了、有新測試，**修完沒再審一次**。它自己定的：每隻 eca 都轉接；新請求叫 `eca tty`、`eca quota`；有 `ns/list.json` 就算關著；**`aos call` 的意思就地改了，縮小了他 12-18 的裁定**（「answers both ways」只在 X 自己有程式又收請求時才算錯）：已跟他說。已知：`aos-eca-usage` 在寬畫面（輸入列旁有蝸牛）會拒絕；呼叫端被 `kill -9` 終端機會留在 raw。
- small-model-merge-1223：8 個補丁 18a8c82c0、67796be6a、4774dbfec、ec9a1aa3c、b8dbd2521、fa148e046、77429ca6a、48c5ea1e2，紀錄 a997adeba。跟成本沾邊、留給他看的：`openai-step` 同一步第二次呼叫失敗時第一次的用量沒記帳；它自帶預設（一答 400 token、一輪 14 次工具）；補丁 3 每個目標可能多一次模型呼叫。
- 全套沒在這台跑。已寄 duet：在收工的 `main` 上跑全套，特別看 eca-relay、ns-box、stub-view、ns-sock、base-fixes、fit（那張長的交叉表這邊沒跑完）、fit-test、misc 的 eca／eca-kept／eca-stay2／p-goal／p-fork／p-mail-words／p-attention／p-me／p-meweb／p-human／p-srv-self／p-orphan／p-top／p-p9ft-sock、aos-refs、aos-mv、aos-srv、mail、mail-pointer、llm-help。
- push：aos、aos-comp-wsl 收工時推了；aos-private 沒有新東西。
