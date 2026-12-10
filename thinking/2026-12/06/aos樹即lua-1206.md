使用者 12-06 晚的靈感「把整棵 aos 檔案樹當成 Lua：read／write／exec＝get／set／call，介面＝Go 的 interface、強制實作時就是 class define，也能當 function define」攤開來看：哪裡對得準、哪裡對不上、推得出哪些設計依據、跟今天已定的規則有沒有出入、給他的題（線 lua-lens-1206，fable，只讀只想，沒改程式）。

← [2026-12-06](README.md)｜規範：[proto9/spec/iface.md](../../../proto9/archive/spec/iface.md)、[proto9/spec/tool.md](../../../proto9/archive/spec/tool.md)｜今天相關的：[只留aosm-1206](只留aosm-1206.md)、[agent-tool基於介面-1206](agent-tool基於介面-1206.md)、[四合一agent-1206](四合一agent-1206.md)

# aos 樹即 Lua

## 使用者原話（12-06 晚，逐字）

> 對了，在介面設計上，我有一些靈感想法，可以讓fable去想想：把整個aos檔案樹，視為lua，rea write exec就分別是get set call，好吧，嚴格來說是fork，但就把它當作普通的call，只是固定都用coroutine。介面就是golang的interface，只是當我們強制某物件必須實作該介面時，某種意義上他就是class define了，好比c++ virtual class。從這個角度去看，把他當class define，再回去看那些把函數當第一級成員的，就會發現它也能作為function define。我在想，是否lua的程式設計原則也能套用到我們這邊，用來做為我們介面設計的依據，或是拿tupescript,javascript做參照。

全文標記：沒有標的都是【擬】（這份的讀法，他看到可以撤）；「定」才是他說過的。所有 aos 的例子都是**示意**，不是格式提案，不替他設計 `.aosm`。語言事實都上網對過，出處在文末，文中用〔L〕〔T〕〔J〕〔G〕〔S〕加節名標。

## 結論

1. **這個比喻站得住，而且比字面還準。** 資料夾＝table、路徑＝鍵鏈、不存在＝nil、可執行檔＝函式值、跑著的 proc 那一格＝coroutine 物件，都對得上。連「write 不能指定位址」都對得上：Lua 的字串不可變，要改只能整串換。
2. **最準的對應不是「裸的 table」，是「三個操作各自可有可無的代理物件」。** v0.1 說 read／write／exec「沒做沒關係」，這正是 Lua 的 metatable（`__index`、`__newindex`、`__call`）或 JavaScript 的 Proxy（`get`、`set`、`apply`）那種物件：長得像資料，其實每個操作背後都可以是程式。
3. **對不上的主要三處**：write 比 set 寬（可以是追加，其實是「送一則訊息」）；exec 的回傳只有退出碼（stdout 不在基礎裡，但 tool 已經在靠它）；proc 是真的同時跑，Lua 的 coroutine 是輪流跑、沒有搶資源的問題。這三處都該遷就 aos，但各有一小件可以從 Lua 借。
4. **「介面＝Go interface」完全成立**，aos 還更徹底（是對活的東西現場量）。「強制實作＝class define」「對函式就是 function define」也成立：tool 的 `NAME.json` 就是函式簽名，而且它像 TypeScript 的 `.d.ts`（宣告與實作分開、宣告是「信」的不是「驗」的）。
5. **這個視角對今天卡住的幾題有話說**（都只是依據，讓他裁）：「target 要有 `.aos/.exec`」應該改用「這個東西 exec 得動」來講；`.aosm` 的設定可以照「什麼事發生時由誰處理」來整理；「每個成員都合某介面」「可有可無」「不准多」是型別語言裡現成的三個詞；四合一撞在「整個夾被執行」只有一個位子。
6. **Lua 自己的教訓也要一起借**：「只給機制、不給政策」讓語言很小，但作者事後承認模組那塊太晚給共同做法，害大家的程式互不相通。對 aos：規則 1（一支程式說了算）是萬能機制，但看得穿、能組合的宣告式介面（規則 5、schema-check）才是讓 AI 與工具能共用的那一半，兩邊都要。

## 給他的題（短）

前四題可以裁，也可以先放著；第五題是方向，不用裁。

**題 1　exec 當 call 看，「回傳值」算什麼？**
現在基礎裡 exec 的結果只有退出碼，stdout「先不管」；但 tool 已經把 stdout 當答案回給模型。
- **甲（推薦）** 明寫：退出碼＝成不成，stdout＝回傳值。後果：基礎多一句；tool、funcs 現在的做法變成有依據。
- 乙 基礎不動，stdout 只算 tool 介面自己的約定。後果：別種「函式」各定各的。

