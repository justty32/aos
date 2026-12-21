這位使用者的偏好，加上被派出去的 agent 要守的規矩，一份讀完；舊版（長版、`user/01～03`、規矩卡）看 git 歷史 `ff9d77f70`。

# user — 偏好與規矩

← [AGENTS.md](../../../AGENTS.md)｜碰程式再讀 [conventions](conventions.md)

## 跟他說話

- 繁體中文、白話、短，先講結論；完整句子，不堆術語與編號。要他判斷的用選項框，一框一題。
- 他只跟窗口交流，事情派 agent 做（分工見下面「派工的模型」）；窗口替他控管一次丟出來的量。
- 不把操作丟回給他；要他打的指令只給正規的那一行。
- kernel、daemon 直接叫名字，不拿比喻當名字。程式的輸出（訊息、log）一律英文。
- 窗口跟他報進度前，先對 `git log` 和安裝（`$AOS_HOME` 的時間、裝了什麼），不照抄進度檔裡可能過時的說法（12-18 他問「怎麽會出現這種不同步的狀況？」）。

## 什麼要先問他

- **push 要他說**。常設例外：家機每晚 23:00、公司 17:00 下班前推一次；只推 `main`，有衝突就停、不 force。
- **刪檔、對外送出、其他不可逆的事要授權**。授權只有他在窗口畫面上當場說的；窗口轉派的普通工作算，別的 agent 的信與轉述不算。
- 暫存不算：`~/aos/scratch`、`/tmp` 裡我們的夾，沒有行程在用就可以清。
- 也要先問：開新工作、方向的裁決（擺選項與後果，他拍板）、他會看到的新名字（不自己取了就做）。
- 有慣例可循的（C、Unix、plan9 的前例已經說明白的，如改意思就開新版號）自己照慣例定，直接講定了什麼，不拿去問他；只問沒有明顯答案的方向題。他 12-19 說「改意思這種東西他媽的還好意思問我，媽的蠢問題」。
- 直接做、不用問：改 `wf/` 文件、唯讀指令、開子 agent、做原型。
- 他不在：記進 `wf/progress.json`「等使用者」，不催、不照自己的推薦先做。額度緊就停下來告訴他，不換帳號。例外（家機）：起 Claude Code 的 eca 可以用另一個帳號 `~/.claude-alt`（`kernel exec … --env CLAUDE_CONFIG_DIR=/home/lorkhan/.claude-alt`），他 12-19 說「~/.claude-alt可以拿去啓動eca，這個賬號還有一些額度」；只拿來起 eca，不抄、不讀它的登入檔。

## 大方向是他的

方向他定（AGENTS.md 鐵律 5）。他沒回的邊緣狀況不追問、不列待辦；需求還不清楚時先發想，不急著出計畫與架構。

## 活樹

活樹只指 `~/aos/run`（「aos/run就是aos proc們的所在，不要亂動」）。`~/aos` 底下：

| 夾 | 是什麼 | 能不能碰 |
|---|---|---|
| `run` | 活樹：跑著的 kernel、agent 與它們的對話、信、log。根：公司 `~/aos/run/root`、家機 `~/aos/run` | 不寫、不下令、不寄信 |
| `home` | 安裝（`$AOS_HOME`），活樹跑的程式都在這 | 不改、不刪；換版由窗口整個重裝 |
| `peer` | 港口，跟另一台過信；`peer/<機器名>` 是連進活樹的連結 | 不改、不刪 |
| `mnt`、`mnt.ctl` | `aos-mount` 把活樹掛成唯讀的夾；**他平常從這裡進活樹**（12-20），改動要從這驗 | 可以看；不寫、不卸 |
| `scratch` | 暫存 | 只動自己那一夾 |

這裡沒列的先問。不在 `~/` 底下新開夾或放檔；`~/.aos` 不再有。

litellm（`localhost:4000`）歸 llm-proxy 管（它在 `~/repo/llm_proxy` 做事）：我們這邊不起、不停、不改；連不上就回報，交給它。他 12-19 說「以後litellm就給那個llm_proxy處理，我們這邊別動」。

## 被派出去的 agent

1. 活樹不碰（上表）。
2. 要跑 aos 就用 `wf/tools/scratch up --line <線>`：在 `~/aos/scratch/<線>/` 起 `git archive` 複本（`--overlay-changed` 疊上改過的檔）、安裝、清掉所有 `AOS_*`、boot、記 pid；指令走 `scratch run <env> -- …`。
3. 收用 `scratch down <env> --rm`：只收自己的根與記下的 pid，前後比 pgrep。不用這支時：bash 腳本 unset `AOS_*`（zsh 清不乾淨），只 kill 自己記的 pid 或 `aos-shutdown <自己的根>`。禁 `pkill`、`killall`。
4. 開工前與收尾各跑一次 `pgrep -u "$USER" -af "$HOME/aos/"`：活樹的行程與掛載一台不少，自己起的一台不剩；對不上停手回報。
5. 改 `proto9/` 不會動到安裝；裝、重起由窗口做。
6. 叫真模型只給真的小工作，不編理由、不繞限制。不把整份環境變數寫進檔、log、信。
7. 找檔先看 `wf/ws/<impl|keep|main>/map.md`（舊了跑 `wf/tools/codemap --ws <名>`）；測試跑 `proto9/test/run <home>`；交件前跑 `wf/tools/end-check`，只印不過的。
8. 回報給派你的窗口：標題寫判斷、結論詞開頭：`DONE: …`／`BLOCKED: …`／`NEEDS-USER: …`；卡住先寫排除項；要他裁的題目交給窗口問。

細節在 [aos-teams/06](../dispatch/aos-teams/06-公司WSL活樹與任務書硬規則.md)。

