eca-kernel 初版規劃（給使用者看了調整，還沒動工）：它是 root kernel 底下的一隻 proc，一個名額就是一條開著的請求；每個起 CLI 的地方前面套一支小程式向它拿名額，CLI 結束名額就還；滿了，畫面外那一輪排隊、`eca open` 當場拒絕；cpu/mem 初版只量、只在門口擋，不殺行程。等他裁兩題、看一輪新名字。

# eca-kernel 初版規劃（12-19，線 eca-kernel-1219）

← [2026-12-19](../README.md)｜格式、表、每一步的細節在 [detail.md](detail.md)

依據：他 12-18 晚（家機）定「eca 不脫離 agent 規範、eca-llm 留著；eca-kernel 管一台電腦同時開的 CLI 數與 cpu/mem 總和，eca-llm 起 CLI 前向它拿名額」，細節說是工程抉擇，先出初版給他看。只讀規範與程式，沒改程式、沒碰活樹、沒叫模型。

## 它在樹裡是什麼

- 一台電腦一隻，起在 root kernel 底下：`kernel exec --name eca-kernel $AOS_HOME/src/eca-kernel`。起過一次，之後跟著 root kernel 起停。
- 它不管 proc（沒有 exec、kill），只管「這台電腦上同時有幾個 CLI 在跑、吃多少 cpu/mem」。跟 llm kernel 管「同時送幾通」是同一種東西，程式也照它的形狀寫成一塊：先當自己一隻 proc，以後要讓某隻 agent 帶著也行。
- 誰會問它：環境裡有 `AOS_ECA_KERNEL`（寫它的根，做法同 `AOS_LLM_KERNEL`）的 eca。放進起 root kernel 那個殼的環境，整棵樹就都帶著。沒有這個變數的 eca 照現在這樣跑，不問、不算。
- 根底下放 `K/eca-kernel/limits.json`（上限表，用現成的 limit 那一套）、`status`、`ledger/<日期>`（每個名額還回來記一行）。
- 宣告：起來後寫 `K/.decl/x.json` 與 `K/.decl/eca-kernel.json`，列它收的字：`take`、`adopt`、`queue`、`limit ls|set`、`move_to`、`drop`、`status`、`help`。

## 拿名額、滿了怎麼辦

- 請求是 `K eca-kernel take <種類>`。這條請求不結束：輪到了回一行 `slot <號碼>`，之後連線開著就是佔著，連線斷了就是還了。沒有另外一個「還」的字。
- 不是 eca-llm 自己去拿，而是每一個起 CLI 的地方前面套同一支小程式 `aos-eca-run <種類> -- <CLI 的指令>`：拿到名額才起 CLI，CLI 結束它跟著結束。畫面外那一輪、壓縮那一通、畫面、agy 四條路都走它。
- 滿了：
  - 畫面外的那一輪排隊等，先到先給，沒有逾時，等的人走了就離隊（跟 llm kernel 的佇列一樣）。這段時間 agent 是 busy；`K eca-kernel queue` 列出誰在等、排第幾，`X eca peek status` 多一行說自己是在等還是佔著。
  - `eca open` 當場拒絕，退非 0，一句英文說哪一種滿了、誰佔著；加 `--wait [秒]` 才等（沿用它現在遇到「畫面外有一輪在跑」的做法）。名額在開 tmux 之前先拿好，再交給畫面裡那支 eca-run 接手（`adopt`）。
- 按種類還是共用一池，不用選：上限表一列管一種。`"cli": "claude"` 只算 claude，不寫 `cli` 的列算全部，`"how": "screen"` 只算畫面。家機第一份表的草稿：claude 同時最多 5、總記憶體過 40 GB 記一行警告。數字他用 `limit set` 隨時改。
- 順序只有先到先給；要插隊由人按 `move_to`。初版沒有優先級。

## 名額佔多久

- 名額跟著 CLI 行程走：從起來前佔到它結束。CLI 在做事還是閒著都算，有沒有人接著畫面都算。
- 插話（做法 A）：一輪不管中途插了幾句、出了幾個 result，都是同一個 CLI 行程，名額一路佔到它結束；eca-kernel 不用知道插話這回事，eca-run 也不碰 stdin 與 stdout，stream-json 原樣穿過去。
- 開著的畫面佔一個名額，直到畫面裡的 CLI 結束（`eca close`、agent 停、人自己退出、tmux 被關）。畫面開著時投進去的話（eca-a2a）不另起 CLI，不多拿。
- 收尾不用掃 pid、沒有到期這種東西：取消、逾時（整組行程被殺）、agent 被 kill、eca-run 自己死，連線一斷名額就還。eca-run 被 `kill -9` 但 CLI 還活著時，K 看那個名額的 cgroup 還有行程就繼續算，空了才還。
- eca-kernel 自己停掉或掛了：正在跑的 CLI 不殺、照跑；排隊的回 `stopping`（那一輪算一次失敗的 llm call，話留著）；它回來後各 eca-run 自己重新登記，一定收。佇列不留。
- eca-kernel 連不上時不起新的 CLI：eca-run 先重連 30 秒，還不行那一輪就失敗、話留著。照「上限表壞了就什麼都不放行」那條定的。這是後果最大的一條，不同意的話改成「連不上就照跑」只是一行。