**題 2　「答案是否」跟「壞了、判不了」要不要在規範層分開？**
Lua 與 Go 都分（回 false 與出錯是兩回事）；現在只有 `iface-check` 自己分 1 與 2，規範只說 0 與非 0。
- **甲（推薦）** 規範層也分（例如 1＝不合、其他非 0＝判不了）。後果：自己寫的檢查程式要守這個約定。
- 乙 照舊只分 0／非 0。後果：簡單；「介面寫壞」與「東西不合」呼叫的人分不出來。

**題 3　被執行的東西怎麼知道「我是哪一個」？**
現在靠 `argv[0]` 的路徑猜，經過連結就會認錯（四合一已經踩到，改成把路徑寫死在小殼裡）；入口以後能搬家的話這招會全壞。Lua 的做法是把「自己」當第一個參數明著傳。
- **甲（推薦）** 定一個明確的傳法（例如一個環境變數說「你是這個夾」）。後果：exec 的約定多一條；連結、入口搬家都不怕。
- 乙 照舊各自想辦法。

**題 4　介面要說「target 要能被執行」時，講能力還是講路徑？**
現在寫不出「target 要有 `.aos/.exec`」；而且入口以後能搬家，照路徑講本來就會錯判。
- **甲（推薦）** 講能力：「這個節點要 exec 得動」（tool 介面已經這樣做）。後果：補洞不必靠改名或跳脫；怎麼寫進佈局等設計 `.aosm` 設定時定。
- 乙 講路徑，靠替換或忽略來寫。

**題 5（方向，不用裁）　佈局介面缺的三個詞，要不要直接沿用 JSON Schema 的意思？**
「可有可無（有就要合）」「每個成員都合某介面」「不准有多的」。JSON Schema 三個都有現成的詞與講好的細節，schema-check 也已經在用；佈局那邊（規則 5）一個都說不出來。沿用的是**意思**，不是把 `.aosm` 寫成 JSON Schema。

## 一、對照表：aos 樹 ↔ Lua

### 對得準的

| aos | Lua | 說明 |
|---|---|---|
| 資料夾 | table | Lua 只有 table 一種裝東西的結構〔L §2.1〕；aos 的物件只有檔與資料夾 |
| 路徑 `a/b/c` | `a.b.c` | `a.name` 只是 `a["name"]` 的簡寫〔L §2.1〕；路徑就是一串字串鍵 |
| 不存在的路徑 | nil | 值是 nil 的鍵不算在 table 裡〔L §2.1〕；刪檔＝設成 nil |
| 普通檔 | 字串值 | Lua 字串是「不可變的一串 byte」、什麼 byte 都能裝〔L §2.1〕 |
| write 不能指定位址 | 字串不可變 | 都只能整串換，不能改中間。**這條看起來像限制，其實跟 Lua 一樣** |
| 可執行檔 | 函式值 | 函式是一級值，可以放進 table、當參數傳〔L §2.1〕；可執行檔一樣放在夾裡、搬得動、連結得到 |
| read 資料夾＝列成員 | `pairs(t)` | |
| 符號連結 | 參照 | Lua 的變數裝的是參照不是 table 本身〔L §2.1〕。差別：連結會斷，Lua 的參照不會 |
| 執行一個資料夾＝跑它的 `.aos/.exec` | `__call` | 去呼叫一個不是函式的值時，Lua 找它的 `__call` 來跑〔L §2.4〕。**一模一樣** |
| 拿資料夾當介面＝跑它的 `.aos/.iface`（規則 4） | JS 的 `Symbol.hasInstance` | `x instanceof C` 時，C 有這個方法就由它說了算，沒有才走預設算法〔J hasInstance〕；規則 4（有入口只跑入口）與規則 5（沒有才比佈局）同一個形狀 |
| 入口從 `argv[0]` 知道自己在哪個夾 | `self` | `v:name(args)` 只是 `v.name(v, args)` 的簡寫〔L §3.4.10〕，Lua 把「自己」明著傳；aos 現在是暗著猜（題 3） |
| exec「給予環境與參數」的環境 | `_ENV` | Lua 裡沒宣告的名字一律變成 `_ENV.名字`，載入一段程式時可以換一份 `_ENV` 給它〔L §2.2、§6.1 load〕＝給它一個自己看得到的世界。kernel 給 proc 的那棵看得到的樹（ns）就是這個 |
| 跑著的 proc 那一格（`K/procs/名`） | coroutine 物件 | coroutine 是「獨立的一條執行」〔L §2.6〕，本身是個值（八種型別之一的 thread），可以存、可以傳；跑著的 proc 也是一個夾，可以被掛進別人的 `tools/` |
| agent 的 `ask`（送一句、等答案） | `resume`／`yield` | 常駐的 agent 就是一條 coroutine：答完停在那裡等下一句 |
| agent 的 `state`、`ctl stop` | `coroutine.status`、`coroutine.close` | 〔L §6.2〕 |
| agent 叫工具時整隻停住 | 狀態 `"normal"` | Lua 的四種狀態裡正好有這一種：「活著但沒在跑，因為它叫了別的 coroutine」〔L §6.2〕 |
| 短命的（`--once`、配方跑完全收） | 普通函式呼叫＋`<close>` 變數 | 標了 close 的變數離開範圍時一定會被收〔L §3.3.8〕；「臨時起一隻、跑完不留行程與暫存夾」就是這個保證 |
| `$AOS_HOME/tool/…`、`PATH` | `package.path` | 用名字找實作的搜尋路徑〔L §6.3〕 |

