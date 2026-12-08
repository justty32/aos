# 第 4 處：proto9/experiments/ 裡 agent-1207 以外 20 個夾的盤點（只列現況，不提搬或封存）

← [入口](../2026-12-08-規範線盤點.md)｜上一份 [03-progress](03-progress.md)｜下一份 [05-裁題](05-裁題.md)

## 現況數字

- 20 夾、git 收的 551 檔（磁碟 9.1 MB，git 收的約 5.4 MB；差的是沒進 git 的 `build/`、`__pycache__/`，例如 `aos-run-1130/build/aos-run` 834 KB）。
- 最大：`pack-1129` 1.8 MB（git 收的），其中 README 226 KB、`scenario/results/run-small-init.json` 591 KB、`test.py` 152 KB；`agent-sock-1202` 1.4 MB（150 檔，README 137 KB）。
- >8 KB 的 md 有 12 份以上，前幾名：`pack-1129/README.md` 226 KB、`agent-sock-1202/README.md` 137 KB、`pack-1129/scenario/README.md` 92 KB、`kernel-exec-1129/README.md` 61 KB、`quad-1206/README.md` 39 KB。
- 小檔：<1 KB 的 208 檔，多半是夾具（`iface-spec-1205/ex/bad` 23、`iface-modules-1205/iface` 12），是一組一組的測試輸入，不是零散紀錄。
- 擠的夾：`agent-sock-1202/tests` 44、`/results` 40、`/core` 29。
- 入站：**20 夾都沒有被 `proto9/spec/aos/` 連到**；舊 `proto9/spec/` 五檔提到 6 夾（iface-dir、iface-modules、iface-spec、kernel-exec、quad、try，見下表）；凍結的 UA 只提到 `quad-1206`。
- 最後一次 commit：11-25～12-07；12-06 那次（`5997a2c4d`）是在 5 個夾的 README 補一段「`.aos/decl` 那套已從規範拿掉」。

## 清單

「入站」＝夾外提到或連到它的檔數，括號是來源分類（thinking 含 12-07、12-08；README＝`proto9/README.md`；proto9 其他＝`proto9/py`、`cpp`、`iface`、`mini-sandbox`、`pi-sandbox` 的說明；網頁＝`proto9/docs/pages`）。「自述」＝它的 README 自己有沒有說被取代。

