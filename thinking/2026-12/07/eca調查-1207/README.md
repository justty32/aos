**已定案（12-08 早上第 188、189 段，第一版）**：寫成「eca agent規範v0.1.1」，在 `proto9/user-advice/20261207-aos呼叫格式.md`（接在 eca v0.1.0 後面）；全文、每句出處、沒進條文的、照字面之後的後果與拿不準的看 [06-第188到189段定案](06-第188到189段定案.md)。
- eca 規範**承繼** agent 規範：agent 規範每一條在 eca 上照字面，agent 系列不開新版（第 188 段「他承繼於agent規範，並在此之上額外規定一些邊緣狀況下的處理方式，還有open/close等使用方法」）。下面擬稿的「agent 開一小版」、05 的「0.讀法」都不用了。
- 第一版「純純把他當LLM接口再用，其他東西管不著」（第 189 段）：eca 的 llm 是一支 CLI 轉接、照 agent v0.1.3 被叫、回覆不帶 calls；aos 工具經 tools call；畫面裡跑的就是這支 CLI、同一個對話。
- 三樣邊緣都**不管**（不照下面的推薦）：人在畫面上自己打的不算一輪；CLI 自己的 Bash 不經 before_tool，要擋用 CLI 自己的 hook；CLI 自己動了它的對話，history 不跟著改。以後有需要另開規範。
- 下面擬稿的原始碼那版（`S/eca/`）、`X/eca/screen`、aos-mcp 的叫法、用量與 compact 的 eca 版等都沒進條文（留給實作；eca 上的 compact 照 agent v0.1.22 字面）。

（以下是答題前的草擬，留著當想法。）

這夾是「eca 補完」的調查與擬稿（搬移調查的介面 I5：身體是外面的 CLI agent——Claude Code、pi——跑在 tmux 裡的 agent，就是你在 proto8 每天用的 eca-claude），這份是給你看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 103 段（搬移第 1 題）：「…搬移這塊，第一題用甲。」（甲＝先搬 API 模型那條，eca 排第 5 步；所以這份是給以後用的草稿）
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」
- 第 129 段：「剩下的就一次全派出去吧」
- 你對 eca 說過的只有第 26、27、29 段（open 印 tmux 名字、`-a`、watch 隨時可退、peek 自動補 `/`、peek context 以後再開）。下面其餘的全是 AI 推的。

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動，沒有起任何 CLI 或模型。

**12-07 晚上改過一處：因第 136～140 段，before_shell 事件不做**（要擋 shell 指令改成在 before_tool 掛 `-b` 的攔截程式；第 146、147 段後寫進執行中的本體 v0.1.14，before_tool 的 `-b` 能擋也能改參數）。所以下面原本寫「eca 發 before_shell」的地方（結論第 5 點、eca v0.1.4 擬稿第 3 條、對照表、第 6 題）都改成「CLI 的 Bash 要不要經過 before_tool 的 hook」；第 6 題照樣留給你答。網頁：[`proto9/docs/pages/drafts-1207/eca.html`](../../../../proto9/archive/docs/pages/drafts-1207/eca.html)（桌面 `aos-規範草擬-1207/` 也有一份）。

## 結論

1. **難在哪**：一般 agent 的一輪是「agent 問模型 → 模型要工具 → agent 叫工具」。eca 的一輪整個在 CLI 裡：CLI 自己叫工具、自己存對話。agent 規範裡講「一輪裡面」的幾條（llm 的呼叫格式、pause 停在兩步之間、cancel 等於沒發生、history 改了下次起生效），eca 沒辦法照字面做。
2. **推薦的形狀**：
   - eca 是另一支本體。收話、listen、chat、status、hook、emit、goal、存檔、kernel 都跟 agent 共用，只把「一輪」換成「把話交給 CLI、等 CLI 答完」。
   - 原始碼的 `S/agent/llm` 那一行直接寫一支「CLI 轉接」，例如 `…/eca/claude --model opus`。所以 `X agent llm set` 換 model 跟一般 agent 打法一樣。
   - agent 系列開一小版（約 10 行），只放寬一件事：「一輪可以整個交給外面做」。這是盟約擬稿的規矩：疊在上面的 eca 不能自己改 agent 的條文。
   - 其餘 agent 的呼叫，eca 全部照收，沒有一個回「不收」。
