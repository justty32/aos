# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 21:xx（家機）——`main` 收工交接（他要 /clear、換 fable 聊天）

寫的人：家機的 `main`（`~/aos/run/kernel/procs/repo-aos/kernel/procs/main`）。只調度、跟他交流，事情派 agent。回覆繁中、白話、短。

### 授權與狀態

- **push**：本機比 origin 多 10 個 commit（09c5f54eb 起到本條交接的更新），**他說「等23:00推」**。舊 session 排的 23:00 排程 /clear 後可能不在：接手的人 23:00 照常設例外推（先 fetch、有衝突就停、不 force）。
- 他接下來要跟 fable「聊一些東西」，題目還沒說。

### 今晚做完的

- **家機港口上線**：`peer-setup comp-wsl --self manjaro --root ~/aos/run --ports ~/aos/peer`，`peer-comp-wsl` 在根底下、`peer-clock` 每 30 分；第一班收到公司 alt 的測試信，main 回了一行、`sync` 印 `sent 1`。**公司那台收回信才算兩邊通**，明天公司開機後看 alt 有沒有收到。港口的模型還沒醒過。家機 argon 停著但進了清單；這台 hostname 是 `nien`，不影響。
- **`~/.aos` 引用全改成 `~/aos/scratch`**（09c5f54eb）。家機沒有 `~/.aos`，也還沒有 `~/aos/scratch`。
- **活樹改正成 `~/aos/run`**（他：「aos/run就是aos proc們的所在，不要亂動。活樹是~/aos/run」）；`~/aos` 底下各夾是什麼寫進 user.md 與 aos-teams/06。
- **刪 `wf/ws/`、`wf/user/`**（他說的）；AGENTS.md 開場改兩軸。
- **規矩精簡**：user.md、user/01～03、rules-card 併成一份 4.7 KB 的 user.md，rules-card 與分檔刪了；舊版看 git 歷史 ff9d77f70。

- **spec 分清「帶上」與「起／掛」**（他：「加掛一隻，跟擴充成X…我希望不同」）：base/ext 主線加「帶上不是底下多一隻」；base/main 的 Godot 比方改用「帶」；cost-llm-1217 的 `10-加掛.md` 改名 `10-一個節點.md`，12-17 各夾把「加掛」當帶上用的改成帶上（原話不動）。掛 hook、掛鐘這類他說不管。
- **llm-proxy 的形狀**記在進度檔 `llm-proxy-shape`：以後是 `~/aos/mnt/root/llm-proxy` 一個物件，既是 llm kernel 也是 agent。家機先不架 llm-proxy、執事、翻譯員，argon 不起。

### 公司那台明天要知道的

- pull 之後 `wf/ws`、`wf/user` 底下 git 沒收的東西（temp/、private/）會留在磁碟，要不要刪問他。
- 公司那份 17:00 交接的「明天」0～5 項照舊（換版補完、argon 審查、Windows、llm-proxy、流水線）；第 0 項「派 fable 改 `~/.aos` 的引用」今晚已做完。
