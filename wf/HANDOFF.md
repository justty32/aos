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
- **換版腳本與 log 改放 /tmp**：他 12-14 14:4x 看到換版紀錄在 `~/aos9/persist/company/switch/` 說「這個算是scratch吧」（第 659 段），接著改口「等等，換版工具產出的...直接放到/tmp吧」（第 660 段）。opus 在改（agent id a366dcf8bf3a8eb2f）：`aos9-switch` 改寫到 `/tmp/aos9-switch/`（照 `aos9-` 開頭夾的慣例；測試要能換位置）、舊紀錄下次換版自己搬、空的 `persist` 幾層用 rmdir 收、不碰活樹。它自己交；回來要核對 commit 與測試數字再回報他。活樹上 14:35 那份紀錄先留著。
- **wca 正規調查（線 p9-wca-1214，地盤 `wf/ws/cmain/p9-wca-1214/`，進度條 `wca-agent-1214`）**：蒐集、匯總、fable 設計（03）、opus 審查（04 與 04a～04f，904cdebd1）、01g（b0d1de7d4）都交了。審查結論：主軸站得住，必修 7 條（第 250 段讀反、僱 wca 的路對不上 `aos9-hire` 真用法、原型第 1 步要跟轉接一起換版…）、設計問題 8 條，還不能給他看。14:35 已把審查交回 fable 設計者改第一輪（續起同一隻，agent id a0d72d497f7864009；會新寫 `05-設計者回應.md`、自己交）；換版把它停在 03c，14:40 再續起，14:48 改完交了（1d11701ea1，含 `05-設計者回應.md`）。14:50 派出兩件：審查那隻（a593e22bb466d5850）做第二輪對帳，寫 `06-審查第二輪.md`；sonnet 查設計者要的兩件事（「兩行起一隻」＝`kernel exec`＋`agent llm set` 成不成立），寫 `01h-辛-兩行起一隻查證.md`。設計者這輪拿掉了 `X wca model`、`X wca effort`（改走 `agent llm set`）、不當員工的 wca 不走 `aos9-hire`。**被換版打斷的話**：看地盤裡 03*、05 改到哪，重派一隻 fable 接著改（任務＝照 04 改 03、寫 05 對帳表）。下一步：設計者改完 → 必要時再審一輪（最多三次）→ 整理給他看，剩三題要他定（wca 要不要當員工能碰哪些檔案、放行一回真頁面驗證 8 句上限 10、【擬】30 萬同時管一句與一段累計）。審過的新名字：`--session`、`--new`、`--keep`、`--throwaway`（原擬 `--once`）、`ls -j` 鍵 `"stage"`（原擬 `"state"`）、`rm-by-hand`（原擬 `stuck`）等，見 04a。設計擬的新名字（`--session` 取代 `--conv` 等）審過才能用、才告訴他是定案。**施工要他看過設計後另外點頭；真頁面（41319、W）不准碰，驗證要他再放行。** 01g 查到、設計要補的：轉接對 W 送話沒帶 `--from`；真頁面刪對話有回報成功但沒刪的；收信通知不帶內文；`aos9-hire` 只有 eca、fsm 兩種、沒有 `--effort`。
- **他沒說要修、窗口只報過的**：`install/test.sh` 在 aos9 的殼裡跑會讀到真的 `~/aos9/conf`（22 項失敗，清掉 `AOS9_*` 就 155/0）；`run.sh` 暫存夾路徑長時兩項失敗；`kernns.py` 338 行、`aos9-switch` 1174 行、`test-switch.sh` 617 行超過 300；單獨打 `aos9-down`、`aos9-switch migrate` 不處理掛載。
- **wca 真頁面舊事**：Tampermonkey 0.3.4 重貼等三件 12-14 早上做完；只剩 AxiosError 400 沒查，要查或送話前先問他。
- 上一條（12-14 13:40 同一窗口寫的）在 git 歷史。
