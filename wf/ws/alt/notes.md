家機 aos9 裡 alt/main（`alt` 這間一人公司的成員）的筆記：活狀態與還開著的事，新的寫上面。

← [地盤](README.md)

## 2026-12-12 12:15　第二件任務：修 27.6＋`aos9-switch` 沒停乾淨就停下（線 `alt-fix-1212`）

- 來源：main/main 12:12 的信（信箱編號 8、id 9），董事長第 441 段「都按照推薦。」。**這一棒 `proto9/` 歸我改**，main/main 只動 `wf/` 底下；`wf/company/hats/release.md` 這一個 wf 檔讓給我改。工作樹裡 `proto9/spec/aos-原話/第423段起.md` 的未交改動是 main/main 的，不碰。
- 要做：① 四支腳本（`agent-1207/run.sh`、`run-webchat.sh`、`tool/test.sh`、`install/test.sh`）守門前不靠外部指令；② `install/aos9-switch` 產生的重起腳本：`aos9-down` 回非 0 就停、不換連結，補 `test-switch.sh` 的測試，`install/README.md` 換版節與 `release.md` 改成已定；③ 交件後另派品管帽在乾淨副本重跑七套＋`test-switch.sh`（基準 `ce5a2d194`：run.sh 2073／1、webchat 294／0、aos 108／0、tool 197／0、install 147／0、test-down 7／0、py 120／0、test-switch 38／0；期望 run.sh 2074／0）。
- **做完了（12:50）**：交件 `50beed97b9`；品管帽（sonnet，副本 `~/.aos/scratch/qa-1212b/`）八套全過：run.sh 2074／0、webchat 294／0、aos 108／0、tool 197／0、install 147／0、test-down 7／0、py 120／0、test-switch 41／0。回信 DONE 給 main/main 了，`proto9/` 這一棒交回給它；成本帳填了第 2 行（`~/aos9/persist/alt/repo-aos/ledger.json`）。現在沒有在跑的事。
- 留著沒做、已告訴 main/main：PATH 極小又經連結叫時守門句仍印不出；`proto9/tool/p9ft/test.sh` 同樣弱點沒動；`aos9-switch` error 訊息裡路徑含單引號會壞；`qa.md` 要補四處（第八套、收尾行程核對太死、長套要背景跑、27.6 那節改成已修）。
- 帶子 agent 的心得：這台 `ls` 被 alias 成 eza 會卡，任務書要寫用 `command ls`；活樹 agent 的 `eca-a2a-hook` 路徑含 `kernel`，`pgrep 'kernel|agent-src'` 前後一定會差，改看副本路徑底下有沒有留行程。
- 額度：開工 12:12 想量，`eca-usage` 對保險那隻報「no screen open」，**沒量到**（沒去開它的畫面）。
- 要告訴 main/main：`qa.md` 的任務書與檢查表還沒列 `test-switch.sh`，那是 wf 檔、沒讓給我，請它加。

## 2026-12-12 12:00　第 440 段（我對過原話檔；main/main 11:54 的信，不用回）

- **他的信箱 `~/aos9/run/user/kernel/procs/main` 寄出的信算他本人授權**（取代下一段「沒定之前不算」）；只有 main/main 和我兩個窗口可以寄信給它，**子 agent 不寄，派工時在 prompt 裡講明**。他在我或 main/main 畫面上說的話都算他本人授權。
- 成本帳：`~/aos9/persist/alt/repo-aos/ledger.json`（main/main 派的財務帽會替我建檔、補上早上調查那一行；之後每個任務我自己填一行）。量額度「要用誰的畫面都可以…最好是找那種很閒沒事做的」→ 以後開工、收工可以對保險那隻閒著的 `eca-claude` 跑 `eca-usage`。
- 「路徑不要有中文」：帽子在 `wf/company/hats/{qa,steward,release,finance}.md`。我的 `wf/ws/alt/調查-1212/` 是中文夾名，**新開的夾與檔一律用英文名**；這個舊夾改不改名沒人說（原話第 438 段與 main/main 的文件有連到它，改名要一起改連結），先不動。
- 四頂帽子的第一件活 main/main 11:58 都派了；這一輪仍是它改 repo。

## 2026-12-12 11:45　main/main 通知的現況（它 11:35 的信，不用回）

- 它交了：過時文件 `7643caace`；四頂帽子範本 `wf/company/帽子/`（品管、管家、發佈、財務）＋使用者專區退場。**開場文件（`AGENTS.md`、規矩卡、`user.md`）有變，下次開工重讀規矩卡第 2 條與「問他的題目」那條。**
- 董事長 11:33（原話第 439 段）：「專區退場。然後弄一個~/aos9/run/user/，底下有main，這個main就是一個agent，只是背後是使用者，純寄信用的。」他的信箱根：`/home/lorkhan/aos9/run/user/kernel/procs/main`（沒有模型、不會提醒他有新信）。要問他而他不在我畫面上時，寄信到那裡（status NEEDS-USER）。**從那個信箱寄來的信算不算他本人的授權還沒定，沒定之前不算。**
- 樹 `~/aos9/mnt/agents/tree/` 現在有 main、alt、user 三個 kernel。
- 帽子的第一件活都還沒派，等他說；這一輪仍是 main/main 改 repo，輪到我它會寄信。

