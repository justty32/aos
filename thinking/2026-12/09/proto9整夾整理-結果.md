proto9 整夾整理的結果（線 p9-archive-1209）：照盤點把不照現行規範的 901 個檔搬進 proto9/archive/（四筆 commit，一個檔都沒刪），留下的樹、驗收數字、列給調度者的清單。

# proto9 整夾整理：結果

← [2026-12-09](README.md)｜盤點：[proto9整夾整理-盤點](proto9整夾整理-盤點.md)｜依據：使用者第 276 段「proto9這整個資料夾都可以整理一下。除去符合規範的實作外，全都可以丟進archive」，第 279 段三題「都按照推薦」（全照甲）

## 結論

- 搬了 901 個 git 追蹤的檔進 `proto9/archive/`，照原相對路徑擺，內容不變（只有 L 批為了連結不斷改了相對連結）。git 全部認成改名（R），沒有一個是刪。
- 留下的三支測試在乾淨複本上數字跟今早一樣（見「驗收」）。
- 搬家造成、還斷著的連結只剩 1 條：`proto9/install/README.md:7`（install 夾別線在動，沒改，列給調度者）。

## 四筆 commit

| 批 | commit | 內容 | 檔數 |
|---|---|---|---|
| A1 | `9c92b3472` | `cpp/`、`docs/`、`home/`、`mini-sandbox/`、`pi-sandbox/` → `archive/`；開 `archive/README.md` 索引 | 203 R＋1 A |
| A2 | `e943c19c9` | 20 個舊試驗夾 → `archive/experiments/`；`.gitignore` 第 44 行換新路徑；索引加 20 列 | 613 R＋2 M |
| A3 | `def4317ed` | `py/` 舊部分 82 檔＋`spec/` 的 `concept.md`、`tool.md`、`obey.md` → `archive/`；`py/README.md` 換短版、舊原文成 `archive/py/README.md` | 85 R＋1 A＋2 M |
| L | `4cf4d7142` | 連結 77 檔 249 處（夾外指進來 42 檔 83 處、搬走的檔指回留下東西 35 檔 166 處）；`proto9/README.md` 改短；`spec/README.md` 換短入口、舊原文成 `archive/spec/README.md` | 80 |

`.gitignore` 第 44 行：`!proto9/experiments/pack-1129/layers/**/bin/` → `!proto9/archive/experiments/pack-1129/layers/**/bin/`。

## 留下的樹

- `proto9/` 頂層：`README.md`、`spec/`、`experiments/`、`install/`、`tool/`、`py/`、`iface/`、`user-advice/`、`archive/`（git 裡就這 9 項；工作樹另有沒追蹤的殘留，見下）。
- `spec/`：`README.md`（短入口）、`aos/`、`aos-原話.md`、`aos-原話/`、`iface.md`。
- `experiments/`：`agent-1207`、`maigpt-1209`。
- `py/`：`README.md`、`schema-check`、`iface-check`、`iface-ls`、`iface-test`、`iface_lib.py`、`tool_lib.py`。

## 驗收

`git archive HEAD proto9` 抄到 `~/.aos/scratch/p9-archive-verify-1209/`，輸出在旁邊的 `res/`：

| 測試 | 結果 | 今早 |
|---|---|---|
| `proto9/install/test.sh` | 107 PASS、0 FAIL | 107／0 |
| `proto9/tool/test.sh <複本>/proto9/experiments/agent-1207` | 113 PASS、0 FAIL | 113／0 |
| `experiments/agent-1207/run.sh` | 1536 PASS、0 FAIL | 1536／0 |

