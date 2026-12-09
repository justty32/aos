`proto9/experiments/` 底下 22 個試驗夾的去留表：除了 agent-1207 與 maigpt-1209，其餘 20 個都沒有被符合規範的實作用到，建議進 archive。
← [入口](../proto9整夾整理-盤點.md)｜上一份 [01-頂層與spec](01-頂層與spec.md)｜下一份 [03-archive與搬法](03-archive與搬法.md)

欄位跟 [01](01-頂層與spec.md#欄位怎麼讀) 一樣。查的方法是讀 agent-1207、install、tool 的程式與測試（含 `tests/`、隱藏檔、符號連結），三個夾的符號連結全部只指向自己夾裡面；`run.sh`、`real.sh`、`eca.sh` 都只 `cd` 進自己的夾，沒有用 `..` 指到別的試驗夾。所以下表「被用到」一欄，除了頭兩列，都是「沒有」。

「斷什麼」的 K 欄：20 個舊夾都是 1，而且都是 `proto9/README.md` 的那一列。README 改寫的時候這些列本來就會拿掉，所以等於 0。

| 夾 | 是什麼 | 大小 | 最後改 | 被用到 | 建議 | 斷什麼（K／A／T／W） |
|---|---|---|---|---|---|---|
| `agent-1207` | 照規範 tag `spec-1209` 做的 agent 原型：kernel、agent、llm kernel、eca、aos mcp | 94／1,047,776 | 12-09 | **它就是實作**；install 抄它（`install/install:17,54,70`）；`tool/test.sh:13-17` 拿它起 kernel | **留** | — |
| `maigpt-1209` | MaiGPT 網頁聊天接進 llm kernel 的最小版：Tampermonkey 腳本、橋、`maigpt-llm` | 11／149,360 | 12-09 | 沒有被那三個夾用到；但 `maigpt-llm` 本身照 llm 介面做（檔頭第 2 行：「an llm (aos llm interface 0.1.0)」），經安裝出的 `llm-kernel` 用（它的 README 第 45～48 行） | **拿不準**（[04 第 3 題](04-拿不準.md#第-3-題-maigpt-1209-留不留)；推薦留） | 0／0／1／0；`proto9/README.md` 沒列它 |
| `agent-first-1204` | 12-04 agent 介面第一版原型（say、ask、state、`.aos/.meta/call`） | 32／102,543 | 12-04 | 沒有 | 進 archive | 1／2／3／1 |
| `agent-sock-1202` | 12-02 最小常駐 agent（`agentd.py` 長到 2571 行那份） | 150／1,418,630 | 12-03 | 沒有 | 進 archive | 1／0／3／4：根層 `spec/README.md:51` 有一條連結；`wf/workflows/common/user/02-交接與收工.md:15` 只寫路徑字樣 |
| `aos-boot-1130` | 11-30「`aos-boot root/` 就是 `aos-exec root/`」 | 9／74,313 | 12-06（12-02） | 沒有 | 進 archive | 1／1／1／0 |
| `aos-run-1130` | 11-30 `aos-run` 的 C 與 sh 重寫版 | 11／528,634 | 12-06（12-02） | 沒有 | 進 archive | 1／2／1／0 |
| `channels-1127` | 11-27 量 aos-daemon 底下的 proc 還碰得到什麼 | 4／66,110 | 11-30 | 沒有 | 進 archive | 1／2／1／0 |
| `fuse-proc-1125` | 11-25 FUSE 玩具 proc | 5／62,044 | 11-25 | 沒有 | 進 archive | 1／1／1／1 |
| `iface-dir-1206` | 12-06 用資料夾寫介面的示範組 | 15／33,801 | 12-07 | 沒有；**舊檢查器的測試用它**（`py/tests/iface-ls.sh:7`、`py/tests/iface-test.sh:7`） | 進 archive（py 的測試一起走，見第 1 題） | 1／3／2／0 |
| `iface-modules-1205` | 12-05 照遊戲階段切的 12 塊介面檔 | 15／45,589 | 12-07 | 沒有；**舊檢查器的測試用它**（`py/tests/iface-check.sh:7`） | 進 archive（同上） | 1／9／4／0 |
| `iface-spec-1205` | 12-05 介面表示規範的例子 | 36／28,648 | 12-05 | 沒有 | 進 archive | 1／2／2／0 |
| `iface-tree-1204` | 12-04 介面名字與介面樹的原型（第四版） | 21／57,827 | 12-04 | 沒有 | 進 archive | 1／1／6／2 |
| `kernel-exec-1129` | 11-29「`aos-run xxx --kernel K`」小實驗 | 36／333,170 | 12-06（12-02） | 沒有 | 進 archive | 1／12／3／1 |
| `kernel-first-1204` | 12-04 kernel 與 proc 介面第一版原型（cgroup 圈） | 13／65,110 | 12-05 | 沒有 | 進 archive | 1／5／4／1 |
| `kernel-kill-1204` | 12-04 kill 一個 kernel 底下怎麼辦，各種解法實量 | 14／82,975 | 12-04 | 沒有 | 進 archive | 1／0／5／1 |
| `pack-1129` | 11-29「資料夾＋資源限制→一包 kernel pack」 | 102／2,079,546 | 12-06（12-02） | 沒有 | 進 archive | 1／3／3／2：**`.gitignore:44` 的例外規則要跟著改**（見 03） |
| `pi-pack-1130` | 11-30 pi 住進 pack | 17／214,930 | 12-06（12-02） | 沒有 | 進 archive | 1／0／1／0 |
| `pi-sandbox-1127` | 11-27 pi 住進沙箱的原型（`pi-sandbox/` 的前身） | 5／68,153 | 12-01 | 沒有 | 進 archive | 1／2／1／0 |
| `quad-1206` | 12-06 四合一 agent；12-07 起 `run.sh` 已跑不完 | 83／423,811 | 12-07 | 沒有 | 進 archive | 1／1／3／0 |
| `schema-1203` | 12-03 schema 檢查第一版 | 12／26,783 | 12-03 | 沒有 | 進 archive | 1／0／1／1 |
| `sky-1125` | 11-25 玩具 daemon 當 PID namespace 的 1 號 | 10／125,457 | 11-26 | 沒有 | 進 archive | 1／3／2／2 |
| `try-1205` | 12-05 給他親手玩的 root kernel→llm kernel→fsm agent 一套 | 23／103,572 | 12-07 | 沒有 | 進 archive | 1／1／5／0 |

20 個進 archive 的試驗夾合計 613 檔、約 5.94 MB（git 追蹤的；另有 `.gitignore` 擋掉的 `build/` 等）。

## 互相依賴（搬的時候要一起走的）

- 舊試驗夾之間、以及它們跟 `py/`、`cpp/`、`pi-sandbox/` 之間，有用 `../../py/aos-kernel`、`../../cpp/aos-daemon` 這類相對路徑互相叫（A 欄就是這些）。**照原來的相對位置一起搬進 `archive/`**，這些路徑在 archive 裡照樣對得上。
- 例外：舊試驗夾指到**留下來的東西**（`../../spec/aos/`、`../../../proto8/thinking/`）的連結，搬了之後會多差一層而指不到。照 archive 規則不修（archive 裡不維護內部連結）。
