# proto9 的規範

這份是 **proto9 自己的**規範。頂層 [`spec/README.md`](../../spec/README.md) 的總原則（**規範沒寫的，就是允許**）與第 1 條（**能用 unix 路徑循址到的東西 `X`，`X/.aos` 就是 `X` 的 aos 屬性描述**）在 proto9 一樣成立，這裡不重抄、只連過去。這裡的條文都是 proto9 在頂層之上多加的；開發途中會斟酌擢升到頂層。概念在 [concept.md](concept.md)。

介面怎麼寫在 [iface.md](iface.md)（12-06 照使用者親手寫的 aos介面通用規範 v0.1 改寫：用物件 A 描述 target 時照規則 1～5 依序判斷——可執行檔跑 `A <target>`、可讀檔配程式跑、可寫檔寫進去等回覆、資料夾跑入口 `.aos/.iface`／`.aos/.exec` 或比佈局，0 是符合；資料夾被執行時跑 `.aos/.exec`；aos 自己的介面檔第一行 `#!` 指向 `schema-check`、下面純 JSON）。

obey（被 kernel 管的那隻願意配合到什麼程度）的條文收在 [obey.md](obey.md)（12-05）。

規矩：

- 一條一句（粗體），下面附「來源（使用者某日，逐字）」與「現在照這條做的程式」。
- 每條標狀態：**定**＝使用者明說；**【擬】**＝使用者說「先照推薦」「都按推薦」之類，或 eca-aos／main-alt 擬的、使用者沒反對。【擬】的可以撤。
- 只收使用者真的說過或拍板的事；沒有原話撐的不寫成條文。
- 方向這兩週改過好幾次；同一件事前後說法不同時，以日期較晚的為準，舊說法不再列。
- 「`__meta`」是 11-27 以前的寫法，11-27 起一律讀成 `.aos`（第 1 條）；引用原話時照抄不改。

由來：使用者 12-01（逐字）「頂層概念就這些，然後我們回來proto9，來繼續進行實作。proto9這邊也會有自己的概念與規範，幫我弄好吧，在proto9的開發途中，會斟酌將其擢升到頂層概念與規範。」

---

## 一、`.aos` 與介面宣告（在頂層第 1 條之上加的）

**12-01 起 `.aos/interfaces` 改名 `.aos/decl`（定）。** 下面條文一律寫 `.aos/decl`；原話照抄舊名。**程式 12-02 跟上了：都用 `.aos/decl`；只有 aos-daemon 這一版還留舊名 `.aos/interfaces`（指到 `decl` 的 symlink），之後拿掉。**

> 來源（使用者 12-01，逐字）：「對，就連.aos/interfaces也是可選的(老實說我想改名為.aos/decl)，這是一個集中式的介面宣告，方便大家查找，不過你也可以放在自己的一畝三分地。」

### 第 1 條：`.aos` 保留給 aos（定）

**`.aos` 這個名字保留給 aos，`.aos` 裡面的名字不再加 `__`（例 `.aos/decl`、`.aos/exec`）。**

> 來源（使用者 11-27，逐字）：「我覺得lua只是一個參考概念，或許我們應該遵從linux慣例？」「那就用.aos好了，這個簡化也很舒服，幸好現在proto9剛開始，還很好改。」

現在照這條做的程式：aos-daemon（daemon 目錄與每個 `procs/<名>/` 的 `.aos/`）、pack-1129（`.aos/pack`、`.aos/decl`、`.aos/kernel/exec`）、pi-sandbox 的 llm kernel（`.aos/decl/aos/llm/`）、mini-sandbox 的網路 kernel（`.aos/decl/aos/net/`）。

### 第 2 條：沒有 `.aos` 也合法（定）

**普通程式什麼都不用知道；沒有 `.aos` 就是沒宣告任何東西，照樣合法。**

> 來源（使用者 11-27，逐字）：「但話又說回來了，如果這個proc就只是一個普通的程序呢？他不需要這麼多功能，頂多就只是存取~/.aos，或$HOME/.aos。」「可以，就這樣切，補進去吧。」

現在照這條做的程式：aos-daemon 起的 proc 不必寫任何 `.aos`。

### 第 3 條：介面宣告＝存取得到（定）

**能存取到 `X/.aos/decl/<介面名>`，`X` 就有這個介面；那個位置放什麼都可以，細節由讀的人自己處理。**

