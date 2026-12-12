一人公司手冊（正本）：家機 main、alt 與公司那台 cmain、calt 四間共用一份，四間的差別放一張表；公司成員開工前先讀。

# 一人公司手冊

← [wf](../WORKFLOWS.md)｜草稿與來歷：[一人公司手冊-草稿-1212](../ws/eca-aos/一人公司手冊-草稿-1212.md)（12-12 擬；使用者第 431、432 段答了之後搬成這份正本，放 `wf/` 一份共用是第 8 題他照推薦定的）

來源：「428」＝[原話](../../proto9/spec/aos-原話/第423段起.md)第 428 段；定案附檔名；**〔補〕＝擬稿時自己補的，他還沒逐條看**；「實測」＝12-12 家機查的。

職務做成「帽子」（任務書範本＋檢查表，有活才派子 agent 戴）：[帽子](hats/README.md)；先開品管、管家、發佈、財務四頂（438）。

## 0. 現在開著的（12-12 10:50 家機）

| 公司（他叫的名字） | 在哪 | 成員 | cwd | 帳號 | 筆記 |
|---|---|---|---|---|---|
| main | kernel `~/aos9/run/main` 底下掛的 kernel `repo-aos`（`~/aos9/run/main/kernel/procs/repo-aos`，專門處理 `~/repo/aos`） | `repo-aos` 底下的 eca `main`（一人） | `~/repo/aos` | `~/.claude` | [`wf/ws/main/notes.md`](../ws/main/notes.md) |
| alt | kernel `~/aos9/run/alt` 底下掛的 kernel `repo-aos`（`~/aos9/run/alt/kernel/procs/repo-aos`） | `repo-aos` 底下的 eca `main`（一人；第 434 段「alt那邊也掛。」；原名 `alt`，第 435、436 段 12-12 11:12 重掛改名） | `~/repo/aos` | `~/.claude-alt` | [`wf/ws/alt/notes.md`](../ws/alt/notes.md) |

