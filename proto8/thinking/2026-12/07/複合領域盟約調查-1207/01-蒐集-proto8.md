這份檔是 proto8（與 12-07 當天 proto9 已寫的條文、原型洞）在「複合領域盟約」上的前例蒐集，給 proto9 擬這份盟約時參考；只讀不改。

路徑都相對 `/home/guanyu/repo/aos`。簡稱：`AJ`＝`proto8/thinking/2026-12/07/agent介面-1207.md`；`UA`＝`proto9/user-advice/20261207-aos呼叫格式.md`；`README`＝`proto9/experiments/agent-1207/README.md`（洞編號用它的）。

先講結論：**proto8 沒有「一個東西同時遵守好幾份規範、衝突時誰贏」這種機制，也沒有人寫過盟約。** proto8 的做法是不撞：agent 只有一層，狀態只有 `phase` 一套，pause 乾脆算 agent 自己的事。「複合」這個問題是 12-07 proto9 把 agent 拆成「proc＋agent 領域＋kernel」之後才出現的。下面分兩塊：proto8 實際怎麼做、proto9 當天已定了什麼與剩下的洞。

## 1. 使用者原話（盟約這件事的來源）

- agent 第 60 段（UA:626、AJ:696）：「後續有需要再去出一版新規範，用於這種複合領域的盟約」。當時只是補一句，前面講的是 `X agent ctl`／`X agent status` 與 proc 的 `X ctl`／`X/state` 各管各的。
- 第 59 段選乙「必須各管各的」（AJ:264）：`X agent ctl pause|resume|cancel`、`X agent status`；proc 的 `X ctl stop`、`X/state` 照舊。「`X agent ctl` 沒有 stop」是 AI 的讀法，不是使用者說的。
- 第 122 段（AJ:1068、UA:685）：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」。盟約是六條之一，從「先放著」變成「要擬」。
- 第 130 段（UA:693）：「啊，可能有點太繁重了，那還是多派三個名額吧」；同段提到 `A4 盟約` 已派出。
- 第 15 段（AJ:424-426）：「甲，確實，我們初期就先簡單一些。要碰kernel的就後續再說。」＝agent 的 ctl 只加跑著時有意義的 pause／resume／cancel，start／wake 歸 kernel。
- 第 109 段（AJ:303，選甲）：proto8 三對各歸各層（見 §3）。
- 第 106～108 段（AJ:302）：「直接用AOS_KERNEL就好」「不用避開proto8。我們就是要來取代proto8的」。
- 第 125 段（AJ:313）：「cwd 只需要 kernel, proc 有…agent 不需要…還是需要？畢竟 agent 這塊最主要的目標就是分為 tool 執行的所在、agent 自身，還有兩者的關聯聯繫。」——這句是目前最接近「複合領域怎麼分工」的原則話。
- 第 89 段（AJ:324）：「不然一堆子領域都用他，我會怕有濫用、混淆的情況出現」（講 log，但直接講到多個領域搶同一個名字）。

## 2. proto8 實際怎麼疊（agent 在 proc 上）

proto8 的 agent 是 daemon 底下的一列 proc，沒有「兩個領域」之分：

