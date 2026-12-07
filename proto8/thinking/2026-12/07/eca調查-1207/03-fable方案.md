這檔是「eca 補完」調查（搬移 I5）的 fable 設計稿：整體形狀的比較與推薦、逐題設計、條文擬稿、「eca 做到哪」表、拍板題初稿、原型改動估計。

依據：[02-匯總](02-匯總.md)（F1～F32、Q1～Q17）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（行號照 12-07 傍晚）、今天的幾份擬稿（盟約、tools call、用量與 compact、before_shell、檢查時呼叫）。全部是推薦與【擬】，沒有一條已定。沒有改任何別的檔，沒有起任何 CLI 或模型。

## 一、先結論

1. **形狀**：eca 是另一支本體，跟 agent 本體共用收話、listen、chat、ctl、status、hook、emit、goal、存檔、kernel，只把「一輪」換成「把話交給 CLI、等 CLI 答完」。`S/agent/llm` 那一行就指到一支「CLI 轉接」，`X agent llm`、`llm set` 照用。
2. **盟約**：agent 系列開一小版（約 8 行），只放寬一件事：「一輪裡面怎麼做」可以由疊上去的規範另定。其餘 agent 的呼叫 eca 全部照收，做不到字面的就想辦法做到（history 改了 → 下一輪換新的 CLI 對話、把紀錄帶進去）。eca 沒有任何一個呼叫回「不收」。
3. **畫面**：照第 26 段字面，開在預設的 tmux server，名字整台不重複，`tmux attach -t xxx` 直接接得上。畫面沒開時，話照樣答：起一次不帶畫面的 CLI（proto8 的 `claude -p --resume`），接同一個對話。
4. **忙閒與回答**：靠 CLI 自己的 hook（Claude Code 的 UserPromptSubmit、Stop），不看畫面猜。人在畫面上自己打的那一輪也算一輪：status 是 busy、記進 history、發 done。
5. **工具**：`aos-mcp <X>` 是一支 stdio 的 MCP server，列工具叫 `X agent tools ls -j`，叫工具叫 `X agent tools call --own <名字>`（`--own` 是 eca 加的修正，hook 看到的 `via` 是 `llm`）。CLI 自己的 Bash 之前，eca 發 before_shell。CLI 自己的其他工具 agent 管不到，條文寫明。
6. **停**：CLI 與畫面是 eca 自身的一部分，停就一起收，4 秒內。再起之後畫面是關的，下一輪接回原來的 CLI 對話。
7. **量**：條文約 83 行（agent 一小版 8、eca 五小版 75）。原型約 1100 行（含假 CLI），要先有 tools call。這題沒有原型、沒起過 CLI，Claude Code 的行為全照 proto8 的實測與記憶。

## 二、整體形狀（Q1 身體 × Q2 原始碼 × Q3 做不到的必有項）

三題綁在一起，所以排成組合來比。

| 組合 | 做法 | agent 條文要動 | 原型 agent.py | 人在畫面打的 | `llm`／`llm set` | pause、cancel、history | 合不合盟約 |
|---|---|---|---|---|---|---|---|
| **一（推薦）** A＋甲＋「放寬一句、其餘照字面」 | 另一支 eca 本體；`S/agent/llm` 指 CLI 轉接；agent 開一小版說「一輪可以交給外面做」 | 一小版約 8 行 | 拆出「一輪」讓 eca 換掉，約 40 行 | 看得到（busy、history、done） | 照用，換 model＝同路徑換參數 | 都收；兩輪之間停；cancel 與改 history 都靠換新 CLI 對話做到 | 合：改的寫在 agent 系列 |
| 二（次佳）A＋乙＋放寬 | 同上，但 CLI 寫在 `S/eca/cli`，`S/agent/llm` 不放 | 一小版約 10 行，還要說 llm 可以沒有 | 同上 | 看得到 | `X agent llm` 要嘛印 `S/eca/cli`、要嘛回非 0 | 同上 | 合，但 llm 這個必有項要另外交代 |
| 三　B：一般 agent＋CLI 小殼當 llm | agent.py 不動；殼收整份 history、只把最後幾句交給 CLI，回 `{"text"}` | 0 行 | 0 行；殼約 200 行 | 看不到：status 說 idle 其實在忙；不進 history | 照用 | pause 字面成立但沒用；cancel 只殺得到殼，CLI 照跑；殼不知道自己是哪隻（llm 沒有 `AOS_AGENT_SELF`），對話 id 沒地方放 | 全合 |
| 四　C：只做畫面 | 話一律打進畫面，沒畫面不答 | 要寫「畫面關著 say 不成」 | 小 | 看得到 | — | — | 跟 v0.1.0「close 之後對話保留」的用意不合（F2） |
| 五　A＋丙：做不到的回非 0 | eca 寫「不收 history rm、llm set…」 | 0 行 | 同一 | 看得到 | 回非 0 | 回非 0 | 不合：等於拿掉 agent 的必有項 |

**推薦組合一**，理由：

1. 你每天就是在畫面上打字。組合三看不到那一輪，`X agent status` 會說錯，這一點最傷。
2. 盟約擬稿說「要改，就到被疊的那個系列開新版」。組合一只在 agent 系列加一小版，而且只放寬「一輪怎麼做」，對外的呼叫一個不少。
3. `llm set` 在 v0.1.3 的原話是「換model、effort就是同一個路徑換參數」。CLI 轉接放在 `S/agent/llm`，這句話在 eca 上一個字不用改。
4. 「放寬一句、其餘照字面」讓腳本不用分兩種 agent：`history rm`、`ctl cancel`、`llm set` 在兩種 agent 上都叫得動，效果也對得上。

**次佳是組合二**：你若覺得「CLI 不是 llm，不該放在 llm 那一行」，就用 `S/eca/cli`。代價是 `X agent llm` 在 eca 上要另外定一句。

組合三留一個用處：CLI 轉接可以**順便**也收 v0.1.3 的格式（stdin 一份 JSON、回 `{"text"}`，不接對話、問一次就走）。這樣一般 agent 也能拿它當普通 llm 用。這是可選的，不寫進條文。

## 三、逐題設計（Q4～Q16）

每題：推薦、別的做法、後果。