> 來源（使用者 11-26，逐字）：「只要我能存取到__meta/__interfaces/aos/name，那就代表他有aos/name這個介面，至於細節，他可以讀取name，那個name可以是任何東西，他就自己處理。」

- （定，12-01）宣告本身也是可選的。`.aos/decl` 是集中放的地方，方便大家查找；也可以放在自己的地盤，例如 `.aos/kernel/decl/`（第 15 條）。

> 來源（使用者 12-01，逐字）：「對，就連.aos/interfaces也是可選的(老實說我想改名為.aos/decl)，這是一個集中式的介面宣告，方便大家查找，不過你也可以放在自己的一畝三分地。」

現在照這條做的程式：aos-daemon（`aos/ctl/`、`aos/procctl`、`aos/jsonpath`、`aos/proc`、`aos/exec/path`、`aos/description`）、llm kernel（`aos/llm`）、網路 kernel（`aos/net`）；aos-daemon 的入口認 daemon 目錄時只看宣告檔在不在。

### 第 4 條：哪一層算介面，由需求者認定（定）

**介面名就是 `.aos/decl/` 底下的路徑；要的是 `aos` 還是 `aos/name`，由需求者各自去存取、各自認定。**

> 來源（使用者 11-26，逐字）：「1.隨意，大家就是自行處理，因為介面這東西，雖然有大家共同說好的，但也可以有自己主觀認定的，有些人說他想要aos介面，有些人說他想要aos/name，反正就各自存取。」

現在照這條做的程式：沒有特別的程式；所有讀宣告的程式都只存取自己要的那一條路徑。

### 第 5 條：宣告不限形狀、可以現算（定）

**`.aos/decl` 是資料夾、JSON 檔都行，也可以用自己的元表現算出來，存取得到就算。**

> 來源（使用者 11-26，逐字）：「2.對。3.可以。」（回「`__interfaces` 可以是 JSON 檔」「宣告可以用 `__index` 現算」兩點）

現在照這條做的程式：現有的宣告都是靜態的檔或夾，還沒有 JSON 檔形式或現算的。

### 第 6 條：宣告不往下傳（定）

**`X` 的宣告只代表 `X` 自己；`X` 底下的子項想繼承，自己處理。**

> 來源（使用者 11-26，逐字）：「4.這個就隨意，子項想要繼承就自己處理。」

現在照這條做的程式：aos-daemon 在每個 `procs/<名>/` 各擺一份自己的宣告，不靠 daemon 目錄那份往下傳。

### 第 7 條：說明放 `.aos/decl/aos/description`（定；內容的寫法【擬】）

**一個東西給人看的說明放在 `X/.aos/decl/aos/description`，內容直接放在這個位置上。**

- 【擬】內容是 UTF-8 文字，第一行一句話摘要，後面可接長說明；只讀、不執行（eca-aos 11-26 建議，使用者沒反對）。

> 來源（使用者 11-26，逐字）：「好，然後__description,__name也改成介面宣告吧」「2.可以。」（回「內容直接放在宣告的位置上」）
> 來源（使用者 11-28，逐字）：「我們倒是可以規定通用界面，比如.aos/description這類。」

現在照這條做的程式：aos-daemon（daemon 目錄與每個 `procs/<名>/`）、pack-1129 的子層說明（11-30 T4 起）、aos-boot-1130 的 `root/`。

### 第 8 條：名字放 `.aos/decl/aos/name`（定）

**`X/.aos/decl/aos/name` 是這一個東西給人看的名字，不是種類名（種類由它有哪些介面決定）。**

- 【擬】一行 UTF-8 文字；只讀、不執行；改它不改路徑（eca-aos 11-26 建議，使用者沒反對）。

> 來源（使用者 11-26，逐字）：「1.B。」（B＝給人看的名字；A＝種類名）

現在照這條做的程式：還沒有。

### 第 9 條：`aos/jsonpath`（定）

**能存取到 `X/.aos/decl/aos/jsonpath`，`X` 底下的位址就能用 `#` 加 JSON Pointer 存取 json 檔裡的東西（例 `procs/w/ns.json#/0/src`）。**

> 來源（使用者 11-26，逐字）：「utilpath應該改名叫jsonpath，也就是可以用#去存取json的東西。」