- 狀態只有一個 `phase`：`running／stopped／sleeping／stopping／stuck`（`proto8/knowledge-zh-md/aos/status.md:21-22` 列 sleeping、stopping）。`paused` **不是** phase，是「表上仍 running」另外標（`proto8/thinking/2026-12/07/proto8搬proto9調查-1207/01-蒐集-agent-tools.md:33`）。loop 的 `state.json` 另有 `phase`（含 paused）加 `paused` 布林（`proto8/thinking/2026-11/25/aos-proc介面架構規劃-1125/報告/18-ctl、status、settings的候選寫法.md:59`）；daemon 表每列 phase 不含 paused（同檔:63）。**所以 proto8 本身就有「兩層各說各的 paused」，只是沒人叫它衝突。**
- 控制分兩條路（同檔 :50-53）：pause／resume 直接寫那隻自己的 `ctl.json`、不經 daemon；stop／start／sleep／wake 寄信給 daemon，daemon 替那列寫它的 `ctl.json`。「繞過 daemon 直接往一隻的 ctl 寫 stop」會讓它退 0、daemon 把那列從表上拿掉（同檔 :53 引 `cpp/aos-daemon/docs/03-起-停-暫停.md:17`）——這就是 proto8 的「兩個 ctl 打架」實例：誰寫 stop 決定了「停了還在不在表上」。
- 擋法：指令先照表擋一輪，stop 只收 running、start 只收 stopped、wake 只收 sleeping、錯了回 `PhaseBad`（同檔 :51，`proto8/py/aos/daemon_ctl/ctl.py:29-56`）。
- paused 跟 sleep／stop 的交會：`proto8/py/aos/apps/agent/ctl/phase.py:148-153`——agent 停下前是 paused，再起時「comes back paused」並提示 `ctl resume`（`paused_tail`）。**proto9 agent v0.1.9 的決定相反**（AJ:159：「再起之後是idle（不是paused）」），盟約要不要接這一條，要有人拍板。
- 三對停與起（`proto8/thinking/2026-11/10/cli-sweep/02-aos-daemon-ctl.md:11、118-140`）：`stop／start`（請它自己收尾）、`sleep／wake`（直接叫它睡）、`pause／resume`（原地暫停）。11-10 的整理就只是在 help 放一張對照表（`10c-施工結果-甲6Q3Q6.md:10`），沒做「誰管哪層」。Plan 9 的 `stop／start` 是「停住／繼續」，跟 aos 同字不同義，已記為不照搬（報告 18:22）。
- 使用者原話（`proto8/thinking/2026-11/06/special-cases/01-盤點.csv:65`）：sleep／wake 起初「先不用開放」，11-05 後翻成指令。
- 工具層：subagent 工具把 `stop/start、sleep/wake、pause/resume` 一律「用法相同」（`proto8/knowledge-zh-md/aos/agents/subagent.md:25`），並註明 `pause` 不打斷正在跑的一步；要立刻停用 `sleep`（同檔 :28）。這就是 proto8 的「各動詞對 agent 的語義」，proto9 沿用「pause 做完手上這一步」。

## 3. 巢狀停止、逾時、孤兒（proto8 做了什麼）

- proto8 daemon 可巢狀：子 daemon 掛成普通 proc（`proto8/cpp/aos-daemon/docs/03-起-停-暫停.md:32`）。**整棵樹 sleep／wake：葉先睡、根最後，是每層自己做的，父不排順序**；父等每支子項 10 秒，孫子不理 SIGTERM 才會撞 10 秒、被父整棵 SIGKILL。開門反過來：父先起、子從自己的 stack 叫醒它的 procs。
- 停止原因寫 `stop_cause.json`（stop／sleep／remove／shutdown／stuck），「第一個原因不覆寫」，只有 sleep 寬限內被 rm 才改寫成 remove（同檔 :39-41）。proc 自己的 `stop_cause` 對應 proto9 沒有的東西：proto9 的 proc 分不出自己是被 sleep 還是 kill（README 洞 91）。
- sleep 現在就睡、wake 或開門就醒；stop 等這輪做完、要人 start（同檔 :69）。
- 使用者曾定「上層不需要、也不該知道下層是什麼（什麼都不往下傳、不繼承）」（C-52，`proto8/thinking/2026-11/19/aos-inherit-1119/00-使用者原話.md:28`）；C-87「所以在呼叫這塊，其實沒有 base class, deriative class 之分」「大家就是各自管好自己的手」「當然，未來可以考慮弄一些契約或機制，但那是以後的事情」（同檔:26）。**這是「契約／盟約」這個字在 proto8 最早的出處：使用者 11-02 就預告過「以後可能弄契約」。**
- 10-14 起頭：「不做繼承：沒有 extends、沒有搜尋路徑」，「繼承」不進規範（同檔:22-23）。意思是 proto8 刻意不做多重遵守的機制，一個東西想沿用就一格一格寫。

## 4. 沒有的東西（誠實說）

