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

### 沒做完
- **aos-mount 的 `folder` 介面**（線 folder-view-1225）：改動在工作區，**還沒 commit**：`proto9/tool/p9ft/`、`proto9/spec/other/folder/`、`proto9/spec/other/readme.md`、`proto9/spec/readme.md`、`proto9/test/misc/p-p9ft-folder.sh`。完整測試沒跑完就停了，要重跑再交；裝好後把 `mailboxes` 從暫時佈局（`mailboxes/kernel/procs/arcagi`）改成正式的，並同步改 `ns.json`、timer、agent 系統提示裡的信箱路徑。
  - 已驗：新測試 23 過、`p-p9ft-sock.sh` 21 過；新舊程式讀活樹五種檢視輸出相同。整套停在 `eca-yield-more`；只有改過的那邊敗 `eca-relay` 的 `usage-plain`（像無關，沒重跑確認）。
  - 接著跑：`wf/tools/scratch up --line folder-view-1225 --name new --overlay-changed`；`E=~/aos/scratch/folder-view-1225/new`；`wf/tools/scratch run $E -- $E/repo/proto9/test/run $E/home --work $E/test-work --only eca-relay eca-yield-more </dev/null`，再去掉 `--only` 跑整套（放背景）；過了用 `commit-request submit --line folder-view-1225` 交。

### 等他的
- `spec-translator` 直接接 api-proxy 的 `llm/.sock`，那個 sock 收 `hook add`，等於能在外面跑任意程式（在暫存樹對同樣的接法試出來的）；要不要照 arcagi 的做法補，問過、還沒回。
- grow-prog-1223 的兩題、方向題與成本上限：照舊，不催。

### 他今晚的提醒
- 他正在用的畫面不要碰：我測試時關掉了他開著的 `cultist`。動別人的 eca 前先看有沒有人在用。
- 說明要短、白話；他說怎麼做就照做，勸一次就好。