- 他 12-12 第 433 段改的：「co-main/co-alt都拿掉吧。main/alt就夠了。然後你在main掛一個kernel，這個kernel就是專門處理repo/aos的。然後在這個kernel底下再去掛一個main。」第 432 段開的 `co-main`、`co-alt` 兩個 kernel 已停掉、刪掉。
- 進 `main` 的畫面：`aos exec ~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main/eca open -a`。進 `alt` 的：`aos exec ~/aos9/run/alt/kernel/procs/repo-aos/kernel/procs/main/eca open -a`。離開畫面：Ctrl-] d。
- 保險那隻 `eca-claude` 跟 `repo-aos` 同在 kernel `main` 底下、是兄弟；成員 `main` 在 `repo-aos` 這個 kernel 裡，跟保險不同 kernel（432）。但最外層的 kernel `main` 停了，兩邊一起停。
- 稱呼（第 435 段）：他是董事長；兩個成員是他的祕書（窗口），簡稱 main/main、alt/main；兩個畫面他都會開，兩個祕書之間用信交流。
- 兩個 kernel 合看的樹（唯讀，FUSE）：`~/aos9/mnt/agents/tree/{main,alt}/…`，例如 `~/aos9/mnt/agents/tree/alt/repo-aos/main`；節點夾裡 `@real` 連到真的根、`aos req . agent …` 可直接叫那隻。起停：`P9FT_MNT=~/aos9/mnt/agents ~/repo/aos/proto9/tool/p9ft/p9ft.sh up --root ~/aos9/mnt/root --view tree`（`down`、`status` 同前綴）；`~/aos9/mnt/root/kernel/procs/` 是兩個連結 `main`、`alt`。重開機後要再 `up` 一次。
- alt 那隻的範本 12-12 11:12 搬到 `~/aos9/run/src-alt/main`（id 取範本夾名，所以另開一夾才能也叫 `main`）；下一條講的 `src/alt` 已不在。兩份範本的工具、信件通知、`agent/llm` 都改成經 `~/aos9/home` 的絕對路徑（原本的相對連結指到不存在的地方）。
- **董事長的信箱**（第 439 段）：kernel `~/aos9/run/user`（`user.env` 是空檔，`aos9-up` 會跟著起；12-12 11:34 起）底下的 `main`，根 `~/aos9/run/user/kernel/procs/main`，範本 `~/aos9/run/src-user/main`（抄 `home/src/human`，路徑改成經 `~/aos9/home` 的絕對路徑）。沒有模型、不會主動提醒有新信。他自己看信、回信：`X=~/aos9/run/user/kernel/procs/main`；`aos req $X agent mail ls --new`、`aos req $X agent mail show --keep <n>`、`echo 內文 | aos req $X agent mail send --re <n> --status DONE 標題`。樹上是 `~/aos9/mnt/agents/tree/user/main`。從這個信箱寄出的信算他本人的授權；只有 main/main、alt/main 兩個窗口可以寄信給它，其他 agent 靠 namespace（還沒做）或 prompt 擋（第 440 段）。
- **資產庫**（第 440 段「放~/aos9/persist底下，main和alt各佔一塊地方，比如~/aos9/persist/main/repo-aos/」）：`~/aos9/persist/main/repo-aos/`、`~/aos9/persist/alt/repo-aos/`（12-12 建）；成本帳放這裡，不進 git。
- 範本夾在 `~/aos9/run/src/`：`repo-aos`（＝`src/kernel`）、`main`（＝`src/eca-claude`，筆記路徑改成 `wf/ws/main/notes.md`）；alt 的範本在 `~/aos9/run/src-alt/main`（筆記 `wf/ws/alt/notes.md`），董事長信箱的在 `~/aos9/run/src-user/main`；名字就是掛上去的 id。換 `~/aos9/home` 版本時 `main` 那份的 `agent/`、`eca/` 是抄來的，不會跟著新版走，要重抄。
- 公司 cwd 現在就是 `~/repo/aos`（第 8 節第 1 題原本定的「`~/aos9/run/<公司>/` 底下另開一夾」隨 `co-*` 一起拿掉了）；交棒單放哪等真的要交棒再定。repo 副本不開。
- 下面第 2 節差異表、第 8 節狀態表裡跟這一節不合的，以這一節為準。

## 1. 公司是什麼、誰是誰

| 角色 | 是誰 | 來源 |
|---|---|---|
| 老闆 | 使用者。交任務、給額度、排誰改 repo；方向由他拍板 | 429、430；鐵律 5 |
| 公司裡的人 | 一個 agent，之後再加人。現在兩間各一個：`repo-aos` 底下的 eca `main`，見第 0 節（12-12 對齊現況，第 438 段） | 429、428、433、434 |
| 公司外的保險 | main、alt 兩隻 `eca-claude`；更外一層是 aos 外的 claude session（432「我開了個aos體系外的claude session」，已開） | 428、432 |
| 什麼時候找保險 | 公司出事時老闆去找，公司自己不找 | 428 |

公司不能自己做的：push（例外是每天那一次）、刪除、對外送出，這些要他本人說；方向題交給他定（鐵律 2、5；`wf/workflows/common/user.md`）。

## 2. 三塊地方

| 地方 | 放什麼 | 來源 |
|---|---|---|
| 本體 | kernel、agent 的狀態、log、信 | 428：`~/aos9/run` |
| 資產庫 | 成本帳等公司自己的東西：`~/aos9/persist/<main 或 alt>/repo-aos/`（440）；筆記、交棒單在 repo 的 `wf/ws/` | 428；440 |
| 工作地方 | 產品，也就是 `~/repo/aos`（現在不開副本，見第 0 節；Q5 定「隨意」，432） | 428：寫在手冊裡 |

