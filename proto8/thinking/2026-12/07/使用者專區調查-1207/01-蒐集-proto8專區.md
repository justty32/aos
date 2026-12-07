這檔是 proto8「使用者專區」現況的蒐集：信放哪、怎麼寄、人怎麼看與回、怎麼驗、agent 怎麼等、哪些地方對人特別處理，供 proto9 使用者專區（人喬裝成 agent 混進群）的條文參考。

蒐集日 2026-12-07，只讀不改。路徑縮寫：`F=proto8/frontend`、`Z=proto8/frontend/aos-user/zone.py`、`K=proto8/knowledge/aos`。前端部署面已有人蒐過，這裡只引用不重做：`proto8/thinking/2026-12/07/proto8搬proto9調查-1207/01-蒐集-前端與部署.md`（下稱「前蒐」，§2.2 專區、§99-100 wf 依賴）。

## 1. 一句話總覽

專區 = 一個「給人用的 aos 信箱」：`~/.aos/user/mailbox/` 版面跟一般 aos-post 信箱一樣，agent 用 `aos-user send`（或工具 `user_send`）把「只有人能決定／能做」的信寄進去；人用 `aos-user` CLI 或網頁列、看、答；答案是一封**普通信**寄回寄件人自己的 mailbox（`in_reply_to` 指原信），寄件人用 `aos-user verify` 驗這封信真的出自專區。人不是 agent，沒有 daemon 表上的一列、沒有 stack、不跑 FSM；專區是掛在 agent 世界旁邊的一個特例。

## 2. 儲存版面（實機 `~/.aos/user/` 看過）

| 路徑 | 內容 | 備註 |
|---|---|---|
| `mailbox/{tmp,new,cur}/` | 待辦信，每封一個資料夾，資料夾內 `letter.json` | `new/`＝沒看過；`show` 後搬 `cur/`（`F/aos-user/README.md` 子命令表 show） |
| `done/<年-月>/<信名>/` | 已回的信：`letter.json`（原信）＋`reply.json`（回信副本＋`sent_as`、`sent_to`） | 驗回信的依據；實機有 `done/2026-11/` 多封 |
| `rejected/<信名>/` | 不合規矩被退的信＋`reason.txt` | 要 `tick` 才會產生；`tick` 先不裝，實機是空的 |
| `drafts/<信名>.json` | 答到一半或寄不出去的答案 | 實機空 |
| `door.json` | 門牌：`door:"user-door/1"`、`who:"the user (a human), not an agent"`、規則清單、`mode`（normal／away）、`announce{text,at,until}` | agent 寫信前該讀；人用 `announce` 改 |
| `schema/letter.json` | JSON Schema（`$id: user-zone/1/letter`） | 建專區時由 `init` 寫出；schema 本體其實內嵌在 `zone.py`，檔是副本（前蒐也沒追到來源，我確認 `check_letter` 在 `Z:203` 是真正的驗證，檔只是給人看） |
| `config.json` | `port 8766`、`notify`、`quiet_hours`、`max_per_hour 10`、`remind_hours 24` | |
| `log.jsonl` | 一行一事件：`init／seen／answered／replied／ok／checked／rejected／notified／reminded／reply_failed` | 實機只有 `init、seen、answered、ok` 幾種 |
| `web/token` | 網頁 CSRF token，0600 | |

專區位置：`--zone` ＞ `$AOS_USER_ZONE` ＞ `~/.aos/user`（`Z:39`、README `where`）。一個 Linux 帳號一台機器一份、不進 git。

## 3. 信的格式

信封是 aos-post 的一般信：`{sender, sent_at, sent_at_cycles, reply_to, in_reply_to?, body}`。專區的欄位全在 `body`，`body.zone == "user-zone/1"`（`Z:20`）。實機樣本：`~/.aos/user/done/2026-11/01795412855625216943.823276.2083748/letter.json`。

**寄去專區（agent → 人）**

