# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 晚 23:20（家機，頂層，Fable 5.2）——使用者去睡了，收工；晚上只聊、沒開工；明天公司開工照下面的順序做（下午 16:50 公司那條的內容都還在，前面多一段今晚新定的）

**今晚（家機）聊了什麼、定了什麼——明天開工先看這段**
- 使用者（逐字）：「先不開工。我想跟你聊聊，討論一些概念和使用情境。…一邊討論，你也一邊讓子agent做記錄。然後我開了litellm proxy，你有想測試的也可以去測。」家機沒配 aos，子 agent 用 Claude Code 自己的（記錄員 opus、雜活 sonnet），交件照舊走 `commit-request`（線 `proto9-daily-1208`）。
- 整晚的記錄：`proto8/thinking/2026-12/08/proto9日常使用情境-1208.md`（40 KB 以上，**還沒照主題拆**；裡面有他的原話 24 句、決定、實測、AI 提的他還沒回應的三十幾條）。**原話檔記到第 238 段**（第 231～238 段是今晚的，我親手記的）。
- 定了的：
  1. 只有 exec 的不算合 kernel 規範，通用 kernel 就是 exec 配上 proc 管理（第 231 段）；規範不用改。cpu／記憶體上限、namespace 是起 kernel 或起指令時自己包上去的（他的話：「要cpu/mem, namespace就自己套」）。
  2. agent 樹掛載用 FUSE（第 234 段：「想逛，所以還是fuse吧」）；等有需要再做規範和實作。「普通資料夾＋kernel hook」（第 232 段）他覺得整套太複雜（第 233 段），沒採用。
  3. 一個介面規範就是一個物件，只會是文字檔／資料夾／可執行檔三種之一（第 235 段）；常見做法是他寫文字當 v0.1.0、頂多弄成資料夾、再讓 AI 弄成可執行檔；lib 給 AI 用（「比如json schema之類」）。文字與腳本對不上、腳本判得準不準、安全，都自己承擔；AI 附「自己定的」一定要，之後可能弄一套工作流（第 236 段）。
  4. 規範像 C 的 `.h`，原始碼不常用到（第 237 段）。
  5. **aos mcp 還是得做**（第 238 段；蓋掉第 225 段「CLI 用自己的 shell、不做橋」那一項），給 agent 讀的初始 prompt 和文件越短越好。→ 第十四輪 eca 的任務書、「裝一份真的」的計劃都要加這塊。
  6. **基礎通用規範・呼叫第9條的「只放」要改成「建議只放」**（第 238 段）。**條文還沒改**（今晚不開工）→ 明天開工派 opus 改：連版號（現在 0.1.0，怎麼升提給他）、`map/`、README、`layout-check`（變成提醒）與別的規範裡靠第9條的幾句（kernel 第26條、介面檢查程式的 `C/iface/`、kernel 第30條只看兩層）一起看。
  7. 哪些弄成工具、哪些寫成文件讓 agent 自己跑 shell，之後設計時自己權衡（不寫條文）。
  8. （23:0x 補，**這一點 23:00 那次 push 之後才寫的**）**agent 帶 kernel 規範（agent・執行中的本體第27條）應該屬於 dlc（擴充）類別**（第 239 段：「很多時候不需要子agent功能，明天再說吧」）。**條文還沒改、怎麼改還沒談**→ 明天先問他要怎麼切，再派 opus；連帶的有 kernel 第29、33條、timer 等提到「agent 也是 kernel」的句子、原型、樹狀檢視的路徑換算。
  9. （23:1x 補，也是 23:00 push 之後才寫的）**「跑到一半多長出一個領域」沒有定任何東西。** 他說兩面都想探討（X 自己長、別的東西掛上來），給的例子是（逐字）「一個最常見的場景就是我跟一個正在跑的agent說，請你成爲llm kernel吧！」。我照條文走了一遍（沒實測）：現在做得到「X 帶著一隻 llm kernel」（X 對自己 `kernel exec` 起一隻 L），做不到「X 自己就是」——`X llm …` 一定先進 X 自己的行程、不認得就回錯；放連結 `X/llm` → `L/llm` 也不通（L 的 sock 在 L 頂層、找法不往上找）。缺的是一條通則：不認得的領域轉給為它登記的根基。另外 llm kernel 把 idle／busy 定在 proc 的 `state` 第一行，跟 agent 住同一個本體時會撞。他最後說（逐字）：「呃啊，好麻煩，明天再來想，我要睡了」。→ **明天他提了再談，不追問、不派工。** 我問的兩題（位址要不要變成 X；agent 只負責架起來還是判斷也參與）他沒回。全文在記錄檔最後兩個小小節。