「exec 當普通 call，只是固定都用 coroutine」這句話攤開就是：**每次 exec 都生出一條 coroutine；呼叫的人一路等到它結束，就是普通的 call（短命）；不等、把它留著之後再跟它講話，就是拿著一個 coroutine（常駐）。** 四合一的第 3 刀（定義當 tool 叫一次）與第 4 刀（跑著的功能）正是這兩種。同一份定義夾兩種叫法，也對得上 JavaScript 的函式「可以直接叫，也可以用 `new` 生出一個實例」〔T Construct Signatures〕。

### `.aosm` ↔ metatable

- 像的地方：一個夾一份、講這個夾自己、不算在一般成員裡（規則 5 不把 `.aosm` 當要求；Lua 的 metatable 也不會被 `pairs` 列出來）。Lua 一個值只有一個放 metatable 的位子〔L §2.4〕，跟「保留字只需要一個 aosm」（定・12-06 晚）同一個精神。
- 不像的地方：Lua 的 metatable 走旁路（`getmetatable`），不佔鍵名，所以沒有跳脫問題。`.aosm` 是夾裡一個真的名字，所以才需要 `.aosmi`。JavaScript 把原型放在叫 `__proto__` 的屬性上，也是佔了普通名字，MDN 現在標成不建議、說它有安全問題與陷阱，建議改用旁路的 `Object.getPrototypeOf`〔J __proto__〕。**這是「佔名字」的已知代價；aos 只有檔案樹、沒有旁路可走，所以遷就 aos：保留字越少越好（他已經收成一個）、跳脫規則越呆越好（多一個 i 剝一個，已定）。**
- 推得出的整理法：Lua 的 metatable 是一張「**什麼事發生時 → 由誰處理**」的表（被呼叫 `__call`、找不到成員 `__index`、要新增成員 `__newindex`、要收掉 `__close`）。現在 `.aos/` 裡定死的位置其實就是這張表的預設值：`.aos/.exec`＝被執行時、`.aos/.iface`＝被當介面時。所以「mapping」最自然的讀法是「這個夾被 X 時，改由哪個成員處理」。

  ```
  示意（不是格式）：某夾的 .aosm 在說
    被執行時     → 跑 bin/main          （預設是 .aos/.exec）
    被當介面時   → 跑 check             （預設是 .aos/.iface）
  ```

  這跟 [只留aosm-1206](只留aosm-1206.md) 第二節的「兩張表」一致：上面這種是**講自己**的（真物件也用得到）；「替換、忽略」是**講 target** 的（只有當介面比佈局時有意義），Lua 沒有對應，要到 TypeScript 那邊找（第三節）。

### 對不上的

