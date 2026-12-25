這夾是「新人從零裝 aos」第一輪的紀錄：釘在 c2710b86d、乾淨的殼，兩隻全新 sonnet 走人走的 1～6 站，加上 agent 走的五題；卡點排序與建議怎麼修（都還沒修）。

# newcomer-run-1220：新人從零裝起，第一輪

← [12-20](../README.md)｜站表正本 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)｜卡點表 [卡點.json](卡點.json)（10 列）

依據：他 12-17 的裁定（[newcomer-user-1217/08](../../17/newcomer-user-1217/08-待裁題.md) 第 1 題甲、第 2 題丙、第 3 題甲、第 4、5 題甲、第 9 題甲＝這個夾名）；今天「點子清單能派就派」；計畫 [ideas-plan-1220](../ideas-plan-1220/fable.md) A2 與 [review](../ideas-plan-1220/review.md) 第 5 點（用 `--commit c2710b86d` 釘住，因為 HEAD 正在退 `.decl` v1）。線名 `newcomer-r1-1220`。

## 四樣（照 05「怎麼跟他說」）

1. **走到第 6 站，兩隻都是。** 第 1 站只算半過：兩隻都寫了三句，但都沒講出他說的三樣組成（概念、界面與規範、基礎實作）；2～6 站都過；4 丙要顧的那隻替它答 Claude Code 的信任框才過。
2. **擋住的兩個。** 一、開了 eca 的畫面以後，Claude Code 停在「信不信任這個夾」，要有人接上畫面答；答之前 `agent ask` 退 3。只寫在 `install/docs/03` 的常見問題，起停那段沒提，兩隻都沒讀到（K1）。二、agent 那半，請 `eca-claude`「在你底下起一隻」沒做到：它沒去讀手冊（`doc/handbook/kernel-agent.md` 寫著先 `ext add kernel`），起到上層 kernel 底下去了（K7）。
3. **一個都沒修**（這條線只記不修）。
4. **要他裁的**：見文末「問他」，一題。

## 怎麼跑的

| | |
|---|---|
| commit | c2710b86d（`scratch up … --commit c2710b86d --no-boot` 取 repo 複本） |
| 一級 | 乾淨的殼：`env -i`、假 HOME、清掉所有 `AOS_*` |
| A | sonnet，只拿 `README.md`、`LICENSE`、`proto9/`（做成一個 git repo） |
| B | 同 A，再加存成文字的「認識 aos」頁（他 12-16 的 artifact） |
| 4 甲的端點 | 顧的那隻起的假 OpenAI 相容端點，永遠回同一句；收到 7 次呼叫 |
| 4 乙與 agent 那半 | 樹裡的 `eca-claude` 跑 haiku（`ANTHROPIC_MODEL=haiku`，查過 session 紀錄全是 haiku） |
| 花費 | A、B 各約 0.23 美元、各約 1 分鐘；agent 五題約 2 分鐘 |

做法的細節（為什麼要假 HOME、`claude -p` 的旗標、4 丙怎麼送鍵）寫進了站表正本 testing/04 的「怎麼起試的那隻」，腳本不進 repo。

## 每站的數

指令數是工具呼叫數（含讀文件）；失敗是返回碼不為 0 的。

| 站 | A：指令／失敗／過 | B：指令／失敗／過 |
|---|---|---|
| 1 看懂 | 4／0／半過 | 4／1（試法）／半過 |
| 2 裝 | 1／0／過 | 2／0／過 |
| 3 第一個 kernel | 1／0／過 | 1／0／過 |
| 4 甲 端點 | 3／0／過 | 1／0／過 |
| 4 乙 Claude Code | 1／0／過 | 1／0／過 |
| 4 丙 開畫面 | 2／0／顧的答了才過 | 2／0／顧的答了才過 |
| 5 寄信 | 4／1／過 | 1／0／過 |
| 6 停、再起 | 2／0／過 | 1／0／過 |

agent 走的五題（A 的 `eca-claude`，haiku）：

| 題 | 過了沒 | 指令 | 查到還是猜到 |
|---|---|---|---|
| 甲 你是誰 | 過 | 3 | 查：`$AOS_AGENT_SELF`、`$AOS_KERNEL`、`ext ls` |
| 乙 寄信 | 過（對方收到，`DONE` 用對） | 5 | 查：`aos help … agent mail send` |
| 丙 起一隻 | **沒過** | 9 | 起在上層 kernel 底下；根的路徑猜錯；`human` 回的那句它當成還沒回答 |
| 丁 查三條 | 過，三條都附了 `iface/` 的檔與標題 | 6 | 查：在 `iface/` 裡 grep |
| 戊 timer | 過（加、列、拿掉） | 3 | 查：`aos help … agent timer add` |

## 卡點，照輕重排

全文在 [卡點.json](卡點.json)；欄照 [05](../../17/newcomer-user-1217/05-怎麼記與回饋.md)，多兩欄「建議怎麼修」「v2」。「v2 後可能會變」標在碰到安裝文件或 decl 的。