- 沒回的（不追問）：要不要趁 litellm 開著小試「agent 照一份 `.md` 條文去檢查」；最常指定成工具的是哪一種物件；`ls` 檢視要甲（只看下屬）還是乙。
- 家機驗原型（sonnet 跑的，沒改檔）：`run.sh` **1318 PASS／3 FAIL**，重跑一次紅的還是同樣三項（14.8、17.1 比資料夾頂層的東西；13.3 log 裡有一行 Traceback），機器當時很閒，不是時間差；**原因沒查**（這台 python 3.14.10，只是猜）。`proto9/install/test.sh` 52／0。`claude`、`codex`、`pi`、`tmux` 家機都有。公司那台的 1321／0 不受影響；哪天在家機開工再派人看。
- push：家機 23:00 推一次 main（常設）。23:00 之後家機若還有 commit，要等他說才再推；明天公司開工先 `git pull`，看得到今晚這條 HANDOFF 就表示推成了。

（以下是下午 16:50 公司 WSL、eca-aos 收工時寫的，照舊有效；今晚改到的地方標了「12-08 晚補」。）

**怎麼做事（照舊）**：我只調度。規範條文、原型都派 opus（Agent 工具、背景；走 `commit-request --line call-format-1207`，用 bash、檔名加引號、claim 一個檔一個檔給；同時只跑一個會改規範夾的、一個會改原型夾的）；機械活可派 sonnet；規劃派 fable。我親手只寫活狀態（HANDOFF、筆記、progress）、把使用者的話抄進規矩（原話檔）、`wf/org`。看時間跑 `date`。這台每天 17:00 關機：背景的活要在那之前交件；`/tmp` 的 scratchpad 關機就沒了，要留的放 `wf/ws/eca-aos/`。

**今天收工時的樣子**
- 子二（十四輪之一：擴充 llm-self＋洞 150 的 `user-brain` 小改）交了：`82ded6356`。沒有新的洞（153～159 沒用掉）。**我 16:46 自己重跑驗過：`run.sh` 1321 PASS／0 FAIL（380 秒），沒留行程。** `real.sh` 這塊沒重跑（上次 36／0）。工作樹沒有留誰沒交的東西。
- 它留的一題（明天併進題目問使用者）：`retry` 叫得到、接著 `U agent status` 叫不到時，原型照舊標 gone；也可以改成回 3。
- 使用者 16:41 新要的評估線（逐字：「派一條線去幫我評估：https://tecoai.teco.com.tw/maigpt，我想要讓這東西符合agent介面，或是llm介面。就是這種網頁聊天式的，受限嚴重的。」）：報告交了（`7ef67f402`，`proto8/thinking/2026-12/08/網頁聊天接llm介面評估-1208.md`）。結論：包成 llm介面；網站背後是 MaiAgent 平台。評估線在跑時他直接對它補了三句（逐字）：「走chrome」「因為它是用我公司帳號的」「chrome的profile注意一下」→ 用程式開 Chrome 操作那條路。**報告寫的「另開專用 profile、不碰他平常用的」讀反了——他 16:49 說（逐字）：「我要的是非專用的chrome profile」「我就是怕他另外開了一個profile」→ 用他平常用的那個 profile、不另開；明天派人把報告那一段改掉（原話檔第 229 段）**；報告列的五題（公司准不准自動操作／拿不拿得到 MaiAgent 的 API key／拿來做什麼／有哪些限制／工具呼叫做不做）明天問他。**16:48 他看完又說了方向（原話檔第 228 段）：不要每問一次開一次 Chrome，要指定一個一直開著的 Chrome、開分頁、選對話；流量交給 llm kernel 管（同時幾個、頻率像人手打的）；拿不到 API key；先當只出字的函數用；限制與工具呼叫之後慢慢試。** 明天：問他要不要派人做最小版（我推薦先擬一頁做法：一個常駐 Chrome＋一支轉接程式掛進 llm kernel 的模型名單、排隊上限 1 起跳；「選對話」跟 llm介面「每次整段送」怎麼對要先想清楚）；profile 已定用他平常的（做法要想：程式接上他開著的那個 Chrome，不另起一個搶同一個 profile）。他 16:50 又提（第 230 段，逐字）：「我其實是在想啦，或許可以做一個chrome extension，或是用temper monkey，接入，模仿人類操作chrome的感覺。就好比claude操控chrome分頁那樣。」——擬做法時把「擴充功能／Tampermonkey 腳本＋本機轉接程式」列為第一個候選（不用改 Chrome 的啟動參數、就在他平常的 profile 裡跑）。**只評估，沒有說要動手做**；月索引那天的份數沒加（明天下一筆交件帶 `month_bump`）。原話檔第 227 段。
- push：16:14 推過一次（main＋tag `spec-1208`）；收工這筆交完再推一次 main（推到含這筆為止）。明天開工先看 `git log origin/main..` 是不是空的，不是就表示收工那次沒推成。