| # | 哪裡對不上 | 遷就 aos 還是借 Lua |
|---|---|---|
| 1 | **write 比 set 寬**：set 是「這個鍵的值換成 v」；write 是「送一串 byte 過去」，可以是覆蓋也可以是追加（規則 3 明說兩種都行），對 FIFO、`ctl` 這類其實是下指令 | 遷就 aos：write 讀成「送一則訊息」（[iface.md](../../../proto9/archive/spec/iface.md) §2 第 3 條已經這樣寫）。對普通檔它剛好等於 set。JavaScript 有現成的名字：屬性分「資料」與「存取器」兩種，對存取器賦值其實是跑一段程式。read 同理（`/proc` 的檔、agent 的 `state`） |
| 2 | **exec 的參數只有字串**（argv 與環境）；Lua 可以傳 table、傳函式 | 遷就 aos，但可以看清現在其實有兩種傳法：**傳值**（tool 的一包 JSON）與**傳參照**（傳路徑：規則 1 的 `<target>`、規則 3 的回覆路徑）。規則 3 把回覆路徑當參數，就是「回呼」 |
| 3 | **exec 的回傳只有退出碼**；Lua 的 call 有回傳值，可以好幾個 | 題 1。另外 Lua 的 `pcall` 回「成不成」加結果〔L §6.1〕，Go 的 `v, ok := x.(T)` 回 ok、不 ok 不算當掉〔G Type assertions〕：都把「否」與「壞了」分開（題 2） |
| 4 | **真的同時跑**：Lua 的 coroutine 只在自己喊 yield 時才停〔L §2.6〕，所以沒有兩邊同時改一個東西的問題；proc 隨時被切換，兩個 proc 可以同時寫同一個檔 | 遷就 aos，Lua 幫不上（「先寫暫存檔再改名」這類規矩照舊）。**但卡死那題可以借**：Lua 對不是停著的 coroutine 做 resume 會馬上回錯（實測：`cannot resume non-suspended coroutine`），不會等。四合一最大的坑是「兩隻互問、等到天荒地老」；借法是「agent 正忙時再被 ask，馬上回一個『忙』，不排隊」。這是逾時、深度上限之外的第三種擋法，只列 |
| 5 | **沒有垃圾回收**：Lua 的東西沒人指著就自動收；aos 的檔留到有人刪，proc 死了那一格消失，別人手上的路徑就懸空 | 遷就 aos。可借的是 `<close>` 的觀念：誰起的誰收、離開就收（四合一的配方已經這樣做）。w1 死了、boss 清單裡的 `w1-*` 自己消失，對應 Lua 的弱表（東西被收，表裡那筆跟著不見） |
| 6 | **權限**：Lua 沒有 rwx | 不必借。照結論 2 的讀法，rwx 就是「這個物件做了哪幾個操作」，本來就在比喻裡 |
| 7 | **型別**：Lua 的值自己帶型別（8 種）；aos 的物件只帶「是檔是夾」加 rwx，內容是什麼完全不知道 | 遷就 aos，這正是介面存在的理由：型別全靠事後量。處境像「TypeScript 之於 JavaScript」，只是沒有編譯期，所以每次都是執行期檢查（第二節） |
| 8 | **資料夾的 write 沒定義**（【擬】，spec §2 第 5 條） | 其實對得上：Lua 也不能對 table 本身賦值，只能對它的鍵賦值（＝在夾裡建檔） |
| 9 | **一個物件可以同時是資料又是函式**（檔同時有 r 與 x；資料夾有成員又有入口） | 對得上：Lua 的 table 配上 `__call` 就又能查又能叫；TypeScript 也寫著函式可以帶屬性〔T Call Signatures〕。v0.1「先 x 後 r 後 w」只管「拿來當介面」這一種用法，不衝突 |
| 10 | **樹裡有兩種 table**：資料夾，以及 JSON 檔裡的物件（`NAME.json`、`.aosm`、tool 的參數）。鍵鏈走到檔的邊界就斷了 | 現況是兩套各管各的：佈局（規則 5）管檔外，JSON Schema 管檔內。Lua「table 一統」的精神會問：這兩套說的是同一類事（要有哪些成員、成員長怎樣、多的行不行），詞彙要不要統一。見題 5 |

## 二、介面 ↔ Go interface、class define、function define

### 對得上的

