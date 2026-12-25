# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-25 11:50（家機，進行中）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論；待裁用選項框。公司那條（12-24 16:30，alt）整條看 `git show 065874475:wf/HANDOFF.md`，週一換版的步驟與等他的勾選題都在那裡，仍有效。昨晚與今早的細節看 `git show ec2d59449:wf/HANDOFF.md`。

### 今天在做的
他要「走正規調查流程找bug，找到一個就派一個去修」。找的線（help、agent、ns、mount、boot、kernel、eca、litellm）都跑完了，確認的 bug 約 70 個，幾乎都修好；commit 都在 `main`，每個都有測試。清單看 `git log 1777ea77d..`，訊息裡有線名。
- **還沒裝到家機。** 裝之前要先有兩件事：`left-alive-1225` 的結論，以及窗口親自跑過整套測試。
- **HEAD 有個已知的壞處**：38565f45d 讓 kernel、agent 停到一半可能出錯結束，底下的 proc 沒人關（`stop_serving_all`）。`left-alive-1225` 在修；家機現在的安裝沒有那段。
- 還在跑的線（Task 子 agent，窗口關掉就沒了，重派看 `/tmp` 的任務書或 claim 表）：`left-alive-1225`、`boot-wake-1225`（叫醒後馬上死掉的 proc）、`eca-late-1225`（晚到的答案）、`from-max-1225`（呼叫者名字 256 改 4096）、`lua-plan-1225`（他要的 Lua／Python 規劃，交在 `thinking/2026-12/25/lua-plan-1225/`）。

### 新的行為，跟他說過
- 每個 eca 預設 8G 記憶體上限，可個別調；一小時內第二次因此被殺會用 hook 告訴它（codex、agy 與最嚴的框裡沒有）。
- `L/llm/door`：給關起來的 agent 叫模型的小入口，不收圖。門會開放那個 llm kernel 名單上的所有模型，所以給框用的要另起一個名單乾淨的。
- `kernel` 自己取的 id 守 `--name` 的規則，中文檔名會變底線。這點還沒跟他說。

### 活樹今天的變動
- `arcagi-gate` 重起，往 litellm 的路有過濾（`aos-private` 926f74f，說明在 `arcagi/filter.md`）；litellm 有 2G 上限。
- `~/aos/mnt` 10:40 被我們一條線用名字比對誤殺，11:23 他說修，已重掛。從此禁止用樣式挑要殺的行程。
- `game-dev`、`mecha-battle` 掛上（它底下自己開了 13 隻）；`mecha-battle`、`rimworld` 會來信要協助，歸 main 處理。
- 關起來的修理工：定義在 `wf/source/`，名單在 `aos-private/work-ns/work.json`，掛在 main 底下，做完就收。

### 裝新版之後要做的
- agent 要重起、開著的 eca 畫面要關掉重開，才有新行為與上限；他正在用的畫面先問他。
- `mailboxes` 改成正式的 `folder` 佈局：`mailboxes/meta.json` 寫 `{"ext": ["folder"]}`，`arcagi/` 直接放底下；同步改 `aos-private/arcagi/ns.json`、main 的 timer `arcagi-mail`、arcagi 四個 agent 系統提示裡的信箱路徑。
- 用 haiku 真的試一次記憶體通知（目前只用假 CLI 測過）。
- `ns` 加嚴後要多一層 `unshare`；公司若有 Ubuntu 24.04 要先試 namespace。

### 記著沒做的
- 很多連線同時送超長的第一行仍會吃記憶體（`aos_serve.py`，本機可信的程式才做得到）。
- `aos-boot`、`aos-shutdown`、`aos-link` 不給路徑時只認 `~/aos/run/root`，家機的根是 `~/aos/run`。
- usage.jsonl 的缺口：帳目，等他看過再動。
- 私庫 `aos-private`、`llm_proxy` 今天的 commit 都還沒 push。

### 等他的
- grow-prog-1223 的兩題、方向題、成本上限、來源能不能指名一個底（rimworld 的願望）、活樹的 `user` 要不要帶 attention：照舊，不催。

### 他的提醒
- 他正在用的畫面不要碰；說明要短、白話；他說怎麼做就照做，勸一次就好。
- 高危險的活關起來做：「所以就是一些高危險操作，值得你單獨在自己底下掛」。