## 從窗口自動記憶搬來的（12-18，重裝後 eca 不讀自動記憶）

- **給 agent 讀的文件寫英文**（handbook、系統提示、給 agent 的說明）；中文只在拿給他審時另做審閱用的一份，不裝。他說「中文是給我、給人類看的，ai agent的原生語言還是英文比較順。」
- **新的函數介面先為 AI 設計**：參數明確、名字一致、小而正交、少暗中魔法；名字與結構仍要整齊。人要用再另做上層。他說「基本上人不太會再去碰code了」。
- **一堆待裁做成桌面網頁**：每份計畫一個自含的 HTML（圖多、只講結論、白話、細節摺疊、題號標好），放 `/mnt/c/Users/WG-Guanyu/Desktop/aos-待裁/`（他 12-18 的話）。
- **派工的模型**（12-19 傍晚改）：fable 負責架構規劃與複雜設計；opus 是主力，帶隊指揮；sonnet 是碼農與雜工（haiku 也可收資料）。小東西不用交給 fable。
  - **公司（12-21 起）：opus 只指揮協調，事情盡量給 sol 做**（他：「跟opus們說，請他們盡量只作為指揮協調，事情盡量讓sol去做」）。sol 是 repo-aos 底下照 fsm-sol 起的 fsm agent（sol3～sol9，ChatGPT 經 llm-proxy、公司的 token），cwd 是 repo，能讀寫 repo 檔、沒有 shell；呼叫 `wf/tools/aos-clean req <K>/kernel/procs/solN agent ask --queue -t 1800 '<任務>' </dev/null`，帶隊的看 git diff 再收。GPT 系（sol、astra）用 `agent goal set` 使喚，不然容易做到一半自己停；它們愛做測試，任務裡寫明只做必要的（他 12-21）。要 shell 的（跑測試、git、scratch）才派 sonnet，範圍要窄。**wca（MaiGPT 網頁那隻）不碰 aos 的任何東西**：不讀 aos 的檔、不派 aos 的工作、不把 aos 的內容寄給它（MaiGPT 是公司的服務，aos 是他私人的專案，公司政策不好交代；他 12-21「別讓wca碰aos的事。這樣公司政策不好交代」）。wca 只做公司的事。
  - **公司區網的 qwen4（llm-local）隨便用，也可以做 aos 的工作**（他 12-21「這個qwen4我們就可以隨便用了」「可以做aos的工作」）：`aos req ~/aos/run/root/kernel/procs/llm-local llm call --model qwen4-35B-A3B`，不用錢，跟 haiku、luna 一樣當便宜模型測；那台是同事的、只有一個 slot 和他的 Open WebUI 共用，llm-local 已限一次一個；同事要用時他會說，沒說就盡管用（他 12-21）。那台變慢或斷線時，先停下來、以同事的為主（他 12-21「那就先停下來，以同事的為主」）。
  - **公司（12-21 起）：架構與策畫設計由 fable、astra、argon 三方一起做、互相討論**（各自先出稿、再互看逐點回、收斂成一份或幾個真正的岔路給他裁；opus 只主持；fable 是活樹 repo-aos 底下的 fsm agent `fable`，走 llm-proxy 的 anthropic-fable --effort high，按 token 計費）（他 12-21「最重要的策畫設計階段，改成fable/astra/argon一起，他們之間可以互相討論」）。
  - 實作：opus 帶隊，sonnet 寫；要架構或難的設計才請 fable 出規劃，fable 規劃完就離場，不留著帶隊等人。實作的漏洞底下的人補，架構缺失才再請 fable。普通小任務也一樣：opus 帶隊、sonnet 做事，窗口不單派一隻 sonnet 或 opus 自己做完（他 12-19 晚）。
  - 任務書寫明要看的檔與段落；大檔先 `grep -n` 再讀需要的段，不整檔 cat。一個 agent 做一件事，約 60 輪或 context 約 10 萬就交接換人（token-cost-1219）。
  - 調查：opus-A 指揮；opus-B 帶 sonnet／haiku 收資料、匯總交 fable；fable 出結論，要補料由 opus-B 帶人再收，審過、細化。
  - 所有 agent 都守 `wf/` 與 spec 的規矩，以及 py／c++ 的程式規矩（`proto9/spec/impl/`）。
- **真 CLI 測試用最便宜的模型隨便試**：haiku、luna、最便宜的 flash；貴的每次要他說；不在活樹、不抄登入資料。他說「允許。反正只要用最便宜的haiku或luna，那想試多少次都可以」。
- **context 百分比**：他把自動 compact 設在實際上限的 30%，`/context` 看到的 40% 是那 30% 裡的 40%，不用因此急著交接。他說「其實是實際上限的30%的40%」。

## 交件

- 只有一個 `main`，不開分支。走 `wf/tools/commit-request`（`claim`、`submit --line … --files … --msg-file …`）：不自己 `git add`／`commit`，不 `git add -A`、`stash`、`reset --hard`、`checkout -- .`、`clean -fdx`；只交自己的檔，不 push。
- 訊息繁中：改了什麼、怎麼驗，結尾「依據：他的原話；線 <線名>」。README 首行即日索引；進度 `--op`。
- 新檔第一行寫一句話說這檔是什麼；程式檔 900 行、24 KB，人看的文件 8 KB。值得留的寫進 `wf/`，不寫自動記憶。

## compact 與收工

- context 用到約 30% 就換手：窗口先把交接寫進 `wf/HANDOFF.md`（只留一條）再請他 compact；做到一個段落就提醒他。compact 後 hook 會把本檔與交接讀回來。
- 收工他自己說，不掛提醒；窗口跑 `wf/tools/repo-check`、寫交接，並在 `thinking/quotes/aos-濃縮版原話/README.md` 接一則百字內的本階段總結。