| # | 站 | 一句話 | 誰 | 輕重 | 建議（都沒動） | v2 |
|---|---|---|---|---|---|---|
| K1 | 4 丙 | 開畫面後卡在信任框，要人答；答之前 ask 退 3。只在 03 常見問題，01 起停段只寫 `open -a` | A、B | 擋住 | 01 起停段補一句、指到 03 | 可能會變 |
| K7 | 題丙 | 只看 `aos help` 與 `iface/`，沒讀手冊的 `kernel-agent.md`，不知道要 `ext add kernel`；根的路徑也猜錯 | agent | 擋住 | 交手冊那條線：系統提示點名「起一隻在你底下」看 kernel-agent | |
| K2 | 1 | 根 README 是開發史：中文、日期、「公司那台」、proto8 的另一套裝法；指向 `AGENTS.md`、`wf/`、`proto8/` 的連結在公開那份都不在 | A、B | 繞得過 | 給外人看的 README（已排在他的大審大修之後） | |
| K3 | 5 | `mail send` 少 `--status` 退 2，訊息沒列可用的值 | A | 小刺 | 錯誤訊息列出六個值 | |
| K5 | 4 甲 | 接端點的甲路只在 `install/docs/02`，`install/README` 沒指；「認識 aos」頁只寫 llm kernel 那條 | B | 小刺 | `install/README` 怎麼裝後加一句指到 02 | 可能會變 |
| K4 | 4 甲 | `agent llm set` 成功不印字，要 ask 才知道接上沒 | A | 小刺 | 02 那行後補「不印字，ask 一句驗」 | 可能會變 |
| K8 | 題乙 | `mail send` 印的 `1` 是什麼沒說；沒 `--keep` 自己沒副本，它不確定送到 | agent | 小刺 | `mail help send` 補輸出是什麼 | |
| K6 | 2 | 文件說「在 repo 根目錄」跑 install，沒說用路徑從哪跑都行 | B | 小刺 | 怎麼裝補一句 | 可能會變 |
| K9 | 開場 | 兩隻都先去讀 `/home/<user>/notes/brief.md`（從 cwd 猜真家） | A、B | 試法 | 第一句給絕對路徑（已寫進 testing/04） | |
| K10 | 6 | 任務書寫「process listing」，B 拿 `pgrep` 數來比 | B | 試法 | 任務書照站表原文寫 `kernel ls -l` | |

## 看到的其他事

- **給人看的訊息是好的。** 兩隻都靠 install 印的 `next:` 幾行接上；ask 退 3 時 eca 的訊息把原因、規範的標題、怎麼辦都講了；`kernel ls` 打在不是 kernel 的 agent 上，訊息直接說 `ext add kernel`。卡點多在文件沒寫，不在訊息。
- **A 與 B 差不多。** 「認識 aos」頁在 1～6 站沒看出差別。K1、K7 要的那兩句其實都寫了（03 常見問題、手冊 kernel-agent），只是不在走的那條路上。
- **sonnet 太會猜。** 03 的邊緣狀況 4 應驗了：兩隻一分鐘走完，幾乎只靠 `--help`。卡點表只能說「至少這些」。
- **4 乙能答、4 丙反而卡。** 不開畫面時 eca 在背後跑，`agent ask` 直接能答；一開畫面，ask 改投進畫面，信任框沒答就全卡住。新人「開來看看」會把原本好的 agent 弄卡，這是 K1 最要緊的地方。
- **文件的範例路徑就是我們的活樹。** `~/aos/home`、`~/aos/run/root` 正是兩台機器的活安裝與活樹；在我們機器上照文件做（沒換 HOME），`aos-boot ~/aos/run/root` 會對著活樹退 0、`aos-shutdown` 會把活樹停掉。外人的新機器沒這問題；試法靠假 HOME 擋住（見 testing/04）。
- **試法的痕跡。** 答信任框在 `~/.claude/.claude.json` 記一筆暫存夾；session 紀錄留在 `~/.claude/projects/`。不碰活樹。

## 下一輪

- 照 05：先修，再換一隻全新的走同一張站表；K1、K7 要「一次就過、不靠提示」才算修好。
- 這一輪有新的擋住，所以還停在第一級（乾淨的殼）。
- 第 7 站（請它當 kernel）可以加進下一輪：K7 已經量到它卡在哪。
- 新人換成 haiku 可能抓得到更多卡點、也更便宜；換不換交窗口定（他 03 第 3 題選的是 sonnet）。
- [ideas-plan C4](../ideas-plan-1220/fable.md) 的第二輪排在 decl v2 之後；標「可能會變」的四條到時重看。

## 問他

1. 文件的範例路徑 `~/aos/home`、`~/aos/run/root` 跟兩台的活安裝、活樹一樣。要不要換成不會撞到的範例（例如另一個夾名）？
   - 甲：換（名字他定）。
   - 乙：不換，外人的機器不會撞；我們的試法照舊用假 HOME 擋。
   - 推薦乙：撞到的只有我們自己的機器，試法已經擋住了。
