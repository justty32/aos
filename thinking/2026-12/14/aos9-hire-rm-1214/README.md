線 aos9-hire-rm-1214 的入口：使用者說把 aos9-hire 刪掉、home/bin 不是垃圾桶；12-14 晚已落地（連 aos9-status、aos9-space 一起刪），這裡記經過。

# aos9-hire-rm-1214

- 使用者的話：原話第 673 段「刪掉」（接在他問「aos9-hire是啥」之後）、第 674 段「~/aos9/home/bin底下不是垃圾桶」（接在他問「aos9-space是啥」之後；他沒說要刪 aos9-space）。
- **落地（12-14 晚，家機，線 rm-tests-1214）**：`debeb17a3` 刪掉 aos9-hire、hire/、aos9-status、aos9-space（第 681 段「aos9-status,aos9-space都刪掉」），連同 proto9/py、proto9/iface（第 685、686 段）；install 不再抄它們，aos9-switch 遇到 `.hire` 的範本改成原樣留著、印一行 warning（不再叫 remake）。下面三件擋路的不用收了：測試整批刪在前一個 commit `7c5891250`（第 679、680 段），aos-teams/07 連到 hire/ 的連結照使用者說的斷著。下面是落地前的紀錄。
- **做到哪（12-14 16:47，公司 WSL）**：opus 在暫存副本做成補丁，`proto9/install/test.sh` 155→152 過 0 錯（少的三條是 hire 兩條與 bin 裡的 aos9-space 一條）。**還沒套進 repo**，因為還有三件沒收：
  1. `proto9/install/test-status.sh` 第 38、53、168～171、263～266、359 行用 `aos9-hire` 起測試用的員工，套了會壞；要改它的起法。
  2. `proto9/install/test-switch.sh` 很長，沒跑（補丁刪了裡面用 `aos9-hire` 做 remake 的 2.17～2.19 整段）。
  3. `wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm.md` 第 5 行連到 `hire/fsm-chore.md`，刪了會斷。
- **補丁內容**（公司那台的原檔在 `~/.aos/scratch/aos9-hire-rm-1214.patch`，不跟 git 走；照下面兩步在任何一台都能重做）：
  1. 刪這 12 個檔：
     - `proto9/install/aos9-hire`
     - `proto9/install/hire/README.md`
     - `proto9/install/hire/fsm-chore.md`
     - `proto9/install/hire/job-chore.md`
     - `proto9/install/hire/job-dev-lead.md`
     - `proto9/install/hire/job-recorder.md`
     - `proto9/install/hire/must-carry.md`
     - `proto9/install/hire/must-carry.zh.md`
     - `proto9/install/hire/system-fsm.md`
     - `proto9/install/hire/system-normal.md`
     - `proto9/install/hire/system-simple.md`
     - `proto9/install/test-hire.sh`
  2. 套 [改動](改動.md) 裡那段 diff（`install`、`test.sh`、`test-switch.sh`、`README.md` 四個檔：拿掉 hire 的安裝行與測試、`aos9-space` 不再連進 `bin/` 只留在 `lib/aos9/`）。
- **沒動、刻意留著的**（認「已經僱的員工」的邏輯，活樹上可能還有以前僱的在跑）：`aos9-switch:1009-1015`（remake 找不到 `aos9-hire` 只印 warning）、`aos9-status:33,39,691,700-721`（桌子、名額帳；第 691 行提示還寫 `aos9-hire move-desk`）、`aos9-space:19,393-419`（認 `.hire` 記號）、`README.md:128,201,213,231,238`、`guide/aos9-使用指南.html:968`。`proto9/spec/aos/` 有沒有講員工、桌子的條文沒查。
- **接下來**：收掉上面三件 → 跑 `test.sh`、`test-status.sh`、`test-switch.sh`（先 `env -u AOS9_CWD -u AOS9_ROOT -u AOS9_RUN`、`LC_ALL=C`）→ 交件（訊息：拿掉 aos9-hire 與 hire/（第 673 段）；aos9-space 不再連進 bin/（第 674 段））。之後另派人把 `home/bin` 現有 14 支逐支盤點（誰在叫、用哪個路徑叫），列出哪些留在 `bin`、哪些只留 `lib`，給使用者看過再改。