## cpu/mem：初版量什麼、限什麼

- 量：eca-run 把 CLI 放進自己的一個 systemd scope（`systemd-run --user --scope`，全部收在 `aos-eca.slice` 底下），K 每 10 秒讀 cgroup 的數字。子行程、孫行程、脫離終端機的背景行程都算得到。`queue` 每列有現在的記憶體與 cpu，帳本記每個名額的記憶體高點與 cpu 秒。
- 限：只在門口擋。表裡 `mem`、`cpu` 的列可以寫 `wait`（超過時新的排隊）、`warn`（記一行）。已經在跑的不殺、不壓。
- 沒有 systemd 使用者層的機器（公司 WSL 還沒查）：名額照算，cpu/mem 那幾格寫沒量到，不拿假數字。家機查過有，cgroup v2 的 cpu、memory 都交給使用者層了。
- 硬上限要不要做是第 1 題。

## Windows 的 agy

- 從 WSL 起的 agy 算在起它的那棵樹的 eca-kernel（WSL 那台），種類 `agy` 佔一個名額。
- cpu/mem 量不到：行程在 Windows 那邊，WSL 裡只看得到一個轉接的小行程。那一格寫沒量到。
- 不經過 aos 自己開的 Claude Code、agy（兩邊都是）不算：K 只算問過它的。

## cost 宣告怎麼跟著改

- 現況：eca 的宣告裡沒有任何 `"cost"`（查過 agentdecl 與出廠的原始碼夾）。
- `X/.decl/eca.json` 的 `req eca open` 加 `"cost": {"slot": 1, "mem": null}`；agent 是 eca 時，起一輪的那幾個字（`req agent say`、`ask`）多帶 `{"slot": [0, 1], "sec": [0, llm 時限]}`。
- `mem` 先寫 null（有、沒說多少）。K 的帳本有了實測的記憶體高點，再把宣稱改成實測的範圍。這是宣稱與實測第一個對得起來的地方。
- 插話做了以後：一個名額佔得比較久。K 的帳是一個名額一行，eca 的 `usage.jsonl` 是一個 result 一行，各記各的，不互相換算。

## 規範要動哪幾頁

新開一夾 `proto9/spec/agent/eca/kernel/`（readme、main、impl），中文版 `spec-zh` 同步。要改的舊頁：eca 的 `index.md`、`main.md`（起 CLI 前先拿名額）、`main-screen.md`（open 滿了拒絕、`--wait`、peek status 多一行）、`as-eca.md`（停的時候名額還回去）、`impl.md`（eca-run、返回碼）、`timeout.md`（排隊的時間算在時限裡）、最上層 `readme.md` 講 kernel 同名那一句、`base/home`（多一個指令、一個原始碼夾）；另有 handbook 的 eca 那頁與安裝說明。`impl/std/limit` 不用改，直接用。

## 施工順序（由 fable 指揮 opus；約 5～6 個 agent 工作天）

| 步 | 做什麼 | 大小 |
|---|---|---|
| 1 | eca-kernel 本體：`take`、`queue`、先到先給、`--nowait`、斷線就還、停的時候回 `stopping`；上限表只認 `running` | 約 350 行，1 天 |
| 2 | `eca-run`：拿名額、起 CLI、傳回它的返回碼；K 重起後重新登記 | 約 150 行，半天 |
| 3 | eca-llm 畫面外那條路（含壓縮、agy）走 eca-run；`peek status` 多一行。做到這裡就能擋背景的 CLI 了 | 改約 60 行，半天 |
| 4 | 畫面：`eca open` 先拿名額、滿了拒絕或 `--wait`、交給畫面裡接手 | 約 120 行，1 天 |
| 5 | 量 cpu/mem：scope、每 10 秒讀、`queue` 與帳本、表認 `mem` 與 `cpu` | 約 250 行，1 天 |
| 6 | `limit ls\|set`、`move_to`、`drop`、宣告與 cost 欄 | 約 150 行，半天 |
| 7 | 規範（英、中）、handbook、安裝 | 1 天 |
| 8 | 上活樹：重裝、起 eca-kernel、環境變數、第一份表。由窗口做，要他說 | — |

第 3 步與插話（做法 A）都要改 eca-llm 起 CLI 那一段，兩件排前後做，不同時做。

## 怎麼測（假 CLI，不叫模型）

暫存樹起在 `~/aos/scratch/eca-kernel-<日期>/`，PATH 最前面放一支假的 `claude`：睡幾秒、印一個回覆，可以叫它再生一個吃記憶體的子行程、或脫離終端機。主要幾項（全列在 detail.md）：