3. **畫面**：照你第 26 段的話，開在預設的 tmux server。名字整台不重複，例如 `aos-3-a1b2c3`，`tmux attach -t aos-3-a1b2c3` 直接接得上。畫面關著時，話照樣答：起一次不帶畫面的 CLI（proto8 的 `claude -p --resume`），接同一個對話。
4. **忙閒與回答**：靠 CLI 自己的 hook（Claude Code 的 UserPromptSubmit、Stop），不看畫面猜。**你在畫面上自己打的那一輪也算一輪**：status 是 busy，記進 history，發 done。
5. **工具**：
   - `$AOS_HOME/bin/aos-mcp <X>` 是一支 MCP server，替 CLI 列 `X agent tools ls -j`、叫 `X agent tools call --own <名字>`，所以 aos 工具照樣過驗參數與 hook。
   - CLI 自己的 Bash 跑之前，eca 替它發 before_tool（`via: cli`），掛在上面的 `-b` hook（例如攔截程式）擋得住、也能改指令（第 6 題）。
   - CLI 自己的其他工具（Write、Edit…），agent 管不到，條文寫明。
6. **改 history**：
   - `history append` 會跟下一句一起交給 CLI，不換對話。
   - `rm`、`set`、`summarize`、`ctl cancel` 改到過去的，下一輪換一個新的 CLI 對話，把紀錄帶進去。proto8 就是這樣做的。
7. **停**：CLI 和畫面算 eca 自己的一部分，停就一起收，4 秒內。再起之後，下一輪接回原來的對話。
8. **量**：條文約 85 行（agent 一小版、eca 原始碼一版、eca 執行中四版）。原型約 1050 行，含一支假 CLI；要先有 `tools call`（I4）。
9. 要你定的有 **7 題**，見下面。其餘的小地方是 AI 取的，都標了。

## 擬稿（全部【擬】；版號 AI 取的）

今天別的擬稿已經佔了執行中的本體 v0.1.12～v0.1.16、eca v0.1.1（用量與 compact 的佔位）、原始碼 v0.1.6（檢查時呼叫）。所以這裡取：執行中的本體 v0.1.17；另起一個「eca・原始碼」系列 v0.1.0；eca v0.1.2～v0.1.5（v0.1.5 取代 v0.1.1 那個佔位）。進 UA 時照當時的順序重編。

