# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-25 00:30（家機，收工）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論；待裁用選項框。公司那條（12-24 16:30，alt）整條看 `git show 065874475:wf/HANDOFF.md`，週一換版的步驟與等他的勾選題都在那裡，仍有效。

### 今晚家機做完的（活樹已掛）
- 換到最新 main 後 role 連結沒了：家機補了 `~/aos/run/kernel/links.json`；港口登記 main、alt；`~/.zshrc` 加 `aos-unmount`；`~/aos/scratch` 清到 1.6M。
- 新掛：`modding`（kernel）底下 `cultist`、`alts`（kernel，用 `~/.claude-alt`）底下 `rimworld`（opus，第一次開要他自己選信任資料夾）。
- `arcagi`（kernel）：關起來，12 CPU、16G，只看得到 `~/repo/arcagi`；底下 `claude-main`、`claude-alt`、`sol`、`fsm-claude`、`net`。出口是 `llms/arcagi-gate`（根目錄要整潔，所以掛在 llms 下）。程式、名單、照打的指令在私庫 `aos-private/arcagi/README.md`（f6f5f1e）。登入檔照他說的用連結、唯讀，不在裡面另外登入。
- 專用信箱 `repo-aos/mailboxes/arcagi`：純資料夾，main 的 timer `arcagi-mail` 每五分鐘看一次，有信才叫；已實測收到。
- litellm 改成開機常駐（user unit `llm-proxy-4000.service`），換 key 會走 systemd 重起；`llm_proxy` 54c0b2b、2d9ff8f。

### 12-25 早上補的
- **`folder` 介面已交件**（259dd5909，線 folder-view-1225）：`p-p9ft-folder.sh` 24 過、整套 8653 過 5 敗（3 項已知舊敗；另 2 項 `eca-yield-more` 的 `c4c-running-turn-holds`、`c11-screen-exits` 在沒改的版本也時好時壞，`eca-relay` 的 `usage-plain` 同樣不穩，都該記進已知不穩）。**家機還沒裝這版**：他有四個殼停在 `~/aos/mnt` 裡，重掛會打斷，等他下次重裝。裝好後把 `mailboxes` 從暫時佈局（`mailboxes/kernel/procs/arcagi`）改成正式的（`mailboxes/meta.json` 寫 `{"ext": ["folder"]}`、底下直接放 `arcagi/`），並同步改 `aos-private/arcagi/ns.json`、main 的 timer `arcagi-mail`、arcagi 裡四個 agent 系統提示尾端的信箱路徑。
- **兩個洞補了**（私庫 353148a，活樹已生效並實測）：`spec-translator` 改走自己的 `llms/spec-translator-gate`，`call` 鎖死一組參數；`arcagi-gate` 與它都擋帶圖（`media`）與非字串 `system`／`text` 的請求。照打的指令在 `aos-private/spec-translator/README.md`、`aos-private/arcagi/README.md`。代價：arcagi 裡的 fsm agent 不能經 api-proxy 送圖。
- **該由 aos 正式修的（週一給公司）**：llm kernel 的 `llm/.sock` 什麼字都收，能連上的就能 `hook before_call add` 在外面跑程式、`hold` 卡住別人，該有只能 `call` 加唯讀查詢的入口；`media` 的路徑用 llm kernel 自己的權限開，不看呼叫者看不看得到，也不驗是不是圖、不限大小；`system`、`text` 不是字串時原樣交給後面（含 `image_url` 的 `file://`）；本體沒有大小與時間上限；`proc/ns/kernel.md` 該補一句 llm 的 sock 給進去也等於能在外面跑程式。
- **沒查**：arcagi 可直連 `localhost:4000`（他要的），litellm 自己會不會照請求裡的 `file://` 或網址去開檔，問過他要不要查、還沒回。
- chores 每天早上把新版的 `user-node` 狀態行當異常報（16 條誤報）、alt 掛著不存在的 `aos_decl`；問過他要不要小修、還沒回。

### 12-25 上午新掛的
- `game-dev`（kernel，cwd `~/repo/game_dev`）底下 `mecha-battle`：eca claude，同時帶 kernel 介面（`ext add kernel`，底下可再掛），cwd `~/repo/game_dev/mecha-battle`，帳號 `~/.claude`、沒指定模型。
- 他已經在跟 `mecha-battle` 做事，說它之後會來信要 aos 體系的協助，交給 main 處理（12-25「他之後會來信尋求aos體系的協助，就要麻煩你了」）。不可逆的事照舊要他在窗口親口說。
- arcagi 的 `claude-alt` 來過兩封信（請代推 GitHub、後來作廢）：他自己推完了，main 沒動，信留在信箱 `read/`。

### 等他的
- 上面兩個「還沒回」。
- grow-prog-1223 的兩題、方向題與成本上限：照舊，不催。

### 他今晚的提醒
- 他正在用的畫面不要碰：我測試時關掉了他開著的 `cultist`。動別人的 eca 前先看有沒有人在用。
- 說明要短、白話；他說怎麼做就照做，勸一次就好。