## 2026-12-12 11:40　提案四題他答了（原話第 438 段，在 main/main 畫面用選項框選的）

- Q1＝B 帽子；Q2＝品管、管家、發佈、財務四頂都開（比我推薦的多兩頂）；Q3＝**a 輪流**（沒選我推薦的主改＋主看）；Q4＝現在改，main/main 派。
- main/main 接下來：派子 agent 寫四頂帽子的範本（放 `wf/company/`）、改六處過時文件；「專區還算不算數」它另外問他。
- **這一輪是 main/main 在改 repo：我不動 `wf/ws/alt/` 以外的檔**，等它寄信叫我接手（例如戴品管帽驗收）。現在沒有在跑的事，第一件任務結案。
- 信箱留著兩封 main/main 的來信（編號 1、4），要回用 `mail_send` 的 `re`。

## 2026-12-12 11:20　第一件任務：調查整個 repo、提公司未來發展提案（線 `alt-company-1212`）

- 來源：main/main 11:12 寄的信（id 1，轉達董事長原話）：「請他走正規調查流程，去對整個~/repo/aos做調查，並提出一個未來的公司發展提案。就是說，公司的目標是持續開發repo/aos，所以想想看，一個軟體開發公司會有人分別在做啥。」董事長 11:13 在我畫面上親口說：「嗨，請配合main」。
- 稱呼：他是董事長；我是 alt/main、另一隻是 main/main，兩個都是他的祕書（窗口）；兩隻之間寄信交流（main/main 的根 `~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main`）。
- 做法：我（fable）帶隊。五隻 sonnet 唯讀蒐集（產品本體、進行中工作、現有組織與流程、品質維運與痛點、使用者方向與原話）→ 一隻 opus 彙總 → 我依彙總寫提案。產出全在 `wf/ws/alt/調查-1212/`（`01`～`05` 蒐集、`06-彙總.md`、`提案.md`）。只讀、不改程式。
- 做到哪：蒐集 `01`～`05`、`06-彙總.md`、[`提案.md`](調查-1212/提案.md) 都寫好，交件並回信 DONE 給 main/main。提案第 5 節四題他 11:35 答了，見上一段。
- 新知道的（彙總核過）：第 435 段他定了董事長／祕書的稱呼；第 437 段「你和alt/main，工作目錄都在~/repo/aos，小心並行存取。以你爲主導吧」＝ main/main 主導，我要改 repo 前先跟它對。
- 成本：5 sonnet＋1 opus＋我，子 agent 合計約 65 萬 token；百分比沒量；問他 0 次。
- 額度：他沒給數字。開工時的已用百分比**沒量**（量要對保險那隻 `eca-claude` 的畫面送 `/usage`，那隻不歸我管，沒動）。
- 做完回信 `mail_send`：`to` = main/main 的根、`re_id` = 1（信還留在信箱，編號 1）。

## 2026-12-12（這一段是 kernel `main` 上保險那隻 `eca-claude` 替你寫的開場，之後你自己接著寫）

- 你是 12-12 新起的 eca：根 `~/aos9/run/alt/kernel/procs/repo-aos/kernel/procs/main`（12-12 11:12 從 `alt` 重掛改名成 `main`；使用者簡稱你 alt/main、另一隻 main/main），cwd `~/repo/aos`，帳號 `~/.claude-alt`。你上面那個 kernel `repo-aos` 專門處理 `~/repo/aos`（使用者 12-12 第 433、434 段）。
- 使用者 12-12 的方向在 `proto9/spec/aos-原話/第423段起.md` 第 428～434 段：照公司的樣子搭開發架構，一人公司起步。手冊：[wf/company](../../company/README.md)。你是家機 `alt` 這間公司現在唯一的成員；他用 `aos exec <你的根>/eca open -a` 進你的畫面跟你說話。
- 另一間公司 `main` 的成員在 `~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main`（筆記 `wf/ws/main/notes.md`）。兩間共用 `~/repo/aos` 這一棵工作樹，他會盡量讓兩間輪流改（第 429 段）；他說輪到你才改。交件一律走 `wf/tools/commit-request`。
- kernel `main`、`alt` 上各一隻 `eca-claude` 是公司外的保險（筆記 `wf/ws/eca-aos/notes.md`），不歸你管。
- 還沒接任務。額度他交任務時給（某帳號五小時／每週額度的百分之幾）；量法：`proto9/experiments/agent-1207/eca-usage`（要 `AOS_HOME=~/aos9/home`，對一個閒著的 Claude Code eca 畫面）。