- **不用宣告、有就算**：Go 的型別只要有介面要的方法就算實作〔G Interface types〕；TypeScript 寫得更白：「y 至少有 x 的那些成員，就相容」〔T Type Compatibility〕。v0.1 規則 5「A 有的 B 也必須有，A 沒有的就忽略」是同一句話。aos 更徹底：Go 是編譯時比型別，aos 是對活的東西現場量，等於 Go 的 `v, ok := x.(T)`〔G Type assertions〕或 TypeScript 的型別守衛（一段執行期的檢查）〔T Narrowing〕。`iface-check` 就是那個 `ok`。
- **介面裡每個節點，本身就是對應節點的介面**（spec §4.5 第 4 條）：就是巢狀的結構型別，`interface A { x: X; sub: { y: Y } }`。
- **組合介面**：Go 把介面嵌進介面，意思是「兩邊都要合」〔G Embedded interfaces〕；TypeScript 是 `A & B`〔T Objects〕。`quad-running`（同時合 agent、proc、kernel…）就是這個。**兩個語言都規定同名成員要對得起來**：Go 要求同名方法簽名一樣；TypeScript 同名不同型會得到一個不可能滿足的型別。四合一的 `ctl`（agent 的是執行檔、aos-daemon 的是寫入檔）就是這種情況：同名不同種，一個物件不可能兩邊都合。
- **強制實作＝class define**：介面本身只是一把尺；「強制」發生在有人拿它擋門的時候（kernel 起東西前先量、`tools/` 裡不合的藏起來、夾具）。TypeScript 的 `class C implements I` 有一句很值得借的話：它「只是一個檢查」，不會改變那個 class 本身〔T Classes〕。對 aos：就算以後讓物件自己宣告「我要合哪些介面」，那也只是「請幫我量」，真相仍然是量出來的。C++ 純虛類別是另一路（一定要宣告繼承才算），aos 不走那路。
- **function define**：一個物件如果是可執行檔，它的「class define」就是函式簽名。tool 的 `NAME.json`（`inputSchema`）就是簽名的參數那一半；回傳那一半（MCP 的 `outputSchema`、退出碼的意思）現在沒有。
- **`NAME.json` ＝ `.d.ts`**：宣告放在實作旁邊、不用改實作本身，連別人的東西都能補一份（tool.md §2 的理由正是這個）。代價也一樣：宣告是**信**的，不是驗出來的，寫錯了要到叫的時候才知道。所以 `tool-call`「叫之前先驗參數」是對的位置：在邊界上驗。
- **介面自己也是函式**：規則 1 的介面就是一支「吃一個路徑、回 0 或非 0」的程式，等於 TypeScript 的型別謂詞 `(x) => x is T`〔T Narrowing〕。介面是樹上的普通物件，可以放進夾裡、當參數傳、被別的介面量（`.aosmii`、「介面的介面」）。這就是他說的「把函數當第一級成員」那一步：**介面是一級值**。

### 這個視角對今天幾題怎麼說（只是依據）

1. **「target 要有 `.aos/.exec`」寫不出來**（spec §4.5 第 3 條的洞）。型別語言裡這種要求叫「可以被呼叫」，問的是能力，不問它怎麼做到的。而且入口以後能被 `.aosm` 搬走，「有 `.aos/.exec` 這個檔」本來就不等於「exec 得動」（只留aosm 報告第二節第 3 點已經碰到）。所以這個洞的正解可能不是 `.execi`、也不是替換名字，而是讓介面能說「這個節點要 exec 得動」。tool 介面已經是這樣量的（「`aos-call` 叫得動」）。→ 題 4。
2. **「夾裡每個成員都合某介面、名字不固定」**（`tools/`、kernel 的 `procs/`）。這是陣列／map 的元素型別：Go 的 `map[string]Tool`、TypeScript 的 `{ [name: string]: Tool }`。佈局現在寫不出來，只能放入口程式；schema-check 那邊用 `additionalProperties` 寫得出來（kernel-demo 的名冊就這樣寫）。兩個語言的細節不同，要選：TypeScript 規定寫了這個之後，**有名字的成員也得合它**〔T Index Signatures〕；JSON Schema 的 `additionalProperties` 只管**沒被點名的**〔S object〕。
3. **`tools/` 不是同質的**：一支工具是 `NAME` 加 `NAME.json` 兩個成員，所以「一支工具」沒辦法單獨當一個物件來量（tool.md §2 寫的代價），四合一也因此撞到「跑著的夾不能整隻當 tool」（相撞表第 3 條）。「table 一統」的看法是一個物件自己帶齊；`.d.ts` 的看法是旁邊補一份很方便。TypeScript 的實際做法是兩種都認：套件自帶宣告，或旁邊另掛一份。→ 第四節第 6 條。
4. **`.aosm` 的設定管多遠**（只留aosm 題 3）。Lua 的 metatable 只管那一個 table，不往下傳給它裡面的 table；會「往裡傳」的是另一個機制（`_ENV`，一段程式看得到的環境）。這支持推薦的甲（只管自己那層）；真要往下傳，那是另一種東西，不要混在同一個設定裡。
5. **入口搬家管不管「被執行」**（只留aosm 題 4）。Lua 裡一個值「怎麼被叫」只有一個答案。如果搬家只在當介面時認、被執行時不認，會出現「量得過但叫不動」，等於宣告檔寫錯。這跟那題推薦的甲有張力：甲省事，但要接受這個不一致；乙一致，但每次執行都要讀 `.aosm`。只列，等他設計設定時一起裁。
6. **四合一撞在「執行這個夾」有三種意思**。一個值只有一個 `__call`。四合一報告的解法（整夾入口留給 agent；kernel 走 `exec` 這個成員；tool 走 `funcs/`）就是 Go 的做法：介面只講**有名字的方法**，不搶「物件本身被呼叫」這個唯一的位子。可以當原則：**能力盡量做成有名字的成員；「整個夾被執行」只留給一個意思。** 另一路是 TypeScript 的多載（同一個入口看參數分流）〔T Function Overloads〕，`quad-agent` 的「一個入口三種叫法」其實是這個；能用，但越加越難懂。
7. **定義夾與跑起來的夾**。跑起來的 `P/tools` 逐支連回定義夾 `S/tools`，工具跑的時候認的「自己」是 P 不是 S：這就是 JavaScript 的原型鏈（方法放在原型上，執行時的 `this` 是繼承它的那個物件，不是原型〔J Inheritance〕）；自己設一個同名的就蓋掉原型的〔同上〕，也就是 mount 多掛一支只影響這一隻。四合一相撞表第 5、6 條都是這個形狀的坑。→ 題 3。
8. **v0.1「至少一種，依序判斷」**就是型別語言的「幾種之一」（union）加由上往下比到第一個中的。拿來分辨的是物件自己帶的兩樣東西：是檔是夾、rwx。這條對得很乾淨，不用動。