原本說公司有自己的 cwd、repo 像外接硬碟（428）；現在 cwd 就是 `~/repo/aos`（437「你和alt/main，工作目錄都在~/repo/aos」；12-12 對齊現況，見第 0 節）。

| | main | alt | cmain | calt |
|---|---|---|---|---|
| 機器 | 家機 | 家機 | 公司 WSL | 公司 WSL |
| 本體 | kernel `~/aos9/run/main` 底下的 kernel `repo-aos`（`~/aos9/run/main/kernel/procs/repo-aos`，433） | `~/aos9/run/alt/kernel/procs/repo-aos`（434） | 待填 | 待填 |
| 帳號 | `~/.claude`（沒有 `main.env`，用預設，實測） | `~/.claude-alt`（`alt.env`，實測） | 待填 | 待填 |
| 公司 cwd | `~/repo/aos`（437） | 同左 | 待填 | 待填 |
| 每天 push | 23:00 | 23:00 | 17:00 前 | 17:00 前 |
| 起停 | `aos9-up`／`aos9-down` | 同左 | 待填 | 待填 |

起停是整台一起：`aos9-up` 起 `main`，再替每個 `run/<名>.env` 各起一個 kernel；`aos9-down` 讓每個 kernel 停下，agent 睡著，下次 up 時醒來。單獨起停一間沒有現成的指令（兩支的檔頭）。

## 3. 接任務：任務單要有的欄

| 欄 | 寫什麼 | 來源 |
|---|---|---|
| 做什麼 | 一件事 | 〔補〕 |
| Done when | 看得到的完成條件 | 〔補〕，照 repo 慣例 |
| 額度 | 哪個帳號、五小時或每週的百分之幾，例如「`~/.claude` 每週的 60%」 | 430 |
| 機器資源 | cpu／mem／網路上限；沒寫就照現行：重運算 `nice -n 19`、80% 是上限、並行 build ≤ 2 | 428；預設見 `wf/workflows/resources.md:49`、`:58` |
| 可以問人 | 幾次、什麼情況；沒寫就只有方向題、刪除、對外送出、撞檔解不了才問 | 〔補〕，依鐵律 2、5 與 430 |
| 範圍與起點 | 能改哪些檔（排除法）、從哪個 commit 起、上一棒是誰 | 〔補〕，參考 skyrim `wf/org/letters.md` |

機器資源的上限靠公司自己守；aos9 的 kernel 能不能擋，本稿沒查。

## 4. 成本怎麼記

每個任務記一行，記在資產庫的 `~/aos9/persist/<main 或 alt>/repo-aos/ledger.json`（440；12-12 兩份都已建，檔裡的欄名是英文，對照與填法見[財務帽子](hats/finance.md)）：

| 任務 | 帳號 | 開工時 5h%／週% | 收工時 5h%／週% | 用掉 | 給的額度 | 問人幾次 | 撞檔（自己解／問人） | 回報字數 |
|---|---|---|---|---|---|---|---|---|

- 額度只記不擋，要擋自己設 hook（定案：12-07 第 160 段，`thinking/2026-12/07/llm-kernel調查-1207/05-第158到161段定案.md:19`）。
- 額度快用完：停下來告訴他，不自己換帳號（定案：`wf/workflows/common/user/01-說話授權與記憶.md`「額度緊時」；套到公司額度上是〔補〕）。
- 額度不換算成 token 或金額（430）。

### 「已用百分之幾」現在怎麼看（12-12 查的結果）

