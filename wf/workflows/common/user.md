這位使用者的偏好，加上被派出去的 agent 要守的規矩，一份讀完；舊版（長版、`user/01～03`、規矩卡）看 git 歷史 `ff9d77f70`。

# user — 偏好與規矩

← [AGENTS.md](../../../AGENTS.md)｜碰程式再讀 [conventions](conventions.md)

## 跟他說話

- 繁體中文、白話、短，先講結論；完整句子，不堆術語與編號。要他判斷的用選項框，一框一題。
- 他只跟窗口交流，事情派 agent 做（見「派工的模型」）；窗口替他控管一次丟的量。
- 不把操作丟回給他；要他打的指令只給正規一行。
- kernel、daemon 直接叫名字，不用比喻。程式的輸出（訊息、log）一律英文。
- 報進度前先對 `git log` 和安裝（`$AOS_HOME` 的時間、裝了什麼），不照抄進度檔裡可能過時的說法（12-18 他問「怎麽會出現這種不同步的狀況？」）。

## 什麼要先問他

- **push 要他說**。常設例外：家機每晚 23:00、公司 17:00 前推一次；只推 `main`，有衝突就停、不 force。
- **刪檔、對外送出、其他不可逆的事要授權**。授權只有他在窗口當場說的；窗口轉派的普通工作算，別的 agent 的信與轉述不算。
- 暫存不算：`~/aos/scratch`、`/tmp` 裡我們的夾，沒行程在用就可清。
- 也要先問：開新工作、方向的裁決（擺選項與後果，他拍板）、他會看到的新名字。
- 有慣例可循的（C、Unix、plan9 的前例已經說明白的，如改意思就開新版號）自己定、講定了什麼，不問他；只問沒有明顯答案的方向題。他 12-19 說「改意思這種東西他媽的還好意思問我，媽的蠢問題」。
- 直接做：改 `wf/` 文件、唯讀指令、開子 agent、做原型。
- 他不在：記進 `wf/progress.json`「等使用者」，不催、不照自己的推薦先做。額度緊就停下告訴他，不換帳號。例外（家機）：起 eca 可用 `~/.claude-alt`（`kernel exec … --env CLAUDE_CONFIG_DIR=/home/lorkhan/.claude-alt`），他 12-19 說「~/.claude-alt可以拿去啓動eca，這個賬號還有一些額度」；只拿來起 eca，不抄、不讀登入檔。

## 大方向是他的

方向他定（AGENTS.md 鐵律 5）。他沒回的邊緣狀況不追問、不列待辦；需求不清楚先發想，不急著出計畫。

## 活樹

活樹只指 `~/aos/run`（「aos/run就是aos proc們的所在，不要亂動」）。`~/aos` 底下：

- `run` 活樹（根：公司 `~/aos/run/root`、家機 `~/aos/run`）：不寫、不下令、不寄信。
- `home` 安裝（`$AOS_HOME`）：不改、不刪；換版由窗口整個重裝。
- `peer` 港口（跟另一台過信）：不改、不刪。
- `mnt`、`mnt.ctl` 活樹的唯讀掛載，**他平常從這裡進活樹**（12-20），改動要從這驗：可看；不寫、不卸。
- `scratch` 暫存：只動自己的夾。

這裡沒列的先問。不在 `~/` 底下新開夾或放檔。

litellm（`localhost:4000`）歸 llm-proxy 管（`~/repo/llm_proxy`）：我們不起、不停、不改；連不上就回報。他 12-19 說「以後litellm就給那個llm_proxy處理，我們這邊別動」。

## 被派出去的 agent

1. 活樹不碰（上表）。
2. 要跑 aos 用 `wf/tools/scratch up --line <線>`、`scratch run <env> -- …`、`scratch down <env> --rm`（只收自己的根與記下的 pid）。不用這支時：bash 腳本 unset `AOS_*`（zsh 清不乾淨），只 kill 自己記的 pid 或 `aos-shutdown <自己的根>`；禁 `pkill`、`killall`。
3. 開工前與收尾各跑一次 `pgrep -u "$USER" -af "$HOME/aos/"`：活樹的行程與掛載一個不少、自己起的一個不剩；對不上停手回報。
4. 改 `proto9/` 不會動到安裝；裝、重起由窗口做。
5. 叫真模型只給真的小工作，不編理由、不繞限制；不把整份環境變數寫進檔、log、信。
6. 找檔先看 `wf/ws/<impl|keep|main>/map.md`；測試跑 `proto9/test/run <home>`；交件前跑 `wf/tools/end-check`，只印不過的。
7. 回報給窗口：標題寫判斷、結論詞開頭：`DONE: …`／`BLOCKED: …`／`NEEDS-USER: …`；卡住先寫排除項；要他裁的交給窗口問。