**Q4　畫面關著時話怎麼答**
- 推薦：起一次不帶畫面的 CLI，接同一個對話，答完就結束（proto8：`claude -p --output-format stream-json --resume <id>`，話走 stdin，讀第一個 result）。
- 別的：第一句話來就自動在背景開畫面。只有一條路，但每隻 eca 都掛一個沒人看的互動 CLI，起來要好幾秒，回答只能靠 hook。
- 後果：兩條路接同一個對話，不能同時跑。所以「沒開畫面的那一輪正在答」時不能 open（回非 0，請改用 watch）；這跟「正在回答時不能 close」對稱。

**Q5　畫面開著時話怎麼進、回答怎麼拿、忙閒怎麼看**
- 話：貼進畫面（`tmux load-buffer` → `paste-buffer -p -d` → 0.3 秒 → Enter）。CLI 開了 bracketed paste 時，多行、中文、引號都原樣到（F24）；沒開的 CLI 多行會半路送出（F25），轉接要自己處理。Claude Code 沒寫進文件的跨 session socket（F12）這版不用。
- 回答：CLI 的「一輪答完」通知帶的最後一則回覆（Claude Code 的 Stop hook：`last_assistant_message`）。
- 忙閒：CLI 的「收到一句」通知（UserPromptSubmit）＝busy，Stop＝閒。不看畫面猜。
- 收下與收進這一輪：say 照 agent（過了 before_received 就收下、給 id）。「收進這一輪」＝交給 CLI 的那一刻（貼完按 Enter，或寫進不帶畫面的 CLI 的 stdin）。ask 逾時時還沒交出去的自動退回，交出去了回 3。
- 插話：畫面開著就馬上貼進去，Claude Code 自己會排到下一步之前收，回答是正在跑的那一輪的（proto8 的觀察）。畫面沒開就等這一輪完、下一輪一起送。
- 輸入框保護（F14）：框裡有人打到一半的字、或畫面停在 CLI 的選單（例如「信任這個資料夾嗎」），先不送、不清人的字，原因寫進 status 第二行之後。這是唯一要讀畫面的地方，看不出來就當成有人在打。
- 條文只寫上面這些意思；貼字的指令、hook 名、秒數都是實作。

**Q6　人在畫面上自己打的那一輪**
- 推薦：算一輪。status 是 busy；答完，history 記一則 user、一則 assistant，發 done。不給話的 id、不發 received、不經 before_received（人已經打進去了，擋不了）。
- 別的：照 proto8，busy 但不進 history、不發事件；或完全不管。
- 後果：你大部分的對話是在畫面上打的。不記的話，`history ls` 是空殼，換新 CLI 對話時帶進去的紀錄也是空殼。記了之後，掛在 done 上的 hook（例如 goal 的催）在你打完一輪之後也會跑。

**Q7　tmux 的名字與 server**
- 推薦：預設的 tmux server。名字 `aos-<根基最後一段>-<根基絕對路徑的雜湊前 6 碼>`，例如 `aos-3-a1b2c3`；不是英文、數字、底線、`-` 的字換成 `_`（F27）。同一隻每次開都是同一個名字。open 的 stdout 最後一行就是它，`tmux attach -t aos-3-a1b2c3` 直接接上，合第 26 段字面。
- 別的：aos 自己一個 server（`tmux -L aos`），接的時候要多打 `-L aos`；或照 proto8 每隻一個 socket、名字都叫 `cli`，最後一行只能印整條指令。
- 後果（預設 server 的）：
  - tmux server 的環境是第一個起它的人的。eca 起 tmux 時要先清掉自己的 `AOS_*`，CLI 要的環境寫在起 CLI 的那條指令裡，免得你之後自己開的 tmux 視窗帶到 agent 的 `AOS_PROC_SELF`。
  - 你自己的 `tmux.conf`、前綴鍵照用（離開就是你平常的 detach）。proto8 的 Ctrl-] 不搬。
  - 你 `tmux kill-server` 會把所有 eca 的畫面關掉。eca 看到 session 不在，就當畫面沒開，對話還在。
  - 人已經在 tmux 裡時，`open -a` 改用 `switch-client`。
  - proto8 用自己的 socket 是因為 /mnt/c 上開不了 socket；預設 server 的 socket 在 `/tmp`，沒有這個問題。

**Q8　aos 工具怎麼交給 CLI**
- 推薦：`$AOS_HOME/bin/aos-mcp [--only <檔>] <X>`。它是「自己執行的包裝」（呼叫格式 v0.0.11）：接 X 的 `.sock`，把收尾拿掉，返回碼非 0 就回 `isError`。列工具＝`X agent tools ls -j`。叫工具＝`X agent tools call --own <名字>`。每次叫完重跑 `tools ls -j`，不一樣就送 `list_changed`。CLI 取消一次呼叫＝把那條連線關掉（tools call 擬稿：斷線＝取消）。
- `--own` 是 eca 加的修正（盟約准「替被疊的呼叫多加參數與修正」）：說這次是它自己的 CLI 叫的，事件的 `via` 是 `llm`。理由：不分的話，eca 上每一次模型叫工具都是 `via: call`；一支「只擋外面叫的危險工具」的 hook 會把 eca 自己的模型全擋掉，一支「只管模型叫的」hook 又全放過。
- 別的：不加修正，一律 `via: call`（tools call 擬稿一個字不動）；或 eca 另開 `X eca tools call`（同一條路寫兩次）。
- done 的 `"tools"`：不從 aos-mcp 數。數 CLI 這一輪叫了幾次工具，它自己的（Bash、Edit…）與 aos 的都算，從 CLI 的紀錄或 hook 數（proto8 的 goal 就是看 transcript 的 tool_use）。理由：goal 用這個數判斷有沒有進展；一隻只用 Bash 與 Edit 做事的 eca，只數 aos 工具會被當成沒進展，催三次就暫停。
- 放哪：`bin/`。搬移草樣寫 `tool/aos-mcp`，但 `tool/` 是「一包一個夾、每支合 tooldef」，aos-mcp 不是 tooldef。
- 子 agent：CLI 自己再起的子 agent 預設拿不到 aos 工具；`S/eca/tools_sub` 列了名字（一行一個）才給那幾支，由 `aos-mcp --only` 管。Claude Code 上的做法照 proto8（`--agents` 換掉 general-purpose、PreToolUse 看 `agent_id` 擋其他種），是轉接的事。

