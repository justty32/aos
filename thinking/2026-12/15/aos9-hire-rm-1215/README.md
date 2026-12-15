線 aos9-hire-rm-1215 的施工紀錄：去刪 aos9-hire，發現 12-14 晚已經刪完，只補改一處說明文件。

# aos9-hire-rm-1215

- 依據：使用者 12-14「刪掉」（指 `aos9-hire`）、12-15「刪aos9-hire這塊也派人去做」。
- 前一版：[12-14 的補丁](../../14/aos9-hire-rm-1214/README.md)（沒套）。

## 盤點結果：本體 12-14 晚已經刪了

- `debeb17a3`（12-14 19:30，家機，線 rm-tests-1214）已刪掉 `proto9/install/aos9-hire`、`proto9/install/hire/` 整夾（10 檔）、`aos9-status`、`aos9-space`，`install` 不再抄、不再連進 `bin/`，install README、使用指南也改了。
- 測試在前一個 commit `7c5891250` 整批刪掉（使用者 12-14「測試通通刪掉」），`proto9/install/` 底下現在沒有任何測試腳本（`test.sh`、`test-status.sh`、`test-switch.sh`、`test-hire.sh` 都不在）。
- `aos9-switch` 也在 12-15 從 repo 刪了，所以 12-14 補丁裡「留著的 remake warning」也不在了。
- 所以舊補丁一行都不用套。

## 這次改的（1 檔）

- `wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm.md` 第 5 行：原本叫人看 `proto9/install/hire/fsm-chore.md`、用 `aos9-hire new --kind fsm …` 起 fsm（連結已斷、指令已不存在）。改成：這條路 12-14 已刪（`debeb17a3`），舊寫法翻歷史，repo 裡現在沒有講怎麼起 fsm 的說明。

刪：0 檔。新增：本檔。

## 驗

- 沒有測試腳本可跑，前後的過／錯數都是「沒有」。
- 改拿安裝程式試裝：`git archive HEAD` 解到 `~/.aos/scratch/hire-rm-1215/base/`，用 `env -u AOS9_CWD -u AOS9_ROOT -u AOS9_RUN LC_ALL=C` 跑 `proto9/install/install` 裝到 `~/.aos/scratch/hire-rm-1215/home-base`：exit 0；`bin/` 有 aos、aos-boot、aos-mcp、aos-mount、aos-shutdown、eca-llm、kernel、layout-check、llm-kernel、webchat、webchat-llm 共 11 支；整棵樹找不到名字含 hire 或 `aos9-` 開頭的檔。
- 這次只改一份 md，不影響安裝，改後沒再裝一次。

## aos9-space

repo 裡已經沒有（`debeb17a3` 一起刪的，使用者 12-14「aos9-status,aos9-space都刪掉」）；不裝、不連進 `bin/`、repo 裡（`thinking/` 以外）沒有人叫它。活樹 `~/aos9/home/bin` 裡若還有，下次換版自然消失（沒去看、沒動）。

## 沒動的地方與原因

- `thinking/`、`proto9/spec/aos-原話/`、`proto9/spec/aos-濃縮版原話/`：歷史紀錄，不改。
- `proto9/experiments/agent-1207/README.md:395`（「這一版沒碰 `aos9-hire`，雇人時不會自動打開」）、`agentcompact.py:9` 註解（「an fsm hired with --fresh-each」）：另一隻在改這夾，不碰。
- `wf/ws/cmain/p9-wca-1214/` 十幾個檔講到 `aos9-hire`（設計討論）：另一隻在改，不碰。
- `wf/ws/eca-aos/notes.md:22`「刪 `aos9-hire`」列在「昨天留下的」：工作樹裡別人正在改這檔，不碰；它的主人可以把這項劃掉。
- `proto8/frontend/` 裡的 `hire`（HR 加人的指令種類）：proto8 那一代的東西，跟 `aos9-hire` 無關。
- 活樹 `~/aos9`：沒動。