| 欄位 | 說明 |
|---|---|
| 必填 | `zone kind from to("user") status title what host` |
| `kind` 五種 | `decide`（有選項的題）、`verify`（請在真機試，要 `done_when`）、`trial`（玩玩看說感覺）、`chore`（只有人能做的雜事，要 `done_when`）、`fyi`（告知，通常不回） |
| `status` | 除 fyi 外一律 `NEEDS-USER`；fyi 只能 `DONE／FAILED／BLOCKED`（`Z:203-225`） |
| decide 的 `questions[]` | 1～7 題；每題 `id question eli5 options[≥2]{key,label,consequence?} recommend why? details? source_path?`；`id` 1～16 字元、`key` 1～8 英數字 |
| 選填 | `urgent`、`deadline`（日期＝當天結束，或本地時間）、`default_if_silent`（要有 deadline、不可配 `risk:irreversible`）、`risk`（normal／irreversible＝push、刪、對外送）、`dedupe_key`（兩隻 agent 問同題只顯示一次、兩邊都收到答案）、`origin`（轉傳時原問者） |
| 舊格式 | 沒 `zone` 鍵的信（`mailbox_send` 寄、`status NEEDS-USER`、`decide` 一段文字）照收，人看到標「舊格式」、用 `reply` 一段話回（`K/user_zone.md` How to send） |

`aos-user send` 補 `zone／from（stack 名）／to／status／host／回信地址`；回信地址 ＝ `--reply-to` 或 `$AOS_STACK/mailbox`（`Z:353`；11-23 起回信地址是自己 stack 的 mailbox 還沒建時會替他 `aos-post init`，`Z:338`）。寄之前照 schema 驗，不合 `SchemaBad`、不寄。

**回給 agent（人 → agent）** 用 `aos-post send --in-reply-to <原信名> <原信 reply_to>` 寄出，寄件人身分＝專區（`_sender_env`：`AOS_STACK` 設成專區、拿掉 `AOS_WS／AOS_CF／AOS_CLOCK`，`Z:607`）。body（`Z:639-693`）：

- 八個標準欄 `from:"user" to status:"DONE" title:"Re: …" what outputs not_done decide`（讓它看起來像普通 agent 的 DONE 信）
- 專區欄：`zone answers[{id,answer,differs,comment?}] answer_line note text via(cli|web) answered_at host letter_hash reply_id auth{level:1,check}`
- `answer` 可為 `other`（人自己的話在 `comment` 或 `note`）；`differs`＝沒選推薦；`*` 記號＝不照推薦。

## 4. 完整流程

```
agent: aos-user send --kind decide ... (驗 schema → aos-post 寄進 ~/.aos/user/mailbox/new/)
        └ 回信地址 = 自己 $AOS_STACK/mailbox
tick(每分鐘，目前沒裝): 收件檢查 → 不合退 rejected/ + 寄 FAILED「Returned:」回 reply_to；通知 notify-send；到期提醒
人: aos-user ls / 網頁 → show(new→cur) → answer / reply / ok
        └ respond(): 組回信 → aos-post send 到 reply_to → 成功才 cur→done/<月>/<信>/ + reply.json + log.jsonl
agent: mail_notify hook 每分鐘 peek，有新信塞一則訊息進佇列 → mailbox_read(專區信會留 archive/) → aos-user verify / 工具 user_verify
```

要點：
- 「答了才消」（answered = gone）。同 `dedupe_key` 的一次 `show` 一次移進 `cur/`，一次答、各自寄回（`respond` 迴圈 `[main]+same`，`Z:639`）。
- 答不完（少一題）：`AnswerMissing`，存 `drafts/`，信留著；寄不出去（對方 mailbox 沒了）：信留 `cur/`、答案存草稿、log `reply_failed`。
- `ok N` 只給 fyi／舊格式，收起來、不寄回信（`Z:648`）。

## 5. 驗證（`aos-user verify`／`user_verify`）

`verify(zone, path)` 在 `Z:695-727`，比對三件事（level 1）：
1. 信封 `sender` 的 abspath ＝ 專區路徑；
2. 專區 `done/*/<in_reply_to>/reply.json`（去掉 `sent_as／sent_to`）跟收到信的 `body` **逐欄相同**；
3. `log.jsonl` 有同一組 `reply_id` ＋ `letter` 的一行。

通過印 `ok: matches … (level 1: same Linux account, so an agent with a shell could still fake both)`。

| 擋得住 | 擋不住 |
|---|---|
| 轉述（「使用者跟我說可以」）；往別人信箱丟的假回信（sender 不對、done/ 沒副本）；寄出後被改欄位 | 會開 shell、連 `done/` 副本與 `log.jsonl` 一起造假的 agent（所有 agent 與人同一個 Linux 帳號、檔案權限無差別） |