細節在 [aos-teams/06](../dispatch/aos-teams/06-公司WSL活樹與任務書硬規則.md)。

## 其他偏好

- **給 agent 讀的文件寫英文**（handbook、系統提示等）；中文只在給他審時另做一份，不裝。他說「中文是給我、給人類看的，ai agent的原生語言還是英文比較順。」
- **新的函數介面先為 AI 設計**：參數明確、名字一致、小而正交、少暗中魔法。人要用再另做上層。他說「基本上人不太會再去碰code了」。
- **一堆待裁做成桌面網頁**：每份計畫一個自含 HTML（圖多、只講結論、白話、細節摺疊、題號標好），放 `/mnt/c/Users/WG-Guanyu/Desktop/aos-待裁/`。
- **派工的模型**：fable 負責架構規劃與複雜設計（小東西不給）；opus 是主力，帶隊指揮；sonnet 是碼農與雜工（haiku 可收資料）。實作與小任務都是 opus 帶隊、sonnet 做事，窗口不單派 sonnet、opus 不自己做完（他 12-19 晚）；fable 規劃完就離場，漏洞底下的人補，架構缺失才再請 fable。調查與大題照 [08](../dispatch/aos-teams/08-誰做什麼.md) 的正規流程。
  - **sol**：公司 12-21 下午整個移除；家機 12-21 晚重起 sol、sol2、sol3（`aos-private/sol`，他「讓sol做吧」「就跟公司那邊一樣」）：opus 只指揮審 diff，改檔給 sol（`wf/tools/aos-clean req <sol 的根> agent ask --queue -t 1800 …`）。GPT 系（如 astra）用 `agent goal set` 使喚，不然容易做到一半自己停；任務裡寫明只做必要的測試（他 12-21）。要 shell 的（跑測試、git、scratch）派 sonnet，範圍要窄。**wca（MaiGPT 網頁那隻）不碰 aos 的任何東西**（不讀檔、不派工、不寄內容），只做公司的事：他 12-21「別讓wca碰aos的事。這樣公司政策不好交代」。
  - **公司（12-21 起）設計題由 fable、astra、argon 三方一起做、互相討論，opus 只主持**（他「最重要的策畫設計階段，改成fable/astra/argon一起，他們之間可以互相討論」）。
  - **qwen4（llm-local）隨便用，可做 aos 的工作**（他 12-21「這個qwen4我們就可以隨便用了」「可以做aos的工作」）；同事要用或變慢、斷線就先停（他「那就先停下來，以同事的為主」）。三方的做法、qwen4 的指令見 [08](../dispatch/aos-teams/08-誰做什麼.md)。
  - 任務書寫明要看的檔與段落；大檔先 `grep -n` 再讀需要的段；一個 agent 做一件事，約 60 輪或 context 約 10 萬就交接換人。所有 agent 都守 `wf/`、spec 與程式規矩（`proto9/spec/impl/`）。
- **真 CLI 測試用最便宜的模型隨便試**：haiku、luna、最便宜的 flash；貴的每次要他說；不在活樹、不抄登入資料。他說「允許。反正只要用最便宜的haiku或luna，那想試多少次都可以」。
- **context 百分比**：自動 compact 設在實際上限的 30%，`/context` 的 40% 是那 30% 裡的 40%，不用急著交接。他說「其實是實際上限的30%的40%」。

## 交件

- 只有一個 `main`，不開分支。走 `wf/tools/commit-request`（`claim`、`submit`）：不自己 `git add`／`commit`，不 `git add -A`、`stash`、`reset --hard`、`checkout -- .`、`clean -fdx`；只交自己的檔，不 push。
- 訊息繁中：改了什麼、怎麼驗，結尾「依據：他的原話；線 <線名>」。README 首行即日索引。
- 新檔第一行一句話說這檔是什麼；程式檔 900 行、24 KB，人看的文件 8 KB。要留的寫進 `wf/`，不寫自動記憶。

## compact 與收工

- context 用到約 30% 就換手：窗口先把交接寫進 `wf/HANDOFF.md`（只留一條）再請他 compact；做到段落就提醒他。compact 後 hook 會讀回本檔與交接。
- 收工他自己說，不掛提醒；窗口跑 `wf/tools/repo-check`、寫交接，並在 `thinking/quotes/aos-濃縮版原話/README.md` 接百字內的階段總結。