- 在 `proto8/` 搜「盟約」「複合領域」「mixin」「trait」「同時遵守」：只在 12-07 thinking 與 UA 出現，proto8 程式與規範（`docs/NORMS`、`docs/CONCEPTS`）沒有。`CONCEPTS/00-概念-下.md`、`附錄1-名詞/01-aos到agent.md` 有命中「複合」類詞，但我沒逐條讀，內容是另一件事（概念層組合，不是衝突規則）。
- 沒有「spec 優先序」。proto8 的優先序是隱含的：phase 以 daemon 表為準，agent 自己的 `paused` 是 stack 裡的旗標（`phase.py` 的 `comes_back_paused`）。
- 沒有「物件宣告自己遵守哪些規範」。proto8 的宣告是定義資料夾裡的 `daemon.json／loop.json／fsm.json／kernel.json`（`01-蒐集-daemon-kernel.md:129`），檔名即型別；沒有一個欄位說「我同時是 A 和 B」。
- proto9 的 `.aosm`、`.iface` 是**入口與介面判斷**，不是「我遵守哪些領域規範」；`proto9/spec/iface.md` 沒有「一個物件同時合多個介面」的條文（我只查了 `.iface` 單一入口那幾條，iface.md:29、53、86、94）。

## 5. proto9 當天已寫、盟約必須接上的條文（現況）

宣告方式現況：靠**資料夾佈局**，沒有欄位。
- 呼叫格式 v0.0.10 第 9 條（UA:36-37）：根基頂層只放呼叫格式的（`.sock .in .out .exec .iface .aosm`）與 proc 的（`state log src`），**其他領域一律放 `X/<領域>/`**。這是 proto9 唯一的「名字不撞」機制；檢查程式 `layout-check`（README 洞 96：頂層資料夾一律當領域，不看名字）。
- agent 條文開頭自稱「依呼叫格式v0.0.9，領域爲agent；本身是一個aos proc，有ctl stop、state、src」（AJ:42；UA:159）。「是 proc」是寫在條文裡的一句話。
- 三對各歸各層（AJ:303；UA:82、114）：proc v0.1.2 的可選 `ctl pause／resume`、`ctl stop` 歸 proc；`start`、`sleep／wake` 歸 kernel（kernel 停時跑著的記 sleeping、再起自動叫醒）。proc v0.1.2 第 1 條明寫「agent規範的 X agent ctl pause／resume 照舊，跟這兩個各管各的」（UA:117）。
- 各管各的（AJ:62-70）：`X ctl stop` 照樣是 proc 的、`X agent ctl` 沒有 stop；`X agent status` 第一行 idle／busy／paused／stopping，「跟proc的X/state各管各的」。
- agent 也是 kernel（AJ:161-165）：agent 本體合 kernel 規範，子 agent 掛 `X/kernel/procs/<id>`；子 proc 的 `AOS_KERNEL` 是 agent 自己；「agent停時，它起的一起停（kernel v0.1.4『kernel停時』）」。這是「AI 推」的，不是使用者原話（AJ:302）。
- 停下（UA:101、125-127）：kernel kill 先讓它自己停、最多 5 秒回完手上的呼叫才強殺；proc `ctl stop` 先回完手上的呼叫、停後不收新的；agent 的 listen 回 `agent stopped`、返回碼 1（AJ:311 的「停下時手上的呼叫」第 116 段選乙）。
- 名字撞的實例（README 洞 97，:234）：頂層不准有 `status` 了（只有 `state`），但 `X status` 呼叫照收，依呼叫格式第 4 條 `X status` 與 `X/status` 不再一樣；建議 proc 的 `status` 別名拿掉。agent 領域也有 `X agent status`，所以 proc 的 `status` 別名、agent 的 `status` 是同一個字被兩個領域要。
- log 的名字（AJ:300、324）：kernel 自己的 log 放 `K/kernel/log`，「等log規範出來才允許放K/log」；而 proc 的 `X/log` 又被 kernel 接 target 輸出（kernel v0.1.3，AJ:294）與 agent 自己寫的行程 log 混用（README 洞 98）。
- `cwd`（AJ:313；UA:118-120）：proc v0.1.2 的 `cwd`／`cwd set`，agent 不另設；是「複合領域時一件事只讓一個領域管」的範例（第 125 段）。
- proc 規範的 `state` 第一版沒有詞表（README 洞 66，:203）：原型寫 `running`、停時 `stopping`；**agent 的 paused 不反映到 proc 的 state**，只看 proc 的人不知道它停著；proc v0.1.2 有了 `X ctl pause` 後，`X/state` 照舊看不出 paused。

## 6. 原型已經撞到、跟盟約直接相關的洞