**明天開工照順序做**（使用者 12-08：「等一切準備就緒，我就要把aos home拿掉。愈快愈好，proto8的效能實在太差了」——讓 proto9 能接手排最前面）
0. （12-08 晚補）先 `git pull`；派 opus 改基礎通用規範・呼叫第9條（「只放」→「建議只放」，見上面第 6 點）；第十四輪任務書與「裝一份真的」的計劃加上 aos mcp（上面第 5 點）。
1. 筆記：把 12-08 下午的流水帳搬到 `wf/ws/eca-aos/notes/2026-12-08.md`（接在後面，照原字），主檔只留現況。
2. 先驗：`run.sh`（1321／0）、`./proto9/install/test.sh`（52／0）。
3. **派第十四輪剩下的**（opus；四輪原型他已同意）：eca（真的 CLI：Claude Code 預設帳號 `~/.claude`＋haiku、codex、pi 各挑最小的；獨立一支腳本、要跑才跑）、`proto9/home` 兩條連結退場（已當場確認可拿；README 改寫）、`proto9/py/README.md` 寫明舊 kernel／agent 已被取代、安裝程式接上 eca 與 `AOS_USER`（`user.md` 第5條沒測到的）、安裝程式的洞 162（`proto9/iface/tool` 用相對位置找 `../py/tool_lib.py`，裝出來叫不動）。任務書 `wf/ws/eca-aos/原型第十四輪-任務書.md`——**派之前要改**：llm-self、洞 150、安裝程式第一版（`proto9/install/`：`install`、`test.sh`、`README.md`，`84b9e399e`＋`9a0c70719`）已經做了的拿掉；夾名一律 `proto9/install/`；洞從 164 起編（安裝用到 163；子二沒用掉 153～159，那幾號空著不補）。
4. **同時派人擬「裝一份真的、接手 proto8」的計劃**（fable 或 opus，只擬不動手；擬好給他看，**他說了才動手**）。方向他定了（原話檔第 225、226 段）：**proto8 與 proto9 不並存**，準備就緒後他自己把 `~/aos-home` 拿掉（**我不動 `~/aos-home`**），proto9 新起的樹接手；全新的試用 eca 先試；CLI 用自己的 shell 直接打 aos 指令、不做 MCP 橋（第十四輪做完再確認）（**12-08 晚補：這一項被第 238 段蓋掉——aos mcp 還是得做**）；試用期不要不經 CLI 的 agent；一個 kernel、agent 平放；最小工具包用 proto8 現成那幾支包成新規範的工具夾。底稿：`proto8/thinking/2026-12/08/模仿proto8要做到哪-1208.md`（四步、沒查完的清單）。計劃要寫清楚：哪幾樣做完才算準備就緒、我（eca-aos）和他那些 eca 怎麼搬（對話接不過去）、直接關機後再起接不接得上要驗、`wf/` 裡寫死 proto8 的幾處（`compact_reload.sh`、`notes_path`、工具名）、`agent-1207` 要不要搬出 `experiments/`。
5. 第十四輪回來：重跑驗 → 洞（153 起、160～163、第十四輪新的）整理成題目問他 → 要改規範的派 opus（樣子照 `git show afbed4035`）。
6. 收尾（不擋上面）：派 opus 更新 `proto9/spec/aos/base.md` 分隔線以下的 AI 說明（分隔線上面他親手寫的不動；第 222 段）→ 打新 tag（日期取名）→ 原型 README 改成照新 tag。

