# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-02 14 點 公司（eca-aos，Fable）——新的常駐 agent（agent-sock-1202）做到第五輪，第六輪在背景跑；aos 的 context_wrap 叫收尾

**授權**：公司 **16:50 push（今天還沒推；16:45～17:00 不交件）**、家機 23:00。子 agent：普通工作 opus、想事情與審查 fable。使用者今天多半回「都按照推薦」；大題一次一題、小【擬】一次約三條。

**今天定的（細節與逐字都在 thinking [2026-12/02](../proto8/thinking/2026-12/02/README.md) 兩份）**：
- 概念（頂層 [spec/concept.md](../spec/concept.md)）：用一個物件三種方式（寫入、執行、讀取並做事情）；個體底下分給你看的、給你用的（工具＝你自己跑／投遞目標＝你寫進去），差別是誰在跑。
- 規範：頂層 [spec/README.md](../spec/README.md) 第 2 條（能怎麼用看權限；不適用於資料夾；順序 執行→寫→都沒有才是看的；投遞包括連上去再寫）、第 3 條（普通檔投遞用 `>>`；投遞目標不在時寫的人不該自己造）；[proto9/spec](../proto9/spec/README.md) 第 44 條（`.aos/decl/aos/util/suffix/in`、`/out`：`X.in` 往裡寫、`X.out` 拿來執行就印出來）。
- 新 agent（使用者叫它新的 fsm agent）：[proto9/experiments/agent-sock-1202](../proto9/experiments/agent-sock-1202/README.md)。常駐一支程式、狀態在記憶體、**預設不寫檔**（`ctl save`／`dump`、設了 autosave 才存）、不靠 proto8、腦直接連 OpenAI 形狀的位址（使用者開了 `localhost:4000` 的 litellm proxy，用 `chatgpt-gpt-6-luna`，不用鑰匙）。
  - 交了五輪：9a6c6c6b3、737df56d4、44b466a9a、4d7ede95a、d7d790c2e。fable 審過第二輪（高 3 中 8 已修）與第三輪（沒有高，中 3 已修）；**第四、五輪未審**。單元 60 項、真模型七步全過。
  - 設計頁 https://claude.ai/artifact/UtYaPuuNVevjbD6yfKLkLq（源檔 `~/.aos/scratch/agent-sock-1202/design/agent-sock.html`；tmux `alt-agent-sock` 的另一個 claude 發佈，改源檔後 send-keys 請它對同一網址重發）。**頁還停在第三輪**。

**正在跑**：第六輪 opus（背景，不 commit，暫存 `~/.aos/scratch/agent-sock-1202/round6/`）：cwd 是工作區、本體是 `/proc/<PID>`；`<cwd>/.aos/agent/` 放標示 `running`、連結 `proc`→`/proc/<PID>`、`use`→放工具的夾、存檔；放工具的夾預設 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`（`--dir` 可省）；`--def`（檔＝定義 JSON；夾＝看 `.aos/decl/aos/agent/def/path`）；起來的四種情況與優先序；同夾第二隻的提示（`.aos/agents/<名>`）；存檔多記定義。

**下次開工先做**：
1. 第六輪回來 → 我重跑 `python3 run.py`（在實驗夾，設 `PYTHONDONTWRITEBYTECODE=1`）→ 看 diff → `wf/tools/commit-request` 交件 → 告訴使用者 → 設計頁改到最新、重發。
2. 派 fable 只讀審第四～六輪（還沒派）。
3. **等使用者回的**：FUSE 這一輪要不要做、他裝套件（`sudo apt install python3-pyfuse3`）還是不裝硬寫（我推薦第六輪後當選項做）。
4. 16:50 push（本地比遠端多很多 commit）。

**還開著、沒談的**：對話沒有壓縮（超過模型上限後每輪失敗）；https 與要鑰匙的端點沒接過；只在公司這台跑過；「個體＝有投遞目標的」沒當定；一次寫入＝一個請求、工具靠不靠所在資料夾、退出碼 0＝成功沒問。

**早上留下、仍在等使用者的**：改名的【擬】剩 7 條（前三條問了沒回）；core 兩題（install.py 裝不裝、第 3 刀何時開與准不准跨範圍；core 被告知先擱著；另外第 2 刀的閘在 agent 忙時每拍寫 `idle_gate.json`，還沒告訴 core）；家機要跑 aos-daemon 整套＋pack、scenario、kernel-exec、pi-pack、mini-sandbox；全都選配與 v1 規範草稿列的 spec 16 處沒改；範圍外舊名 `proto8/kernels/README.md:12`。

細節看 eca-aos 筆記〈2026-12-02 早上（公司）〉後半（注意：11 點以後我寫的鐘點有一段是猜的、偏晚）。
