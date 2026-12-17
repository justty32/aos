# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 上午（公司）——`alt` compact 前交接

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。只調度、跟使用者交流（他 12-17「老規矩，事情盡量交給agent做」「你就負責跟我交流」）；子 agent 不交件，我用 `commit-request` 交。

**授權**：在公司；push 先問（今天還沒推）；裝 `~/aos/home` 先 scratch 測、備份再裝（他「裝吧，沒差」）；刪檔要他說；多開 agent 可以（「轉正那塊可以多開agent做」）。

**今早**：機器 07:57 重開、home 07:58 自動裝成 06aba175e；sol、sol2、eli5-sol 的 agent/llm 從已拆的 litellm 改成 `$AOS_HOME/lib/agent-1207/llm/openai-text --url http://localhost:4000/v1/chat/completions --model chatgpt-gpt-6.1-sol-high --timeout 900`（litellm 代理 localhost:4000 今早沒起，要他開）。

**今天交的**：e6f4c0850 收圖（llm 第三步）；236383dd0 later-1216 十二處落差；cb3c0e7cb wca 範本（十支工具、新提示、spec agent/wca/impl.md）；11b1a5253／8c4f7b322／7100c4dd4 wca-1217 規劃與真頁面驗證；761b26a7e wca 提示補兩句（system.md 誤併進 967fbd2a0）；f23cb68b9 promote-1217 規劃；轉正第 0～4 批 54f8554f7、f9217636c、9355538ac、f2b6bf755、967fbd2a0；7101c1b4d 第 9、10 題（README 自己定的 155 條逐條分去向，35 條進 impl.md）；a78d78629、5784a39ce、9b92411b6 progress（點子 12 updatable、13 Windows kernel 開 Chrome；after-promote-fixes）。

**活樹**：08:35 裝 236383dd0（備份 `~/.aos/scratch/home-backup-1217-0835`），guanyu、webchats-maigpt、repo-aos 三棵都重啟過；guanyu 六隻 eca 與 alt、comp-wsl、argon 都 `ext add image`。活的 wca（webchats-maigpt/test）：ext add wca、新提示 245 words、加 read_file、list_dir、json_ls、json_get（namespace 先不關）。真頁面六句：①②④過、⑤半、③⑥不過，疑似「字＋框」被腳本讀丟，W 沒帶 --log 查不到。

**他今天定的**：轉正 14 題全選推薦（promote-1217/07 有記；第 3 題 agent-1207 README 與 docs/ 刪）；wca 六題全推薦；later 三題（工具與 timer 叫不起來 exit null、繼承的名字照現在）；收圖規範補一句；comp-wsl 的整理（webchat --log、腳本看門狗、.exec 相對連結、fsm-sol 的 llm）排在轉正之後；hook_drain 接回去（轉正後）；eca-usage 補正式規範。

**還在跑的子 agent**（compact 後通知照樣會來）：轉正搬檔那隻（一批一停：我用 `~/.aos/scratch/promote-run-1217/commit-batch.sh N` 交 batch-N.files／.msg，交完叫它做下一批；現在做第 5 批 proto9/aos；第 8 批搬 defs；第 9 批起等我看）；eca-usage 規範（交件檔 `~/.aos/scratch/eca-usage-spec.msg`／`.files`）；fable 規劃 handbook（`thinking/2026-12/17/handbook-1217/`，他 12-17 原話：分層找、目標→exec 或 req→動作→一行或指向規範，想了解的答案是一串規範連結；交件後要 day_upsert 一列、帶題目問他）。

**記著沒做的**：轉正後活樹換版（舊名連結照跑）；webchat 頁面 s1 要他手動刪再 `webchat forget s1`；ns 的兩個擋路（同 kernel 的 sock 比規範嚴、絕對路徑 .exec 在 bwrap 起不來）；家機 HANDOFF 那批（later 程式落差之外的：llm 第四、五步生圖等）。