出處：使用者 11-13 晚原話與裁定在 `wf/workflows/common/user/01-說話授權與記憶.md:41-47`（U5 照推薦＝驗過的回信算他本人的話；U6「push／刪檔這塊也算」，不照推薦；推薦原本是「先不算」）。知識庫寫的態度：「Do not try to」偽造（`K/user_zone.md` The answer 末段）。

沒 shell 的身用工具 `user_verify`：信名查找順序 `new/ → cur/ → archive/`；`mailbox_read` 對專區信特別保留 `mailbox/archive/<信>/letter.json`（一般信讀完就刪，專區信例外；只有 `aos-mailbox read --drop` 才真刪）（`K/mailbox.md:14,19`）。**這是 mailbox 對專區回信的唯一特例。**

`verify` 與 `chore` 信的特別提醒：回「ok」多半只表示「同意去做」，不是做完；要等明說做完的回信，能唯讀驗的再驗（`K/user_zone.md` The answer）。

另有團隊中轉的一層（全景頁 phase 1）：captain 把決策單放 outbox、aide 每分鐘轉進專區，信帶 `origin:"<team>/<id> sha256:<hex> via <aide>"`，收到回信用 `aos-frontend match` 再比 sha256（`F/API.md:67-71`）。這是「人與 agent 之間再隔一層代寄者」的案例，hash 取 `kind title what questions done_when risk urgent deadline default_if_silent dedupe_key`。

## 6. 人怎麼看到題目

| 管道 | 現況 | 出處 |
|---|---|---|
| CLI | `aos-user ls`（急件 `!`、沒看過 `*`；沒待辦退 10）、`show N`、`ls --json`、`ls --done`、`ls --rejected` | README「你最常用的」 |
| 專區小網頁 | `aos-user serve`，`127.0.0.1:8766`；`GET / /l/<信> /done /door /api/ls`，POST 答信、公告；每題可留言；待辦頁頂端提醒公告 | `F/aos-user/web.py:264-312` |
| 全景頁 `aos-frontend serve` | `127.0.0.1:8767`（舊頁）／8768（v2）；`GET /api/asks` 列專區待答、`POST /api/answer {letter,do:answer|reply|ok,answers,note}`；後端直接 import `zone.py` 讀專區（唯讀）、答信則**跑 `aos-user answer/reply/ok` 子程序** | `F/API.md:28-40`、`F/bin/aos-frontend:1427`（do_answer）、`:531`（zone_letters） |
| 桌面通知 | `notify-send`，只帶標題與寄件人；`away` 模式或 `quiet_hours` 只報急件；靠 `tick`，**目前沒裝計時器、這台也沒 notify-send** | README 段 2；實機 `config.json` `notify:true` 但 tick 不在跑 |
| 手機 | 11-13 使用者裁：「先不考慮手機」；「先做網頁就好」「就先只考慮家裏這臺」 | `wf/.../01-說話授權與記憶.md:43` |

使用者日常多半看全景頁（`wf/public/user-zone-mail.md`：「使用者多半在看全景頁，寫得清楚的題幾分鐘內就回」）。三個入口（CLI／專區網頁／全景頁）全部匯到同一個 `zone.respond()`，所以回信格式一致，`via` 只記 `cli` 或 `web`。

## 7. agent 怎麼等

沒有阻塞呼叫、沒有同步 ask；是純非同步的「寄了就繼續」：

- 寄完拿到信名就結束這一步；`mail_notify` hook（stock 範本預設開，`on_clock` 每 60 秒）發現新信時塞一則 `[aos] new_mail: …` 進佇列，**不打斷當前回合**（`K/mailbox.md:43-65`）。專區的回信與普通信走同一條通知路。
- 慣例：「不在時有事要他裁」→ 只寄專區、不另外問、不催；那一題等他答，**不先照自己的推薦做**，不靠那題的工作照做（`01-說話授權與記憶.md:74`，原話 11-07）。
- 等很久沒回：先讀 `aos-user announce`／`aos-user door`（人貼的「睡午覺，一小時後回來」）；公告說不在就繼續等，**不重寄、不催**（`K/user_zone.md` The announcement；`wf/public/user-zone-mail.md`）。**沒有任何東西在公告上線時通知 agent，只能自己去讀。**
- `default_if_silent` + `deadline`：寄件人自己約定「到期沒回我就照 X 做、人事後可撤」；專區只記載、不代執行；`irreversible` 不准用。
- 實測的等待上限：沒有逾時機制；`aos-user tick` 的到期提醒是提醒「人」，不是通知 agent。

