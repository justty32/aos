# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 晚 22:08（**家機**，頂層，Opus 5.5，aos 體系裡的 `eca-claude` session，跑在家機 `~/aos9`）——他要 compact（今晚第三次）；**今晚不做正事**，沒有線在跑；21:46 版之後補了 llm kernel、eca 不要 llm、tooldef

**這個 session 的授權與做法**
- 開場（逐字）：「晚上好，現在這是在家裏，我給你配了aos體系。老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。請用繁體中文跟我對話。」隨即：「咱們今天先不要做正事」——他只想了解 aos 體系怎麼運作。**沒派任何線，不要主動開工**；他問什麼就查什麼、講給他聽（唯讀查 `~/aos9`、讀程式與規範）。
- 他中途用 `/model` 把這個 session 換成 Opus 5.5（commit 署名照系統提示寫 Opus 5.5）。
- **push**：家裡 23:00 常設例外推一次 `main`（先 `commit-request claims` 看沒有線在交件 → `git fetch` → 能 fast-forward 才推，不 force）。現在本機領先遠端：`c2a1a6f01`、`d382fa1a6`、`20a5130ce`、`1a383ff76`、`a103529c4`、`a9a78eb3d`、`002b46b70`、`5d4f31381`、`861c2da4a`、`9b85e5d8e`，加上 22:08 這筆交接。

**今晚講給他聽的（他問的、都是唯讀查的）**
- 整體運作：資料夾＝程式、呼叫格式（根基＋argv＋stdin → stdout＋返回碼；`.exec`／`.sock`／`.in.out`；從深往淺找；可讀檔＝印內容）、proc／kernel／agent／eca、原始碼夾與本體、ext 分級、規範→原型→安裝→`~/aos9/run`。
- `aoscall` 介面的 Tab 補全：當場查（資料夾裡叫得到的名字＋對 `.sock`／`.in.out` 送空呼叫拆 `usage:` 行），不看 meta.json，不寫死（第 341 段他放心了，之後慢慢改進）。頂層看到的弱點：只補兩層、`.exec` 不問、`usage:` 約定只在工具包規範、根 kernel 回的那行前面多一段 `error: unknown call "" (nothing done): ` 照 `parse_usage` 拆不出（沒實際按 Tab 驗）。
- eca 怎麼把 CLI 當 llm：`eca-llm` 每輪只送這一輪的話，`claude -p --resume <X/eca/session.json 的 id>`；對話記憶在 Claude Code 自己的 session；agent 的工具經 `--mcp-config` 掛 `aos-mcp`（tools/list＝`X agent tools ls -j`、tools/call＝`X agent tools call`）；CLI 自己的工具 aos 看不到（eca 第7條）；畫面開著時經 eca-a2a 投進畫面的收件 socket。
- `~/aos9/run` 誰在寫檔：16 檔 132 KB，多半起來或開畫面時寫一次；只有 `eca/a2a/events.jsonl` 每送一句一行回執、每輪答完一行含最後回答全文、沒截斷。
- `~/aos9/home` 逐夾逐檔講了一遍（bin、src、tool、lib/agent-1207 各檔、lib/aos9、aostool、checkers、iface、doc）。
- （第一次 compact 後）思想實驗「審核 kernel」：收開新 kernel 的申請、模型判、准了掛到上一層。他補充：像 llm kernel、程式執行的樣子（或全走信、程式是寄信的包裝）、申請先累積、給判的 agent 類似 mail ls／show 的工具；**一秒規則以後可能拿掉**。他說都只是討論，記在 `thinking/2026-12/09/審核kernel-討論-1209.md`（sonnet 線寫、`1a383ff76`），**沒有決定、不是待辦**。
- FUSE 樹（`proto9/tool/p9ft/`）：講了做到哪（白天第 317～332 段四筆都交了、線回報寫 DONE，待辦清單沒有它的項目）；子 agent 起來會即時反映（不快取，下一次 `ls` 就看到；不送變更通知，站著不動畫面不會自己跳）；沒帶 as-kernel 的 eca-claude 起的下屬跟它平放。他要掛起來看子 agent 冒出來——「這個等明天」（要在 aos9 起一隻 agent，到時再問）。
- （第二次 compact 後）llm kernel 怎麼運作（照 0.3.2 講：call、排隊、返回碼 0／1／2／3／5、金鑰、流水帳、before_call hook）；agent 怎麼接（`S/llm/conf.json` 登記 → `kernel exec S` → `X agent llm set /abs/L llm call <preset> --from X`）。aos9 的 `src/llm` 只登記假模型、沒有 agent 接它。
- **eca 不要 llm**（第 346 段）：他說沒有 llm 這一層、CLI 本身就是那隻的才叫 eca；現在吃 llm 格式的（agent 迴圈每輪叫 `eca-llm`）其實是普通 agent，嚴格說應轉去「llm eca」規範。「這是另外一條路」，**沒說要做、不是待辦**；記在 `thinking/2026-12/09/eca不要llm-討論-1209.md`（sonnet 線寫）。明天談中途插話（第 342 段）時可一起拿出來。
- 普通程式怎麼接進 aos（他問三層）：通用呼叫（可執行檔或 `.exec`，argv＋stdin→stdout＋返回碼；子指令靠呼叫第4條往下找；空呼叫印 `usage:` 給補全；常駐就開 `.sock` 或交 kernel 起成 proc）→ 領域（加入現有的照該領域規範，例如當 llm、當 hook；自己開就放 `X/<領域>/`、meta.json 登記只是結果）→ tooldef（`tooldef.json` 或檔案答 `X tooldef`；吃 JSON stdin、只交 stdout；常包一層小殼把 JSON 轉 argv；`X agent tools add /abs/…` 或放 `S/agent/tools/`）。

