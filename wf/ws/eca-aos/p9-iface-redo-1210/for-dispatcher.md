線 p9-iface-redo-1210 交給頂層的回報：iface 夾與 iface-check 照現行規範重做，盤點、使用者第 342 段的裁示、已交的幾筆與還卡的事（細節在同夾 第二段.md、盤點細節.md）。

← [第二段細節](第二段.md)｜[盤點細節](盤點細節.md)

## 現況

- **第一筆** `59c4e7524`：盤點與選項（四題）。
- **使用者第 342 段**（12-10 08:28）：①乙 做滿含 kind；②丙 認種類先看登記、沒登記再看實際；③甲 只留 iface-check，iface-ls、iface-test、schema-check 連同 tool_lib.py、iface_lib.py 送 archive；④丙 舊 `spec/iface.md` 整份進 archive，那幾條小規矩不管。
- **第二筆** `7b6cb2455`：新 iface-check（規範 iface-check 0.2.1、介面通用規範 0.3.0 全條）、kind 三種（agent、eca、kernel）、新 `iface/tools`、`tool/test.sh` 改新叫法、`install` 多抄新模組。舊的五支還在原位、照常能跑（`iface-test` 已改用新叫法），等下一筆。
- **第三筆** `4d8656f1e`：舊五支搬 `proto9/archive/py/`，`iface/tool`、`iface/tools-cases` 搬 `proto9/archive/iface/`（`iface/tool` 靠 `tool_lib.py`，留著就跑不動，所以一起搬）；`install` 只裝 iface-check，`install/test.sh`、安裝說明與指南跟上；`install/test.sh` 第 4 節對真的 alice、K 照種類判。
- **第四筆**（跟這段同一個 commit）：舊 `proto9/spec/iface.md` 搬 `proto9/archive/spec/iface.md`（④丙）。真的連到它的 28 個檔改指新位置（`proto9/spec/README.md`、`spec/aos/README.md`、`spec/aos/map/iface.md`、archive 裡 18 個、`thinking/2026-12/05`、`06` 裡 7 個），搬過去的那份自己的相對連結也跟著改；`proto9/README.md`、`spec/README.md`、`spec/aos/README.md` 說它「程式照著做」的那句改成「已進 archive、不算規定」。原話檔沒改（見下）。

## 測試（乾淨複本、`AOS_*` 清空、對齊當時的 HEAD）

- 第二筆（HEAD `7862555b1`）：`py/test.sh` 112/0、`tool/test.sh` 113/0、`install/test.sh` 137/0。
- 第三筆（HEAD `7b6cb2455`）：`py/test.sh` 112/0、`tool/test.sh` 113/0、`install/test.sh` 135/0（少的是拿掉的三支 bin 連結與它們的 `--help`，多了三個照種類判）。
- `experiments/agent-1207/run.sh` 沒跑：兩筆都沒動 agent-1207，它也不叫這些檢查器。

## 替使用者定的事（逐條，細節與理由在 第二段.md）

1. 「登記有、實際叫不動」照字面：登記有就答合，不叫 target。
2. 登記怎麼讀：`X/.aosm` 的 `"meta"` 是字串（擴充通用規範第5條的寫法），指到的 meta.json 的 `"ext"` 列了那個名字才算登記。`.aosm`、meta 不在、讀不到、不是 JSON、`"meta"` 寫成物件，都當沒登記，改叫實際。
3. 出廠三種：`agent`（叫 `agent status`，第一行要是 idle、busy、paused、stopping）、`eca`（叫 `eca ext ls`）、`kernel`（叫 `kernel ls`）。proc 沒出（登記表裡沒有 proc，認法要另想）。
4. readonly 還沒 add／rm 過，就等於各種類要叫的那幾個；一改就存檔，之後照存的。
5. 照種類判時，target 是普通檔（叫它只會印出自己）、或叫不到任何東西：答不合，不算判不了。
6. 照種類判加上 `--run=no`：答 2（判種類一定要叫）。
7. 現行規範沒寫、但不做就不能用的，照做：連結走到底；系統說不是程式才落到規則 2；檢查程式答「不合」就定案、不往下試；沒給 `--with` 的可讀檔是說明（第 76 段乙），在佈局裡「有就算合」；佈局裡的檢查程式只要名字在，target 那邊是檔是夾交給它判；stdout 空時返回碼 2 算判不了。
8. `.aosmi` 跳脫照留，但只認現行規範第5條寫的那一個（`.aosmi`→`.aosm`）；舊細則的「多一個 i 剝一個」拿掉。`.ifacei` 本來就沒做。`.aosm` 的其他鍵（例如 `description`）照規範只讀不管。
9. 第三筆順手：`iface/tool`、`iface/tools-cases` 一起進 archive（頂層說這部分使用者還沒說；`iface/tool` 靠的 `tool_lib.py` 照③甲搬走，留著就壞，`tools-cases` 只有 `iface-test` 用）；只有 schema-check 用的 proto8 `aos-directive` 不再裝進 `$AOS_HOME`。要退回就把兩個檔搬回來、`tool_lib.py` 一起。

## 還卡的

- 原話檔裡提到舊路徑的（只是文字，沒有連結，照規矩不改）：`proto9/spec/aos-原話/第274段起.md`、`第333段起.md`、`proto9/user-advice/20261207-aos呼叫格式.md`（12 處）。`spec/aos/map/` 出處表裡寫的 `proto9/spec/iface.md §…` 是出處的舊路徑，也沒改。
- 這條線交辦的都交了；沒有拿著的 claim。
- 給規範線的洞（細節在 第二段.md）：安裝佈局第2條要拿掉 `schema-check`、`iface-ls`、`iface-test`；第6條的例子 `iface/tool` 要換（`iface/tool` 第三筆搬走了）；`.aosm` 的 `"meta"` 在介面通用規範第5條是物件、在擴充通用規範第5條是字串。