- 殘留搜尋（`proto9/` 不含 `archive/`，找 `proto9/<搬走的>` 或 `../<搬走的>` 字樣）：37 處、12 檔，全是純文字（歷史說明），連結只剩上面那 1 條。其中 19 處在 `user-advice/`、6 處在原話檔（都不改）；其餘 12 處在 `spec/iface.md`（4，寫「測試在 `proto9/py/tests/…`」等）、`spec/aos/map/`（3，其中 2 處是 `../home.md`＝現行的 `spec/aos/home.md`，誤中）、agent-1207（3，都是「`proto9/home` 退場」這類紀錄）、`iface/README.md`（1，「12-09 前是指到 `proto9/home`」）、`install/README.md`（1，就是那條連結）。
- 全 repo 斷鏈：搬前（`9be5338aa`）730 處，現在 731 處；多的就是 `install/README.md:7`（另有一條舊網頁 `brainstorm.html` 裡 JS 被誤認成連結的，跟著搬家換了路徑，不算）。指到搬走路徑的連結，現在全 repo 只剩那 1 條。

## 列給調度者

- **install 夾**：`proto9/install/README.md:7` 連 `../home/README.md`，要換成 `../archive/home/README.md`（或照 tidy 拿掉連結）。
- **調度者的檔、使用者地盤**：沒有指到搬走東西的連結（HANDOFF、notes、待辦清單、原話檔、`user-advice/`、`wf/user/` 都 0 條）；純文字提到的不用改。
- **沒追蹤的東西（原地沒動）**：`proto9/cpp/` 底下三個 `build/` 與三個 `tests/__pycache__/`（所以工作樹裡 `proto9/cpp/` 還在）；`experiments/` 底下 `aos-run-1130/build/`、`fuse-proc-1125/__pycache__/`、`kernel-exec-1129/__pycache__/`、`pack-1129/__pycache__/`、本來就空的 `kernel-kill-1204/probes/`，和 pack-1129 的兩個建置出的執行檔 `intercept/layers/gate/usr/local/libexec/aos-gate/gate`、`scenario/layers/c/usr/local/libexec/scn/drop`。後兩個原本靠 pack-1129 夾內的 `.gitignore` 擋著，那份跟著搬走了，現在 `git status` 會顯示 `?? proto9/experiments/pack-1129/`；archive 裡 pack-1129 有 6 條符號連結指著它們，現在是懸空的（重建那個實驗就會長回來）。要清（刪或搬）等調度者決定。
- **「可刪」改成進 archive 的**：盤點沒有建議刪的；規範夾那條線原本排的「刪 `concept.md`、`tool.md`」（第 270 段），照第 279 段第 2 題甲改成原樣進 `archive/spec/`。
- **拿不準、留著的**：`proto9/thinking/` 不存在（thinking 中午整夾搬到 repo 頂層），盤點那一列不適用。`spec/iface.md` 裡「測試在 `proto9/py/tests/…`」幾句是舊細則的字，沒改。

## 跟盤點不一樣的地方

1. **連結是換到新位置，不是拿掉**：盤點照 tidy 第 1 條要把指到封存檔的連結改純文字；任務書要求連結不斷、`map/` 出處換新位置，所以一律換成 `archive/` 路徑（只換路徑，字不動）。搬走的檔指回留下東西的連結也補了一層 `../`（盤點原說 archive 內部不維護）。
2. **沒追蹤的東西沒跟著搬**：盤點說 `build/`、`__pycache__` 跟著 `mv` 走；任務書要求不動，所以只搬追蹤的檔，殘留列在上面。
3. **兩份舊 README 的原文保留在 archive**：`py/README.md`（169 行）與 `spec/README.md`（含舊第 1～43 條）原樣放成 `archive/py/README.md`、`archive/spec/README.md`，原位置換成短版；盤點只說改寫。`proto9/README.md` 的舊長表照盤點靠 git 歷史，沒另存。
4. **`spec/README.md` 短入口**：用規範夾 tidy 交接書 09 的全文，把「舊規範已刪、看 tag」改成指 `archive/spec/`，`obey.md` 那格拿掉（已進 archive）。
5. **留下的是 9 項不是 10 項**：盤點的「`thinking/`」不在 proto9 了。