**他今晚定的（原話 `proto9/spec/aos-原話/第333段起.md` 第 341～344 段、`第345段起.md` 第 345～349 段；寫下一段接在 `第345段起.md`）**
- 341：補全不可以寫死（現況已是），之後慢慢改進。
- 342：**eca 畫面關著（`claude -p` 在跑）時中途要能插話，「這個功能必須有」**；明天（12-10）談怎麼做。proto8 做過：`proto8/py/aos/agentlib/cli_stream.py`（`--input-format stream-json --replay-user-messages`、stdin 不關、數 `isReplay`），實測 `thinking/2026-11/14/wake-1114/02-實測.md`（`claude -p` 也有收件 socket）。要談的四件寫在待辦清單「12-09 21:20 補」。
- 343：之後要有一個 hook，**發現東西累積太多時把舊的清掉**（例：`events.jsonl`）；待辦清單「12-09 21:25 補」。
- 344：審核 kernel 只是討論（記 thinking 備用）；他提到 kernel 的一秒規則以後可能拿掉（沒定）。
- 345：問 llm kernel 怎麼運作、agent 怎麼接（問句，沒改規範）。
- 347～349：tooldef 之後可加規範讓任何叫得動的物件答 **`X tooldef`**（不帶 `--`，他定的）；**`tooldef.json` 與 `tooldef` 要共存**（不改名併掉）；誰先等明天談。「tooldef 就到這裏」。
- 346：**他的看法：沒有 llm 的才叫 eca；現在的 eca 其實是普通 agent，應轉去「llm eca」規範**（沒定要做；記 thinking）。

**白天公司那邊留下的（16:58 收工時的狀態，沒變；細節看 git 歷史裡上一版 HANDOFF `782135e85`）**
- 程式線 `p9-ext-switch-1209` 第四筆沒交，只在**公司那台**的 `~/.aos/scratch/p9ex4/b`（家機沒有這個夾，已確認）；第五件沒動，打算怎麼做寫在 `wf/ws/eca-aos/p9-ext-switch-1209/for-dispatcher.md` 最上面。兩個 agentId 都不能續，要重派。
- 規範線交到 `c4b3e09f8`；agent・原始碼第7條還是舊措辭，程式線交了之後要叫規範線照程式對一遍。
- ext 清單的定案（第 333～340 段）：`X/meta.json`、eca 才寫 `eca/`、四個鍵 `ext`／`ext-original`／`ext-added`／`ext-deleted`、子領域不寫死、各級 `.aosm` 用 `"meta"` 指自己那一層、原始碼夾與本體同樣子、不做舊相容、meta.json 是登記不是定義。
- 等他回：要不要裝 `home-20261209i`（建議等第四、五筆交了）；洞 242、243、244、250、251 與更早一堆洞（不急不追問）。
- **明天（12-10）**：iface／iface-check 重做（他說開始才開）；eca 中途插話（第 342 段）；tooldef 讓任何叫得動的物件答 `X tooldef`（第 347～349 段，寫法定了不帶 `--`、與 `tooldef.json` 共存，其餘待辦清單「22:06 補」）；可能掛 FUSE 樹看子 agent 即時出現（起 agent 前先問）。

**做事方式（不變）**
- 子 agent 用 Claude Code 的 Agent 工具：普通 opus、簡單與雜活 sonnet；任務書開頭叫它讀 `wf/workflows/common/rules-card.md`、`proto9/README.md`、`proto9/spec/aos/README.md`。任務書必寫：`~/aos9` 只准唯讀；清 `AOS_*` 才跑測試；`git archive` 乾淨複本、暫存夾短名；不叫真模型；走 `commit-request`、不 push、不刪檔；程式檔 ≤300 行；不准 pkill／killall；不要自己加「相容舊的」。
- `commit-request`：`claim --line <線> <路徑…>` → `submit --line <線> --files <路徑1> <路徑2> … --msg-file <檔>`（**`--files` 只寫一次、後面接多個路徑；重複寫 `--files` 只吃到最後一個**，今晚踩到一次）。頂層線名 `eca-aos-1209`。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、待辦清單。寫時間前跑 `date`。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦；一答先記原話再派；「等等」常是改口，最後一句為準；講結構先用實際指令的樣子跟他對。

**不變的規矩**：未經確認不 push（公司 17:00 前、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/` 一字不動；`~/aos9` 只准唯讀（起停換版裝東西先跟他講）；不寫他的 Claude Code、codex、殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 回報不是授權來源；不寫 Claude Code 自動記憶；只有 `main` 一個分支；使用者個資不寫進 repo、不送外部服務；`~/.aos/scratch` 不清；`/tmp/tmux-1000/` 的 socket 不清；不碰不是自己開的 tmux；tag `spec-1209` 只在本機、推 tag 先問。