**Q9　CLI 自己的 Bash 與 before_shell**
- 推薦：接上。Claude Code 的 PreToolUse(Bash) → eca 發 before_shell：`name` 是 `Bash`、`command` 是 `tool_input.command`、`via` 是 `cli`。被擋時 hook 的 stdout 當理由，回給 CLI 的模型。
- 別的：只寫明「管不到，要擋用 CLI 自己的 hook（`S/eca/settings`）」。
- 後果：第 38 段說「之後可以開新版本，做before_shell這種」。在 eca 上，會跑任意指令的就是 CLI 的 Bash；不接的話，before_shell 在你每天用的那種 agent 上一次都不會發。接了之後一支 before_shell 的 hook 兩種 agent 都能用。它不是牆：人在畫面上打的 `!xxx`、CLI 不通知的，都不經過。CLI 自己的 Write、Edit 不發 before_tool（名字不在 `tools ls` 裡，發了反而亂）。

**Q10　ctl pause／resume／cancel**
- pause：這一輪做完才停住，之後不再把話交給 CLI。agent 一小版把「兩步之間」在這種 agent 上讀成「兩輪之間」。一輪很長時用 `-t`（逾時回 3，要求照留）。人在畫面上打的不擋；CLI 經 aos-mcp 叫工具也不擋（tools call 第 2 題甲）。
  - 別的：用 PreToolUse hook 在 CLI 叫下一支工具前卡住。真的停在兩步之間，但 hook 有逾時，卡久了 CLI 會當成失敗。不採。
- cancel：打斷 CLI 這一輪（畫面開著送中斷鍵，沒開就收掉那個 CLI 的行程群），history 裡這一輪的拿掉、發 cancelled，都照 agent。因為 history 改了，下一輪換新的 CLI 對話（Q11）。這樣「等於這一輪沒發生過」在 CLI 那邊也成立。
  - 代價：換新對話之後，CLI 只剩文字紀錄，之前讀過的檔、工具結果都不在了。
  - 別的：只打斷，CLI 那邊留著被打斷的那幾句。省，但不合 v0.1.1 的字面，要在 agent 一小版再多放寬一句。
- 人在畫面上自己按 Esc：算「這一輪沒問成」（agent v0.1.3）：話留著，下一輪一起送，發 llm_failed，正在 ask 的人拿到 3。不換對話。所以兩種打斷都有：要乾淨就 `ctl cancel`，要留著前文就在畫面上按 Esc。
  - Claude Code 被 Esc 打斷時不發 Stop（F32，憑記憶）。要靠它的紀錄檔裡那則「被使用者中斷」來認，沒驗過。

**Q11　history、system、llm、cwd 的改動**
- history：eca 這邊只記話與每輪最後的回答；工具來回在 CLI 自己的紀錄裡。`append`、`rm`、`set`、`summarize` 都收。改了之後，下一輪換一個新的 CLI 對話，把 history 帶進去（proto8 的 reseed，上限 48000 bytes，太長只帶後面的）。proto8 就是這樣，你 11-10 接受過。
  - 別的：只保證 `ls`，其他回非 0（搬移草樣）。不合盟約。
- system set：下一輪起生效。不帶畫面的 CLI 每輪重讀（proto8：`--append-system-prompt-file`，是「附加」在 CLI 自己的系統提示後面）。
- llm set：下一輪起生效；同一個對話接著。只收 CLI 轉接，別的路徑回非 0。換成另一種 CLI，就是換新對話帶紀錄。
- 畫面開著時 system、llm 換了：eca 在兩輪之間讓畫面裡的 CLI 跟上（可能把 CLI 重起一次、同一個對話接著；tmux 的 session 不關，接著看的人不會掉）。沒驗過。
- cwd set（proc 的）：CLI 起在這個 proc 的 cwd。Claude Code 的對話是照 cwd 存的，換了 cwd 接不回去 → 換新對話帶紀錄。

**Q12　停、睡、再起**
- 推薦：停就收。CLI 與畫面是 eca 自身的一部分（盟約第 7 條），`tmux kill-session` 當場就回，塞得進盟約一 d 的 4 秒。沒答完的話照 agent v0.1.9 留著。
- 再起：idle、畫面沒開；下一輪用 `X/eca/session` 記的 id 接回原來的對話。不自動重開畫面。
- 別的：照 proto8 延後 600 秒才關。eca 已經停了、CLI 還活著，CLI 再叫 aos 工具會連不上，kernel 的名單也說它停了。要在盟約開例外。
- kernel exec 要一秒內回：eca 起來時不起 CLI、不開畫面，第一句話來了才起。

**Q13　peek**
- status：eca 自己答，只讀自己的檔，不問 CLI。一行一項（名字 TAB 值）：cli、llm、session、screen、busy 或 idle。
- usage：另起一個 CLI 問（proto8：`claude -p --no-session-persistence`，stdin 給 `/usage`），不碰這隻的對話、不往畫面送字。最多等 30 秒。沒有這個指令的 CLI 回非 0。
- 唯讀（檢查時可以叫）：`peek status`、`X eca screen`、`X eca session`。`peek usage` 會起行程、連網，不算；open、close、watch 都不算。檢查時呼叫擬稿寫「peek 會往畫面送字」，照這份不會，那一句要跟著改。

**Q14　watch**
- 印什麼：一行一件事（CLI 說的話、叫了哪支工具、成功與否），從 CLI 的事件來（不帶畫面的讀 stream-json，畫面開著的跟 CLI 的紀錄檔），不抄畫面。`-j` 改成一行一個 JSON。
- 沒有一輪在跑：馬上結束，返回碼 0，印一行 `idle`。`-w` 改成等下一輪開始。理由：`say` 之後接 `watch`，那一輪可能已經答完；預設等的話會等到不知道哪一輪。
- 結束：答完回 0；被丟掉、沒做成回 1，最後一行是原因；agent 停了回 `agent stopped`、1。
- 看的人斷線：eca 寫不出去就把這個看的人拿掉，不影響它。可以好幾個人同時看。人打的那一輪也看得到。

**Q15　compact、clear、用量**
- `X agent compact [指示]`＝`X agent ask /compact [指示]`（用量擬稿第 7 題甲，照舊）。`-k`、`-n`、`auto`、`check` 不收：CLI 自己會在快滿時自動壓。
- 壓完（誰起的頭都算，CLI 自動壓的也算）：history 換成一則 CLI 寫的摘要，發 compacted。原文在 CLI 自己的紀錄裡，eca 不另留。
- `/clear`（say 進來或人打的）：CLI 為主，history 跟著清空。
- `/` 開頭的話：原樣交給 CLI，自己一輪，不跟別句併；回答可以是空的。
- tokens：用量擬稿的佔位寫「不知道」。Claude Code 其實讀得到（不帶畫面的 result 有 usage，紀錄檔每則 assistant 也有）。推薦：讀得到就照印，讀不到才印 `-`。

