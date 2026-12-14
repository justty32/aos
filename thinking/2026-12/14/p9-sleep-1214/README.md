線 p9-sleep-1214（特殊 sleep：遮蔽或換掉 agent 的 sleep，讓它睡著時叫得醒）的入口：使用者的話、計畫、審查、做到哪。

# p9-sleep-1214

- 使用者的話：原話第 665、669 段（`proto9/tool/quotes/quotes get 665 669`）。背景調查：`wf/ws/eca-aos/sleep遮蔽-調查-1214.md`（12-14 交件 `1182692cc`；`wf/ws` 之後會清，要看去 git 歷史）。
- [計畫](計畫.md)（fable 擬，全是讀程式推的）→ [審查](審查.md)（opus：**要改才能做**，十條必修，不用重擬；名字與數字已定案）。施工的人照「計畫＋審查的必修」做，兩者有出入以審查為準。
- **做到哪（12-14 16:40）**：四步裡只做了**第 2 步**（`eca-sleep` 程式本身），在暫存副本做的，自己的測試 `tests/34r-eca-sleep.sh` 29 項全過（沒跑整套 `run.sh`）。**補丁 `~/.aos/scratch/p9-sleep-step2-1214.patch`（`git apply --check` 過），還沒套進 repo**；動到 `proto9/experiments/agent-1207/` 的新檔 `eca-sleep`、`ecasleep.py`、`tests/34r-eca-sleep.sh` 與 `run.sh` 一行。建議訊息：`p9-sleep-1214 第 2 步：eca-sleep 與 ecasleep.py（30 秒內照睡、30～600 秒被 pending: 叫醒、超過 600 秒與 infinity 不睡；審查必修 2、7、9），tests/34r`。
  - 施工的人自己定、計畫與審查沒寫到的五處（套補丁時交下一隻審一眼）：① status 檔不見時訊息只有一行、沒有 timer 那行 ② 超過 600 秒時第二行只留「同一行後面的指令會現在就跑」③ `sleep infinity` 沒有 timer 那行，改印 `tail -f /dev/null` 那句 ④ 往上兩層找不到 `bin/aos` 時 timer 那行只寫 `aos` ⑤ `1e3` 這類少見寫法與 `--` 以外的選項原樣交給真的 sleep（沒遮到）。另：`--help` 的用法行會印出 `X/eca/bin/sleep` 的完整路徑。
  - 還沒做：第 1 步（agent 寫 `pending:`）、第 3 步（接上 PATH）、第 4 步（hook）。`proto9/experiments/agent-1207/` 裡 wca 第 1 步的改動 12-14 還沒交，施工前先看工作樹。
- 要換版後用真的 CLI 驗的六項（審查最後一節）要使用者放行才做。