| 法子 | 結果 |
|---|---|
| Claude Code 的 `/usage` | 人在畫面上打，看得到五小時與每週的百分比；agent 用 `proto9/experiments/agent-1207/eca-usage` 對一隻畫面開著、閒著的 eca 打 `/usage` 讀得出來（12-12 10:45 做好，真機讀到週 88%／83%；還沒裝進 `~/aos9/home`；用法見[財務帽子](hats/finance.md)） |
| status line 的 `rate_limits` | Claude Code 2.1.80 起，status line 腳本收到 `five_hour`、`seven_day` 的 `used_percentage` 與 `resets_at`（本機 2.1.346 的 changelog）。兩個帳號都沒設 status line（實測），**這條路量不到**；Q4 已改走 `/usage`、不設 status line（431） |
| `aos req <agent> agent tokens` | 對 `eca-claude` 回 `(2 calls without usage)`（實測）：看不到 Claude Code 的用量 |
| 11-14 電表原型 | 讀 `~/.claude*/projects` 的紀錄、按 cwd 算 token，不是百分比；腳本夾 `~/code/llmk2-1114/meter/` 已不在（實測）。原本想等公司有自己的 cwd 後拿它分出哪間用的；現在兩間 cwd 都是 `~/repo/aos`（437），這條用不上 |

坑：百分比是整個帳號的。11-14 量過主帳號約 62% 用在 aos 外（`thinking/2026-11/14/llmk2-1114/06-Claude電表原型.md`）；同帳號同時有別的 session 在跑，也會算到公司頭上。

### 人的成本

- **問人幾次**：數得到，每寄出一題就記一次。問人是成本（430）。
- **人讀回報要多久**：**量不到**。先記字數代替，字數換分鐘沒有根據（Q6）。

## 5. 輪流改 repo

盡量輪流改，不同時改（429）。

**交棒**〔補〕

- 輪到誰：老闆說了才算（本稿對 429「我會盡量讓大家輪流改」的讀法）。
- 開工前：讀上一棒的交棒單、拿到最新的 `main`（怎麼拿看 Q5）、確認沒有別人沒放掉的 claim。
- 收工時：經 commit-request 全部交進 `main`、放掉 claim、寫交棒單放到下一間拿得到的地方（Q7）。
- 交棒單：誰交給誰、時間（`date` 看到的）、交出時 `main` 的 commit、做完與沒做完的、改過哪些檔、這次成本帳那一行。

**副本選法對交棒步驟的影響**（Q5 他定「隨意」，432；現在不開副本、共用 `~/repo/aos`，見第 0 節；下表留著對照）

| 選法 | 開工前多做的 | 收工時多做的 | 家機和公司 WSL 之間交棒 |
|---|---|---|---|
| 不開副本，共用 `~/repo/aos`（現況） | 沒有 | 沒有 | 只能經 origin，綁每天的 push |
| 各一份副本，經本機中繼（調查 E） | 從中繼拿 | 送進中繼 | 中繼每晚推 origin，要指定誰推 |
| 各一份副本，經 origin | pull | push：每次交棒都 push，超出常設授權，要他另外授權 | 同左 |
| git worktree（調查 D） | — | — | 要先改「不開 worktree」那條定案 |

公司那台只能經 origin（調查 §3），所以照現行授權，家機與公司之間一天最多交棒一次，跟著 push 時間走（本稿的推論）。

**撞檔**：公司先自己解，解不了才問人（430）。下面的步驟是〔補〕：

1. 停下，不蓋掉別人的東西。
2. 生成物（`_index.json`、`wf/knowledge/code-map/`）：重跑 `index_gen.py`（調查 §3）。
3. 不同檔或同檔不同段：git 自己合，合完自己驗。
4. 同一段：看兩邊 commit 訊息與交棒單，判斷得出來就合，記「自己解 1 次」。
5. 判斷不出來：照第 6 節寫給人——一句結論、哪個檔哪幾行、兩邊各要什麼、選項與後果、推薦。記「問人 1 次」。

不刪對方的成果，刪除要他本人說（鐵律 2）。rebase 還是 merge 見 Q5。共用一棵時，撞檔會變成 claim 被擋，先等、不搶〔補〕。

## 6. 回報給人