**Q16　哪些 CLI、轉接要不要定介面**
- Claude Code 先做，pi 第二，codex 不搬（proto8 有程式沒有範本）。
- 轉接的介面這版不進條文。只有一支的時候定介面，定的會是 Claude Code 的樣子。原型先照五件事分開寫（起一輪、開畫面的指令、讀回答與忙閒、用量、compact），等 pi 做完再定。

## 四、條文擬稿（全部【擬】；版號是 AI 取的）

今天別的擬稿已經佔了執行中的本體 v0.1.12～v0.1.16、eca v0.1.1（用量與 compact 的佔位）。這裡取執行中的本體 v0.1.17、eca v0.1.2～v0.1.6，寫進 UA 時照當時順序重編。agent 原始碼不用開新版（`S/agent/llm` 照原始碼 v0.1.3 的寫法就夠）。

```
aos agent規範v0.1.17・執行中的本體（一輪交給外面做的agent）【擬】：
    v0.1.3的「呼叫llm」（stdin、stdout的格式）、v0.1.4的「呼叫llm時，stdin的tools就是各支的tooldef」，說的是agent自己跑一輪時怎麼做。
    疊在這份上面的規範，可以把一輪整個交給外面做（例如eca交給CLI），怎麼交由那份規範定。這種agent：
        1.對外的呼叫一個不少：say、ask、listen、chat、ctl、status、history、system、llm、tools、hook、emit、goal照樣收，返回碼照舊。
        2.llm照舊是一個路徑與參數，X agent llm、llm set照舊；那份規範可以只收它會用的那幾種llm，別的返回碼非0。
        3.各條裡的「兩步之間」「下次問模型」「問模型之前」，在這種agent上是「兩輪之間」「下一輪開始」「把一輪交出去之前」；「沒問成」是交出去的那一輪沒做成。
        4.工具是外面那個在叫：經agent叫的（tools call）照樣驗參數、發before_tool、tool；外面自己的工具agent看不到，由那份規範寫明。
          done的 "tools" 怎麼數，由那份規範定。

aos eca agent規範v0.1.2・原始碼（依agent規範・原始碼，領域爲eca）【擬】：
    eca的原始碼是一份agent原始碼（kernel exec <S> 起成一隻eca），多一個 S/eca/ 夾。
    1.S/agent/llm：一行，路徑是一支CLI轉接，後面是給它的參數。例如 /opt/aos/lib/eca/claude --model opus --effort high。
        CLI轉接：替eca起CLI、交話、讀回答的程式，一種CLI一支。eca怎麼叫它是實作，這版不定。
      S/agent/system、S/agent/tools/、S/agent/hooks/ 照agent原始碼v0.1.3。
    2.S/eca/ 底下（都可以沒有；照agent原始碼v0.1.3的找檔規則）：
        S/eca/flags：多給CLI的旗標，一行一個argv（所以一個argv裡可以有空白）。轉接自己會帶的那幾個不准寫，寫了起不來。
        S/eca/settings：CLI自己的設定（例如Claude Code的settings，裡面可以掛CLI自己的hook）；跟eca要用的併在一起。
        S/eca/mcp/：別的MCP server，一台一個檔。
        S/eca/tools_sub：一行一個工具名；CLI自己再起的子agent只拿得到這幾支aos工具。沒有這個檔就一支都不給。
        哪支CLI認哪幾項，由那支轉接說明；不認的不理。
    3.S eca flags 這類呼叫就是印出那個檔（呼叫格式第4條）。只能看。
    4.agent ask（agent原始碼v0.1.1，可選）：有做的話不開畫面。

aos eca agent規範v0.1.3（一輪；依agent規範v0.1.17・執行中的本體）【擬】：
    eca是一輪交給外面做的agent（agent v0.1.17）：外面就是CLI。
    1.起來時不起CLI、不開畫面；第一句話來了才起。
        CLI起在這個proc的cwd（agent v0.1.13）。env給 AOS_AGENT_SELF 與 AOS_KERNEL（都是這隻的根基）；eca自己被起時拿到的AOS_PROC_SELF、AOS_KERNEL不往下傳。
    2.一輪：把收下的話交給CLI，等CLI這一輪答完；回答＝CLI這一輪最後的回覆文字。
        畫面開著：話送進畫面裡的CLI，跟人打的一樣出現在畫面上。
        畫面沒開：起一次不帶畫面的CLI，答完就結束。
        兩種接的是同一個CLI對話；對話的id記在 X/eca/session（可讀檔）。
    3.busy＝CLI正在答（不管是誰起的頭）。在不在答、答完了沒，靠CLI自己的通知（例如Claude Code的hook），不看畫面猜。
    4.話什麼時候算「收進這一輪」（agent v0.1.0的ask逾時）：交給CLI的那一刻。
      正在答時又來話（agent v0.1.0的插話）：畫面開著就馬上送進去，CLI自己在下一步之前收，共用這一輪的回答；畫面沒開，等這一輪完，下一輪一起送。--queue照舊。
    5./開頭的話是CLI自己的指令（例如 /compact、/clear）：原樣交給CLI，自己一輪，不跟別句併；回答是CLI印的，可以是空的。
    6.畫面的輸入框裡有人打到一半的字、或畫面停在CLI自己的選單：先不送，等好了再送；不清人的字。等的原因寫進status第二行之後。
    7.人在畫面上自己打的一輪也算一輪：status是busy；答完，history記一則user、一則assistant，發done。不給id、不發received、不經before_received。
        人在畫面上打的CLI指令（/xxx、!xxx）不記。
    8.history：eca這邊只記話與每輪最後的回答；CLI中間叫的工具在CLI自己的紀錄裡，history ls看不到。
        history append、rm、set、summarize照收。改了之後，下一輪換一個新的CLI對話，把history帶進去（太長只帶後面的；上限是實作）。
        CLI那邊接不回原來的對話時（例如換了cwd、換了另一種CLI）也一樣。
        CLI自己壓過（/compact或自動）：history換成一則摘要。CLI清過（/clear）：history清空。
    9.system set、llm set：下一輪起生效。畫面開著時，eca在兩輪之間讓畫面裡的CLI跟上（對話接著）。
        llm set只收CLI轉接；不是的返回碼非0，stdout用英文說明。
    10.ctl pause：這一輪做完才停住，不再把話交給CLI；人在畫面上打的不擋。ctl resume照舊。
       ctl cancel：打斷CLI這一輪（畫面開著送中斷鍵，沒開就收掉那個CLI），照agent v0.1.1、v0.1.8拿掉history裡的、發cancelled；history改了，所以下一輪換新的CLI對話（第8條）。
       人在畫面上自己打斷的（例如按Esc）：算這一輪沒問成（agent v0.1.3）：話留著，下一輪一起送。
    11.事件：before_llm在把一輪交給CLI之前發一次（人打的那輪不發）；llm_failed是這一輪沒做成（CLI出錯、被人打斷）。
        done的 "tools"：CLI這一輪叫了幾次工具，它自己的（例如Bash）與aos的都算。
    12.停（ctl stop、被kernel收掉）：CLI與畫面是eca自身的一部分（盟約第7條），一起收掉，照盟約一d在4秒內；沒答完的話照agent v0.1.9留著。
        再起之後是idle、畫面沒開；下一輪接著原來的CLI對話。

aos eca agent規範v0.1.4（畫面；補v0.1.0）【擬】：
    1.open印的名字xxx：預設的tmux server上的一個session名，整台不重複，只用英文、數字、底線、-；同一隻eca每次開都是同一個名字。
        開著時 X/eca/screen 是一行這個名字（X eca screen 印的一樣）；沒開時是空的。
        「已經開著」＝這個session在、裡面的CLI還活著。CLI自己結束了（例如人打 /exit）就是沒開。
        沒開畫面的一輪正在答時不能open：返回碼非0，stdout用英文說明，請改用watch或等它答完。
        -a 在交給對方執行時（.sock、.in/.out）：畫面照開，返回碼非0，stdout用英文說明接不上，最後一行照樣是名字。
        tmux不在、CLI不在：返回碼非0，stdout用英文說明。
    2.close：正在回答（busy）就拒絕，人打的那一輪也算。close之後照樣能say（v0.1.3第2條）。
    3.watch：一行一件事（CLI說的話、叫了哪支工具、成功與否），是給人看的文字；-j 改成一行一個JSON。
        沒有一輪在跑：馬上結束，返回碼0，stdout一行 idle；-w（--wait）改成等下一輪開始。
        這一輪答完，返回碼0；被丟掉、沒做成，返回碼1，最後一行是原因；agent停了，照agent v0.1.12回 agent stopped、返回碼1。
        看的人斷線不影響它；可以好幾個人同時看。
    4.peek status：eca自己答，不問CLI、不起東西。一行一項（名字 TAB 值）：cli、llm、session、screen、busy或idle；後面可以再加。
      peek usage：另起一個CLI問，不碰這隻的對話、不往畫面送字；最多等30秒。那支CLI沒有這個指令，返回碼非0。
      唯讀的（檢查時可以叫）：peek status、X eca screen、X eca session。其餘都不是。

aos eca agent規範v0.1.5（工具；依agent規範的tools call【擬】、before_shell【擬】）【擬】：
    1.aos工具經aos-mcp交給CLI：$AOS_HOME/bin/aos-mcp [--only <檔>] <X>，一支stdio的MCP server；X是這隻eca的根基（絕對路徑）。eca起CLI時替它接上。
        列工具＝X agent tools ls -j；叫工具＝X agent tools call --own <名字>，參數走stdin。
        它是自己執行的包裝（呼叫格式v0.0.11）：把收尾拿掉；返回碼非0（含沒收尾的125）就回isError，stdout照樣當內容。
        每次叫完重跑一次 tools ls -j，跟上次不一樣就通知CLI清單變了。一次呼叫一條連線，不互等。CLI取消一次呼叫＝把那條連線關掉。
        --only <檔>：只列、只叫檔裡的名字（一行一個）；給子agent用。
    2.tools call --own：eca加的修正，說這次是它自己的CLI叫的；事件JSON的 "via" 是 "llm"。其餘照tools call。
    3.CLI自己的工具（Bash、Write…）不經agent：不驗參數，不發before_tool、tool。
        例外：CLI要跑shell指令之前（例如Claude Code的Bash），eca發before_shell：{"agent", "name": CLI的工具名, "id", "command", "cwd", "args", "via": "cli"}；擋法照before_shell，理由回給CLI的模型。
        人在畫面上自己跑的（!xxx）、CLI不通知的，不經過。
        要再細管CLI自己的工具，用CLI自己的hook（原始碼的S/eca/settings）。
    4.CLI自己再起的子agent：只拿得到原始碼S/eca/tools_sub列的aos工具；沒列就一支都不給。

aos eca agent規範v0.1.6（用量與compact；取代v0.1.1【擬】那個佔位）【擬】：
    X agent tokens：轉接從CLI的紀錄讀得到就照印（last＝CLI最近一次問模型的；total＝這隻eca經手的各輪加起來）；讀不到的照「不知道」印。額度照舊 peek usage。
    X agent compact [指示]：等同 X agent ask /compact [指示]，CLI自己壓，等它做完才回。-k、-n、auto、check不收：返回碼非0，stdout用英文說明。
    壓完（誰起的頭都算，CLI自動壓的也算）：history照v0.1.3第8條換成摘要，用emit發compacted（JSON只有 "agent" 與 "auto"）。原文在CLI自己的紀錄裡，eca不另留。
```