- 洞 66（README:203、also :150 第 13 條）：上面那條 state vs paused，標「留給複合領域的盟約」。
- 洞 85（:222）：agent 叫工具、hook、llm 時的 `AOS_KERNEL` 是上層 kernel 還是 agent 自己？原型：工具給 agent 自己、hook／llm 不給。
- 洞 87（:224）：add 進來的 proc 不歸 kernel 起停，`ls -l` 那欄只是 kernel 最後做過的，不是去問來的。
- 洞 88（:225）：kernel 被 SIGKILL 後再起，名冊寫 running 的記成 stopped，但行程可能還活著，`start` 會讓兩隻搶同一個 `.sock`。
- 洞 90（:227）、91（:228）：停那一刻正在跑的那一輪被丟；sleep／wake 與 stop／start 對 proc 來說一樣（都 SIGTERM），proc 分不出，差別只在 kernel 名冊。
- **洞 92（:229，最直接）一層套一層的停**：上層 kernel kill 一隻 agent 等 5 秒；agent 自己停要「關 sock 最多 2 秒、子 agent 各最多 5 秒（同時）、notify hook 最多 2 秒」，加起來可能超過 5 秒，上層就 SIGKILL；那時子 agent 已收到 SIGTERM，不理 SIGTERM 的子 agent 成為孤兒（新 session，SIGKILL 行程組碰不到）。原型沒處理、沒測。建議：當 kernel 的 proc 等子的時間要比上層短（例如 3 秒），或 kernel 停時先 sleep 子的、再停自己，由條文定順序與秒數。
- 洞 61（:198）：notify hook 排一列，`ctl stop` 時最多再等 2 秒、剩下的丟掉。
- 洞 83（:220）：根基一層套一層，AF_UNIX 路徑超過 107 位元組。屬實作限制，但說明「複合」會使巢狀變深。
- 對比 proto8：同樣的巢狀逾時問題 proto8 用「每層自己做、父等 10 秒、孫不理 SIGTERM 就整棵 SIGKILL」處理，並明說「葉先睡、根最後」。proto9 目前沒有「葉先」這句。

## 7. proto8搬proto9 調查裡提到盟約的地方

- `proto8搬proto9調查-1207/02-匯總.md:113`：列為第 8 項「複合領域盟約（agent × proc 的 ctl／status）｜proc 的 state 要不要反映 agent 的 paused、kernel 怎麼停一隻 agent｜（先放著，317）」。
- `03-fable方案.md:187`：**拿掉**這項，理由「使用者說『後續有需要再去出一版新規範』（主檔 317）。搬 proto8 用不到它：活不活看 `kernel ls -l`，agent 的狀態看 `X agent status`」。
- `04-細化.md:180-187`（第 3 題乙之下）：fable 擬過 `AOS_PROC_KERNEL`、「先停子再停自己」、版號 v0.1.10，並列出未決：X 停了再起時底下停了的子 proc 跟著留還是清掉；子 agent 的子 agent 根 kernel 看不到（`K kernel ls` 只到第一層）；走 `.sock` 的工具拿不到 `AOS_AGENT_SELF`（洞 43）。**後來被使用者第 107、108 段推翻**（改用 `AOS_KERNEL`、不避開 proto8）；「先停子再停自己」留成 AI 推，未被拍板。
- `README.md:79`（同調查）：使用者選乙；第 109 段甲把三對各歸各層。
- `01-蒐集-proto9規範.md:9、101、130`：把盟約列為「明確先放著」，與 eca context peek、meta、隔離並列。

## 8. 一句話整理（給擬規範的人）

- proto8 做過、可借：葉先睡根最後（每層自己做）、停止原因第一個不覆寫、動詞對照表、指令先照表擋（PhaseBad）、sleep 與 stop 的差別（會不會自己醒）。
- proto8 走過頭、proto9 已改：paused 再起「仍 paused」（phase.py:148-153）與 proto9 v0.1.9「再起是 idle」相反；`status` 別名；把 pause 放 agent 自己、stop 放 daemon（兩條 ctl 路）。
- 放棄的：繼承／extends（10-14）、避開 `AOS_KERNEL`（第 108 段）、agent 另設 cwd（第 125 段）、`.aos/` 那層（第 72 段）。
- 沒有先例：spec 優先序、物件宣告遵守哪些規範、跨領域一致性的檢查。這三塊是真空，只有使用者 C-87 與第 60 段兩句「以後再弄契約／盟約」可引。
