# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 中午（公司）——`alt` 第二次 compact 前交接

寫的人：`alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。今天交了十幾個 commit，最後一個是 0a31e2552（spec-new-1216 線），**都還沒 push，公司 17:00 前要推**。

**規範現況**：`proto9/spec-new` 是英文正本，`proto9/spec-zh` 是中文版，兩邊佈局一樣。已搬：spec/、base/、proc/、llm/（tooldef 是 llm 的支線 `llm/tooldef.md`）、agent/（含擴充 goal／compact／tools-call／llm-self／aos-mcp、子領域 timer、mail、eca（含 eca-a2a）、wca）。詞表 `thinking/2026-12/16/spec-en-1216/01-glossary.md`（最後幾節優先）。連結檢查 `/tmp/claude-1000/s/950370115448/scratchpad/linkcheck.py <樹>`（scratch，沒了就重寫）；現在兩棵樹各 302 個連結 0 壞。還沒搬的：webchat 等其餘 iface。

**待他定（還沒問，整理在 `thinking/2026-12/16/spec-en-1216/05-待裁-agent-eca-wca.md`）**：eca、wca 的新檔名；推出來的答案；四個缺口；sol／sol2 列的六句含糊句。compact 後用選項框問他。

**今天已定、已做**
- agent 那批「照建議」（04 最後一節）；「只是建議不要互相引用」：舉例提到後面的領域可以留。
- `kernel exec --env` 的值以 `~/` 開頭或是 `~` 就退回（d97ae2523，kernenv.py 已裝進 ~/aos/home；跑著的 kernel 重起才生效）；規範 proc/kernel/exec.md 有提醒。
- eca 流水帳上限（fable，50627b126）：steps 預設照記、兩份共 8 MiB，a2a 只寫有人讀的；五個檔已換進 ~/aos/home/lib/agent-1207（舊檔備份 ~/.aos/scratch/eca-events-1216/home-backup/）。

**樹上的東西（公司這台）**
- `repo-aos` 底下：alt；argon（agy 助手，只能用 aos 工具）；sol、sol2（fsm，`chatgpt-gpt-6.1-sol-high`，要 LiteLLM :4000；潤英文用，給 goal set 再 say 催；兩隻都已交件，閒著）；**comp-wsl**（新：eca claude ＋ kernel，工作夾 `~/repo/aos-comp-wsl`，**不設 CLAUDE_CONFIG_DIR**——設成 ~/.claude 會去讀 ~/.claude/.claude.json 而變成新安裝；已寄信說明角色，公司的東西由使用者交給它；畫面 `tmux -L aos-eca-7522423887`，等他按信任資料夾）。
- root 底下 `webchats-maigpt` kernel：W `webchat` 與 wca `test`；W 離線，等他重載分頁。
- 原始碼夾在 `~/repo/aos-comp-wsl`（eca-agy、wca-maigpt、webchat-maigpt、fsm-sol），沒有 remote。

**還沒做**：progress.json 更新（wca、argon、sol 重建、comp-wsl 新起、iface-rewrite 指向 spec-new）；舊 `proto9/iface/*` 留著等他說刪。

**授權與邊界**：人在公司，17:00 前 push；新名字由他定；不在 `~/` 底下放東西；裝進 ~/aos/home 要先問。
