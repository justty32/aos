# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 中午 12:00（公司 WSL，eca-aos，Fable 5.2）——主線重整做完：規範在 proto9/spec/aos/（基礎通用規範＋15 份主線＋4 份擴充），UA 大檔凍結，tag spec-1208 打在本機；等 17:00 push（main＋tag），之後談原型第十一輪

**怎麼做事（照舊）**：我只調度。規範條文派 opus（走 `commit-request --line call-format-1207`，用 bash、檔名加引號；同時只跑一個會改規範夾的，只寫自己新檔的可並行）；規劃派 fable。看時間跑 `date`（我筆記裡的時間標常標錯）。**今天還沒 push**：公司下午五點下班前 push，使用者已同意 tag `spec-1208` 一起推（`git push origin main` 與 `git push origin spec-1208`）。背景沒有 agent 在跑。

**規範現在在哪（12-08 起的新做法）**
- `proto9/spec/aos/`：`base.md`（aos 基礎通用規範 0.1.0，從 user-advice 搬來，內容沒動；使用者說之後自己修）＋15 份主線（kernel、proc、agent-src、agent、timer、mail、tooldef、hook、llm、eca、user、llm-kernel、iface 0.3.0、iface-check、home；hook介面與 llm介面是 0.1.0，其餘 0.2.0）＋`ext/` 4 個擴充（goal、compact、tools-call、llm-self，各 0.1.0）＋`map/`（每份的對照表：UA 哪版哪條→新檔哪條、字動了哪些、拿不準的、檔頭的需要；`refs.md` 是跨檔引用總表）＋`README.md`（規矩、檔案一覽、誰需要誰、tag）。
- 規矩：每個檔只放現在的全文；改內容的 commit 連檔頭版號一起改（第一個 tag 之前不升號——**現在 tag 打了，之後改就要升號**）；條號不重排、拿掉的留空號；版號規則在 `base.md`「三、通則：版本號」。
- **原話之後記在 `proto9/spec/aos-原話.md`，從第 216 段起**（每段後面一行「→」記改了哪個檔哪一條）；檔尾有「先放著的」清單（從 UA 帶過來 32 項，之後在那裡更新）。
- **UA（`proto9/user-advice/20261207-aos呼叫格式.md`）與 `proto8/thinking/2026-12/07/agent介面-1207.md` 已凍結在第 215 段，不再動。** 舊版號（v0.1.x）只在 UA 裡有意義。
- 檢查報告：`proto8/thinking/2026-12/08/主線重整-1208/05a～05d`（三個沒參與的逐條對過＋第二批改動複核；結論可以過）。

**使用者今天下午前定的（原話第 207～215 段，都已記）**：eca 檔頭全列四個擴充；hook 獨立成 hook介面、呼叫 llm 的格式獨立成 llm介面；agent 第 27 條改成合整份 kernel 規範；檔頭「需要」＝條文直接引到且不是舉例的就列、互相需要照實列；hook介面的 `--name` 與「只通知的排成一列」留在共通，並加他的話成第 13 條（一個物件同時是 agent 和 llm kernel 時用同個 hook介面、撞名風險自己承擔）；舊 `proto9/spec/iface.md` 第 2 節以後的細則不算規範、不搬；kernel 第 15 條拿掉「就是AOS_PROC_SELF」；agent 三份清單併回第 5、19、20 條；他說之後有問題會自己去看介面檔。

**下一步**
1. 17:00 前 push main＋tag `spec-1208`（常設授權＋他同意 tag 一起推）。push 前看一眼 `git status`、`git log origin/main..`。
2. 原型第十一輪（他同意是 tag 之後的下一件；**先講打算、他點頭才派**）：照 `spec-1208` 把今天新定的補進原型——mail 投遞改成呼叫 `put`（丙）、eca 第一版、kernel `ls -l` 寫 `added`、被停時 ask 與 chat 回 3、安裝佈局補的 5 條、擴充 llm-self、hook介面第 13 條不用做事。原型在 `proto9/`（第十輪 run.sh 716／real.sh 21）。
3. tag 之後要開的：mail 下一版改第 9、11 條還帶寫檔時代的字（「壞檔不算」「只寫號碼、檔名與對方」；改的字給他看過再進、要升號）。
4. 可以找機會講給他的小事：`base.md` 分隔線以下 AI 的說明有 4 句過時（留給他修時處理）；新原話檔「先放著的」有三項判成已結沒抄（12 題、自動壓的 hook 腳本、版號新用法）；檔頭偏列的四處（llm kernel 列 kernel、使用者專區列安裝佈局、安裝佈局列 kernel 與 tooldef）複核說得通、照留。

**他說先記著／先不管的**：完整清單在 `proto9/spec/aos-原話.md` 檔尾；今天新加的有多頻道 hook介面規範。`proto9/home` 退場只記了決定，拿掉連結算刪檔，做安裝程式時動手前當場問。`proto9/spec/` 舊的五個檔沒動。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；arknights 凍結到至少 2026-12-14。