## 8. 誰能寄、人還能做什麼

**誰能寄**：任何能跑 `aos-user send` 的 agent（claude／codex 身、wf 隊伍；`--from` 可自填）；沒 shell 的 agent-fsm／eca 用 aos 工具 `user_send`（預設**不掛**，要用自己 `self_tools add`）。權限上**沒有**身分驗證：信封 `sender` 是 aos-post 從寄件端 `AOS_STACK` 算的，`body.from` 是自填；同一 Linux 帳號，誰都能直接寫 `mailbox/new/`。

**限制**（都靠 `tick`，目前不裝）：每寄件人每小時 10 封（用信封 `sender`，退不到 `body.from`）、schema 檢查退信、到期提醒。沒 tick 時：題目照樣寄得進、上全景頁，少的就是這三樣（README 段 2、`user_zone.md`）。

**守門 hook `user_zone_guard`**（eca 身可掛，預設不掛）：`before_tool` 事件，aos 工具的字串參數像路徑、落在專區但不在 `mailbox/` 底下、工具名不是唯讀（`*_get/_ls/_len/_search/_peek/_view`、`peek_*`）→ 退 10 擋。自述「只是紀律、不是保證」：只看得到 aos 工具，擋不到 CLI 自己的 Bash／Write（`py/tools/agent/user_zone_guard/_entry:1-8`）。`K/user_zone.md`：「Never read the zone with `aos-mailbox read` / `mailbox_read`: they delete letters. Never write … except by sending a letter」——整個專區的隔離靠規矩與 hook，沒有權限。

**人除了答還能做什麼**

| 動作 | 管道 | 怎麼做 |
|---|---|---|
| 公告給所有 agent | `aos-user announce TEXT [--until|--for]`／網頁「門上公告」 | 寫 `door.json` 的 `announce`；一次一則；過期當沒有；agent 只讀不寫 |
| 切出門模式 | `aos-user door --mode away` | `door.json.mode`；只影響通知（只報急件）；對 agent 的語意只在公告與 wf 慣例 |
| 對某 agent 說一句 | 全景頁 `POST /api/say {name,text}`＝`aos-agent say -t <name> --from user-via-view`，內文前綴 `[使用者經全景頁]` ＋回覆方式 | `F/bin/aos-frontend:78,1477-1489` |
| 對某 agent 寄一封結構化信 | 全景頁 `POST /api/mail {name,status,title,what}`：from `user`、`reply_to`＝全景頁中轉信箱 `~/.aos/view/mailbox`，回信顯示在 `/api/thread` | `F/API.md:44-50`、`:1965` |
| 下「董事長令」 | `POST /api/order {kind: expand|hire|power,target,…}`：寄一封 REQUEST 信給接令者，頁面**不自己改樹**；沒有 stop／rm／push／start 端點，「by design」 | `F/API.md` Chairman's orders |
| 斜線指令、compact | `POST /api/slash`、`/api/compact`（`do_slash`:1519） | 同檔 |
| 進度看板 | `/api/board`：桌面看板 11-14 已停用；問題改進專區（`01-說話授權與記憶.md:74,83`） | |

**人發起工作**：專區本身**不能**發起——它只收信、不寄新工作。人想指派 agent 做事走的是**全景頁**的 say／mail／order（另一個程式、另一套信格式 `view/1`），或在 CLI 前面（Claude Code）直接說話。專區跟「發任務」是兩個互不相通的面。

## 9. 授權（為什麼專區重要）

AGENTS.md 鐵律 2：push、刪檔、對外送出要使用者授權。使用者 11-13 裁定：**經專區回信、`aos-user verify` 通過**，算他本人的話，連 push／刪檔也算（`01-說話授權與記憶.md:41-47`）。wf 用法：

- `wf/workflows/dispatch/aos-teams.md:36-45`：問使用者寄專區；回信 `mailbox_read` → `aos-user verify <archive 夾>` → 看到 `ok: matches` 才算數；「push、刪檔的授權一定要驗」。
- `wf/public/user-zone-mail.md`：寄信寫法、題目寫法、回信驗過再轉給線，轉的時候附兩個信名（題目與回信）。
- `wf/workflows/common/rules-card.md:24`、`common/user.md:14`：「問他的題目寄使用者專區」，不在時不另外問、不催。

