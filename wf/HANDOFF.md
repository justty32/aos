# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-02 22:5x 家機收工（main）——agent-sock-1202 修到第十輪；使用者「push。明天公司繼續」（12-03 早公司 pull 到這裡）

**session 內授權**：
- 使用者說「開工，但我們自己來」：這晚由 main 和它的子 agent 做，沒經 main-alt。是不是以後都這樣，他沒說。
- 使用者說「好，去吧」：修第四次審查的七條。
- 使用者說「push。明天公司繼續」：22:5x 推了。

**今晚做的（細節在 `proto9/experiments/agent-sock-1202/README.md` 的「第十輪」，main 筆記 `wf/ws/main/notes.md` 的「2026-12-02 晚」）**

- **家機跑測試**：Python 3.14，另用 uv 的 3.12 再跑一次，`run.py`、`--e2e` 都過。
  - 測試暫存夾不要設在很長的路徑下：socket 路徑上限 107 位元組。
- **第四次審查**（fable，審第七～九輪合起來的程式）：高 0、中 3、低 14。
- **第十輪 `74a5289e7`**：修了中 1～3、低 1、8、9、13，新測試在 `tests/test_fix_r10.py`。
  - 中 1：3.13 以上停下時會刪掉工作區的 `./sock`，公司的 3.12 看不到。
  - 3.14／3.12 各 203 項過。
- **第五次審查**（fable，審第十輪的改動）：高 0、中 0、低 6，都沒修，列在 README 第十輪。
  - 模型能用 shell 跑 `use/goal resume`，繞過 goal 上限。
  - 存檔裡 hook 的 `timeout_s` 是 NaN 時，整個 agent 會卡死。這條屬於第四次審查還開著的低 2。

**12-03 早公司（eca-aos，Opus 5.5）補記**：pull 到 528a1d110；公司 `localhost:4000` proxy 有開（模型清單有變，`chatgpt-gpt-6-luna` 還在不在沒查），可補跑 `real.py`／`real2.py`；發佈總覽頁用的 tmux `alt-agent-sock` 已不在，要重發得重開（`env -i`、`CLAUDE_CONFIG_DIR=~/.claude-alt`，cwd `~/.aos/scratch/agent-sock-1202/design/`，源檔在 repo `proto9/experiments/agent-sock-1202/docs/overview.html`，網址 Q6zYR42DPmrLBoktboTgAi）。repo 根的 `ls`（11-25 的 2 位元組檔）與 kb／templates 兩份筆記的未交改動不是 eca-aos 的，沒動。公司 push 16:50。

**下次開工先做**

1. 等使用者回話：
   - 公司 17:05 那條的三件：別人存檔裡的 hook／tools 一起來就照用；沒在跑時工具放哪；第八、九輪的【擬】。
   - 第一個 bob 要不要從「甲＝包舊的 aos agent」改用 agent-sock-1202。
   - goal 上限要不要連 shell 繞過也擋（要能認得指令是不是自己的工具子行程發的）。
2. 第四次審查其餘的低、第五次審查的低 6：還沒修，要修先問。
3. 「agent 沒在跑的時候」（`away=`）還沒做。
4. 真模型的 `real.py`／`real2.py` 這輪沒跑（家機沒有 proxy），公司有 `localhost:4000` 可以補跑。

**仍開著（公司早上留下的，照舊）**

- 改名 7 條【擬】。
- core 的兩題。
- 家機要跑 aos-daemon 全套＋pack、scenario、kernel-exec、pi-pack、mini-sandbox。
- 12-01 thinking 的 16 處 spec 改動。
- `proto8/kernels/README.md:12` 的舊名。
- 信箱沒有欠的信。
