# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 早（公司）——`alt` 重開前交接（08:4x）

寫的人：公司這台的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。他要馬上重開這隻。

**這台的現況（12-16 早上實查）**：`~/aos9` 整個不在了，換成跟家機一樣的 `~/aos`（07:58 裝、08:00 起；`AOS_HOME=~/aos/home`，根 `~/aos/run/root`）。root 底下：`repo-aos`（只有 `alt`）、`guanyu`（底下一隻 `ops`，cwd `/mnt/c/code/guanyu/ops-notes`）。他用選項框裁：`~/aos9/persist`（手冊、地盤圖、wca-maigpt／webchat-maigpt 原始碼）「故意不要了」；他的信箱「以後再說」——現在沒有信箱，問他就當場問，不在就記 progress「等使用者」。`~/repo/aos-maigpt` 也不在這台。`~/.aos/scratch/home-ref-1215/` 的補丁還在。

**重開的原因**：`repo-aos` 的 registry 給 `alt` 的 env 是 `CLAUDE_CONFIG_DIR: "~/.claude-alt"`，`~` 沒展開，Claude Code 把設定、對話、/login 的登入資料寫進 repo 根的 `~/.claude-alt` 夾（真的 `/home/guanyu/.claude-alt` 有在）。重開時 env 寫絕對路徑；重開後確認不再寫進 repo，再刪 repo 根的 `~` 夾（他已說「刪掉」；裡面有登入資料，絕不交件）。

**做了一半、都停了、工作樹沒改**
- 對齊路徑：要改的現行文件（只改講現況的句子，工作紀錄與原話不動）：AGENTS.md、README.md、common/user.md、user/01、rules-card、aos-teams/06、dev-env/04、testing/02、proto9/install/README、proto9/tool/README、experiments/agent-1207/README、ws/eca-aos/notes、ws/cmain/03-1214實況（只在檔頭加「12-16 起過時」）。程式裡的 `~/aos9`（aos-mount 註解、install 第 185 行、p9ft 預設路徑）只回報、要不要改問他。progress 這次已改。
- 代審昨晚 Argon 後半那 12 檔小改（4ccc4a240）：他說「argon可以繼續審」，這台沒有 agy、argon 也跟 `~/aos9` 一起沒了，他選「先用 Claude 代審」。派了一隻 opus 被停，要重派：對 `spec-new-argon-1215/02-後半.md` 每條「採」查改得對不對、有沒有改到規則意思、新的前後打架、程式行為查證。

**他的指示**：「先把路徑和信箱對齊現況。然後能做的先做。先不要急著搬後續的。我要繼續聊一些東西」——spec-new 的搬遷（llm → agent…）先別動；Argon 四題 A～D、後半剩下的分揀照舊等著（細節見 progress `iface-rewrite`）。

**授權與邊界**：在公司；23:00 push 照常，其他時間推先問。不在 `~/` 底下放東西。要他動手的只給正規一行。
