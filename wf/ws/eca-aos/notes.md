頂層 agent `alt`（公司 WSL）自己的筆記：正在做什麼、還開著什麼、決定了什麼；壓縮後先讀這份。

# alt 筆記

← [地盤 README](../README.md)｜規矩：[AGENTS.md](../../../AGENTS.md)、[user.md](../../workflows/common/user.md)

## 我是誰、在哪

- 我是 `~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt`（eca，帳號 `~/.claude-alt`，工作夾 `~/repo/aos`，公司 WSL）。同一個 kernel 底下還有 `main`（12-15 中午閒著）。
- 我只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable；蒐集雜活可用 fsm 的 gpt astra——使用者 12-15 中午：本地 litellm proxy 開了、gpt 訂閱回來了）。我親手做的只有筆記、HANDOFF、progress、交件。
- 到點叫自己：`aos req "$AOS_AGENT_SELF" agent timer add --name N --at HH:MM -- "$AOS_HOME/bin/aos" req "$AOS_AGENT_SELF" agent say --from "$AOS_AGENT_SELF" '<話>' </dev/null`（一定要 `</dev/null`；不丟長的背景 sleep）。
- 12-14 以前的流水帳在 git 歷史（`git log -p -- wf/ws/eca-aos/notes.md`）。

## 現況（2026-12-15 15:10，公司 WSL）

**全部以 [`wf/HANDOFF.md`](../../HANDOFF.md) 最上面那條為準**（15:10 compact 前我寫的：下班前依序要做的 4 件、各線現況、今天學到的）。要點：

- **15:30 之後在跑的**（compact 後沒收到通知就直接看檔在不在）：
  - opus 起 fsm（gpt astra、思考 high）審 llm 設計 → `thinking/2026-12/15/gpt-image-1215/08-審查-astra*`（16:20 前回）。他：「弄好設計後開一個fsm astra high幫忙審查，然後再丟給argon審查。」Argon 那一棒等 `proxy-agy`。
  - fable 新線 `exec-req-1215`（釐清 exec、對 kernel req exec、req 的區別與這套規範怎麼設計）→ `thinking/2026-12/15/exec-req-1215/`（16:20 前回）。
  - **eca `proxy-agy`**（我照他的話掛的，在 `$AOS_KERNEL` 底下，cwd `~/repo/llm_proxy`，預設帳號）：研究 agy 的登入憑證接進 proxy、讓 Argon 叫得到（不行看 Gemini，參考 pi coding agent）；做完寄信給我。它不是子 agent，換版會停掉它、之後要 `kernel start`。
- llm 設計現況：06（重排）→ 07（審，必修 9 條）→ 06 改完 `8100bdad0`。直連三支叫 `openai-*`，**體系裡不該出現 `litellm`**（他：「litellm？喵的，要是以後換成別的openai api格式怎麼辦？」「你到底懂我意思沒有？litellm ?」→ 我重講後「好，就是這樣」）。審完要帶給他兩題：`$AOS_HOME` 清單、殼設定檔加一行 `AOS_LLM_KERNEL`（我代加）。
- timer `wrapup` 16:30 叫我收尾；17:00 前推；之後他貼換版指令；換版後要他叫我，我才套 home-ref 補丁、起 `wca-maigpt`。
- 他最後一句指令還沒進總結：「llm kernel規範裡面，新增一個用法，用於列出有哪些模型可用。」（已轉給重排的那隻）。
- 交件：`wf/tools/commit-request submit --line <線> --files … --msg-file … </dev/null`；檔名有中文時用 `git -c core.quotepath=false ls-files -m -o --exclude-standard -- <夾>` 取清單。
- 續派同一隻子 agent 用 SendMessage（給 agentId）；會保留它的脈絡。

## 今天的流水帳