照 `user.md`：先結論、短、大白話；問「要不要」附判準與後果。為了省他的注意力，細節寫進檔、回報只給路徑。樣子〔補〕：

```
結論：X 做完了（或：卡在 Y）。
用了：~/.claude 每週 +12%（給的是 60%）；問你 0 次。
要你定的：（沒有就不寫這行）
細節：<檔案路徑>
```

## 7. 從一人公司變多人時，要跟著改的節

第 1 節（有誰、誰對老闆）、第 3 節（任務與額度怎麼往下分）、第 4 節（帳按人還是按公司記）、第 5 節（公司內也要輪流或分範圍；部門副本，428）、第 6 節（誰回報）。

## 8. 要他拍板的

**他 12-12 第 431 段答了**：「都按照推薦。公司問我這塊等之後慢慢說...一開始就是有一個窗口eca，我就open，然後就跟他說話。然後已用額度這塊，通常是開一個空的eca，啥都不做，就是想量的時候給他下/usage，這塊可以做，就是弄一個，然後吃他的stdout，解析額度這個。」

| 題 | 現在的狀態 |
|---|---|
| Q1 | **定：a**，公司 cwd 放 `~/aos9/run/<公司>/` 底下另開一夾（後來被第 0 節取代：cwd 現在是 `~/repo/aos`） |
| Q2 | **定：成員和保險放不同 kernel**（432「成員和保險確實要放不同kernel。」）；現在成員在 `repo-aos` 這個 kernel 裡，見第 0 節（12-12 對齊現況，第 438 段） |
| Q3 | **定：a**，開工到收工漲了幾個百分點，各窗加起來算 |
| Q4 | **改成他講的做法**：開一個空的 eca，要量時對它下 `/usage`、解析畫面上的字；不設 status line、不改帳號設定。工具做好了：`proto9/experiments/agent-1207/eca-usage`（12-12 10:45，還沒裝進 `~/aos9/home`；用法見[財務帽子](hats/finance.md)）（頂層 12-12 試過：空的 Claude Code 下 `/usage` 抓得到「Current week … N% used」與重置時間） |
| Q5 | **定：隨意**（432「repo副本這塊就隨意。」）；現在不開副本、共用 `~/repo/aos`，見第 0 節（12-12 對齊現況，第 438 段） |
| Q6 | **定：a**，只記回報字數 |
| Q7 | **定：a**，交棒單放 repo 的 `wf/ws/<公司>/` |
| Q8 | **定：a**，手冊正本先放 repo 的 `wf/` 一份共用 |
| Q9 | **定了（12-12 第 439 段）**：專區退場，問他就當場問或由窗口寄他的信箱，見表下「Q9 定了」（原本 431 是「之後再說」） |

下面是原來的題目表，留著對照。

