# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-14 14:30（公司 WSL，窗口 root/repo-aos/main 寫，他要 compact 前）——交接在各窗口自己的筆記，這裡只留指標與公司那台今天的現況

- **每個窗口壓縮後先讀自己的筆記入口**（鉤子輸出的第 2 行會印它的路徑）：家機 `wf/ws/main/notes.md`、`wf/ws/alt/notes.md`；公司那台的實況在 [`wf/ws/cmain/03-1214實況.md`](ws/cmain/03-1214實況.md)。公司這個窗口（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/main`）沒有筆記檔（`~/aos9/persist` 不存在），當場的事寫在這一條。
- **push**：公司照例 17:00 前推一次（窗口排 16:50：先 fetch，能 fast-forward 才推，有衝突就停、不 force）；其他時間不推。14:30 時本地比 origin 多約 20 個 commit。
- **換版做完了**：他 12-14 14:35 自己打了 `aos9-switch all --go`（第 658 段「我換版了」），紀錄 `~/aos9/persist/company/switch/switch-20261214-143459.log`：done，root 底下 4 個、`guanyu` 底下 6 個、`repo-aos` 底下 `main` 都 running，p9ft 掛載自己卸、自己掛回（`all` 整條這次在真的樹上跑過了）。`kernel exec --env`、`kernel rename`（kernel 規範 0.10.0）現在活樹上都有。`~/aos9/home-backup` 是 09:18 那版。
- **換版腳本與 log 改放 /tmp：做完了（cfb4ec957）**：他第 659 段「這個算是scratch吧」、第 660 段「換版工具產出的...直接放到/tmp吧」。`aos9-switch` 改寫到 `/tmp/aos9-switch/`（`--tmp`／`AOS9_TMP` 可換）、舊紀錄下次換版自己搬、空的 `persist` 三層 rmdir。新測試 `test-switch-tmp.sh` 16/0、`test.sh` 清掉 `AOS9_*` 後 155/0（窗口自己跑過）；`test-switch.sh` 106/0、`test-switch-p9ft.sh` 19/0 是施工那隻報的。**還沒裝進活樹**（要再換一次版，他沒說要換）；活樹 `~/aos9/persist/company/switch/` 那份 14:35 的紀錄還在。
- **p9ft 頂層夾**：他第 661 段問為何掛載點底下還有 `tree`。答了：p9ft 一定有一層頂層夾，`tree` 是掛的時候 `--view tree` 給的名字；沒有「不要頂層夾」的選項。窗口提議加一個，**他還沒說要**，沒說就不做。
- **`alt` 起來了**：他 12-14 15:0x 說「你在你頭上的kernel repo-aos底下，掛一個alt」（第 662 段）。窗口 15:06 下 `aos req ~/aos9/run/root/kernel/procs/repo-aos kernel exec --cwd ~/repo/aos --name alt --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt ~/aos9/home/src/eca-claude`：`alt` running、idle、畫面沒開、還沒有 session。跟 `main` 同一個 target（所以筆記路徑也是同一個 `wf/ws/eca-aos/notes.md`，沒另做範本）。他要用就 `aos exec ~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt/eca open -a`。
- **wca 不管員工**：同一段「不要管員工啥的了，公司體制這塊我之後會整個重新設計」→ 題一定掉（不當員工、只帶信與時間、兩行起）；15:08 請設計者把當員工那條路（`aos9-hire --kind wca`、`--webchat`、hire 的 `--effort`、拆 aos9-hire 那步）從設計拿掉。【擬】小題（30 萬同時管一句與一段累計）他看過沒反對，照做。**施工他還沒說「做」**：設計者改完回原型步驟清單，拿去問他做不做。
- **wca 正規調查（線 p9-wca-1214，地盤 `wf/ws/cmain/p9-wca-1214/`，進度條 `wca-agent-1214`）**：規劃流程走完了——蒐集 01、01a～01i；匯總 02；fable 設計 03、03a～03m（設計者 agent id a0d72d497f7864009）；審查三輪 04、06、07（審查 agent id a593e22bb466d5850）；設計者回應 05、05a；最後一版 724bcde9f2。新名字三輪審過、可當定案（`--session` 取代 `--conv`、`--new`、`--keep`、`--throwaway`、`s1`／`s2`、`X wca session`、`ls -j` 鍵 `"stage"`、`"used"`、去留字 `current`／`kept`／`removing`／`rm-by-hand`、返回碼 6、`max_sessions`、`src/wca`；`X wca model`／`effort` 拿掉改走 `agent llm set`）。起一隻不當員工的 wca＝兩行一起貼（`kernel exec`＋`agent llm set`）。15:1x 已把 `03-設計.md` 最上面九行整理給他看，並開始問三題（03j）：題一 wca 要不要當員工、能碰哪些檔案（推薦不當、只帶信與時間）；題二 放行一回真頁面驗證 8 句上限 10（施工最後才問）；小題【擬】30 萬同時管一句與一段累計。**施工（原型步驟在 03m）要他另外點頭才派；真頁面（41319、W）不准碰，驗證要他再放行。**
- **他沒說要修、窗口只報過的**：`install/test.sh` 在 aos9 的殼裡跑會讀到真的 `~/aos9/conf`（22 項失敗，清掉 `AOS9_*` 就 155/0）；`run.sh` 暫存夾路徑長時兩項失敗；`kernns.py` 338 行、`aos9-switch` 1174 行、`test-switch.sh` 617 行超過 300；單獨打 `aos9-down`、`aos9-switch migrate` 不處理掛載。
- **wca 真頁面舊事**：Tampermonkey 0.3.4 重貼等三件 12-14 早上做完；只剩 AxiosError 400 沒查，要查或送話前先問他。
- 上一條（12-14 13:40 同一窗口寫的）在 git 歷史。
