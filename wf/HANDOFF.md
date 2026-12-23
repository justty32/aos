# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 22:54（家機，收工）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論。opus 帶隊、sonnet 做事；家機 sol 可用。同時最多兩條線。他說「弄一弄，今天就先這樣了」；沒有在跑的子 agent。兩個 repo 收工時都推了。

### 正在聊的：try.txt（grow-prog-1223）
- 他在 `thinking/user/try.txt`（他的夾，只看不寫，沒進 git）現想語法寫一支 agent 程式；原話第 779、780 段。做法是他寫、窗口邊看邊聊，告一段落丟 fable。
- fable 的設計在 `thinking/2026-12/23/grow-prog-1223/`（5faef3c23、be41ae7f9）：編出來是現成的 agent source 夾，main 只變設定檔；有第一版 compiler.txt。**全部沒跑過。**
- 他定了：計畫走到第幾步誰定「那個就隨意」；「我如果跟agent說可以，那就可以」改檔；any_agent()「乙」＝呼叫當下挑一隻合適的（kv cache、知識、有空、能力與工具），細節在同夾 pick.md。
- 還沒問他：README 的兩題（aos.stdlib 是展開的寫法還是新機制；agent 改完能不能自己套用）和 compiler 要問的幾題。他想接著談再拿出來。
- 最小第一步（要他點頭才開工）：暫存樹加假模型起 compiled/src，改 plan 一行，src diff、src merge，看 ledger.jsonl。
- 已知缺口：等別隻 agent 超過 240 秒後沒東西叫醒 AI；知識與 cache 留多久沒人記；被挑中那隻的影響標籤管不到。

### 今晚做完的
- **換版**到 e7b140b4b、活樹收攏（llms/*、peer/*），紀錄 ~/aos/scratch/reinstall-guard-1223/。**活樹住在保險那支 tmux pane 的 scope（tmux-spawn-c5698e71…）裡，別 stop 它。**
- **claude 的 opus／sonnet 指到 5.6**：~/.claude 與 ~/.claude-alt 的 settings.json 各加 ANTHROPIC_DEFAULT_OPUS_MODEL、ANTHROPIC_DEFAULT_SONNET_MODEL。alt、api-proxy 沒重開，最晚下次開畫面生效。litellm 的 anthropic-opus、anthropic-sonnet 還是 5.5（~/repo/llm_proxy，歸 api-proxy）；已跟他說要換講一聲。
- 舊名三處改好（00b3edd76、aos-private 6b4ad16），api-proxy 活的提示開頭也改了。
- 小修 69ba356ac、固定位址 84e90d895；固定位址五題、方向 3、4、7 裁了。

### 等下次換版才上活樹
69ba356ac、84e90d895。~/aos/mnt 還是舊 p9ft：他的殼離開後 aos-unmount ~/aos/mnt; aos-mount ~/aos/run ~/aos/mnt，@srv 才看得到。

### 剩的
- 方向 1、2、5、6 是成本與上限，他說要多想想，不催。csv-decider 三句規則「先放著」，不再提。
- 搬家後港口第一班 sync 沒確認，alt 下次來信時看。公司明早換版是 alt 的事。