| 題 | 選項 | 後果 | 推薦與判準 |
|---|---|---|---|
| Q1 公司 cwd 放哪 | a `~/aos9/run/<公司>/` 底下另開一夾；b 另開 `~/<某夾>/<公司>/`；c 先維持 `~/repo/aos` | a、b：每個帳號第一次開要答一次 Claude Code 信任，舊對話 `--resume` 找不到（調查 §4）；c 跟 428 不合 | a（資產庫先跟本體一起，428） |
| Q2 成員怎麼起 | a 公司 kernel 底下另起一隻 `eca-claude`，用公司 cwd 與這間的帳號；b 同 a，保險另放一個 kernel | a：kernel 掛了或 `aos9-down`，成員和保險一起倒；b 多一個 `.env` | 「公司出事」含 kernel 掛掉就 b，否則 a |
| Q3「每週的 60%」怎麼算 | a 開工到收工，帳號的已用百分比最多漲 60 個百分點；b 開工時剩下的 60% | 另有一問：五小時窗在途中重置時，各窗加起來算，還是每窗各算 | a，各窗加起來算 |
| Q4 要不要設 status line 腳本量百分比 | a 設，寫進檔（改兩個帳號的設定）；b 不設，人看 `/usage` 再告訴公司；c 先不量 | a 量的是整個帳號，畫面有更新才寫；b 每次花他的注意力 | a |
| Q5 副本與同步 | [調查](../ws/eca-aos/公司repo副本-調查-1212.md)檔尾四題：副本種類、origin 或本機中繼、`dev-env.md:37` 改不改、誰解衝突與 rebase 或 merge | 對交棒的影響見第 5 節；rebase 會改掉未送出 commit 的編號，merge 讓歷史分岔 | 不推薦，照調查 |
| Q6 人讀回報的時間怎麼記 | a 只記字數；b 他偶爾報幾分鐘；c 不記 | a 換不成分鐘；b 花他一點注意力 | a |
| Q7 交棒單放哪 | a repo 的 `wf/ws/<公司>/`；b 資產庫；c aos 信 | a 跟 git 走，換機也收得到；b、c 只有同台看得到 | a |
| Q8 手冊正本放哪 | a repo 的 `wf/` 一份共用；b 各資產庫一份 | a 換機自動同步，但產品 repo 裡放了公司的東西；b 四份要各自對齊 | 先用 a 過渡 |
| Q9 公司問人走哪條 | a 寄信給他（他 12-09 第 251 段：「沒有使用者專區了，我重新強調。對，就是把人類當普通agent」——但 aos9 裡「人」這個 agent 的信箱在哪還沒有）；b 寫進 repo 的 `wf/user`；c 只在他開的畫面上回 | a 要先有人的信箱；b 跟 git 走、他要自己去看；c 他不在畫面上就等 | 不推薦，等他定（頂層改：原稿推薦寄 proto8 的專區，跟第 251 段不合） |

**Q9 定了（12-12 第 439 段）**：使用者專區退場；他的信箱是 `~/aos9/run/user/kernel/procs/main`（kernel `~/aos9/run/user` 底下的 `main`，背後是他本人、沒有模型，純寄信用）。公司問他：他在畫面上就當場問，不在就寄信到那裡；只有兩個窗口 main/main、alt/main 可以寄給這個信箱，從這個信箱寄出的信算他本人授權（12-12 對齊現況，第 440 段）。

## 9. skyrim 那邊現成、可以對照的（頂層補，出處見 [skyrim 調查](../ws/eca-aos/skyrim成本與體制-調查-1212.md)）

只列對應，搬不搬他定。路徑從 `~/repo/moddings/skyrim/` 算。

| 這份手冊的哪裡 | skyrim 的做法 | 出處 |
|---|---|---|
| 第 2 節四間差異表 | 「一個組織、兩個場地」，兩地的差別只寫在一個檔；路徑寫代號不寫絕對路徑 | `wf/org/sites.md`（`:40`） |
| 第 3 節「可以問人」 | 只經一個窗口；一封信最多 7 題；給他看的頁一頁最多 8 KB、清單最多 5 條 | `wf/org/decisions.md:39`、`wf/org/lead/README.md:15` |
| 第 3 節額度 | 沒有按任務給百分比的先例；有的是「哪種模型貴、派誰」的分級表，與人數上限由他給、往下不倍增 | `agentctl/docs/team-model.md:45`～`:70` |
| 第 3 節機器資源 | CPU 八成是上限、記憶體上限 6G、公司網路節制 | 調查第 1 節 |
| 第 4 節什麼時候用額度 | 他的話：「台灣白天時間使用AI，能避開美國高峰時間，所以能在公司做的就盡量做。」 | `wf/org/decisions-2026-11b.md:63` |
| 第 5 節交棒 | 兩地照星期輪流；開場 `pull --ff-only`；公司做不了的寫「回家單」；家 23:00／公司 16:50 統一推。兩邊同時改了怎麼解，那邊沒寫 | `wf/org/sites.md:78`～`:87` |