## 三、可以借的、不適合的

### Lua

| 原則 | 借不借 | aos 的樣子（示意） |
|---|---|---|
| 機制而非政策；少而通用 | **借，但連教訓一起借** | 規則 1 是唯一的機制，規則 2～5 都能還原成它（規則 2＝程式配資料、規則 4＝入口、規則 5＝`iface-check A`）。新需求先問「規則 1 做得到嗎」，做得到就加工具（`$AOS_HOME/tool/`），不加規則。教訓：Lua 作者回顧時寫，模組那塊「應該早點給一套明確的政策」，沒有共同做法讓大家的程式無法共用〔Evolution of Lua〕。對 aos：全靠規則 1 的話，每份介面都是看不穿的程式，`iface-ls` 列不出、別的介面疊不了（spec §7 第 8 條已經碰到）。**看得穿的那一半（佈局、schema-check）是政策，值得給** |
| 元機制：不寫死行為，給使用者自己做的辦法〔Evolution of Lua〕 | 借 | 規則 4 就是：物件自帶 `.aos/.iface`，自己回答「什麼樣的東西合我」 |
| table 一統 | 借一半 | 樹已經是。另一半是 JSON 物件與資料夾算不算同一種（對不上 #10、題 5） |
| metatable＝「事發生時由誰處理」的表 | 借來當 `.aosm` 設定的整理法 | 見第一節。附帶的紀律：metatable 只放「改變行為」的東西，資料放 table 自己。這就是「.aosm不要濫用」（定・12-06 晚）的判準：是這個夾的資料就當普通成員；是「對這個夾做事時該怎麼辦」才進 `.aosm` |
| coroutine | 借觀念 | 狀態四種、忙的時候再叫馬上回錯、`close`。真的同時跑那一面借不了 |
| `_ENV` | 借觀念 | 「環境」可以是一整棵看得到的樹，不只是幾個字串變數；深度、死線這類要跟著呼叫鏈走的值，四合一發現不能放環境（kernel 起的東西拿的是 kernel 的環境），只能當參數明著傳。跟題 3 是同一件事 |
| 拼錯鍵拿到 nil、不報錯 | **不適合借，是共同的坑** | 介面夾裡的錯字會變成「要求 target 有一個錯字檔」；`.aosm` 不認得的鍵照留不報錯。`iface-ls` 是現有的解藥 |

### TypeScript

