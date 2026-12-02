# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-02 17:05 公司收工（eca-aos，Fable）——agent-sock-1202 交到第九輪、總覽頁已發佈；使用者關機下班，回家繼續

**session 內授權**：公司 16:50 push（今天照做）；使用者 15 點說「隨意。我在忙公司的事情，弄好之後，弄個總覽全景圖artifact…我下班後看」——中 2 的修法照我的推薦，其餘不等他回話照推薦做完。回家那台 23:00 push。派工：opus 做事、fable 想與審。

**今天定的（細節與原話都在 [fsm-agent寫檔量測與常駐化-1202](../proto8/thinking/2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)、[三種用法與看用之分-1202](../proto8/thinking/2026-12/02/三種用法與看用之分-1202.md)）**

- 概念（[`spec/concept.md`](../spec/concept.md)）：用一個物件三種方式；個體底下分給你看的、給你用的（工具／投遞目標，差在誰在跑）；**定義與宣告**（宣告是做了才寫、要不要做寫在定義）。
- 規範（[`spec/README.md`](../spec/README.md) 第 2、3 條；[`proto9/spec`](../proto9/spec/README.md) 第 44 條 `aos/util/suffix/in|out`）。
- 新的常駐 agent：cwd 是工作區、本體是 `/proc/<PID>`；`./.aos/agent/`（`running`、`proc`、`use`、`saved.jsonl`）；每支行程的夾預設 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`；預設不寫檔；`--def`、`--load`；FUSE 先不做；`open`／`close` 不做；`use/` 裡的工具只傳話；**一個程式檔最多三百行**（也寫進 [user/02](workflows/common/user/02-交接與收工.md)）。
- 使用者的方向、細節【擬】：agent 沒在跑時「堆著等」「讀存檔」，可選、開關在定義、宣告是結果（[架構.md](../proto9/experiments/agent-sock-1202/架構.md)「agent 沒在跑的時候」）。

**程式現況（`proto9/experiments/agent-sock-1202/`）**

- 交件到第九輪 `4f3307af8a`（17:05 收工時全部 push 了）：`core/` 26 檔＋`parts/` 15 樣（say、ctl、shell、files、listen、chat、llm、system、context、history、compact、goal、hook、tools）＋`client.py`；`tests/` 37 個測試檔 190 項；每個 `.py` ≤300 行。真模型 `real.py` 8/8、`real2.py` 13/13。第三次審查（中 4 低 11，報告 `~/.aos/scratch/review3-agent-sock-1202/report.md`）的修正已合回。重跑：`cd proto9/experiments/agent-sock-1202 && PYTHONDONTWRITEBYTECODE=1 AGENTD_TEST_TMP=/tmp/agentd-eca python3 run.py`（`--e2e`；真模型 `python3 real.py --llm-url http://localhost:4000/v1 --model chatgpt-gpt-6-luna`、`real2.py` 同）。背景沒有在跑的 agent。
- 總覽頁（使用者下班後看，已是第九輪的內容）：https://claude.ai/artifact/Q6zYR42DPmrLBoktboTgAi ，源檔 `~/.aos/scratch/agent-sock-1202/design/overview.html`；發佈靠 tmux `alt-agent-sock`（`send-keys` 請它重發同一網址，文字卡在輸入框就再按 Enter）。舊的設計頁 UtYaPuuNVevjbD6yfKLkLq 內容停在第三輪。

**回家那台要知道的**（使用者 17:03：「今天先到這邊，我要關機下班了，弄一弄就push，我要回家繼續」）

- 公司機關機了：公司那邊的暫存（`~/.aos/scratch/…`：審查報告與探針、七隻的副本、各輪的暫存）、發佈用的 tmux `alt-agent-sock`、`localhost:4000` 的 litellm proxy，家裡都**沒有**。需要的東西只有 repo 裡的。
- 總覽頁的源檔已放進 repo：[`proto9/experiments/agent-sock-1202/docs/overview.html`](../proto9/experiments/agent-sock-1202/docs/overview.html)。在家要改頁面：改這個檔，再用家裡能發 artifact 的方式重發到同一網址（eca-aos 自己沒有 Artifact 工具；公司是另開一個 `CLAUDE_CONFIG_DIR=~/.claude-alt` 的 claude 來發）。
- 這隻 agent **只在公司那台跑過**。在家第一件事可以跑一次：`cd proto9/experiments/agent-sock-1202 && PYTHONDONTWRITEBYTECODE=1 python3 run.py`（Python 3.12；3.11 沒試過），再 `python3 run.py --e2e`。真模型的 `real.py`／`real2.py` 要有一個 OpenAI 形狀的端點（`--llm-url … --model …`）；家裡沒有 proxy 就先不跑。
- 收工時查過中文版知識庫：沒有過期的頁。

**下次開工先做**

1. 等使用者看完總覽頁的回話。要他定的：①別人放的存檔裡的 `hook`、`tools` 不給選項起來就會照用（第九輪掃出來，沒擋；我推薦存檔不是這支自己寫的時候先停用、stderr 列出、明說才用）②沒在跑時工具本身放哪（我推薦停的時候 `use` 改指 `./.aos/agent/away/`）③實驗夾 README「第八輪」51 條、「第九輪」那批【擬】。
2. 合起來的程式（第七～九輪）還沒有人審：派 fable 只讀審（快照用 `git archive 4f3307af8a proto9/experiments/agent-sock-1202`）。
3. 「agent 沒在跑的時候」還沒做（`away=` 只存不做事）。
4. 家機 23:00 push。

**仍開著（早上留下的）**：改名 7 條【擬】（前三條問過沒回）；core 的兩題（跑不跑 `install.py`、開不開第 3 刀／准不准跨區）——core 被我叫先等著，另外還沒告訴它「第 2 刀的閘在 agent 忙的時候每拍寫 `idle_gate.json`」；家機要跑 aos-daemon 全套＋pack、scenario、kernel-exec、pi-pack、mini-sandbox；12-01 thinking 裡列的 16 處 spec 改動沒做；`proto8/kernels/README.md:12` 的舊名。信箱沒有欠的信。
