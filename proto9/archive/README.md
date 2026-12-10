proto9 的封存區：不照現行規範的舊實驗、舊實作與舊規範，照原本在 proto9 的相對路徑擺，不再維護。

← [proto9](../README.md)

依據：使用者第 276 段（12-09）：「proto9這整個資料夾都可以整理一下。除去符合規範的實作外，全都可以丟進archive」；第 279 段三題「都按照推薦」。去留表與理由在 [thinking/2026-12/09/proto9整夾整理-盤點.md](../../thinking/2026-12/09/proto9整夾整理-盤點.md)。

## 規矩

- **照原相對路徑擺**：`proto9/<x>` 搬到 `proto9/archive/<x>`。舊實驗之間用 `../../py/…`、`../../cpp/…` 互相叫，一起平移後這些路徑照樣對得上。
- **不在維護鏈上**：留在 proto9 的程式不准靠這裡的東西；這裡的程式不保證跑得動。
- **只往下加列**：下表一列一項（原路徑、封存日期、原因），不刪列、不改舊列。
- 搬的時候只動 git 追蹤的檔；原位置沒追蹤的建置產物（`build/`、`__pycache__/` 等）沒跟著搬。

## 索引

| 原路徑 | 封存日期 | 原因 |
|---|---|---|
| `proto9/cpp/` | 2026-12-09 | 11-25～12-06 照 11-26 daemon 想法寫的 C++（`aos-procfs`、`aos-daemon`、`aos-exec`）；現行規範的實作沒用到 |
| `proto9/docs/` | 2026-12-09 | 11-25 介面草稿、可抄的做法、12-03～12-04 的網頁源檔與 `refs/` 報告 |
| `proto9/home/` | 2026-12-09 | 12-06 的固定 `$AOS_HOME`，12-09 已退場，只剩說明；現在由 `proto9/install/` 裝 |
| `proto9/mini-sandbox/` | 2026-12-09 | 11-27 最小沙箱原型（`systemd-run`＋`unshare`） |
| `proto9/pi-sandbox/` | 2026-12-09 | 11-27 pi 住進 aos-daemon 沙箱的原型 |
| `proto9/experiments/agent-first-1204/` | 2026-12-09 | 12-04 agent 介面第一版原型（say、ask、state、`.aos/.meta/call`） |
| `proto9/experiments/agent-sock-1202/` | 2026-12-09 | 12-02 最小常駐 agent（`agentd.py`） |
| `proto9/experiments/aos-boot-1130/` | 2026-12-09 | 11-30「`aos-boot root/` 就是 `aos-exec root/`」 |
| `proto9/experiments/aos-run-1130/` | 2026-12-09 | 11-30 `aos-run` 的 C 與 sh 重寫版 |
| `proto9/experiments/channels-1127/` | 2026-12-09 | 11-27 量 aos-daemon 底下的 proc 還碰得到什麼 |
| `proto9/experiments/fuse-proc-1125/` | 2026-12-09 | 11-25 FUSE 玩具 proc |
| `proto9/experiments/iface-dir-1206/` | 2026-12-09 | 12-06 用資料夾寫介面的示範組（`archive/py/tests/` 的舊測試用它） |
| `proto9/experiments/iface-modules-1205/` | 2026-12-09 | 12-05 照遊戲階段切的 12 塊介面檔（`archive/py/tests/` 的舊測試用它） |
| `proto9/experiments/iface-spec-1205/` | 2026-12-09 | 12-05 介面表示規範的例子 |
| `proto9/experiments/iface-tree-1204/` | 2026-12-09 | 12-04 介面名字與介面樹的原型（第四版） |
| `proto9/experiments/kernel-exec-1129/` | 2026-12-09 | 11-29「`aos-run xxx --kernel K`」小實驗 |
| `proto9/experiments/kernel-first-1204/` | 2026-12-09 | 12-04 kernel 與 proc 介面第一版原型（cgroup 圈） |
| `proto9/experiments/kernel-kill-1204/` | 2026-12-09 | 12-04 kill 一個 kernel 底下怎麼辦，各種解法實量 |
| `proto9/experiments/pack-1129/` | 2026-12-09 | 11-29「資料夾＋資源限制→一包 kernel pack」；根層 `.gitignore` 的 `layers/**/bin/` 例外跟著改到新路徑 |
| `proto9/experiments/pi-pack-1130/` | 2026-12-09 | 11-30 pi 住進 pack |
| `proto9/experiments/pi-sandbox-1127/` | 2026-12-09 | 11-27 pi 住進沙箱的原型（`archive/pi-sandbox/` 的前身） |
| `proto9/experiments/quad-1206/` | 2026-12-09 | 12-06 四合一 agent；12-07 起 `run.sh` 已跑不完 |
| `proto9/experiments/schema-1203/` | 2026-12-09 | 12-03 schema 檢查第一版 |
| `proto9/experiments/sky-1125/` | 2026-12-09 | 11-25 玩具 daemon 當 PID namespace 的 1 號 |
| `proto9/experiments/try-1205/` | 2026-12-09 | 12-05 給使用者親手玩的 root kernel→llm kernel→fsm agent 一套 |
| `proto9/py/` 的舊部分（`agent`、`agent-client`、`alice/`、`aos-call`、`aos-kclient`、`aos-kernel`、`aos_kernel_lib.py`、`fake-llm`、`tool-call`、`tool-ls`、`tests/`） | 2026-12-09 | 12-05～12-07 的舊 kernel、agent 與全部測試，已被 `experiments/agent-1207/` 取代；6 支檢查器還有安裝程式在用，留在 `proto9/py/`（第 279 段第 1 題甲）。`archive/py/README.md` 是當時 `proto9/py/README.md` 的原文 |
| `proto9/spec/concept.md`、`tool.md`、`obey.md` | 2026-12-09 | 12-01～12-06 的舊規範：proto9 概念 8 條、舊 tool 介面、舊 kernel 的 obey；現行規範在 `proto9/spec/aos/`（第 279 段第 2 題甲；`iface.md` 跟檢查器留在原地） |
| `proto9/spec/README.md` 的舊內容 | 2026-12-09 | 12-01～12-06 的舊規範入口（含舊的第 1～43 條），原文放成 `archive/spec/README.md`；原位置換成短入口 |
| `proto9/py/` 的 `schema-check`、`iface-ls`、`iface-test`、`iface_lib.py`、`tool_lib.py` | 2026-12-10 | 照舊細則 `spec/iface.md` 做的介面檢查附屬工具；使用者第 342 段③甲只留照現行規範重做的 `iface-check`（線 p9-iface-redo-1210） |
| `proto9/iface/tool`、`proto9/iface/tools-cases` | 2026-12-10 | 12-06 舊格式的 tool 介面（認 `NAME.json`，靠 `tool_lib.py`）與 `iface-test` 的夾具；現在量工具用 `iface/tooldef`、`iface/tools`（線 p9-iface-redo-1210） |
| `proto9/spec/iface.md` | 2026-12-10 | 12-05～12-07 介面檢查程式（iface-check、iface-ls、iface-test、schema-check）照著做的細則與 schema-check 的格式；使用者第 342 段④丙整份進 archive，那幾條小規矩不管；現行規範是 `proto9/spec/aos/iface.md`、`iface-check.md`（線 p9-iface-redo-1210） |