| 東西 | 借不借 | aos 的樣子（示意） |
|---|---|---|
| 結構型別（有就算）〔T Type Compatibility〕 | 已經是 | 規則 5 |
| optional `x?`：「可以沒有，但有的話要長這樣」〔T Objects〕 | **值得借，現在佈局說不出來** | 示意：`A/notes` 標成可有可無＝target 沒有 `notes` 也合，有就要是檔。跟「忽略」不同：忽略是介面自己的雜物，完全不看 target |
| index signature〔T Index Signatures〕 | 值得借 | 示意：`A/tools/` 裡一個代表「其餘每個成員」的節點。這是「mapping」的另一個可能意思，要跟「入口搬家」分清楚 |
| 交集 `A & B`、`extends` | 已經有 | schema-check 的 `$override`、`allOf`；佈局那邊靠入口程式裡連叫幾次 `iface-check` |
| 聯集（幾種之一）＋判別欄位〔T Narrowing〕 | 借觀念 | 「單檔工具或資料夾工具」「檔或夾」。最穩的寫法是有一個一眼可分的欄位；aos 內建的判別就是 d／- 與 rwx |
| 型別守衛＝執行期檢查〔T Narrowing〕 | 已經是 | 規則 1；`tool-ls` 把不合的濾掉 |
| `.d.ts`：宣告與實作分開 | 已經是 | `NAME.json`。記得它是「信」的 |
| `implements` 只是檢查〔T Classes〕 | 借觀念 | 物件就算宣告自己合什麼，也只是請人量 |
| 多出來的成員：預設放行，只在特定場合抓〔T Excess Property Checks〕 | 借觀念 | 規則 5「A 沒有的忽略」是對的預設；「不准多」是另外講的（JSON Schema 的 `additionalProperties: false`） |
| 泛型、條件型別那類型別運算 | **不借** | aos 沒有編譯期，量一次就是跑一次程式；介面語言要小，複雜的交給規則 1 的程式 |

### JavaScript

| 東西 | 借不借 | aos 的樣子（示意） |
|---|---|---|
| duck typing | 已經是 | |
| 原型鏈：找不到就往原型找〔J Inheritance〕 | **只借觀念，不建議做進核心** | 現況是起來時逐支做連結（把鏈攤平成實際的檔），路徑看到什麼就是什麼。隱式的查找鏈會讓「這個路徑到底有沒有東西」變成要算的，違反路徑的直白。真要用，檔案系統有現成的（疊層掛載），屬於實作層 |
| 資料屬性與存取器屬性 | 借名詞 | 解釋「read／write 背後可以是程式」 |
| Proxy：`get`／`set`／`apply`／`ownKeys`〔J Proxy〕 | 借來當心智圖 | aos 物件最準的一句話描述（結論 2） |
| `Symbol.hasInstance` | 已經是 | 規則 4 |
| `__proto__` 佔普通名字的後果〔J __proto__〕 | 反面教材 | 支持「保留字只留一個」 |
| 方法被單獨拿走後 `this` 跑掉 | 共同的坑 | `argv[0]` 經連結認錯夾（題 3） |

## 四、跟今天已定的規則：衝突或推得出的修正（只列，他裁）

沒有發現跟「定」的規則直接衝突的。下面是這個視角下會冒出來的建議，全部可以不採。

1. **write 記成「送出」**：核心規則的 write 可以是覆蓋也可以是追加，比 set 寬。建議在比喻裡把 write 讀成「送一則訊息」，set 只是它對普通檔的特例。規範不用改。
2. **stdout 當回傳值**（題 1）：tool、funcs 已經依賴它，基礎規範還寫「先不管」。
3. **「否」與「壞了」**（題 2）：規範層現在不分。
4. **`self` 的傳法**（題 3）：`argv[0]` 這招在連結底下已經壞過，入口能搬家之後會全壞。
5. **「要有 `.aos/.exec`」改用能力講**（題 4）：跟已定的「`.execi` 不內建、以後用 `.aosm` 設定講」相容，只是提醒那個設定該講能力、不是講另一個路徑。
6. **tool 的描述放哪**（tool.md §2，【擬】）：現在只認旁邊的 `NAME.json`。可以考慮兩種都認（物件自帶的先、旁邊掛的後），資料夾工具與跑著的夾就能整隻當一支 tool。代價是兩條規則。
7. **規則 4 是「蓋掉」不是「補上」**：Lua 的 `__index` 是本體沒有才問；規則 4 是有入口就完全不看佈局（定・「不算，只跑入口」），跟 `Symbol.hasInstance` 同一種。不衝突，只是提醒這兩種是不同的設計，他選的是蓋掉；想要「佈局也比」得在入口裡自己叫 `iface-check`（現況）。
8. **組合介面的同名成員**：借 Go 與 TypeScript 的規定，明寫一句「同名成員要兩邊都合，否則這兩份介面不能同時實作」，並讓工具在組合時就指出來（現在要到量的時候才發現）。
9. **入口搬家只管當介面、不管被執行**（只留aosm 題 4 推薦的甲）：這個視角下有「量得過叫不動」的風險。那題本來就留到設計設定時再裁，這裡只補一個考量。
10. **設定的三個詞，建議心裡分成四件事**：講自己的「入口在哪」（metatable 那種）；講 target 的「名字替換」「可有可無」「其餘每個成員」；再加介面自己的「忽略」。「mapping」這個詞現在可能同時指第一種與「其餘每個成員」，他開口時值得先對一下指哪個。