## 10. 對人特別處理的地方（跟 agent 對 agent 的 mailbox 比）

| 項目 | 專區 | 一般 agent mailbox | 備註／痛點 |
|---|---|---|---|
| 收件人身分 | `to:"user"`，不在 daemon 表、無 stack、無 hook | `to:` agent 名；有 stack、`mail_notify` | 人靠自己看，沒有 `mail_notify` 類的主動推；靠 `tick` 發 notify-send（沒裝） |
| 寄之前驗格式 | `aos-user send` 照 schema 驗，`SchemaBad` | `mailbox_send` 只驗六個 status 字 | 專區多了 kind、questions、風險欄 |
| 讀信 | `show` 搬 `cur/`；答才搬 `done/` | `mailbox_read` 讀完刪（或 `keep`） | 專區是「答了才消」；一般信是「讀了就消」 |
| 回信 | 專一 reply 結構（`answers`、`answer_line`…）＋雙副本（`done/` ＋ `log`） | 隨便寫 DONE／BLOCKED 信 | 回信偽裝成一封普通 `from:user status:DONE` 信，agent 端不用特判（這點跟「喬裝」同方向） |
| 收信方保留回信 | `mailbox_read` 對專區回信例外保留 `archive/` | 讀完刪 | **唯一的 mailbox 特例**，只為了 `user_verify` 事後可驗 |
| 驗證 | `aos-user verify`＋`user_verify` 工具 | 沒有 | 驗證靠對照「專區自己的存檔」，不是簽章；L1 擋不到同帳號造假 |
| 限速／退信 | 每寄件人每小時 10 封、退信、到期提醒 | 無 | 都在 `tick`，現況沒裝 |
| 優先序 | `urgent`、`deadline`、`risk`、`dedupe_key` | 無（status 六字） | 給人排序用 |
| 工具 | `user_send／user_verify` 預設不掛；shell 身用 `aos-user` | `mailbox_*` 預設有 | 沒 shell 的 agent 要先被「加工具」才寄得到 |
| 專區「地址」 | `~/.aos/user/mailbox`（絕對路徑，要知道 `$HOME`） | 靠 daemon 表名（`to: bob`） | 寄專區沒有名字可寫，要記路徑或用 `aos-user` 包裝 |
| 保護 | 靠規矩＋`user_zone_guard`；一個 Linux 帳號 | 無 | 沒有真隔離 |

對人的特判總數不多，但**散在四處**：`aos-user`（寄與答）、`mailbox_read` 的 archive 例外、`mail_notify`/`tick` 兩套通知路、全景頁另一套 `view/1` 中轉信箱。

## 11. 網頁安全

只綁 `127.0.0.1`；Host 只收 `127.0.0.1:埠／localhost:埠`；POST 要表單 token 與 cookie token 都等於 `web/token`；有 `Origin` 要是本機。全景頁另有 `X-View-Token` ＋ cookie `aosview` ＋ Origin 檢查（`F/API.md:8-15`）。README 自述：同帳號的 agent 一樣連得到，「網頁回的不比指令列回的更可信」。

## 12. 對 proto9 設計有用的觀察

**該保留**
1. **答案是一封普通信**，寄到寄件人自己的 mailbox，`in_reply_to` 指原信，`from:user status:DONE`。agent 端不必知道對方是人——正好是「喬裝」的現成雛形，proto9 要延續。
2. **非同步、不阻塞**：寄了就走，回信由一般的新信通知帶回來；等的人看公告、不催。proto9 的人當成「很慢的 agent」即可。
3. **每題附推薦與 eli5、`differs` 標記、`other` 自由答、每題留言**：使用者實際使用裁定過的格式，11-23 還加了留言；題目品質規矩（結論第一句、後果寫清誰動手）在 wf 已成熟。
4. **三處共用一個 `respond()`**（CLI／專區網頁／全景頁），回信格式只有一種。
5. **`letter_hash` ＋ `reply_id` ＋ 雙副本 ＋ log** 的驗證骨架，以及「驗過才算授權」的條文；以及誠實承認 L1 擋不住同帳號造假（寫進條文、不假裝安全）。
6. **公告（`announce`）**：人對全體 agent 的一則廣播，帶 `until`、過期當沒有；解了「沒回信是睡著還是壞了」。
7. **`dedupe_key`**：兩隻問同題只問一次、兩邊都收到。
8. **`default_if_silent`＋`irreversible` 禁用**：把「人沒空時 agent 自己的預設」變成信裡的明文。
9. `risk`、`urgent`、`deadline` 讓人排序，「專區只收只有人能決定的事，進度不放這裡」。