- 上限 2、同時起 3 輪：第三輪排隊，前面一輪完了它才起，順序對。
- 滿的時候 `eca open` 當場拒絕；`--wait` 等得到、等不到各一次。
- 排隊中、佔用中各做一次取消、逾時、`kill -9`：名額都回來，沒有留下行程。
- K 停掉再起：跑著的沒被殺、重新登記；排隊的那一輪失敗、話還在。K 連不上：那一輪失敗。
- 沒有 `AOS_ECA_KERNEL`：跟現在一模一樣，行程樹不多一層（repo 裡沒有 proto9 的測試，eca-override 那幾套假 CLI 測試在它的暫存夾；拿得到就原樣跑，拿不到就重寫畫面外、畫面各幾項）。
- 子行程吃 200 MB：`queue` 與帳本看得到；脫離終端機的也算到。
- 表壞了全部不放行；`limit set` 調高，排隊的就動。
- 最後用 haiku 真跑一次：上限 1、兩輪。

## 已照前例定的（不問你）

- 滿了就等，要不等的自己說（`--nowait`）。窗口原本傾向「擱著、返回碼 3、ctl retry」，沒採用：擱著的那一輪要有人按 retry 才會動，排隊不用。
- 名額從拿到佔到放掉，閒著也算；所以開著的畫面算。
- 只算經過它的；量得到的才拿來判，量不到就寫沒量到。
- 上限用現成的 limit 表；被表擋下退 5，表壞了什麼都不放行。
- 記帳用 cgroup。
- 排隊的時間算在那一輪的 llm 時限裡（eca 預設三小時），跟排 llm kernel 一樣。

## 初版不做

等太久寄信通知、優先級與保留名額、按帳號分、看 Claude 額度擋、Windows 那邊的量測、跨輪常駐的 CLI。llm-proxy 是 eca，名額滿時它也要排；真的不能等的那隻，先不給它 `AOS_ECA_KERNEL`（就不算、不排）。

## 要他裁的

**第 1 題：cpu/mem 要不要硬上限？**
- a（建議）初版只量、只在門口擋。不會有 CLI 被殺；已經在跑的可以繼續長大。先看兩週帳本再說。
- b 加 cpu 上限（對 `aos-eca.slice` 設 CPUQuota）。只會變慢，不會死；一行設定。
- c 再加記憶體硬上限（MemoryMax）。超過時 Linux 會在這群裡挑行程殺，可能殺到正在做事的 CLI：那一輪失敗，對話還在。
- 三個都不用再改程式，slice 初版就在。

**第 2 題：名額被開著沒在用的畫面佔滿了，怎麼辦？**
- a（建議）不自動收。排隊的那行寫誰佔著、佔多久，人或窗口自己 `eca close`。後果：畫面開滿放著，背景的 eca 會一直等，要有人看。
- b 有人等超過 N 分鐘，eca-kernel 請「沒人接著、agent 閒著」最久的那個畫面 `eca close`（對話留著，再 open 接回）。後果：他離開一下回來，畫面可能要重開；多約 100 行。
- c 畫面不算名額。不用寫程式：表裡只寫 `"how": "turn"` 的列就是。後果：畫面開幾個都不擋。

## 新名字（要他點頭）

| 名字 | 是什麼 |
|---|---|
| `eca-kernel` | 領域的字（`K eca-kernel …`）、proc 的名字、原始碼夾 `src/eca-kernel`、指令 `aos-eca-kernel`、規範夾 `agent/eca/kernel/`。不用 `eca` 當字，是因為 eca 自己已經收 `X eca open` 那些 |
| `AOS_ECA_KERNEL` | 環境變數，eca-kernel 的根 |
| `eca-run`（`aos-eca-run`） | 套在 CLI 前面的小程式；旗標 `--nowait`、`--how`、`--adopt` |
| `take`、`adopt` | 拿名額；接手一個已經拿到的名額 |
| `--nowait`、`--again`、`--how turn\|screen` | `take` 的旗標：不等；已經在跑的重新登記；是一輪還是畫面 |
| `queue`、`limit ls\|set`、`move_to`、`drop`、`status` | 沿用 llm kernel 的字，意思相同 |
| `running`、`mem`、`cpu` | 上限表的三種讀數；列上多兩個鍵 `"cli"`、`"how"` |
| `orphan` | `queue` 裡的狀態：eca-run 不在了、CLI 還在 |
| 帳本的鍵 `wait`、`mem_peak`、`cpu_sec`、`how` | 排了幾秒、記憶體高點、cpu 秒、是一輪還是畫面；其餘照 llm kernel 的帳本 |
| `X/eca/slot`、`slot:` | eca 這邊記自己名額狀態的檔，與 `peek status` 多的那行 |
| `aos-eca.slice`、`aos-eca-<號碼>.scope` | systemd 的名字 |
| `slot` | cost 宣告裡的一種：佔幾個名額 |
| 返回碼 75、125 | eca-run 自己的：K 說現在不行（滿了又不等、K 正在停）；K 連不上、被表擋、或 eca-run 自己失敗 |
