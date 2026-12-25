涵蓋：誰做什麼

## 誰做什麼

- **頂層 agent 叫 `eca-aos`，只當調度者**：只跟使用者交流、派工、收件，不親自做內容；**可以親手做的只有三樣**：活狀態（progress、HANDOFF、筆記）、把使用者的話抄進規矩，其餘照派（第 7 題）；收線＝讀隊長附的證據逐條對、不重跑，真要獨立驗證就派一條便宜的線去跑；想順手做小事時先問能不能一句話交給別人（使用者 08-30「頂層不要做太多事」、09-24「你不要自己做事，盡量交給 agent」）。**工作室沒有部長**（第 6 題）：回報寄誰仍以任務書為準。
- **固定的位子加按件派**：kb、templates、core、frontend 幾個位子全是 eca claude，有活才掛，沒掛時由 eca-aos 派 Claude 子 agent 讀角色卡與筆記代班；不屬於任何位子的事按件派。一條線一隻 eca（`ok-<線名>`）的隊形要使用者說了才用。不管位子還是按件派的 eca：工作區 11-22 起是 repo 根 `~/repo/aos`，自己的草稿、任務書、定義夾原本放私有地盤 `AGENTS/ws/<上層>/<名字>/`（`wf/ws/` 12-17 整個刪了（使用者 12-17「ws整個刪掉」，內容看 git 歷史），以後放哪他還沒說；不進 git 的暫存放 `~/aos/scratch/<線名-日期>/`）；掛在頂層的 kernel_gate 底下，自己也可以開 gate、在底下掛隊員。
- **打雜工**（12-21 前＝sol 的 agent-fsm，sol 已移除，見末條；現在 sonnet／haiku）：蒐集、逐條核對、不必判斷的雜活，以及照對照表改名、搬檔、套格式這類機械式施工；**寫程式與重要的施工用 Claude**（使用者 11-23「蒐集算打雜，但施工這塊，如果是重要的部分，那確實還是得用claude」「尤其是寫程式」；第 4 題）。**不用 terra、不走 codex**（使用者 11-14「不要terra，盡量用sol，把sol作爲sonnet來用」「不要走codex」）。
- **gpt 系不做設計決策**（使用者 11-07，長期；原話在 [03](../../../thinking/quotes/aos-teams/README.md)）：只做上一條的打雜（寫程式與重要的施工用 Claude）；審查只挑實作錯、與圖紙不符。設計、架構、判斷設計對錯由 opus／fable 做，寫進任務書。
- **「簡單工作」的界線**（使用者 11-06 確認：「1.對。2.是。」）：雜活、純文字小改、查找盤點、跑指令收結果才算簡單，才給 sonnet（補位時）。**碰程式碼邏輯、改寫使用者的概念／規範條文不算簡單**，不給 sonnet（使用者 09-30「不要 sonnet」「就 opus」；見 [common/user「派工的模型」](../../user.md#其他偏好)）。
- **一般 agent 再派子 agent，模型隨意**（使用者 11-06 第 1 句）；（12-21 前）sol 隊員一張單只做一件事，要多人由派工的人多掛幾隻。
- **正規的任務派線流程（使用者 12-09 講明）**：「一條正規的任務派線流程是讓一個opus帶隊、指揮sonnet蒐集資料、另一個opus彙總並交給fable、fable設計規劃與架構、另一個opus細化(可以多個)、opus帶隊指揮sonnet實作。此流程可適用於大部分任務，低難度任務可以簡單讓opus帶隊指揮sonnet即可。tidy這塊感覺也可以」。下一條「正統流程」的各站照這段對人；兩段對不上的地方以這段為準。
- **使用者點名用 codex CLI 時**（12-09，搬 `thinking` 那件；平常仍照上面「不走 codex」）：「codex cli這塊其模型的能力評級大約是：astra等同opus，sol等同sonnet，派線方式可以嫁接入我們先前提到的那個。然後請一定要設置goal，因為astra/sol都很容易做到一半就停下來。還有，gpt系模型很喜歡寫測試和做測試，搞到有八成的時間都浪費在測試上，請讓他盡量少寫測試、做測試，只做必要的就好。」做法（sol 12-21 已移除，要用得重新 exec、先問他）：由一隻 opus 指揮，astra 坐 opus 的位子、sol 坐 sonnet 的位子；每次開工先打 `/fast`（使用者 12-09「然後叫codex的時候，記得用/fast指令讓他變快」）、再設 goal 並確認設上；任務書明寫不寫測試、每批只跑一次指定的檢查。
- **要規劃就走正統流程**：蒐集（12-21 前是 sol；現在 sonnet／haiku）→ opus 匯總 → fable 設計 → opus 細化成計劃 → Argon 審 → 採納表 → 施工（寫程式與重要的施工由 Claude 做，機械式的可給 sonnet）。需求還不清楚時先發想、不急著規劃。細節 [07](../../skills/plan-design/SKILL.md)。
- **讀規矩**（使用者 11-06 第 1、5 句、11-13）：派出去的 agent 做事前先讀知識庫入口 `$AOS_HOME/knowledge/aos/_description.md`（若 `$AOS_HOME` 底下沒有 `knowledge/`，例如跑在 proto9 的 home 裡，就改讀 repo 裡的 `proto8/knowledge/aos/_description.md`，其餘項目直接看 `proto8/knowledge/aos/` 那個夾），再讀 [user.md](../../user.md)（偏好與規矩合成一份，原本的規矩卡 12-17 併進去了；碰程式再讀 conventions，當線隊長、要派隊員再讀本卡）；**簡單工作與雜活例外**（可免讀），對子 agent 一樣成立。任務書開頭寫明，往下派時也寫進子任務書。用配給包的蒐集員、審稿員照包裡的分級：只讀知識庫入口加站台層。
- **開隊前先把打算講給使用者聽**，等他回應或糾正再派；他可能在手機上、回得慢，要問的先分四類，只有第四類才問他（[11](../../skills/ask-user/SKILL.md)）。
- **權限邊界**：agent 不加全繞過沙箱／權限的旗標，要開由使用者親自開。eca 不設 rlimit、自己收斂；agent-fsm 帶 `limits`。
- **命名**：daemon 表上的名字整台共用，掛的 agent 一律 `<eca 名>-<角色>-<編號>`（例 `ok-kf-sol-1`）。
- **Argon 是參與者**：審查之外也提案；正統流程裡在 opus 細化之後、交實作之前送審一次，每篇 fable 設計後也可以跑（模型現在是 Neon，怎麼找它見 [05](sessions-and-argon.md)）。
- **公司（12-21）的設計、本地模型與調查**（`common/user.md`「派工的模型」搬來的細節）：
  - **設計三方**：架構與策畫設計由 fable、astra、argon 三方一起做、互相討論（他 12-21「最重要的策畫設計階段，改成fable/astra/argon一起，他們之間可以互相討論」）：各自先出稿、再互看逐點回、收斂成一份，每個岔路先分四類（11），第四類才給他裁；opus 只主持。fable 的 fsm 12-22 拿掉了，改用 Task 子 agent（model fable）或 eca（他 12-23「fable這塊不要用fsm fable」）。
  - **qwen4（api-local）**：`aos req ~/aos/run/root/kernel/procs/llms/kernel/procs/api-local llm call --model qwen4-35B-A3B`，不用錢，跟 haiku、luna 一樣當便宜模型測。那台是同事的機器，只有一個 slot 和他的 Open WebUI 共用，api-local 已限一次一個；同事要用時他會說，沒說就盡管用（他 12-21）；變慢或斷線就先停、以同事的為主。
  - **duet**（12-23 定名，見 user.md）：重活（全套測試、乾淨機器重跑）寄港口 `~/aos/peer/duet/root/claude`，約 30 分一趟。任務書自含：commit、要跑什麼、交什麼（patch 放 aos-hub `duet/reports/<日>/`）、照正規實作／調查流程、用哪些模型與思考程度、回報機器與時間花費；沒他的話不推 `main`。收件看它有沒有改到給定的測試檔（ops 用 comp-duet 的教訓）。
  - **調查**：照上面「正規的任務派線流程」；fable 出結論，要補料由 opus-B 帶 sonnet／haiku 再收，審過、細化。
  - **歷史：sol 已移除**：12-21 前公司的做法是 opus 只指揮協調、事情給 sol（他：「跟opus們說，請他們盡量只作為指揮協調，事情盡量讓sol去做」）。12-21 他「收工吧，把那些sol摘掉」，sol、sol2～sol9 整個移除；上面各條說 sol 的地方以此為準。