跟著要動的別份擬稿（這次沒動那幾份檔）：
- 用量與 compact：eca v0.1.1 佔位由 v0.1.6 取代；「`-k`、`-n`、`auto`、`check` 不收」照盟約應該寫在 agent 那一版裡（加一句「一輪交給外面做的 agent 可以不收」），不是只寫在 eca。
- tools call：`via` 多一種來源（eca 的 `--own`）；before_shell 的 `via` 多一個值 `cli`。
- 檢查時呼叫：「eca：還沒有」改成 v0.1.4 第 4 條列的三個；「peek 會往畫面送字」拿掉。
- 盟約一：加一句「eca 的 CLI 與畫面是它自身的一部分」（04-細化 E7 已經這樣說）。

例子：

```
$ aoscall K kernel exec /opt/aos/src/eca-claude        # 一秒內回，CLI 還沒起
3
$ X=K/kernel/procs/3
$ aoscall $X agent ask 這個夾有幾個檔                    # 畫面沒開：起一次不帶畫面的 CLI
12 個。
$ aoscall $X eca open                                   # 接同一個對話
aos-3-a1b2c3
$ tmux attach -t aos-3-a1b2c3                           # 在裡面自己打一輪，離開
$ aoscall $X agent history ls -n 2                      # 人打的那一輪也在
3	user	順便看一下 run.sh
4	assistant	看了，第 40 項……
$ aoscall $X agent llm set /opt/aos/lib/eca/claude --model haiku   # 下一輪起用 haiku，對話接著
$ aoscall $X agent history rm 1-2                       # 下一輪換新的 CLI 對話，帶第 3、4 則
```