```
aos agent規範v0.1.17・執行中的本體（一輪交給外面做的agent）【擬】：
    v0.1.3的「呼叫llm」（stdin、stdout的格式）、v0.1.4的「呼叫llm時，stdin的tools就是各支的tooldef」，說的是agent自己跑一輪時怎麼做。
    疊在這份上面的規範，可以把一輪整個交給外面做（例如eca交給CLI），怎麼交由那份規範定。這種agent：
        1.對外的呼叫一個不少：say、ask、listen、chat、ctl、status、history、system、llm、tools、hook、emit、goal照樣收，返回碼照舊。
        2.llm照舊是一個路徑與參數，X agent llm、llm set照舊；那份規範可以只收它會用的那幾種，別的返回碼非0。
        3.各條裡的「兩步之間」「下次問模型」「問模型之前」，在這種agent上是「兩輪之間」「下一輪開始」「把一輪交出去之前」；「沒問成」是交出去的那一輪沒做成。
        4.工具是外面那個在叫：經agent叫的（tools call）照樣驗參數、發before_tool、tool；外面自己的工具agent看不到，由那份規範寫明。done的 "tools" 怎麼數，由那份規範定。
        5.compact（v0.1.16【擬】）：可以交給外面做；-k、-n、auto、check可以不收（返回碼非0），compacted事件的欄位可以少。

aos eca agent規範v0.1.0・原始碼（依agent規範・原始碼v0.1.3，領域爲eca）【擬】：
    eca的原始碼是一份agent原始碼（kernel exec <S> 起成一隻eca），多一個 S/eca/ 夾。
    1.S/agent/llm：一行，路徑是一支CLI轉接，後面是給它的參數。例如 /opt/aos/lib/eca/claude --model opus --effort high。
        CLI轉接：替eca起CLI、交話、讀回答的程式，一種CLI一支。eca怎麼叫它是實作，這版不定。
      S/agent/system、S/agent/tools/、S/agent/hooks/ 照agent原始碼v0.1.3。
    2.S/eca/ 底下（都可以沒有；照agent原始碼v0.1.3的找檔規則）：
        S/eca/flags：多給CLI的旗標，一行一個argv（一個argv裡可以有空白）。轉接自己會帶的那幾個不准寫，寫了起不來。
        S/eca/settings：CLI自己的設定（例如Claude Code的settings，裡面可以掛CLI自己的hook）；跟eca要用的併在一起。
        S/eca/mcp/：別的MCP server，一台一個檔。
        S/eca/tools_sub：一行一個工具名；CLI自己再起的子agent只拿得到這幾支aos工具。沒有這個檔就一支都不給。
        哪支CLI認哪幾項，由那支轉接說明；不認的不理。
    3.S eca flags 這類呼叫就是印出那個檔（呼叫格式第4條）。只能看。
    4.S agent ask（agent原始碼v0.1.1，可選）：有做的話不開畫面。

aos eca agent規範v0.1.2（一輪；依agent規範v0.1.17・執行中的本體）【擬】：
    eca是一輪交給外面做的agent（agent v0.1.17）：外面就是CLI。
    1.起來時不起CLI、不開畫面；第一句話來了才起。
        CLI起在這個proc的cwd（agent v0.1.13）。env給 AOS_AGENT_SELF 與 AOS_KERNEL（都是這隻的根基）；eca自己被起時拿到的AOS_PROC_SELF、AOS_KERNEL不往下傳。
    2.一輪：把收下的話交給CLI，等CLI這一輪答完；回答＝CLI這一輪最後的回覆文字。
        畫面開著：話送進畫面裡的CLI，跟人打的一樣出現在畫面上。
        畫面沒開：起一次不帶畫面的CLI，答完就結束。
        兩種接的是同一個CLI對話；對話的id記在 X/eca/session（可讀檔）。
    3.busy＝CLI正在答（不管是誰起的頭）。在不在答、答完了沒，靠CLI自己的通知（例如Claude Code的hook），不看畫面猜。
        CLI的通知回到eca的路放在 X/eca/ 底下，是實作，不算介面。
    4.話什麼時候算「收進這一輪」（agent v0.1.0的ask逾時）：交給CLI的那一刻。
      正在答時又來話（agent v0.1.0的插話）：畫面開著就馬上送進去，CLI自己在下一步之前收，共用這一輪的回答；畫面沒開，等這一輪完，下一輪一起送。--queue照舊。
    5./開頭的話是CLI自己的指令（例如 /compact、/clear）：原樣交給CLI，自己一輪，不跟別句併；回答是CLI印的，可以是空的。
    6.畫面的輸入框裡有人打到一半的字、或畫面停在CLI自己的選單（例如權限提問）：先不送，等好了再送；不清人的字，不替人按鍵。等的原因寫進status第二行之後。
    7.人在畫面上自己打的一輪也算一輪：status是busy；答完，history記一則user、一則assistant，發done（"ids" 是空的）。不發received、不經before_received。
        人在畫面上打的CLI指令（/xxx、!xxx）不記。
    8.history：eca這邊只記話與每輪最後的回答；CLI中間叫的工具在CLI自己的紀錄裡，history ls看不到。
        history append：加的那幾則跟下一輪的話一起交給CLI，不換對話。
        history rm、set、summarize改到已經交給CLI的、或ctl cancel：下一輪換一個新的CLI對話，把history帶進去（太長只帶後面的；上限是實作）。
        CLI那邊接不回原來的對話時（例如換了cwd、換了另一種CLI）也一樣。
        eca自己爲了跟上CLI改的不算（第7條、CLI壓過換成摘要、/clear清空）。
    9.system set、llm set：下一輪起生效，對話接著。畫面開著時，eca在兩輪之間讓畫面裡的CLI跟上。
        llm set只收CLI轉接；不是的返回碼非0，stdout用英文說明。換成另一種CLI，照第8條換新對話。
    10.ctl pause：這一輪做完才停住，不再把話交給CLI；人在畫面上打的不擋。ctl resume照舊。
       ctl cancel：打斷CLI這一輪（畫面開著送中斷鍵，沒開就收掉那個CLI），照agent v0.1.1、v0.1.8拿掉history裡的、發cancelled；下一輪換新的CLI對話（第8條）。
       人在畫面上自己打斷的（例如按Esc）、或畫面被關掉：算這一輪沒問成（agent v0.1.3）：話留著；已經在CLI對話裡的不再送，下一輪的回答照樣算它們的。
    11.事件：before_llm在把一輪交給CLI之前發一次（人打的那輪不發）；llm_failed是這一輪沒做成（CLI出錯、被打斷）。
        done的 "tools"：CLI這一輪叫了幾次工具，它自己的（例如Bash）與aos的都算。
    12.停（ctl stop、被kernel收掉、sleep）：CLI與畫面是eca自身的一部分（盟約第7條），一起收掉，照盟約一d在4秒內；沒答完的話照agent v0.1.9留著。
        再起之後是idle、畫面沒開；下一輪接著原來的CLI對話。

aos eca agent規範v0.1.3（畫面；補v0.1.0）【擬】：
    1.open印的名字xxx：預設的tmux server上的一個session名，整台不重複，只用英文、數字、底線、-；同一隻eca每次開都是同一個名字。
        開著時 X/eca/screen 是一行這個名字（X eca screen 印的一樣）；沒開時是空的。
        「已經開著」＝這個session在、裡面的CLI還活著。CLI自己結束了（例如人打 /exit）就是沒開。
        沒開畫面的一輪正在答時不能open：返回碼非0，stdout用英文說明，請等它答完或用watch。
        -a 在交給對方執行時（.sock、.in/.out）：不開，返回碼非0，stdout用英文說明-a只能自己執行。
        tmux不在、CLI不在、名字被別人用了：返回碼非0，stdout用英文說明。
    2.close：正在回答（busy）就拒絕，人打的那一輪也算。close之後照樣能say（v0.1.2第2條）。
    3.watch：一行一件事（CLI說的話、叫了哪支工具、成功與否），給人看的文字；-j 改成一行一個JSON。
        沒有一輪在跑：馬上結束，返回碼0，stdout一行 idle；-w（--wait）改成等下一輪開始。
        這一輪答完，返回碼0；被丟掉、沒做成，返回碼1，最後一行是原因；agent停了，照agent v0.1.12回 agent stopped、返回碼1。
        看的人斷線不影響它；可以好幾個人同時看。
    4.peek status：eca自己答，不問CLI、不起東西。一行一項（名字 TAB 值）：cli、llm、session、screen、busy或idle；後面可以再加。
      peek usage：另起一個CLI問，不碰這隻的對話、不往畫面送字；最多等30秒。那支CLI沒有這個指令，返回碼非0。
      唯讀的（檢查時可以叫）：peek status、X eca screen、X eca session。其餘都不是。

aos eca agent規範v0.1.4（工具；依agent規範的tools call【擬】、執行中的本體v0.1.14）【擬】：
    1.aos工具經aos-mcp交給CLI：$AOS_HOME/bin/aos-mcp [--only <檔>] <X>，一支stdio的MCP server；X是這隻eca的根基（絕對路徑）。eca起CLI時替它接上。
        列工具＝X agent tools ls -j；叫工具＝X agent tools call --own <名字>，參數走stdin。
        它是自己執行的包裝（呼叫格式v0.0.11）：把收尾拿掉；返回碼非0（含沒收尾的125）就回isError，stdout照樣當內容。
        每次叫完重跑一次 tools ls -j，跟上次不一樣就通知CLI清單變了。一次呼叫一條連線，不互等。CLI取消一次呼叫＝把那條連線關掉。
        --only <檔>：只列、只叫檔裡的名字（一行一個）；給子agent用。
    2.tools call --own：eca加的修正，說這次是它自己的CLI叫的；事件JSON的 "via" 是 "llm"。其餘照tools call。誰都能加，不是牆。
    3.CLI自己的工具（Bash、Write…）不經agent：不驗參數，不發before_tool、tool。
        例外：CLI要跑shell指令之前（例如Claude Code的Bash），eca替它發before_tool：{"agent", "name": CLI的工具名（例如 Bash）, "id", "args": CLI給的參數, "via": "cli"}；不驗inputSchema。
            掛在before_tool的-b照執行中的本體v0.1.14第2條：擋下時理由回給CLI的模型；改過的參數交回CLI去跑（CLI收不收得下改過的參數，看那支CLI的hook）；寫壞照樣放行。
            不發tool事件（CLI自己跑，eca拿不到結果）。
        人在畫面上自己跑的（!xxx）、CLI不通知的，不經過。
        要再細管CLI自己的工具，用CLI自己的hook（原始碼的S/eca/settings）。
    4.CLI自己再起的子agent：只拿得到原始碼S/eca/tools_sub列的aos工具；沒列就一支都不給。它們經Bash自己叫aoscall的擋不住。

aos eca agent規範v0.1.5（用量與compact；取代v0.1.1【擬】那個佔位）【擬】：
    X agent tokens：從CLI的紀錄讀得到就照印（last＝CLI最近一次問模型的；total＝這隻eca經手的各輪加起來）；讀不到的照「不知道」印。額度照舊 peek usage。
    X agent compact [指示]：等同 X agent ask /compact [指示]，CLI自己壓，等它做完才回。-k、-n、auto、check不收（agent v0.1.17第5點）：返回碼非0，stdout用英文說明。
    壓完（誰起的頭都算，CLI自動壓的也算）：history照v0.1.2第8條換成摘要，用emit發compacted（JSON只有 "agent"、"n"、"auto"）。原文在CLI自己的紀錄裡，eca不另留。
```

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
$ echo '外面剛替你跑了 build' | aoscall $X agent history append     # 不換對話，下一輪一起交給 CLI
$ aoscall $X agent history rm 1-2                       # 改到過去的：下一輪換新的 CLI 對話，帶第 3 則以後
```

## eca 做到哪

「一小版」＝agent v0.1.17【擬】；「eca N」＝eca v0.1.2 第 N 條。全表在 03 第五節（中間稿已刪，看 git 歷史）（append 那格照 04 的 K3 改過）。

| agent 的項目 | 在 eca 上 |
|---|---|
| say、ask（`-t`、逾時退回或 3）、listen、chat、`--queue`、返回碼 3 | 照做。「收進這一輪」＝交給 CLI 的那一刻（eca 4） |
| 插話（併進這一輪） | 畫面開著：馬上送，CLI 自己收；畫面關著：等下一輪（一小版第 3 點） |
| ctl pause／resume | 兩輪之間停，不再交話給 CLI；一輪裡面停不住（一小版第 3 點、eca 10） |
| ctl cancel（含 `<id>`）、cancelled | 照做：打斷 CLI、history 拿掉、下一輪換新 CLI 對話（eca 10） |
| status | 照做；busy 也包括你在畫面上打的那一輪（eca 3、7） |
| history ls | 只有 user、assistant 兩種；工具來回在 CLI 自己的紀錄裡（eca 8） |
| history append | 照做：跟下一輪的話一起交給 CLI，不換對話（eca 8） |
| history rm／set／summarize | 照做：下一輪換新 CLI 對話，帶紀錄（eca 8） |
| system、system set | 照做：附加在 CLI 自己的系統提示後面，下一輪起生效（eca 9） |
| llm、llm set | 照做：路徑是 CLI 轉接，只收轉接（eca 9、一小版第 2 點） |
| 呼叫 llm 的格式（v0.1.3） | 不照：CLI 不是這種 llm（一小版第一句） |
| tools add／rm／ls／get、驗 inputSchema、`AOS_AGENT_SELF` | aos 工具照做，經 aos-mcp 給 CLI；CLI 自己的工具不驗（eca v0.1.4） |
| hook、`-b`、notify 順序、emit | 照做 |
| received、before_received | 照做；你在畫面上打的不發（打進去了，擋不了） |
| done、`"tools"` | 照做；`"tools"`＝CLI 這一輪叫的全部工具；你打的那一輪也發，`ids` 是空的 |
| tool、before_tool | aos 工具照做（`via: llm`）；CLI 自己的工具不發 |
| before_llm、llm_failed | 一輪一次：交給 CLI 之前；沒做成、被打斷算 llm_failed（eca 11） |
| goal | 照做；催的那句是新的一輪 |
| 停了再起、也是 kernel、cwd、stop 時 listen 馬上回 | 照做；多存 CLI 對話的 id；換了 cwd 就換新 CLI 對話；watch 也馬上回 |
| tools call、tools ls -j（擬） | 照做；多一個 `--own`（eca v0.1.4） |
| before_tool 的 `-b` 能改參數（v0.1.14） | 照做；多發一種：CLI 自己的 Bash，`via: cli`（第 6 題） |
| tokens（擬） | 從 CLI 的紀錄讀；讀不到印 `-`（eca v0.1.5） |
| compact（擬） | 交給 CLI 自己壓；`-k`、`-n`、`auto`、`check` 不收（一小版第 5 點） |

## 跟著要動的現有條文與別份擬稿

- eca v0.1.0 的 open、close、watch、peek 照留；v0.1.3 只補細節（名字、`X/eca/screen`、watch 的結束、peek 的欄位）。
- 用量與 compact：eca v0.1.1 佔位由 v0.1.5 取代；「`-k`、`-n`、`auto`、`check` 不收」照盟約改寫在 agent v0.1.17 第 5 點；壓完改成發 compacted（少欄位）。
- tools call：多一個修正 `--own`；before_tool 的 `via` 多一個值 `cli`（原本寫在 before_shell，因第 136～140 段 before_shell 不做，改到 before_tool）。
- 檢查時呼叫：eca 的唯讀呼叫是 `peek status`、`X eca screen`、`X eca session`；「peek 會往畫面送字」拿掉。
- 盟約一：加一句「eca 的 CLI 與畫面是它自身的一部分」。
- 搬移 I5 草樣：`S/eca/cli` 改成 `S/agent/llm`＋`S/eca/`；`tool/aos-mcp` 改成 `bin/aos-mcp`。

## 方案比較

整體形狀（第 1 題）：

| 方案 | 做法 | 你在畫面上打的那一輪 | `llm set` 換 model | pause、cancel、history | agent 條文要動 | 合不合盟約 |
|---|---|---|---|---|---|---|
| **甲 另一支本體＋`S/agent/llm` 是 CLI 轉接＋agent 一小版（推薦）** | eca 本體自己跑「一輪」，其餘跟 agent 共用 | 看得到（busy、history、done） | 跟一般 agent 一樣 | 都收：兩輪之間停；cancel、改過去的 history 換新 CLI 對話 | 約 10 行 | 合：放寬寫在 agent 系列 |
| 乙 同甲，但 CLI 寫在 `S/eca/cli` | 同上 | 看得到 | `X agent llm` 要另外定 | 同上 | 約 12 行，還要交代 llm | 合 |
| 丙 一般 agent＋CLI 小殼當 llm | agent.py 不動，殼只把最後幾句交給 CLI | 看不到：status 說 idle 其實在忙 | 一樣 | pause 字面成立但沒用；cancel 停不了 CLI | 0 行 | 全合 |
| 丁 只做畫面 | 話一律打進畫面，畫面關著不答 | 看得到 | — | — | 要寫「關著不能 say」 | 跟 close「對話保留」的用意不合 |
| 戊 做不到的回非 0 | eca 寫「不收 history rm、llm set…」 | 看得到 | 回非 0 | 回非 0 | 0 行 | 不合：等於拿掉 agent 的必有項 |

各題推薦一覽：

| 題 | 推薦 | 主要代價 |
|---|---|---|
| 1 形狀 | 甲：另一支本體、`S/agent/llm` 是 CLI 轉接、agent 一小版 | agent 多一小版；原型要把「一輪」拆出來 |
| 2 tmux | 甲：預設 server、名字整台不重複 | 你的 `tmux ls` 看得到它們 |
| 3 畫面關著 | 甲：起一次不帶畫面的 CLI | 兩條路；那一輪在答時不能 open |
| 4 你打的那一輪 | 甲：算一輪、記進 history | goal 的催在你打完之後也會跑 |
| 5 停時畫面 | 甲：馬上關 | 停完不能回頭看畫面 |
| 6 CLI 的 Bash | 甲：經過 before_tool 的 `-b` hook | 每跑一次 Bash 多一次呼叫；改過的參數要 CLI 吃得下 |
| 7 aos 工具算誰叫的 | 甲：`--own`，`via: llm` | 誰都能加 `--own`，不是牆 |

## 拍板題（7 題）

「第 N 段」指你回這題時的段號。可以一次答好幾題，沒意見的說「照推薦」。

**第 1 題　eca 的身體、原始碼、做不到的必有項**（三件事綁在一起問）

為什麼要問：CLI 不是 v0.1.3 那種 llm。盟約擬稿說疊上去的只能加，所以「做不到字面」的那幾條要有地方交代。

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | 另一支 eca 本體；`S/agent/llm` 指 CLI 轉接；agent 開一小版 v0.1.17，只放寬「一輪可以交給外面做」；其餘 agent 的呼叫全收 | `llm set` 換 model 兩種 agent 一樣打；你在畫面上打的看得到。agent 多約 10 行；`history rm／set／summarize`、`ctl cancel` 之後會換新的 CLI 對話 |
| 乙 | 同甲，但 CLI 寫在 `S/eca/cli`，`S/agent/llm` 不放 | CLI 不跟 llm 混在一起。`X agent llm` 在 eca 上要另外定（印 `S/eca/cli`，或回非 0） |
| 丙 | 一般 agent，把 llm 換成一支 CLI 小殼 | agent 條文與原型都不動。你在畫面上打的那一輪 agent 不知道（status 說 idle）；cancel 停不了 CLI |

**第 2 題　畫面的 tmux 開在哪、名字是什麼**

為什麼要問：你第 26 段要「stdout 最後一行是 xxx，用 `tmux attach -t xxx` 接上」。這只在預設的 tmux server 上成立；proto8 每隻用自己的 socket，名字都叫 `cli`，這樣接不到。

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | 預設的 tmux server；名字像 `aos-3-a1b2c3`（根基最後一段＋路徑雜湊），整台不重複 | `tmux attach -t aos-3-a1b2c3` 直接接上。你的 `tmux ls` 會看到它們；你自己的 tmux 設定、前綴鍵照用；`tmux kill-server` 會全關（對話還在） |
| 乙 | aos 自己一個 server（`tmux -L aos`） | 跟你自己的 tmux 分開。要打 `tmux -L aos attach -t xxx`，或用 `open -a` |
| 丙 | 每隻自己的 socket（proto8），名字都叫 `cli` | 最後一行只能印整條指令，不合第 26 段 |

**第 3 題　畫面關著時，對它 say**

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | 起一次不帶畫面的 CLI 答這一輪，接同一個對話（proto8 的 `claude -p --resume`） | 不開畫面也能用，最穩（有結構化的結果）。這一輪在答時不能 open（請用 watch 或等它答完） |
| 乙 | 自動在背景把畫面開起來，再送進去 | 只有一條路，隨時接得上去看。每隻 eca 都掛著一個沒人看的互動 CLI，起來要幾秒 |
| 丙 | 拒絕，請先 open | 最簡單。腳本要自己先 open |

**第 4 題　你在畫面上自己打的那一輪**

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | 算一輪：status busy；答完記進 history（一則 user、一則 assistant）；發 done（`ids` 是空的） | `history ls` 看得到你打的；換新 CLI 對話時帶得進去；掛在 done 上的 hook（例如 goal 的催）在你打完之後也會跑 |
| 乙 | busy，但不進 history、不發事件（proto8） | aos 這邊的紀錄只有經 say 進來的；換新對話時你打的那些都不在 |
| 丙 | 完全不管 | status 可能說 idle 其實在忙 |

**第 5 題　eca 停的時候，畫面怎麼辦**

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | 馬上關（CLI 一起收），4 秒內 | 合盟約「停往下傳」。剛停完想回頭看畫面，看不到；再起後 open 接得回對話 |
| 乙 | 延後 600 秒才關（proto8） | 停完還能看。eca 已經停了、CLI 還活著，它叫 aos 工具會連不上；盟約要開例外 |
| 丙 | CLI 收掉，tmux 的 session 留著給人看最後的畫面，下次 open 才清 | 沒有活著的行程。全螢幕的 CLI 結束後留下的畫面可能是空的（沒試） |

**第 6 題　CLI 自己的 Bash，要不要經過 before_tool 的 hook**

為什麼要問：第 38 段「之後可以開新版本，做before_shell這種」；第 136～140 段改成不加 before_shell 事件，要擋 shell 指令就在 before_tool 掛 `-b` 的攔截程式（執行中的本體 v0.1.14）。在 eca 上，會跑任意指令的就是 CLI 的 Bash，而它不經過 agent 叫工具那條路；不接的話，攔截程式在你每天用的那種 agent 上一次都不會被叫到。

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | 要：CLI 跑 Bash 之前（靠 CLI 自己的 hook 通知 eca，例如 Claude Code 的 PreToolUse），eca 替它發 before_tool（`name` 是 CLI 的工具名、`via: cli`）；`-b` hook 照 v0.1.14 擋、放行或改參數；擋下的理由回給 CLI 的模型 | 一支攔截程式兩種 agent 都能用，只要它的對照表多一列 CLI 的 Bash（例如 `"Bash": "command"`）。改過的參數要交回 CLI 去跑，CLI 吃不吃得下要另看（Claude Code 的 PreToolUse 據記憶能回改過的輸入，沒驗）。你在畫面上打的 `!xxx` 不經過；不是牆 |
| 乙 | 不要：寫明管不到，要擋用 CLI 自己的 hook（`S/eca/settings`） | 條文少 3 行。攔截程式在 eca 上幾乎不會被叫到 |

**第 7 題　CLI 經 aos-mcp 叫 aos 工具，算誰叫的**

為什麼要問：tools call 擬稿讓 hook 分「模型叫的」（`via: llm`）與「外面叫的」（`via: call`）。eca 的模型叫工具，走的也是 tools call。

| | 做法 | 後果 |
|---|---|---|
| **甲【推薦】** | aos-mcp 用 `tools call --own`：算它自己的模型叫的，hook 看到 `via: llm` | 給一般 agent 寫的 hook（只擋外面叫的、或只管模型叫的）在 eca 上不用改。誰都能加 `--own`，不是牆 |
| 乙 | 一律 `via: call` | tools call 擬稿一個字不動。hook 分不出是它自己的模型還是外面的人 |
| 丙 | eca 另開 `X eca tools call` | 分得出來。同一條路寫兩次 |

三案下，done 的 `"tools"` 都是數 CLI 這一輪叫的全部工具（含它自己的 Bash）。這樣 goal 才判斷得出有沒有進展。

**不問，但要讓你知道的**：
- `history rm／set／summarize`、`ctl cancel` 之後，下一輪會換一個新的 CLI 對話、把紀錄帶進去。這是照 v0.1.1「等於沒發生過」、v0.1.2「下次起生效」的字面。代價是 CLI 讀過的檔、工具結果都不在了。要留前文，就在畫面上按 Esc：算「沒問成」，話留著，不換對話。`history append` 不換。
- 這份是第 5 步，要先有 `tools call`（I4）、停了再起、cwd。

**不問，AI 取的（做了會報）**：
- 名字：「CLI 轉接」、`X/eca/screen`、`X/eca/session`、`S/eca/flags`（一行一個 argv，解掉「不支援帶空白的參數」）、`settings`、`mcp/`、`tools_sub`、`--own`、`--only`、watch 的 `-j`、`-w`。
- tmux 名字 `aos-<根基最後一段>-<路徑雜湊前 6 碼>`，不安全的字換 `_`。eca 叫 tmux 一律用預設的 socket；起 tmux 時清掉自己的 `AOS_*`。CLI 拿到的 env 是 `AOS_AGENT_SELF` 與 `AOS_KERNEL`（都是這隻自己）。
- eca 被 kernel 起來時不起 CLI，第一句話來了才起（kernel exec 要一秒內回）。再起後不自動開畫面。
- `open -a` 經 `.sock` 叫：不開，回非 0（agent 第 5 條：非 0＝沒做）。
- `/` 開頭的話自己一輪；`/clear` 之後 history 清空；CLI 壓過之後 history 換成摘要，發 compacted（只帶 `agent`、`n`、`auto`）。
- 人按 Esc、畫面被關掉＝這一輪沒問成，已經在 CLI 對話裡的話不再送。
- 輸入框裡有人在打、或 CLI 停在選單（例如權限提問）：不送、不清字、不替人按鍵，原因寫進 status。這是唯一要讀畫面的地方。
- watch 沒有一輪在跑就馬上回 `idle`；`-w` 才等。peek status 的欄位：cli、llm、session、screen、busy 或 idle；peek usage 最多等 30 秒。
- `X agent tokens` 從 CLI 的紀錄讀得到就印（改掉用量擬稿「不知道」的佔位）。
- 自動重試、冷卻（proto8 的 retry、cooldown）不進規範；要重試的掛 hook 在 llm_failed 上。Claude Code 的跨 session socket、live_mail 這版不做。
- aos-mcp 放 `$AOS_HOME/bin/`（`tool/` 是放 tooldef 工具的）；MCP 裡的名字叫 `aos`。
- Claude Code 先做，pi 第二，codex 不搬。CLI 轉接的介面這版不寫進條文，等 pi 做完再定。

## 證據不足

- **沒有原型，沒起過 CLI。** Claude Code 的行為照 proto8 的實測（2.1.32x）與記憶。
- 帶隊自己用假 CLI 在 tmux 3.4 試過：bracketed paste 時多行、中文、引號原樣到；CLI 沒開 bracketed paste 時多行會半路送出；CLI 死了看得出來（`pane_dead`）。沒在預設 server 上跑過真的 Claude Code。
- 推的、沒驗：按 Esc 之後怎麼認（「不發 Stop」是憑記憶）；忙的時候貼進去的話怎麼對回哪一輪；畫面開著讓 CLI 跟上新的 system、model；`history append` 的那幾則怎麼標角色；權限提問看不看得出來；`/usage` 花不花額度。
- 業界那份全憑記憶，沒上網查。
- 今天的擬稿都還沒拍板（盟約、tools call、用量與 compact、檢查時呼叫）。哪份改了，這份要跟著改。before_shell 那份第 136～140、146 段定了（不做 before_shell 事件，before_tool 的 `-b` 能擋能改，條文在執行中的本體 v0.1.14），這份已照改。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | eca 與 agent 各版條文對 eca 的意思、你的原話、原型的一輪怎麼跑與 eca 的兩條路、今天別份擬稿碰到 eca 的地方、27 個缺口 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | proto8 eca 的定義夾、指令列、tmux、話怎麼進、答案與忙閒、aos-mcp、tools_sub、peek、compact、pi／codex、已知限制、保留／丟／改表 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | tmux 驅動、無頭模式、hook 判閒、MCP 給工具、斜線指令與用量、tmux 多 agent 專案、9 種模式（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F32（含 tmux 小實驗）、要回答的 Q1～Q17、約束、方案空間 | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 形狀組合比較、逐題設計、條文擬稿、eca 做到哪表、替代方案、拍板題初稿、原型估計 | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 核對 03（K1～K9：版號改排、`-a` 不開、append 不換對話等）、10 個邊緣、條文定稿、拍板題定稿、要跟著改的別份擬稿、原型清單 | opus |
