# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-19 傍晚（家機）——main（窗口）第三次 compact 前（他還在外面，用 remote control）

寫的人：家機的 main。回覆繁中，白話、短。**他今天火氣大**：有前例可循的題（C、Unix、plan9）自己照慣例定，不拿去問；舉例站在「宣告＋程式＋規範三位一體」那層，不拿程式逐函數的例子。規矩在 user.md。

### 授權與額度
- 不用省額度；我額度用完由 fsm `repo-aos/opus` 接手。Claude 主帳號週額度約 94%；`~/.claude-alt` 約 87%（只拿來起 eca／eca 的 CLI，不讀它的檔）。
- 不換版、不 push（家機 23:00 例行照舊）。litellm 歸 llm-proxy，我們不碰。

### 他同意的四件：都做完了，等他回來看
1. **eca 覆寫**：c2d845b4f、579be6514、9c6ad2694。審過；要換版才在活樹生效（進度 eca-override「等換版」，裝完看的三件寫在那）。觀察：真畫面打斷後 haiku 三次把插話當別的 session 不答，/clear 後好，沒查。
2. **插話 haiku 實測**：259c42cb8，`thinking/2026-12/19/eca-interject-test-1219.md`。收得下：stream-json 寫入的話在下一個工具邊界併進同一輪；帶 uuid、不帶 priority；now 會丟掉前一輪回答別用。照做法 A 做要開新工作，等他說。
3. **tooldef**：462391cd5，llm/tooldef.md：先跑 `X tooldef`，資料夾的 `tooldef.json` 只在失敗或沒印時讀，不先跑就讀的自擔風險；agent/main/detail.md 跟著改。
4. **eca-kernel 初版規劃**：a9b5533bd，`thinking/2026-12/19/eca-kernel-1219/plan.md`、detail.md。滿了排隊（照 llm kernel 前例，不是窗口原本傾向的擱著）、連不上就不起 CLI（改一行可反過來）。待他裁兩題：cpu/mem 要不要硬上限（建議只量）、閒著的畫面佔滿名額怎麼辦（建議不自動收）；一批新名字待點頭（eca-kernel、AOS_ECA_KERNEL、eca-run…）。公司 WSL 有沒有 systemd 使用者層還沒查。

### .decl 第三輪（8fb958ca6，think-1219 README 已加 brief-3、fable-3、astra-3 三列）
- 兩隻大致一致：v1 在現格式上加 include 與另外六個基礎操作當鍵；介面＝宣告＋頁＋程式一份；portable 是沒有呼叫的標記；`aos decl --check` 當連結器；.iface 先退、timer 先試。
- 不同：版號 astra 寫進 id（`base/req@1`→`@2`，較貼他「開新版號」），fable 是開新夾；include 掛層 fable 用 `at`。
- 留給他一題（fable）：精簡到哪——timer 形狀只佔約十分之一，要「精簡很多」得把規則降到 impl，介面變弱。
- 已跟他講過要點；下一步排「規範精簡、.decl include 與版號、.iface 退場」計畫給他看，不自己開工。

### telegram 專線：上活樹了（窗口照 setup.md 做）
- aos-private d64ea54 有 `butler` 原始碼夾；`~/aos/run/kernel/procs/user` 建了（帶 kernel），底下 `butler`（fsm opus，cwd `~/aos/user`）在跑；user 上掛 new_mail hook `mail_copy`（repo 那支）；`tg setup` 收到他按的 Start；`tg-up serve` 起了（pid 318121，log `…/user/tg/serve.out`）；測試訊息已送。
- 跑的是 repo 工作樹的 tg、shell、line_connect、mail_copy：改這些檔就是改正在跑的。換版後照 setup.md「換版之後」三步。機器重開要再 `tg-up serve`。
- 管家的提示沒跟真模型對過，他前幾句就是驗收。信不驗寄件人、管家有 shell。
- 進度 `tg-line`（doing-code.json）的 next 還寫著「活樹還沒上」，要改成已上、等他試。
- tg-line 給他裁的五題（還沒問）：接通時別人的信一行〔待看〕或完全不出聲；tg serve 樹外常駐或做成節點；舊按鈕要不要回來；家機要不要掛 attention 與翻譯員；提示裡「Windows」「可以代答的事」兩格要不要填。

### 等他的
- 上面幾批題目與新名字（eca-kernel、tg-line、think-1219 一題）；兩條 fable 線取的新名字；llm-iface-3 能否結；agy 測試對話與 eca-override 暫存夾外寫到的東西（~/.claude/projects 四夾、~/.claude.json 一筆、~/.gemini 兩段、/tmp/tmux-1000/aos-eca-62696b0131）要不要刪；公司機還要跑 llm-setup。
- 背景 agent：都收完了，沒有在跑的。