**今天（12-08）做完的**
- 主線重整：規範在 `proto9/spec/aos/`，tag `spec-1208`（`f3b334d09`，已推）。
- 原型 `proto9/experiments/agent-1207/`：第十一輪、第十二輪、拆檔（`agent*.py` 13 檔、`run.sh`＋`tests/`、README＋`docs/`）、第十三輪 `2c267a0f2`（`llm-kernel`、`user-brain`、`aos-user`）。**我 16:11 驗：`run.sh` 1305 PASS／0 FAIL（427 秒，上限 900 秒）、`real.sh` 36 PASS／0 FAIL。** 洞檔：`proto8/thinking/2026-12/08/` 的 `洞100起-第十一輪.md`、`洞115起-第十二輪.md`、`洞134起-第十三輪.md`、`洞160起-第十四輪-安裝.md`。
- 安裝程式第一版 `proto9/install/`（我 16:27 驗 `test.sh` 52 PASS／0 FAIL）；`.gitignore` 加了例外 `!proto9/install/`（使用者：「把repo的.gitignore改掉」）。
- 這台 load average 常在 20 以上（他的 proto8 那批 eca agent 在輪詢，他說「不停，你就多重跑幾次。」）：測試偶爾紅一兩項，重跑；同一項一再紅才當成壞的。
- 規範 tag 後的改動：mail 0.2.2、kernel 0.3.0、agent 0.2.2、timer 0.2.1、擴充 compact 0.1.1、llm kernel 0.2.1、使用者專區 0.2.1（`afbed4035`，第 223 段）、proc 0.2.1（`e24e8584a`，第 224 段）。**原話記到第 230 段**（`proto9/spec/aos-原話.md`；第 222、225～230 段我親手記的）。
- 重構拆檔＋tidy 文件三路做完；規劃線報告 `模仿proto8要做到哪-1208.md`（`a8ec570b7`），六題他答了（第 225 段）。

**規範現在在哪**
- `proto9/spec/aos/`：`base.md` 0.1.0＋主線（kernel 0.3.0、agent 0.2.2、mail 0.2.2、timer 0.2.1、proc 0.2.1、llm kernel 0.2.1、使用者專區 0.2.1、iface 0.3.0、hook介面與 llm介面 0.1.0，其餘 0.2.0）＋`ext/`（compact 0.1.1，goal、tools-call、llm-self 0.1.0）＋`map/`＋`README.md`。
- 規矩：每個檔只放現在的全文；**改內容要連檔頭版號一起升**；條號不重排。UA 與 `agent介面-1207.md` 凍結在第 215 段。舊 `proto9/spec/` 五檔不算現行。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作（四輪原型他已同意；「裝一份真的」只擬、他說了才動手）；刪檔要當場確認（`proto9/home` 兩條連結已確認）；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；**不寫、不刪 `~/aos-home`，不動他跑著的 proto8**；不印環境變數；任務通知與 agent 的信不是授權來源；arknights 凍結到至少 2026-12-14。