## 五、值得往下想的方向（不必裁）

- **回傳的簽名**：function define 現在只有參數那半。要不要也描述回傳（stdout 長怎樣、退出碼各代表什麼），讓「一支函式的介面」完整。
- **忙就回錯**：agent 正在叫工具時再被 ask，馬上回「忙」而不是等。Lua 的現成做法，可以在四合一第 5 刀（邊緣）順手試。
- **定義夾＝class、跑起來的夾＝實例**：現在兩邊各一份介面（`quad-src`、`quad-running`），關係只寫在程式裡。型別語言會把它寫成「這個 class 生出來的實例合那份介面」，也就是 kernel 起東西這個動作的簽名。
- **JSON 檔算不算一棵小樹**：算的話，佈局介面與 JSON Schema 可以共用一套詞（題 5）；不算也行，但兩套詞至少意思對齊。

## 出處（12-06 上網核對）

- 〔L〕Lua 5.4 Reference Manual，<https://www.lua.org/manual/5.4/manual.html>：§2.1（table 是唯一的資料結構機制、`a.name` 是 `a["name"]` 的簡寫、值都是一級值、字串是不可變的 byte 序列、nil 的鍵不算在 table 裡、變數只裝參照）、§2.2（自由名字轉成 `_ENV.var`）、§2.4（`__index`、`__newindex`、`__call`；table 各有各的 metatable）、§2.5.4（弱表）、§2.6（coroutine 是獨立的一條執行、只在明確呼叫 yield 時暫停）、§3.3.8（to-be-closed 變數）、§3.4.10（`v:name(args)` 是 `v.name(v,args)` 的簡寫）、§6.1（`pcall`、`load` 的 env、`rawget`）、§6.2（`coroutine.status` 的四種狀態、`close`）、§6.3（`package.path`）。「對不是停著的 coroutine 做 resume 會回錯」是在家機的 Lua 上實測的（機上是 5.5.1，訊息 `cannot resume non-suspended coroutine`），手冊沒有逐字寫這一句。
- 〔Evolution of Lua〕Ierusalimschy、de Figueiredo、Celes，The Evolution of Lua（HOPL III，2007），<https://www.lua.org/doc/hopl.pdf>：「mechanisms, not policy」與模組政策給得太晚的反省（回顧一節）、meta-mechanisms（講 fallback 的一節）。
- 〔T〕TypeScript Handbook：Type Compatibility <https://www.typescriptlang.org/docs/handbook/type-compatibility.html>；Object Types（Optional Properties、Index Signatures、Excess Property Checks、Intersection Types）<https://www.typescriptlang.org/docs/handbook/2/objects.html>；Narrowing（type guards、type predicates、discriminated unions）<https://www.typescriptlang.org/docs/handbook/2/narrowing.html>；Classes（implements Clauses）<https://www.typescriptlang.org/docs/handbook/2/classes.html>；More on Functions（Call Signatures、Construct Signatures、Function Overloads）<https://www.typescriptlang.org/docs/handbook/2/functions.html>。
- 〔J〕MDN：Inheritance and the prototype chain <https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Inheritance_and_the_prototype_chain>；Symbol.hasInstance <https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Symbol/hasInstance>；Proxy <https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Proxy>；Object.prototype.__proto__ <https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/proto>。
- 〔G〕The Go Programming Language Specification，<https://go.dev/ref/spec>：Interface types、Implementing an interface、Embedded interfaces、Type assertions。
- 〔S〕JSON Schema，Understanding JSON Schema：object，<https://json-schema.org/understanding-json-schema/reference/object>（`required` 預設不要求、`additionalProperties` 預設放行、`patternProperties`）。