## 五、「eca 做到哪」表

「一小版」＝agent v0.1.17【擬】。「eca N」＝eca v0.1.3 的第 N 條，其他版會寫版號。

| agent 的項目 | 照做 | 意思不同（怎麼做） | 做不到（為什麼、條文怎麼處理） |
|---|---|---|---|
| say（v0.1.0） | 是 | | |
| ask、`-t`、逾時退回或 3 | 是 | 「收進這一輪」＝交給 CLI 的那一刻（eca 4） | |
| listen | 是 | | |
| 插話（預設併進這一輪） | | 畫面開著馬上送、CLI 自己收；沒開等下一輪（eca 4） | 沒開畫面時併不進正在跑的那一輪；一小版第 3 點把「下次問模型前」讀成「下一輪開始」 |
| `--queue` | 是 | | |
| chat | 是 | | |
| 返回碼 3 | 是 | 沒問成＝CLI 那一輪沒做成、被人按 Esc（eca 10、11） | |
| ctl pause／resume、`-t` | | 兩輪之間停；不再交話給 CLI（eca 10） | 一輪裡面停不住：CLI 的迴圈在外面；一小版第 3 點 |
| ctl cancel、cancel `<id>`、cancelled 事件 | 是 | 打斷 CLI＋history 拿掉＋下一輪換新 CLI 對話（eca 10） | 已經跑完的工具做的事收不回（一般 agent 也一樣） |
| status 第一行四個詞 | 是 | busy 含人打的那一輪（eca 3、7） | |
| status 第二行之後的警告 | 是 | 多寫「在等輸入框空」等原因（eca 6） | |
| history ls（含 `-j`、`--tools`） | | 只有 user 與 assistant 兩種，`--tools` 沒東西可顯示（eca 8） | 工具來回在 CLI 手上；eca 8 寫明 |
| history append／rm／set／summarize | 是 | 改了 → 下一輪換新 CLI 對話帶紀錄（eca 8） | 換了之後 CLI 讀過的檔、工具結果不在了；紀錄太長只帶後面的 |
| system、system set | 是 | 是附加在 CLI 自己的系統提示後面；下一輪起生效（eca 9） | CLI 自己的系統提示拿不掉 |
| llm、llm set | 是 | 路徑是 CLI 轉接；只收轉接（eca 9、一小版第 2 點） | |
| 呼叫 llm 的 stdin／stdout 格式（v0.1.3） | | | 不照：CLI 不是這種 llm；一小版第一句 |
| ask `-k`、chat 的 `(llm failed: …)` | 是 | | |
| tools add／rm／ls／get | 是 | CLI 經 aos-mcp 看到；清單變了會通知（eca v0.1.5） | |
| 驗 inputSchema | 是（aos 工具） | | CLI 自己的工具不驗；eca v0.1.5 第 3 條 |
| `AOS_AGENT_SELF`（叫工具時） | 是（aos 工具） | CLI 本身也拿到 `AOS_AGENT_SELF`、`AOS_KERNEL`（eca 1） | |
| 「呼叫 llm 時 tools 就是各支 tooldef」 | | 改由 aos-mcp 的 tools/list 給 | 一小版第一句 |
| hook add／rm／ls、`-b`、`-t`、notify 的順序 | 是 | | |
| 事件 received、before_received | 是 | 人在畫面上打的不發（eca 7） | 人已經打進去，擋不了 |
| 事件 done、`"tools"` | 是 | `"tools"`＝CLI 這一輪叫的全部工具（eca 11）；人打的那輪也發 | |
| 事件 tool、before_tool | 是（aos 工具） | `via` 是 `llm`（`--own`） | CLI 自己的工具不發；eca v0.1.5 第 3 條 |
| 事件 before_llm | | 一輪一次，交給 CLI 之前（eca 11） | CLI 一輪裡問幾次模型看不到；人打的那輪不發 |
| 事件 llm_failed | | CLI 那一輪沒做成、被人打斷（eca 11） | |
| 事件 status | 是 | | |
| emit（v0.1.6） | 是 | | |
| goal（v0.1.7、v0.1.12 第 1 條） | 是 | 催的那句是新的一輪；goal_done 工具經 aos-mcp 給 CLI；CLI 自己的 `/goal` 是另一回事 | |
| 停了再起（v0.1.9） | 是 | 多存 CLI 對話的 id；再起後畫面沒開（eca 12） | |
| 也是 kernel（v0.1.10） | 是 | CLI 用 `$AOS_KERNEL kernel exec` 起的掛在它底下 | |
| cwd（v0.1.13） | 是 | CLI 起在 proc 的 cwd；換了 cwd 就換新 CLI 對話（eca 8） | |
| ctl stop 時 listen 馬上回（v0.1.12 第 3 條） | 是 | watch 也馬上回（eca v0.1.4 第 3 條） | |
| chat 的返回碼（v0.1.12 第 2 條） | 是 | | |
| tools call（擬） | 是 | 多一個 `--own`（eca v0.1.5 第 2 條） | |
| tools ls -j（擬） | 是 | | |
| before_shell（擬） | 是（有宣告的 aos 工具） | 多發一種：CLI 自己的 Bash，`via` 是 `cli` | 人打的 `!xxx` 不經過 |
| tokens（擬） | | 從 CLI 的紀錄讀；讀不到印 `-`（eca v0.1.6） | 每一次問模型的 `llm` 事件沒有 |
| compact（擬） | | 交給 CLI 自己壓（eca v0.1.6） | `-k`、`-n`、`auto`、`check` 不收；要在 agent 那一版寫明 |

## 六、替代方案（沒採的）