- 11:44　他：「來看看狀況」。讀了 HANDOFF、AGENTS.md、user.md、progress；沒信；本地多 52 個 commit、工作樹乾淨。回了現況。
- 11:5x　他定了上面那幾條。派兩隻 opus（wca、改名盤點）；設 timer `wrapup`。
- 12:0x　他：「刪aos9-hire這塊也派人去做」。派 opus 查：`aos9-hire`、`hire/`、`aos9-space`、`aos9-status` 與 `proto9/install/` 的測試腳本 12-14 晚家機就刪了（`debeb17a3`、`7c5891250`）；這次只改 aos-teams/07 一句、補紀錄，交 `d447b6766`。活樹 `home/bin` 裡的舊連結等換版才消失。
- 12:05　wca 第一隻回來：甲（模型不叫工具）改了說明文字，交 `fab0333f9`；乙（換段截掉開頭）要改規範。審查 25 交 `c1f39fca0`（甲必修兩條、乙裁「留頭尾截中間」、介面 0.4.1）。派 opus 照 25 施工中。**真頁面驗甲要他放行＋給模型與思考程度**（4 句、上限 6 次送話；做法在 23 第三節：`git archive` 抄 agent-1207 到暫存夾、測試 wca 的 `llm set` 指過去，不用換版、他不用動手）。
- 12:1x　改名：他「走丙，派人去擬計畫」（丙＝json 存 `$AOS_HOME/…`、讀檔解開、`.exec` 不動）。計畫 `7a3cf2f95`、審查 `6b4412d21`（改完再過、必修 6 條、今天不進活樹）、必修改進計畫＋第 1 步副本施工紀錄 `72b2eac2a`。**補丁 `~/.aos/scratch/home-ref-1215/step1.patch`（基底 `6b4412d21`）還沒套、沒交——要等今天換版之後才能套、交**（換版裝的是已交的版本）；補丁內容也抄在 `thinking/2026-12/15/home-ref-1215/03-施工第1步/`。交後要用正式 commit 重跑 A、C、E；K（真的 eca）沒做。
- 12:26　換版步驟單交 `9c84b6eb3`（`thinking/2026-12/15/reswitch-1215/`）：他只貼一段到樹外一般終端機。**等他確認 `lib/agent-1207/wcreload.py` 可不可以進 `$AOS_HOME`**（沒問過他）。
- 12:35　他：「wcreload.py可以進去。2.可以放行，都隨意」。wca 照 25 施工交 `b27ea4688`（0.4.1）。真頁面第三回（Haiku 5.5、低；0～3 句）全過、送 4 次，紀錄 `9bc9672b7`。
- 12:50　他：「第4～9句放行，換完版起一隻給我試用」。第四回停在第 4 句（壓縮的摘要只有 3 個字、換段又把摘要截掉），送 6 次，紀錄 `ec483fd60`；派 opus 查根因、擬 30、重排 4～9 句的單（**修好再上真頁面要另外放行**）。
- 13:2x　試用的一隻：步驟單 28（`b8551826c`）、審查 29（`a91cf9bec`）：名字定案 `wca-maigpt`、放 root 底下、原始碼夾 `~/wca-maigpt`、擴充只留 `llm-self`／`compact`、不掛收信通知、W conf 加 `model`／`effort`。他：「給，四支都加」＝工具給 `mail_ls`、`mail_show`、`mail_send`、`now`。**換完版要他叫我一聲，我才照 28 起它**；起完不替它送話驗活，第一句他自己問；agent 代它送話每回要他放行（這條還沒跟他正式對過，他沒反對）。
- 13:55　他：「放行。然後fsm agent去多試試看，尤其是多媒體那塊。」wca 0.4.2 交 `90bcb4c1e`（審查 32 `a91683b54`）；**真頁面第五回每格都過**（送 7 次；紀錄 `4ca13a0ad`；一處沒照單字面：開工沒看到腳本版號報到就跑了）。wca 線今天告一段落，剩換版後起 `wca-maigpt`。
- 14:08　fsm 試用交 `61b3875bc`（`thinking/2026-12/15/fsm-try-1215/`）：給圖大致能用，毛病 9 條（高：壞圖／超大圖留在 history 卡死整隻 agent）。**要不要修等他說**。
- 14:03　他：「我記得gpt也可以生成圖片，派一條線去調查看看。可以使用codex」→ 調查 `b6dc2b7da`（能生圖，proxy 的 images 與 responses 通、chat completions 會丟圖）。他：「接在 llm 那層，走 proxy，派人去擬計畫」→ 計畫 `fccdaab07`、審查 `5de329363`、必修改完＋任務書 `6fb297531`。
- 14:30　他：「應該說，你得做兩種fsm和兩種llm。一個是簡單純文字的，另一種是有多媒體的。好吧，可能要三種，有多媒體的也分可以看圖、可以生圖」「agent本體一份，差別在範本，派人去擬計畫」→ fable 擬 `thinking/2026-12/15/gpt-image-1215/03-三個等級*`（15:50 前回；回來送 opus 審；名字表送審；會進 `$AOS_HOME` 的範本要他確認）。**施工排在 home-ref 補丁交件之後，今天不動程式。**
- 14:35　他：「fsm那幾條毛病派人去修」→ 修 1、2、3、7（`09675ef5e`）、5、8 一半（`7c137f670`），各有另一隻 opus 審過；4 與 8 另一半要改規範、只寫計畫（`thinking/2026-12/15/fsm-fix-1215/`）；6、9 不修。
- 14:50　三個等級計畫 `5c1806ba9`、審查 `d6e50de46`（名字：`litellm-text`／`-image`／`-image-gen`、附加功能只有 `image`、範本 `fsm-*`）。我把「範本寫死模型名」當成只是告知，他：「寫死模型名？」「乾，怎麼會這樣呢？這兩種做法我都不喜歡」→ 我回頭提 llm kernel，他：「對，走 llm kernel，派人去查實再重排」。**先前給他看的 `$AOS_HOME` 清單作廢。**
- 14:56　他排的框架（原話第 714、715 段，逐字在原話檔）：llm 呼叫介面規範分三版（純文字 → 看圖 → 生圖），每版各弄「直接對接 OpenAI API 的」與「llm kernel」兩個；模型名只寫在 llm kernel 一處是**硬要求**；fsm 指定哪個 llm kernel＋用能力取名的模型（如 `smart-and-can-see-image`）。**教訓：「三種」是規範的版，不是程式名；計畫別繞過體系已有的東西（llm kernel）；半成品的後果別當「告知」丟給他。** 查實的 opus 寫 `05-查實-llm-kernel*`（15:40 前回）→ 回來派 fable 照 714、715 重排（別用「三支 llm 程式」當起點）→ opus 審。舊計畫的必修已改、相關處加「待重排」註（`0f3ec2fdd`）。
- 規矩跟昨天不同的：原話只逐字記深聊（`quotes-put`），決策與指令收工時寫一則總結接在 `proto9/spec/aos-濃縮版原話/README.md`；`_index.json` 與 `index_gen` 整套拿掉；往 `$AOS_HOME` 加東西先給他確認；換版最多只刪 `home`、`run`。