| 夾 | 一句話 | 大小（git 收的） | 最後 commit | 入站 | 自述被取代 |
|---|---|---|---|---|---|
| fuse-proc-1125 | 用標準庫講 FUSE 協議做的玩具 aos proc＋daemon，試「proc 掛出自己的目錄」 | 62 KB | 11-25 | 6（thinking 1、README 1、網頁 2、proto9 其他 1、wf/ws 1） | 自稱「spike，不是正式實作」 |
| sky-1125 | 玩具 daemon 當 PID namespace 1 號，「daemon 當容器」十項實測 | 125 KB | 11-26 | 8（thinking 2、實驗夾 2、wf/ws 2、README 1、proto9 其他 1） | 自稱 spike |
| channels-1127 | 量 aos-daemon 底下的 proc 除了檔案還有哪些路通到外面 | 66 KB | 11-30 | 4（thinking 1、README 1、實驗夾 1、proto9 其他 1） | 沒說 |
| pi-sandbox-1127 | pi 整隻放進 aos-daemon 的 proc，腦只能走 `/llm` | 68 KB | 12-01 | 4（thinking 1、README 1、實驗夾 1、proto9 其他 1） | 沒說 |
| pack-1129 | 把幾個帶 `.aos/` 的夾合成 kernel pack，經 aos-daemon 起 proc | 1843 KB | 12-06 | 9（thinking 3、實驗夾 2、README 1、proto9 其他 1、wf/ws 1、根 1） | 12-06 註：`.aos/decl` 那套已拿掉 |
| kernel-exec-1129 | 用沒改過的 `aos-exec` 當 `aos-run CMD --kernel K`，六種 K 實跑 | 333 KB | 12-06 | 18（實驗夾 10、thinking 3、proto9 其他 2、spec 舊 1、README 1、wf/ws 1） | 12-06 註：同上 |
| aos-boot-1130 | `aos-exec root/` 一行起根 kernel（T5） | 74 KB | 12-06 | 4（實驗夾 2、README 1、thinking 1） | 12-06 註：同上 |
| aos-run-1130 | `aos-run` 用 C 與 sh 各重寫一次並量速度（T6） | 529 KB | 12-06 | 4（README 1、thinking 1、實驗夾 1、proto9 其他 1） | 12-06 註：同上 |
| pi-pack-1130 | pi 住進 pack，bash 每個命令經 kernel 起成同級 proc（T7） | 215 KB | 12-06 | 2（README 1、thinking 1） | 12-06 註：同上 |
| agent-sock-1202 | 最小常駐 agent（Python，腦是 HTTP），做了九輪 | 1398 KB | 12-03 | 7（thinking 3、wf/ws 2、wf 1、根 1） | 沒說；`proto9/README.md` 沒列它 |
| schema-1203 | schema 檢查第一版（`aos-tree2json`＋`aos-check`） | 27 KB | 12-03 | 3（thinking 1、README 1、wf/ws 1） | 沒說 |
| agent-first-1204 | 第一版 agent 介面原型（`.aos/.meta/call`、say、ask、state） | 87 KB | 12-04 | 6（thinking 3、README 1、網頁 1、wf/ws 1） | 沒說；`iface-modules-1205` 的 README 說它的 alice 12-06 起「不再合」 |
| kernel-first-1204 | 第一版 kernel 與 proc 介面原型（能起、能 kill） | 55 KB | 12-05 | 8（thinking 3、網頁 2、README 1、實驗夾 1、wf/ws 1） | 沒說；同上，`iface-modules-1205` 說它起不了 py 的 alice |
| kernel-kill-1204 | kill 一個 kernel 時底下怎麼辦，各條路實跑 | 83 KB | 12-04 | 7（thinking 5、README 1、wf/ws 1） | 沒說 |
| iface-tree-1204 | 「介面是一棵有名字的樹」第四版（`aos-fits`） | 58 KB | 12-04 | 11（thinking 7、wf/ws 2、網頁 1、README 1） | 沒說；`iface-modules-1205` 說後繼的 `iface-tree-1205` 12-06 已刪 |
| iface-modules-1205 | kernel／proc／agent 介面按 demo→正式版→DLC 切 12 塊 | 46 KB | 12-07 | 16（thinking 5、proto9 其他 4、實驗夾 3、網頁 2、README 1、spec 舊 1） | 寫了「12-05 晚起資料夾寫的介面 aos 不再自動檢查」「舊實驗夾不改」 |
| iface-spec-1205 | 介面表示規範的例子與實跑 | 29 KB | 12-05 | 5（thinking 2、proto9 其他 1、網頁 1、spec 舊 1） | 自稱「小原型，丟掉也不可惜」；`proto9/README.md` 沒列它 |
| try-1205 | 給使用者玩的一套：root kernel→llm kernel＋普通 kernel→fsm agent | 78 KB | 12-07 | 9（thinking 5、spec 舊 2、網頁 1、README 1） | 沒說 |
| iface-dir-1206 | 用資料夾寫介面的 5 塊示範，跟 1205 的介面檔並排量 | 33 KB | 12-07 | 17（thinking 8、proto9 其他 5、網頁 2、README 1、spec 舊 1） | 沒說（內文標了 12-07 改過的地方） |
| quad-1206 | 四合一 agent（agent＋proc＋kernel＋tool）第 1～5 刀 | 193 KB | 12-07 | 14（thinking 7、spec 舊 3、UA 1、wf 1、網頁 1、proto9 其他 1） | 12-07 註：部分範例（`iface-way2-1206`）已退場；`aos-原話.md`「先放著的」記「照新規範要改哪些，先不用派工改」 |

## 看到的事實（不是建議）

- 沒有一夾被現行規範 `proto9/spec/aos/` 引用；現行原型只有 `agent-1207`。
- 有 3 夾 `proto9/README.md` 沒列：`agent-sock-1202`、`iface-spec-1205`、`quad-1206`（後兩個有被別處連）。
- `proto9/README.md` 的表還寫著「現在住的活樹還是 proto8」「還沒有 agent」這類 11-25 時的話。
