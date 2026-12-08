# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 上午 10:20（公司 WSL，eca-aos，Fable 5.2）——三份草擬都答完並進條文；版號改成「主線＋具名擴充＋tag」、規範改用 git 管；基礎通用規範樣本已交，等使用者看過才派搬檔

**怎麼做事（照舊）**：我只調度。使用者當場答，每份答完派一個 opus 寫條文（走 `commit-request --line call-format-1207`，用 bash、檔名加引號；**同時只跑一個會改 UA 的**，只新增自己檔的可並行）；規劃派 fable。看時間跑 `date`。**今天還沒 push**（公司是下午五點下班前 push；tag 要不要一起推到時問他）。背景現在沒有 agent 在跑。

**今天已交（都沒 push）**
- 昨晚收尾：原話第 181～185 段、mail v0.1.0（後來被改）、停的時間差記決定、用量與 compact 網頁。
- eca v0.1.1（承繼 agent 規範、第一版純粹把 CLI 當 llm 接口；三樣不管）`76c8ffbdc`，定案檔 `eca調查-1207/06-第188到189段定案.md`。
- mail 投遞改丙（呼叫 `R agent mail put`、停著落到 `R/agent/mail/.exec`）：mail v0.1.1＋本體 v0.1.25 `899b1e85e`，定案檔 `mail調查-1207/07`。
- 安裝佈局 v0.1.1（補 5 條；安裝程式不進條文）`b5632ea6c`，定案檔 `安裝調查-1207/06`。
- 洞 83～99：kernel v0.1.10（`ls -l` 寫 `added`）、本體 v0.1.26（被停時 ask 回 3）`640182fb9`；本體 v0.1.27（chat 裡等的也回 3）`13322c315`。
- 主線重整提案（fable）`cdc98f994`：`proto8/thinking/2026-12/08/主線重整-1208/`（README＋01～04）。
- **aos 基礎通用規範一整份** `58838a31e`：`proto9/user-advice/20261208-aos基礎通用規範.md`（概念＝他 12-06 親手寫的原字＋三處 AI 註；通則呼叫＝呼叫格式 v0.0.8～12 併成全文；通則版本號 8 條；版號 0.1.0 是 AI 取的）。UA 條文區沒動、沒開 v0.0.13。他說「先放著，我之後有空會修」。
- 原話記到第 204 段。

**今天定的方向（原話第 193～204 段）**
- 版號：主線 `X.Y.Z`（普通版號的意思）；不需要納入主線的寫成**具名擴充**（短名字、自己的版號、寫明要哪個系列幾版以上；要用的人列「幾版以上＋哪幾個擴充」）；一整組版本用 **tag**；不用 `-` 後綴；真要分岔另取系列名。
- 規範用 git 管：放同一個 repo 的一個夾、只用 main 加 tag、不開分支、不用 submodule；每個系列一個檔只放現在的全文、擴充各自一個檔；UA 大檔到時凍結當歷史。
- 基礎通用規範＝所有領域都要守的一整份（概念＋通則），只分版本、不拆擴充；他親手寫的也補進去。
- 主線重整兩大題「都按照推薦」：①只拉 goal、compact、tools-call、llm-self 四樣成擴充，其他留主線（只拆 agent 本體）；②新全文不逐條標誰說的，放 `proto9/spec/` 底下新開的夾（提案擬 `proto9/spec/aos/`）、自己的 README 訂規矩，另附「UA 哪版哪條→新檔哪條」對照表，版號第一位維持 0。

**還沒記的原話（第 205 段起，逐字）**
- 我問版本號規則寫進基礎通用規範那步可不可以派。他回：「可以派」
- 我報主線重整提案的結論與兩個大題。他回：「都按照推薦」

**下一步**
1. 把基礎通用規範樣本報給他看（還沒報）。要講的拿不準：他寫的「不限制 `.exec` 用法」跟呼叫第 2 條怎麼並存；第 9 條「kernel 的 log 放 `X/kernel/log`」已被 kernel v0.1.7 推翻但照原字留著；proc v0.1.4 加進第 9 條的 `logs` 沒補；條文裡指到別份的舊版號照留；他 12-06 那份叫「aos基礎規範v0.1」跟新檔 0.1.0 容易混；他原文編號重複照抄；版本號第 8 條後半是我的讀法。沒抄進來的：介面通用規範 v0.1 規則 1～5、實作方式與實作規劃、UA 的設計原則三條。
2. 他看過點頭後**才派搬檔**（已把打算講給他）：四個 opus 並行各寫自己的新檔（①kernel、proc、安裝佈局 ②agent 原始碼、agent 本體＋擴充 goal、compact、tools-call ③timer、mail、eca、使用者專區＋新寫的擴充 llm-self ④tooldef、llm kernel、介面通用規範、介面檢查程式）→ 另派一個沒參與的逐條對 UA → 他點頭 → UA 檔頭標凍結 → 打第一個 tag。eca 新檔頭寫「需要 agent 主線＋tools-call＋llm-self」（就是原本的 eca v0.1.2；goal、compact 我傾向不列，要跟他確認）。llm-self＝叫 llm 時 env 也給 `AOS_AGENT_SELF`。
3. 記第 205 段起的原話（併進下一個改 UA 的 opus）。
4. 搬完再談原型第十一輪（先講打算、他點頭才派）。
5. 下午五點前 push（常設授權）；tag 要不要一起推問他。

**他說先記著／先不管的**：`--from` 拉到基礎通用規範那層；before_timer_exec；kernel 的 timer；`after_stop` hook；停的時間；aos-user。`proto9/home` 退場只記了決定，拿掉連結算刪檔，做安裝程式時動手前當場問。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；arknights 凍結到至少 2026-12-14。