1. **一般 agent＋CLI 小殼（組合三）**：盟約全守、agent.py 不動，但看不到人在畫面上打的那一輪，cancel 停不了 CLI。使用者每天的用法正好踩在這兩點上。
2. **做不到的回非 0（組合五）**：最省，但寫腳本的人要分兩種 agent，也不合盟約。
3. **每隻自己的 tmux socket（proto8）**：隔得最乾淨，但 `tmux attach -t xxx` 接不上，跟第 26 段字面對不上。
4. **一律開著畫面，不做不帶畫面的那條路**：少一條路，但 close 之後要嘛不能 say、要嘛自己又開回來，close 就沒有意義了。
5. **讀畫面判斷忙閒與回答**：畫面一改版就壞。只在「輸入框有沒有人在打字」這一處讀畫面，而且看不出來就不送。
6. **pause 用 CLI 的 PreToolUse 卡住**：hook 有逾時，卡久了 CLI 當成失敗。
7. **cancel 只打斷、不換對話**：留得住前文，但不合 v0.1.1「等於這一輪沒發生過」。要這個效果，在畫面上按 Esc 就是。
8. **CLI 自己的每支工具都發 before_tool**：名字不在 `tools ls` 裡，hook 要多認一套名字。只接 Bash → before_shell。
9. **轉接的介面寫進條文**：只有 Claude Code 一支時定，會定成它的樣子。等 pi。
10. **停了延後 600 秒才關畫面（proto8）**：eca 停了、CLI 還活著，跟盟約「停往下傳、4 秒」衝突。

## 七、拍板題初稿（7 題）

**第 1 題　eca 的身體、原始碼、做不到的必有項**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | 另一支 eca 本體；`S/agent/llm` 指 CLI 轉接；agent 開一小版，只放寬「一輪可以交給外面做」；其餘 agent 的呼叫全收 | `llm set` 換 model 兩種 agent 一樣打；人在畫面上打的看得到。agent 多 8 行；改 history、cancel 會換新的 CLI 對話 |
| 乙 | 同甲，但 CLI 寫在 `S/eca/cli`，`S/agent/llm` 不放 | CLI 不跟 llm 混在一起。`X agent llm` 在 eca 上要另外定（印 `S/eca/cli`，或回非 0） |
| 丙 | 一般 agent，把 llm 換成一支 CLI 小殼 | agent 條文與原型都不動。人在畫面上打的那一輪 agent 不知道（status 說 idle）；cancel 停不了 CLI |

**第 2 題　畫面的 tmux 開在哪、名字是什麼**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | 預設的 tmux server；名字像 `aos-3-a1b2c3`，整台不重複 | `tmux attach -t aos-3-a1b2c3` 直接接上，合你第 26 段的話。你自己的 `tmux ls` 會看到這些 session；`tmux kill-server` 會把它們全關掉（對話還在） |
| 乙 | aos 自己一個 server（`tmux -L aos`），名字一樣 | 跟你自己的 tmux 分開。接的時候要打 `tmux -L aos attach -t xxx`，或用 `open -a` |
| 丙 | 每隻自己的 socket（proto8），名字都叫 `cli` | 最後一行只能印整條指令，不是一個名字 |

**第 3 題　畫面關著時，對它 say**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | 起一次不帶畫面的 CLI 答這一輪，接同一個對話（proto8 的做法） | 不用開畫面也能用。這一輪在答的時候不能 open（請改用 watch） |
| 乙 | 自動在背景把畫面開起來，再把話送進去 | 只有一條路，隨時接得上去看。每隻 eca 都掛著一個互動 CLI；起來要幾秒 |
| 丙 | 拒絕（返回碼非 0），請先 open | 最簡單。腳本要自己先 open |

**第 4 題　你在畫面上自己打的那一輪**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | 算一輪：status 是 busy；記進 history；發 done | `history ls` 看得到你打的；換新 CLI 對話時帶得進去；掛在 done 上的 hook（例如 goal 的催）也會跑 |
| 乙 | status 是 busy，但不進 history、不發事件（proto8） | aos 這邊的紀錄只有經 say 進來的；換新 CLI 對話時你打的那些都不在 |
| 丙 | 完全不管 | status 可能說 idle 其實在忙 |

**第 5 題　CLI 經 aos-mcp 叫 aos 工具，算誰叫的**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | `tools call --own`：算它自己的模型叫的，hook 看到 `via: llm` | 給一般 agent 寫的 hook（只擋外面叫的、或只管模型叫的）在 eca 上不用改。誰都能加 `--own`，它不是牆 |
| 乙 | 一律 `via: call` | tools call 擬稿一個字不動。hook 分不出是 eca 自己的模型還是外面的人 |
| 丙 | eca 另開 `X eca tools call` | 分得出來。同一條路寫兩次 |

三個方案下，done 的 `"tools"` 都是數 CLI 這一輪叫的全部工具（含它自己的 Bash、Edit），goal 才判斷得出有沒有進展。

**第 6 題　CLI 自己的 Bash，要不要經過 before_shell**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | 要：CLI 跑 Bash 之前 eca 發 before_shell（`via: cli`），擋得住，理由回給模型 | 一支 before_shell 的 hook 兩種 agent 都能用。CLI 每跑一次 Bash 多一次呼叫。你在畫面上打的 `!xxx` 不經過 |
| 乙 | 不要：條文寫明管不到，要擋用 CLI 自己的 hook | 條文少 3 行。before_shell 在 eca 上幾乎不會發 |

**第 7 題　eca 停的時候，畫面怎麼辦**

| | 做法 | 後果 |
|---|---|---|
| 甲【推薦】 | 馬上關（CLI 一起收），4 秒內 | 合盟約「停往下傳」。剛停完想回頭看畫面，看不到；對話還在，再起後 open 接得回 |
| 乙 | 延後 600 秒才關（proto8） | 停完還能看。eca 已經停了、CLI 還活著，它再叫 aos 工具會連不上；盟約要開例外 |
| 丙 | CLI 收掉，但 tmux 的 session 留著給人看最後的畫面，下次 open 才清 | 沒有活著的行程。Claude Code 是全螢幕畫面，結束後留下的可能是空的（沒試） |

## 八、AI 直接定的小細節（做了會報）

較大的一項，04 可以考慮升成拍板題：**`ctl cancel` 與改 history 之後換新的 CLI 對話**（照 v0.1.1、v0.1.2 的字面；代價是 CLI 讀過的檔、工具結果不在了）。另一個做法是 cancel 只打斷、不換對話，要在 agent 一小版多放寬一句。

