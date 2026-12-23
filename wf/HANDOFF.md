# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 19:55（家機，compact 前）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論。opus 帶隊、sonnet 做事；家機 sol 可用。同時最多兩條線。今晚沒有在跑的子 agent。

### 今晚做完的
- **換版**：他說「git pull然後換」。保險 session（樹外，scope aos-guard-1223-home，tmux -L guard1223，已收）關卡 PASS（6393 過、2 項是測試本身），19:22 停 2 秒換到 e7b140b4b。紀錄 ~/aos/scratch/reinstall-guard-1223/（gate、after、regroup）。**活樹住在保險那支 tmux pane 的 scope 裡，別 stop 它。** 舊安裝他說刪，已刪。
- 換完 main、alt、api-proxy 系統提示 src merge 衝突：窗口手補兩句（別空等、答覆在回合結束才送出）並 iface→spec（prompt-fix/）。argon 只有 llm 行不同，沒動。
- **收攏**（alt 信 #41、#42，他裁家機照公司）：aos-mv 搬成 llms/eca-kernel、llms/api-proxy、peer/comp-wsl，角色用 kernel srv。aos-private 五檔改指 srv/api-proxy（9933ed7，**aos-private 還沒推**）。剩：aos-private/tg/setup.md 第 21 行、tg/fake 測試、aos-teams/06/01-現況.md 第 9 行寫舊名；搬家後港口第一班 sync 沒確認（comp-wsl running、~/aos/peer/comp-wsl 已指新位置），alt 下次來信時看。
- **小修 eca-spawn-expand-1223**（69ba356ac）：systemd ≥254 時 systemd-run 加 --expand-environment=no（ecakspawn、nsbwrap），eca-stat 13 過。
- **固定位址**：他裁 1 甲、3 甲、4 甲、5 甲（2 早上已裁乙）。fixed-addr-do-1223（84e90d895）：兩棵暫存樹試驗 p-srv-two 17 過；~/aos/mnt 多 @srv 小夾。
- **方向 direction-1223**：他裁 3「先甲後乙」、4「乙」、7「甲」（f9092f971）。1、2、5、6 是成本與上限，他 15:40 說要多想想，**沒擺、不催**。

### 等下次換版才上活樹
69ba356ac、84e90d895（@srv 要重掛 ~/aos/mnt 才看得到）。~/aos/mnt 現在還是舊 p9ft 在供應：他的殼離開後 aos-unmount ~/aos/mnt; aos-mount ~/aos/run ~/aos/mnt。

### 剩的
- csv-decider-1223：12-23 晚家機重跑，加三句規則的與舊版平手（各 10/12），問過他，他說「先放著」，不再提。
- alt 信 #44（alt-audit-1220 停在週額度，彙整沒寫）只是告知。alt 週額度 04:00 恢復。
- 公司明早換版是 alt 的事（見 alt 那邊的交接）。
- 進度 home-regroup 已 done、留著當紀錄；next-reinstall 的家機抽看已被今晚換版蓋過。