現在照這條做的程式：aos-daemon 的目錄擺了這個宣告（只宣告，解析由讀的人做）。

### 第 44 條：`aos/util/suffix/in`、`aos/util/suffix/out`（定；內容【擬】）

**能存取到 `X/.aos/decl/aos/util/suffix/in`，`X` 底下名字以 `.in` 結尾的就是往裡寫的（只能寫）；能存取到 `X/.aos/decl/aos/util/suffix/out`，`X` 底下名字以 `.out` 結尾的就是執行它就把東西印出來的工具（拿來執行的）。**

- 例：`echo "hello" > bob/say.in`、`bob/history.out >> history.jsonl`。
- 兩個宣告各自獨立，可以只放一個。
- 這跟頂層[第 2 條](../../spec/README.md#第-2-條能怎麼用看權限)（能怎麼用看權限）是同一件事的兩面：權限說能寫還是能執行，名字的尾巴讓人不用看權限就先知道方向。
- `.in` 沒有回覆；要看結果的用 `.out` 或別的工具。
- 【擬】`.out`「拿來執行的」照頂層第 2 條的順序看：有執行就看執行。腳本要讀得到才跑得起來，所以它的權限常是能讀也能執行，不是只有執行那一格（12-02「另外兩個也都按照推薦」）。
- 【擬】放了就算宣告，內容不規定；建議放一兩句說明（eca-aos 12-02，比照第 15 條）。
- 位置在 `aos/` 底下（使用者先說 `util/…`，後改 `aos/util/…`）；`aos/util/` 底下還放什麼沒談。

> 來源（使用者 12-02，逐字）：「歐歐，那這樣的話，.out感覺就可以bob/history.out >> history.jsonl」「對，就是執行的那種。」
> 來源（使用者 12-02，逐字）：「.in,.out這塊，幫我弄成decl，我想想...就用.aos/decl/util/dots/in還有/out吧」「副檔名感覺用dots不太對」「好，那就suffix」「等等，還是放X/.aos/decl/aos/util/suffix/in, out吧」

現在照這條做的程式：[agent-sock-1202](../experiments/agent-sock-1202/README.md)（第三輪起擺兩個宣告；`say.in`、`ctl.in` 是只能寫的具名管道，`history.out`、`state.out` 是拿來執行的工具）。

---

## 二、存取

### 第 10 條：存取得到就是存在（定）

**用基本檔案操作存取得到就是存在，存取不到就是不存在；限時內存取不到算不算不存在，由需求者自己決定。**

> 來源（使用者 11-26，逐字）：「3.是的，能存取到，也就是plan9中的檔案基本操作能夠訪問到的，那就是存在，訪問不到就是不存在。至於"時限內訪問不到"這個，就各自決定，有些人可能會覺得，可能只是我阻塞了但他還在，有些人就比較嚴格，說我在這個條件下存取不到就是不在，都可以。」

現在照這條做的程式：aos-daemon 的 `procs/` 列出來的就是還在的名字（`forget` 了夾就消失）。

### 第 11 條：基本操作八個，其餘靠介面宣告（定）

**基本操作只有走、列、讀、寫、建、刪、看屬性、執行八個，其他都在介面裡宣告。**

> 來源（使用者 11-26，逐字）：「基本操作就這八個，剩下的就全都在介面中宣告。」

現在照這條做的程式：沒有特別的程式；改名、監看、鎖這類都還沒有人宣告。

### 第 12 條：用名字，不用 PID（定）

**指一隻 proc 時推薦用名字，盡量不用 PID。**

> 來源（使用者 11-25，逐字）：「pid這塊，就是說，我們會推薦盡量不要用pid，盡量用名字。」

現在照這條做的程式：aos-daemon 的 `procs/<名>/`、`ctl` 的指令都用名字。

---

## 三、kernel 與入口

**12-01 起 kernel 的入口在 `.aos/kernel/exec`（第 14 條）。** 第 16～25 條與原話裡的 `.aos/exec`、`/.aos/exec`、`/bin/aos-exec` 一律讀成它。**程式 12-02 搬好了：入口都在 `.aos/kernel/exec`；只有 aos-daemon 這一版還在舊位置 `.aos/exec` 擺同一份，之後拿掉。**

### 第 13 條：有 `.aos/kernel` 就是 kernel（定）

**`K` 有 `K/.aos/kernel`，`K` 就是 kernel。**

- 12-01 稍早的【擬】「kernel＝能寫成 `K CMD` 來用的東西」被這條取代；`K CMD` 變成可選的宣告（第 15 條）。

> 來源（使用者 12-01，逐字）：「然後kernel這塊我覺得可以更加簡單：只要你有.aos/kernel，那我們應該可以使用.aos/kernel/exec，讓你做為kernel，去啟用另一個proc。當然，你也可以放一個.aos/kernel/decl/cmd，宣告你可以用K CMD來使用。」

現在照這條做的程式：aos-daemon（daemon 目錄與每個 `procs/<名>/` 都有 `.aos/kernel/`）、pack-1129（`OUT/.aos/kernel/`，有入口時）、aos-boot-1130（`root/.aos/kernel/`）。

### 第 14 條：用 `K/.aos/kernel/exec` 起另一支 proc（定）

**要用 `K` 當 kernel 起另一支 proc，就執行 `K/.aos/kernel/exec`。**

- 叫法：`K/.aos/kernel/exec CMD [ARGS…]`【擬】（沿用 11-29 起 `.aos/exec` 的叫法；12-01「都按照推薦」）。
- `.aos/exec` 不再定義（照頂層總原則，誰要用都可以）；現有擺在 `.aos/exec` 的入口都搬到 `.aos/kernel/exec`【擬】（12-01「都按照推薦」，程式 12-02 搬了）。

> 來源（使用者 12-01，逐字）：同第 13 條。
> 來源（使用者 11-29 深夜，逐字）：「kernel那個佈局中，有一個/bin/aos-exec，要用這個kernel起東西，就執行這個程式。」

現在照這條做的程式：aos-daemon（daemon 目錄與每個 `procs/<名>/`，一支靜態 C 程式；這一版舊位置 `.aos/exec` 還擺同一份）、pack-1129（`OUT/.aos/kernel/exec`、裡面的 `/.aos/kernel/exec`）、aos-boot-1130（`root/.aos/kernel/exec`）、pi-pack-1130（pi 的 bash 工具經 `/.aos/kernel/exec`）；kernel-exec-1129、aos-run-1130 的 aos-run 沒有宣告時也找 `.aos/kernel/exec`。

### 第 15 條：`K/.aos/kernel/decl/cmd` 宣告能用 `K CMD`（定；內容【擬】）

**`K` 可以放一個 `K/.aos/kernel/decl/cmd`，宣告能直接寫成 `K CMD` 來用。**

- 【擬】放了就算宣告，內容不規定（照頂層總原則；12-01「都按照推薦」）。
- 11-29 的「入口位置可以在 `/.aos/interfaces` 裡另外宣告」（舊第 15 條）跟著入口搬到 `.aos/kernel/` 不再適用；aos-daemon 以前寫的 `aos/exec/path`（只有擱著的 aos-run 會讀）12-02 拿掉了；aos-run 讀不到就用預設 `.aos/kernel/exec`。

> 來源（使用者 12-01，逐字）：同第 13 條。

現在照這條做的程式：還沒有。

### 第 16 條：入口兩種共存（定）

**入口可以是一般的可執行檔（ELF、`#!` 腳本），直接執行；也可以是 aos 自己的格式，由 aos-exec 讀懂再跑；兩種共存。**

- 第二種現在不往前推（第 30 條）。

> 來源（使用者 12-01，逐字）：「共存，一種是shebang或是普通腳本/執行檔，另一種是我們專門做的格式和相應的aos-exec。」

現在照這條做的程式：aos-daemon、pack、aos-boot 的入口都是第一種；proto9 的 aos-exec 收第二種（JSON 陣列、字串轉向、往下挑、`#/指標`），擱著。

### 第 17 條：入口不是可執行檔時，看 kernel 的說明（定）

**入口不是可執行檔時，怎麼用由 kernel 的使用者自行決定，kernel 的設計者要寫說明。**

> 來源（使用者 11-29 深夜，逐字）：「這個/bin/aos-exec因爲是可以被aoslua尋址，所以他也可能是一個json obj，或其他任意東西，反正如果不是可執行檔，那就由kernel使用者自行決定如何使用，當然，kernel設計者也會做說明，比如aos inst格式」

現在照這條做的程式：沒有；擱著的 aos-run 碰到不認得的格式就印說明、停下。

### 第 18 條：怎麼處理由 kernel 自己的定義決定（定）

**kernel 收到要起的東西怎麼處理（送請求或直接跑、前景或背景、回什麼），由 kernel 自己的定義決定；aos 只規定最基礎的。**

> 來源（使用者 11-29 深夜，逐字）：「至於這個kernel怎麽處理，就看他自己，因爲定義也是他自己寫的」「隨意，或許可以由定義自行決定，我們就盡可能的放寬，只要規定最基礎的東西就好。」

現在照這條做的程式：aos-daemon 的入口是前景、退出碼照傳，寫在它的 `aos/description`；pack 的入口是起一個自己用的 daemon、跑完收掉。

### 第 19 條：配方與活著的 kernel 是同一種東西（定）

**還沒跑的 kernel（配方）和活著的 kernel 是同一種東西，只要符合佈局就是。**

> 來源（使用者 11-29 深夜，逐字）：「1. 我希望兩個就是同一種東西，只要符合佈局就是。」

現在照這條做的程式：pack-1129 的 `OUT/` 與它裡面的 `/.aos/kernel/exec` 同一種佈局（11-30 T4）；aos-boot-1130 的 `root/` 帶 CMD 時也是跑完就收（11-30 乙【擬】）。

### 第 20 條：起同級的 proc 是選配（定）

**一隻 proc 自己執行檔案起出來的，算它自己的一部分；用頭上那個 kernel 起一支跟自己同級的 proc，是選配。**

> 來源（使用者 11-29 深夜，逐字）：「假如我是一支某層kernel pack下的proc，我可以隨意執行任何我有權限執行的檔案，那執行這東西會起proc，這支proc算是我的一部分對吧。那我如果想要用我頭上那個kernel pack，產一個跟我同級的proc，……應該是走ctl那塊，不過我覺得這會是一個選配功能。畢竟大多時候前者就夠了。」

現在照這條做的程式：aos-daemon 預設不給普通 proc 碰 `ctl`；pack 的 `/.aos/kernel/exec` 只在有人可以問時才有（pi-pack-1130 的 bash 工具就是經它起同級的）。

### 第 21 條：agent 也能當 kernel（定）

**agent 擺出了東西，就能被當成 kernel 用；它是當邊界還是當決定的人，隨 agent 自己。**

> 來源（使用者 11-29 深夜，逐字）：「之後我又用類似的方式起了一個agent程式，並且因爲他有暴露一些東西，所以我可以透過/proc/<agent PID>/cwd訪問他的一些資料夾，……也就是把這個agent當kernel去起proc，agent本身也可以把自己當kernel去起proc」「2.隨agent自己決定」

現在照這條做的程式：aos-daemon 的 `start -in <名>` 與 `procs/<名>/.aos/kernel/exec`（在某隻的包裡起）。

### 第 22 條：起之前就定好在哪些 kernel 上（定）

**一隻 proc 在哪些 kernel 上，起它之前就定好；跑到一半再加一層，是很久以後的事。**

> 來源（使用者 11-27，逐字）：「這塊你應該問的是"是否在起這個proc前，就要先定好他要在哪些kernel上嗎？"吧，我的回答是"是"，要在運行途中加...雖然很有誘惑力，但那應該是很久以後再來做的了。」

現在照這條做的程式：aos-daemon 的 `start` 設定、pack、mini-sandbox 的 `--kernels` 都在起之前排好。

### 第 23 條：環境套環境（定）

**kernel 疊 kernel 時，後一層就跑在前一層給出的環境裡。**

> 來源（使用者 11-27，經 main 轉，逐字）：「應該說，後一層就是運行在前一層給出的環境裡，環境套環境」

現在照這條做的程式：mini-sandbox 的 `--kernels`（每個 kernel 在前一層的環境裡起下一層）、pi-sandbox 的 llm kernel 疊 llm kernel。

### 第 24 條：繞圈不限制（定）

**kernel 回答時繞圈，aos 不限制，風險自己承擔。**

> 來源（使用者 11-25，逐字）：「kernel的回答繞圈這件事，我覺得不用這樣限制，這應該是要自行承擔的風險。」

現在照這條做的程式：沒有擋繞圈的程式。

### 第 25 條：起東西的共同起點是 `/.aos/kernel/exec`（【擬】）

**一隻 proc 要經頭上的 kernel 起東西，共同的起點是自己天空裡的 `/.aos/kernel/exec`（11-30 時是 `/.aos/exec`，12-01 跟第 14 條搬家）；`/aos` 與 `aos/ctl` 退成 daemon、init 自己的做法，不是大家共同的契約。**

> 來源（使用者 11-29 深夜，逐字）：「起proc...我覺得就不管ctl啥的了」
> 來源（使用者 11-30，逐字）：「都先按推薦」（完全體規劃題 2 甲）

現在照這條做的程式：pack 的 `/.aos/kernel/exec`、pi-pack-1130；proto9 其他程式都不讀 `aos/ctl` 的宣告（12-01 查過）。

---

## 四、kernel pack

### 第 26 條：一包 kernel pack＝資源一層＋檔案縮成一層（定）

**跟檔案無關的資源（cpu、mem、net 等）由使用者自己整合成一層；檔案想疊多少疊多少，aos 提供工具縮成一層；兩者合起來就是一包 kernel pack，使用者自己挑 pack 來疊。**

> 來源（使用者 11-29 凌晨，逐字）：「最主要的是，這類跟檔案無關的，偏向於aos底層的linux機制(？)的東西，我認爲使用者應該認真管理，並且這才是應該被納入32層限制中的，也就是使用者要自行將其整合成一塊，並弄成一層，這樣才好處理。檔案這塊，就是想疊多少疊多少，反正aos會提供東西幫忙縮減成一層，並和先前的資源那塊整合起來。所以這樣子的一層，就是一包aos kernel pack，使用者可以自行挑選pack進行疊層。」

現在照這條做的程式：pack-1129（`pack build` 把幾個子層合成一份 aos-daemon proc 設定、佔 1 層）。

### 第 27 條：底下有 `.aos` 且符合介面，就能當子層（定）

**不管是普通資料夾、FUSE、`/proc/<PID>` 還是別的，只要底下有 `.aos` 並且符合指定的介面（檔案佈局），就能當 kernel pack 的子層。**

> 來源（使用者 11-29 早，經 main 轉，逐字）：「隨便指定幾個資料夾，不管他是普通檔案、fuse、proc，還是啥都好，只要他底下有.aos，並且符合指定介面（檔案佈局），那他就能當kernel子層。」「指定這幾個之後我們的程式會自動做合併覆蓋，配上指定的資源限制，最後弄出一層kernel pack」

- 12-01 起 kernel＝有 `.aos/kernel`（第 13 條），子層不必是 kernel；原話的「kernel子層」讀成「pack 的子層」【擬】。

現在照這條做的程式：pack-1129（四種子層：普通夾、帶遮蔽清單、FUSE、活 proc 的夾都跑過）。合併的細節（後蓋前、合出來的唯讀等八條）是「先照推薦」的【擬】，寫在 pack-1129 的 README。

### 第 28 條：pack 的格式以 aos-daemon 的 proc 設定為底（定）

**一包 pack 的格式，以 aos-daemon 的 proc 設定為底（`ns`、`locks.cgroup`、`net`、`uid`，拿掉 `argv`）。**

> 來源（使用者 11-29 早，選擇題，逐字）：「拿它當底（推薦）」

現在照這條做的程式：pack-1129（`pack.json`）。

---

### 第 41 條：kernel 由機制與一個 namespace 組成（定）

**一個 kernel＝一些機制（cpu、mem、net、cgroup、seccomp…，有哪些依各 kernel 的實作而不同）＋一個 namespace（決定用這個 kernel 起的 proc 看到的世界）。**

> 來源（使用者 12-01，逐字）：「然後我再多說一些：在proto9中，kernel就是由一些機制和一個namespace組成，機制包括cpu/mem/net等，各kernel依據其實作而各有不同，有些沒有cgroup，有些有seccomp...，然後namespace這塊就是決定了以該kernel啟動的proc能看到的世界，至於是否會占用32層中的一層，同樣依據各kernel的實作而各有不同，有些kernel的實作很簡單，只是普通的檔案遮蔽，沒啥大需求。假設現在有一百個kernel想要合併使用，那首先要確定他們是否有機制，如果有的話要怎麼處理，再來是看看namespace能否合併，綜上，將這一百個kernel盡量合併成一個新的kernel，如果不行的話，那就合併成數個需要串聯使用的kernel。」

現在照這條做的程式：aos-daemon 的 proc 設定（`locks`、`net`、`uid` 是機制，`ns` 是 namespace）、pack-1129、mini-sandbox 的各 kernel（cgroup、網路、檔案遮蔽、uid 各一個）。

### 第 42 條：佔不佔一層看實作（定）

**一個 kernel 會不會佔掉 32 層中的一層，依它的實作而定；只做普通檔案遮蔽的 kernel 可以很輕。**

> 來源（使用者 12-01，逐字）：同第 41 條。

現在照這條做的程式：pack-1129（一包佔 1 層）、mini-sandbox 的檔案遮蔽 kernel。

### 第 43 條：多個 kernel 盡量合成一個，不行就合成數個串聯（定）

**多個 kernel 合用時，先看各有哪些機制、要怎麼處理，再看 namespace 能不能合；盡量合成一個新 kernel，不行就合成數個要串聯使用的 kernel。**

- 第 26 條（一包 pack＝資源一層＋檔案縮成一層）是這條的特例。怎麼合的細節（要宣告什麼、合得對不對的判準、同種機制怎麼合）還沒定，見 [proto9-kernel與decl-1201](../../proto8/thinking/2026-12/01/proto9-kernel與decl-1201.md)。

> 來源（使用者 12-01，逐字）：同第 41 條。

現在照這條做的程式：pack-1129 的 `pack build`（幾個子層＋資源限制合成一份設定）；串聯：mini-sandbox 的 `--kernels a,b,c`。

---

## 五、根基

### 第 29 條：根基是一般的腳本與執行檔（定）

**proto9 盡量以一般的 `#!` 腳本與執行檔為根基；叫一個資料夾 kernel 就直接執行 `K/.aos/kernel/exec CMD…`。**（12-02 跟第 14 條改；原本寫 `K/.aos/exec`，使用者 12-02「都按照推薦。」）

> 來源（使用者 12-01，逐字）：「可以的話，aos-run/exec都先放著，盡量以普通sheband或腳本/程式為根基。」

現在照這條做的程式：aos-daemon 的入口、pack、pi-pack 都是直接執行 `.aos/kernel/exec`。

### 第 30 條：aos-run、aos-exec 先放著（定）

**aos-run、aos-exec 與它們讀的宣告格式先放著：留在 repo、測試照跑，不補功能、不開新工作。**

> 來源（使用者 12-01，逐字）：「可以的話，aos-run/exec都先放著，盡量以普通sheband或腳本/程式為根基。」

現在照這條做的程式：`proto9/cpp/aos-exec`、`experiments/kernel-exec-1129`、`aos-run-1130`、`aos-boot-1130` 照原樣留著。11-29「`aos-run xxx --kernel yyy` 是標準叫法」那句跟著擱著。

---

## 六、daemon 與 init（proto9 自己的做法）

照第 25 條【擬】，這一節是 proto9 的 daemon 與 init 自己的做法，不是大家共同的契約。設定檔、`ctl` 指令、天空表這些細節在 [aos-daemon 的 README](../cpp/aos-daemon/README.md)，這裡不抄。

### 第 31 條：daemon 只提供資訊與工具（定）

**daemon 只提供資訊與工具（只管起收行程、組天空、給身分、上鎖、發開關這些碰 Linux 權力的事），實際判斷與使用交給 kernel。**

> 來源（使用者 11-26，逐字）：「很好，就是這樣，daemon就是提供資訊與工具，實際判斷與使用交給kernel。」
> 前一步（使用者 11-25，逐字）：「調好了，是這樣的，我決定做減法。首先是我覺得，其實不必特別規定procs/xxx/底下一定要有啥，那些ctl,sock之類，應該是後續agent界面的東西。」；括號裡那五樣是同晚 main 的推薦，使用者回「剩下這些都按照推薦。」

現在照這條做的程式：aos-daemon。

### 第 32 條：daemon 的資訊與工具用 unix 路徑存取（定）

**daemon 的資訊與工具用 unix 路徑存取：`/proc/<daemon PID>/` 底下（實作是 `/proc/<PID>/cwd/…`）。**

> 來源（使用者 11-26，逐字）：「然後我會希望這些東西能夠用unix路徑存取，也就是/proc/<daemon PID>/xxx，這個xxx就是相關資訊，還有工具」

現在照這條做的程式：aos-daemon（`status`、`ctl`、`events`、`procs/<名>/`）。

### 第 33 條：daemon 的 `ctl` 只開給 init（定）

**daemon 的工具（`ctl`）只開給一個 kernel，叫 `init`，地位像 Linux kernel；其他 proc 不直接碰 daemon。**

> 來源（使用者 11-26，逐字）：「但是這塊只暴露給一個kernel，那就是類似linux kernel的地位。」「喔等等，那還是init吧」

現在照這條做的程式：aos-daemon（init 從自己天空裡的 `/aos` 讀寫；其他 proc 用 Landlock 擋）。

### 第 34 條：init 可以把部分資訊與開關分出去（定）

**daemon 的資訊與開關可以由 init 用 `ctl` 指定分給別的 kernel（把某隻的 cgroup 夾交給它、讓它唯讀地看 `procs/` 與 `events`）；daemon 只照做。**

> 來源（使用者 11-26，逐字）：「那就乙吧。」（決策審查第 2 題）

現在照這條做的程式：還沒查到 aos-daemon 做了這兩樣機制（它的 README 沒寫）。

### 第 35 條：init 做最小的，加收窄檢查（定）

**init 只做照設定起第一批、轉交「請起一隻」、記誰起了誰，再加收窄檢查（新 proc 不能比請求者看得多、管得鬆，不合就拒）；登記表、准不准、重起規則都做成可以不裝的其他 kernel。**

> 來源（使用者 11-26，逐字）：「甲」（init 做最小）；「按照推薦。」（決策審查第 1 題：收窄檢查算進 init）

現在照這條做的程式：還沒有正式的 init；aos-daemon 給了兩樣機制（bind 的 `beneath`、`ns.json` 的 `real`）讓 init 守。

### 第 36 條：PID namespace 開，daemon 的死活由使用者保證（定）

**daemon 開 PID namespace；daemon 一死，底下整片一起收掉，daemon 的死活由使用者保證。**

> 來源（使用者 11-25，逐字）：「2.PID namespace可以開，daemon的死活是使用者必須保証的東西，也是他必須承擔的風險」

現在照這條做的程式：aos-daemon（自己當 1 號）。

### 第 37 條：天空是路由，行程之間是牆（定）

**一隻 proc 看得到什麼是路由（天空），行程與行程之間是牆。**

> 來源（使用者 11-26，逐字）：「啊...沒想到會自然而然發展成這樣。好，那就改成這樣吧」

現在照這條做的程式：aos-daemon（每隻自己的 IPC namespace、Landlock domain、預設 `net none`、內建 seccomp 清單）。

### 第 38 條：准再開 user namespace（定）

**天空裡的 proc 預設准自己再開 user namespace，可以層層疊疊。**

> 來源（使用者 11-26，逐字）：「我認為還是預設準，因為我一開始就打算讓他可以層層疊疊嵌套」

現在照這條做的程式：aos-daemon 的內建 seccomp 清單不擋開 namespace。

### 第 39 條：舊版 Linux 照跑，風險講明（定）

**Linux 太舊時照樣能跑，但要寫明用的人得承擔哪些風險。**

> 來源（使用者 11-26，逐字）：「1.對，就跟大家說，你linux版本如果是舊的，那你就可能要承擔X風險。」

現在照這條做的程式：aos-daemon（正式要求 6.12 以上；Landlock ABI 小於 6 時 `status` 多一行警告）。

### 第 40 條：`AOS_ROOT` 是 root kernel 的目錄（【擬】）

**`AOS_ROOT` 指 root kernel 的目錄（從自己站的地方看過去）。**

> 來源（使用者 11-29 深夜，逐字）：「我就可以輕鬆的透過AOS_ROOT訪問/proc/<root kernel的PID>/cwd的東西。」
> 來源（使用者 11-30，逐字）：「都先按推薦」（完全體規劃題 4：`AOS_DAEMON` 改回 `AOS_ROOT`）

現在照這條做的程式：aos-daemon（印 `export AOS_ROOT=…`、只給 init）。