其餘：
1. 版號：執行中的本體 v0.1.17、eca v0.1.2～v0.1.6；agent 原始碼不開新版。
2. 名字：「CLI 轉接」；`X/eca/screen`、`X/eca/session`；`S/eca/flags`、`settings`、`mcp/`、`tools_sub`；修正 `--own`、`--only`、watch 的 `-j`、`-w`。
3. tmux 名字的做法：`aos-<根基最後一段>-<雜湊前 6 碼>`；不安全的字換成 `_`。
4. 起 tmux 時清掉自己的 `AOS_*`；CLI 的環境寫在起它的指令裡。
5. `S/eca/flags` 一行一個 argv（解掉「不支援帶空白的參數」）。
6. aos-mcp 放 `$AOS_HOME/bin/`，不放 `tool/`；MCP 的 server 名叫 `aos`（工具在 Claude Code 裡是 `mcp__aos__<名字>`）。
7. eca 起來時不起 CLI；再起後不自動重開畫面。
8. 沒開畫面的一輪在答時 open 回非 0（不是等它答完再開）。
9. `-a` 經 `.sock` 叫時：畫面照開，返回碼非 0，最後一行照樣是名字。
10. 人打的那一輪不給 id、不發 received；人打的 `/xxx`、`!xxx` 不記進 history。
11. 人按 Esc＝沒問成（話留著）；`ctl cancel`＝丟掉。
12. `/` 開頭的話自己一輪。`/clear` 之後 history 清空，原文不留（照 v0.1.2「不留」；CLI 自己的紀錄檔還在）。
13. watch 沒有一輪在跑就馬上回 `idle`；`-w` 才等。
14. peek status 的欄位（cli、llm、session、screen、busy 或 idle）；peek usage 最多等 30 秒。
15. tokens 讀得到就印（改掉用量擬稿的佔位）；compact 完發 compacted。
16. 自動重試、冷卻（proto8 的 retry.json、cooldown.json）不進規範；要重試的掛 hook 在 llm_failed 上自己 say。
17. 中途把話寫進不帶畫面的 CLI（proto8 的 live_mail）、Claude Code 的跨 session socket，這版都不做。
18. 換新 CLI 對話時帶的紀錄上限照 proto8 的 48000 bytes，是實作。
19. codex 不搬；pi 第二。

## 九、原型改動估計（只估、沒動）

前提：tools call（I4）、停了再起、cwd 先在原型裡。

| 檔 | 動什麼 | 約幾行 |
|---|---|---|
| `proto9/experiments/agent-1207/agent.py` | 把 `run_round` 拆成可以換掉的一段；`handle1` 認 `eca` 這個頭；`tools call --own` | 60 |
| 新 `eca.py`（eca 本體） | 一輪的兩條路、對話 id、換新對話帶紀錄、人打的那一輪、pause／cancel、open／close／watch／peek、存檔多兩項 | 350 |
| 新 `lib/eca/claude`（轉接） | 組指令列（旗標、settings 合併、MCP 設定）、讀 stream-json、hook 進來的入口（UserPromptSubmit、Stop、PreToolUse、SessionStart、PreCompact）、數工具、讀 usage、看輸入框 | 280 |
| 新 `aos-mcp` | initialize、ping、tools/list、tools/call、cancelled、list_changed；拆收尾 | 180 |
| 新 `fake_claude`（測試用假 CLI） | 認 `-p`＋stream-json 與互動兩種；讀 bracketed paste；照 `--settings` 叫 hook；當 MCP client 叫一支工具；`/compact`、`/clear` | 160 |
| `run.sh` 新測項約 60 個 | 兩條路各答一輪；同一個對話接著；open／close／名字／`tmux has-session`；人打的那一輪；插話；輸入框有字不送；改 history 換新對話；cancel；Esc＝沒問成；pause；llm set；stop 時畫面關、再起接回；watch 四種結束；peek；aos-mcp 的 isError、list_changed、取消；`--own` 的 `via`；before_shell 擋 Bash；done 的 `"tools"`；layout-check 認 `X/eca/` | — |

程式合計約 1030 行，加測試。

- `run.sh` 用假 CLI，要有 tmux（這台是 3.4），不起模型。proto8 的 `py/tests/apps/eca/fake_claude*` 可以照著寫。
- 真的 CLI 另外一支 `real.sh`，要 tmux 與 Claude Code，用 haiku 跑約 15 項，人手動跑。假 CLI 驗不到的都在這裡：hook 欄位名、Esc 之後有沒有 Stop、畫面開著換 model、`--resume` 換 cwd、輸入框判斷。

## 十、證據不足

1. **沒有原型，沒起過 CLI。** 這份的每一個行為都是推的。
2. **來自 proto8 實測的**（Claude Code 2.1.32x）：`claude -p --resume` 讀第一個 result；UserPromptSubmit／Stop 當忙閒與回答；貼字的做法與 0.3 秒；`--settings` 只有最後一個算數；改 history 後換新對話帶紀錄；`/usage` 另起一次；`--agents` 與 PreToolUse 看 `agent_id`；list_changed 同一輪生效。版本換了要重驗。
3. **帶隊的 tmux 小實驗**（假 CLI）：bracketed paste、`pane_dead`、session 名的限制（F24～F27）。
4. **推的、沒驗過的**：
   - 預設 tmux server 上跑 Claude Code 的 hook、MCP 是否跟 proto8 的私有 socket 一樣（應該一樣，沒試）。
   - 清掉 `AOS_*` 起 tmux server 的做法。
   - 人按 Esc 之後怎麼認（F32 說不發 Stop，憑記憶）。
   - 忙的時候貼進去的話會不會發 UserPromptSubmit、怎麼對回哪幾句。
   - 畫面開著時讓 CLI 跟上新的 system、model（重起 CLI、同一個 tmux session）。
   - Claude Code 卡在權限提問時 eca 看不看得出來（記得有 Notification hook，沒查）。
   - Claude Code 能不能從對話的某一則接回去（有的話 cancel 不必整個換新對話），沒查。
   - PreToolUse 對子 agent 的 Bash 發不發。
   - `/usage` 花不花模型的額度。
5. **業界那份全憑記憶**，沒上網查。這份只用了它的大方向（hook 為主、不讀畫面、工具走 MCP stdio）。
6. **使用者對 eca 只說過第 26、27、29 段**。形狀、工具、history、停，全是 AI 推的；第 1、3、4 題尤其要他自己定。
7. **今天的擬稿都還沒拍板**：盟約、tools call、before_shell、用量與 compact。哪一份改了，這份的 v0.1.17、`--own`、`via: cli`、v0.1.6 要跟著改。
8. **pi 沒看細節**（蒐集只引了檔頭）。pi 沒有 hook，靠外掛回報；條文寫的「CLI 自己的通知」是不是蓋得住，要等做 pi 時才知道。
