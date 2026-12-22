# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。


## 2026-12-22 11:55（公司，compact）——alt（窗口）

寫的人：公司 alt。回覆繁中，白話、短，先講結論。今天規矩：sol 代替 sonnet，opus 只指揮審 diff；設計題 fable、astra、argon 一起、opus 主持（argon 額度少，少說話）；他「都走正規調查與實作流程」。信標題不加開頭詞。公司 17:00 關機；17:00 前常設 push aos main。

### 換版（今天 12:15–12:45，他選「裝最新 main」，ops 信 #392 OK）
- 12:02 有 cron 提醒（本 session 的 CronCreate）。做法：照 ~/aos/scratch/reinstall-guard-1222/brief.md 開保險 session（tmux 在 ~/aos 外、env -i 留 HOME PATH TERM、cwd ~/repo/aos，第一句點明「你是 alt 的下屬」），go 時釘 main HEAD；開換前確認各背景 lead 沒有 sol／三方的 ask 在跑（都已通知 12:10 起停手、等 alt 說樹回來）。
- 換完：寄 ops 說好了；寄 comp-wsl 說好了（它才註冊 Windows 排程 aos-autostart，他已同意）；告訴各 lead 樹回來了；告訴他。remount ~/aos/mnt（他不在裡面時）。
- go 時釘 main HEAD：已含 ns-env、iface→spec（cf850ca3a，留 iface 連結、AOS_IFACE_DEFS 轉接）、meweb、peer-setup 修。換完多驗：$AOS_HOME/spec 與 iface 連結都在。
- alt 現在帶 kernel ext，底下有 eca rf-talk（claude opus --effort high，他要跟它談資源框架；畫面 tmux -L aos-eca-ac317dea33）。換版時隨 alt 停、起來自動醒；換完確認 rf-talk running。

### 在跑的線（背景 Agent，交件會通知）
- cost-step2-1222：資源框架第 2 步（llm.tokens/v1、價格、llm kernel readings、llmkstat），帶他 Q1–Q8 裁定（a76ad27b0）。
- agent-ops-1222 實作：他答 U1「先寄給窗口」、U2 只管共用服務、U3 aos-top/aos-watch/aos-fork；設計 75c5fa157。
- user-web-1222 交了 9e40633dc：meweb（user 底下網頁，127.0.0.1:7311）。他裁 M1 先唯讀、M2 名字埠號照舊。換版後照 thinking/2026-12/22/user-web-1222/README.md 起：kernel exec --name meweb --log log $AOS_HOME/src/meweb，接著 meweb actions off，請他用 Windows 瀏覽器開一次。handbook/attention.md 的 --once 一行等 iface-spec 交完再補。
- peer-wake-1222 交了 730b97c7f：scratch 四次叫醒都對；活樹沒醒過只因 12-17 後沒有定時出港帶過信（手動 sync 不叫醒）。peer-setup 重跑會保留 --eca-kernel。真跨機來回步驟在 thinking/2026-12/22/peer-wake-1222/README.md，要家機港口在跑時做。
- rf-page-1222：資源框架＋未來想像桌面網頁 → Desktop/aos-待裁/資源框架與未來想像-1222.html。
- rf-talk-1222：他跟 rf-talk 談，裁定它自己交 thinking/2026-12/22/rf-talk-1222/README.md 並寄信給 alt；影響第 2 步的轉給 cost-step2 lead。
- comp-wsl：Windows wca 提醒工具已裝（最少 5 分鐘，2e05fff）；自動起樹計畫 d701740／23beae3 試跑 OK，等換版完才註冊。他又派給 comp-wsl：Windows 跟新版 aos（等 alt 寄換版完成＋hash 才開始；含 lib 改名、沙盒預設、iface→spec 行號清單）；轉信兩修已交 910dc8b（退信已上線、WSL 寄件人等 Windows 換版）。

### 今天交的（未 push）
iface→spec cf850ca3a、aos-top 414ce0c6f、rf-page 911fd42c0（桌面網頁）、aos-private fe1fa90（新舊 lib 名都能跑、system 文字改 spec，未 push，要問他）、fulltest 7ad28d4c9（可換版）、ns-env 00637d34d（沙盒沒寫 env 只給小預設）、cost-step1 94d4c171b、resource-futures c55491a20＋a76ad27b0（Q1–Q8 全選推薦）、agent-ops 設計 75c5fa157、user-to-win 調查 62d3263c6（W1 網頁、W2 Telegram 不綁、W3 兩邊都自動起）。

### 收工前（17:00 前）
- wf/tools/repo-check；HANDOFF；thinking/quotes/aos-濃縮版原話/README.md 接百字總結；push aos main（只 main、衝突停、不 force）。
- 家機今晚：重起 chores-home、重做 butler 提示、重起 sol～sol3。備份 ~/aos/scratch/wca-test-bak-1222、~/aos/scratch/alt-1222/rf-bak-1222 留著。