**痛點／特判，proto9 該設法消掉**
1. 人沒有 agent 身分：沒有 daemon 表一列、沒有 stack，所以 `from:user` 靠 `AOS_STACK=專區` 偽裝；寄專區要記絕對路徑 `~/.aos/user/mailbox`，不能寫 `to: user`（全景頁走另一個 `view/1` 中轉信箱就是為了繞這個）。
2. `mailbox_read` 對專區回信的 archive 例外——一般信沒有的特判，只為了 `user_verify` 事後可驗。
3. 驗證是「對照專區自己的存檔」，不是簽章；同一帳號下可偽造。條文層已認帳，但授權 push／刪檔是靠它——proto9 若有 per-proc 身分或檔案權限，這裡可以強化；沒有就只能維持 L1 並明說。
4. 通知兩套：`mail_notify`（agent 端 on_clock 輪詢）與 `tick`（人端 systemd 計時器、`notify-send`）；而 `tick` 現在沒裝，使用者其實靠「開著全景頁」。限速、退信、到期提醒都掛在 `tick`，沒裝就全無。
5. 「人發起工作」不在專區：專區只是 agent→人，人→agent 的 say／mail／order 住在全景頁，信格式與專區不同（`view/1`、`[使用者經全景頁]` 前綴、`from:user-via-view`），agent 收到的是兩種不同形狀的「人的話」。
6. `user_send／user_verify／user_zone_guard` 預設不掛，沒 shell 的 agent 先要被加工具；舊格式信（沒 `zone` 鍵）還要一直相容。
7. 錯誤與權限靠規矩：`mailbox_read` 讀專區會刪信、不准寫專區 `mailbox/` 以外——都只是文件上的 Never。
8. 實作大：`zone.py` 約 1376 行、`web.py` 21 KB、`aos-frontend` 3100 行，其中專區相關的只佔一部分；全景頁與專區互相 import（`load_zone` 用 `importlib` 讀 `zone.py`）。

## 13. 證據不足

- **`user_send` 的 README 不存在**：只看了 `_entry` 檔頭與 `_tooldef.json`，沒跑；工具實際在 agent-fsm 身上行為未驗。
- **`tick` 沒實機跑過**：只讀了 `zone.py:960` 開頭與 README，退信、通知、到期提醒的完整行為沒親眼看；實機 `rejected/` 空、`log.jsonl` 無 `checked／notified` 事件，可以佐證它沒在跑。
- **全景頁 v2 UI 怎麼顯示專區題目**：只確認 `ui/v2/src/model/inbox.ts` 等檔有 ask 相關字，沒讀出畫面流程；`API.md` 開頭說 ui/v1，與現況（v2）對不上（前蒐 §1 已記）。
- **`aos-user serve` 與全景頁的答信兩條路徑**如何不重複：全景頁呼叫 `aos-user answer` 子程序（`do_answer`），專區網頁自己 import `zone`；沒逐行比對兩處的權限檢查是否等價（前蒐 L137 同樣標為未查）。
- **`mail_notify` 對專區回信是否有特別字樣**：知識庫只說「與普通信同」，沒讀 hook 程式；僅有 `K/mailbox.md:43-65` 敘述。
- **使用者實際的使用頻率與習慣**：只看 `log.jsonl` 約 5 行（11-23／24）；難判斷長期負擔。「使用者多半在看全景頁」是 wf 文件的說法，沒有統計。
- **使用者 11-13 晚規劃文件 `proto8/thinking/2026-11/13/user-zone-plan*` 的完整決策理由**沒讀（只引用 wf 裡的摘要與原話）；如要追「為什麼是這樣」要另派。
- **「喬裝混進 agent 群」目前有多接近**：觀察 1 是我的推論，不是 proto8 文件的說法；proto8 文件沒用過這個框架。
