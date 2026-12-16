# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 上午（公司）——`alt` compact 前交接（11:0x）

寫的人：`alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。今天交了 9 個 commit，最後一個 5dcf1957f；都還沒 push，公司這台 17:00 前推。

**規範現況**：`proto9/spec-new` 是英文正本，`proto9/spec-zh` 是中文版，兩邊檔案佈局一樣。已經搬進來的有 spec/、base/、proc/、llm/。寫規範的規則在 spec-new/spec/，共四份：readme、main（怎麼分）、structure、writing。詞表在 `thinking/2026-12/16/spec-en-1216/01-glossary.md`，最後一節優先於前面的表。連結檢查用 `/tmp/claude-1000/s/950370115448/scratchpad/linkcheck.py <樹>`；這是 scratch，重開機會消失，消失了就重寫一支。

**還在跑的子 agent（compact 後通知照樣會來）**
- **搬 agent**：iface/agent 搬進 spec-zh/agent 與 spec-new/agent。計畫在 `spec-en-1216/04-agent-plan.md`。已告訴它的事：支線檔名用 `as<名>.md`；eca、wca 兩個夾名留空。交了以後要做四件事：
  1. 審一遍，看有沒有改到意思、中英是否一致。
  2. 照 sol 那次的做法潤色（給 sol 設 goal；它回一句話就停，要再 say 一次催它）。
  3. 交件。
  4. 派人把 iface/eca、iface/wca 搬到 agent 底下當子領域，各寫支線 as-eca、as-wca。wca 的示意見 `ext-可成擴充-1216/08`。
- **fable 處理 eca 流水帳無限長**：eca 的 steps/events.jsonl 和 a2a/events.jsonl 一直往後加、沒人清（alt 的已經 2 MB）。他說「讓fable去做」，又補一句「要考慮寫入頻率，非必要不寫」。fable 寫方案（`thinking/2026-12/16/eca-events-上限-1216/`）後直接改 repo 原始碼並跑測試；不 commit，不裝進 ~/aos/home（裝之前要問他）。規範條文等 eca 搬進 agent/eca 時再放。

**待他定、待做**
- llm 裡有幾處拿 agent 當例子，但 agent 排在 llm 後面。我打算改成不點名 agent 的說法，還沒做；見 `spec-en-1216/03-llm.md`。
- tooldef 還沒搬，llm 先寫成指向 `proto9/iface/other/tooldef`。
- 舊的 `proto9/iface/{llm,agent,…}` 留著，等他說了再刪。
- progress.json 還沒更新：wca、argon、sol 都已重建並起好；iface-rewrite 改成指向 spec-new。

**樹上的東西（公司這台）**
- `repo-aos` 底下：alt、argon（agy 助手，負責審東西；只能用 aos 工具，不能 run_command）、sol（fsm，用 `chatgpt-gpt-6.1-sol-high`，要本機 LiteLLM 代理 :4000，起法見 ~/repo/llm_proxy/start_litellm.sh）。
- root 底下有 `webchats-maigpt` kernel，裡面跑著 W `webchat` 和 wca `test`。W 目前離線，等他重載分頁。
- 原始碼夾都在 `~/repo/aos-comp-wsl`（eca-agy、wca-maigpt、webchat-maigpt、fsm-sol），各自 commit 過，沒有 remote。

**授權與邊界**：人在公司，17:00 前 push；新名字由他定；不在 `~/` 底下放東西。
