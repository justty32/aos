這夾是「複合領域的盟約」的調查與擬稿（agent 第 60 段使用者說「後續有需要再去出一版新規範，用於這種複合領域的盟約」，第 122 段派正規流程去擬）。這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 59 段（pause 放 `X ctl` 還是 `X agent ctl`）：「乙。必須各管各的」
- 第 60 段（ctl／status 各管各的寫好之後）：「後續有需要再去出一版新規範，用於這種複合領域的盟約」
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」
- 第 129 段：「剩下的就一次全派出去吧」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。網頁：[`proto9/docs/pages/drafts-1207/compound-pact.html`](../../../../../proto9/docs/pages/drafts-1207/compound-pact.html)。

## 結論

1. **問題是什麼**：一隻跑著的 agent 同時是 proc、是 agent、也是 kernel（v0.1.10）。三份規範疊在同一個根基上，目前沒有條文說「誰贏」「要對齊什麼」「怎麼知道它合哪幾份」。
2. **其實已經做了一半**：條文一路在用三種做法，只是沒寫成總則：
   - 各領域關進自己的 `X/<領域>/`，頂層只留呼叫格式與 proc 的名字（呼叫格式第 9 條）。
   - 各管各的：pause、status 兩層各一份（第 59 段）。
   - 一件事只歸一層：cwd 只歸 proc（第 126 段），start／sleep／wake 只歸 kernel（第 109 段）。
3. **還沒對齊的三處**：
   - 同一隻 paused 的 agent，`X agent status` 說 paused，`X/state` 和 `kernel ls -l` 都說 running（洞 66）。
   - `X ctl pause` 與 `X agent ctl pause` 條文說各管各的，原型做成同一件事。
   - 上層 kernel 只給 5 秒，一隻也是 kernel 的 agent 自己停最壞要 10 秒，會被強制收掉、留下孤兒（洞 92）。
4. **推薦**：新開一份「盟約規範」。九條總則把上面三種做法寫明，再加四件新的：
   - 被疊的贏：呼叫格式 > proc、kernel > agent > eca。疊上去的只能加，要改就到被疊的那個系列開新版。
   - 不另外宣告：頂層有 `X/<領域>/` 就是合那個領域，有 `X/state` 就是 proc。
   - 狀態各層各放，但要列對照：agent paused 時 `X/state` 寫 paused。pause 不往下傳，stop 往下傳。
   - 停的時間要塞進上層的 5 秒：也是 kernel 的 proc 收它起的只給 3 秒，而且同時做。
5. **第一份具體盟約「跑著的 agent」**：
   - 寫明各件事歸誰、狀態對照、停的順序（合計最多 4 秒）。
   - 給工具的 `AOS_KERNEL` 是 agent 自己，順便答掉 UA「先放著的」那題。
6. **改動量**：盟約規範約 45 行，proc、kernel、執行中的本體各補一小版約 12 行；呼叫格式、原始碼、tooldef、eca 不動。原型程式約 35 行、新測項約 15 個。

## 擬稿（全部【擬】；版號是 AI 取的：proc v0.1.4、kernel v0.1.7、執行中的本體 v0.1.13～v0.1.14 已被別線的擬稿佔用，這裡先用下一個空號，進 UA 時照當時順序重編）

```
aos 盟約規範v0.1.0（複合領域；依呼叫格式v0.0.11，沒有自己的領域）【擬】：
    一個根基同時合好幾份規範時，照這份。只合一份的不受影響；現有的根基不用改、不用多放東西。
    1.怎麼疊：規範B寫「依A」「本身是一個A」「也合A」，就是B疊在A上；合B的根基也要合A（A的可選項照舊可選）。
        B可以：加新的名字（放自己的領域裡）；把A的可選項定成必有；替A沒定的值定值（例如src指回S）；替A的呼叫多加參數與修正、多加返回碼。
        B不能：改A已經定的；拿掉A的必有項。要改，就到A那個系列開新版（寫明「改」「取代」哪一條），不寫在B裡。
    2.誰贏：兩份說法不一樣時，被疊的贏：呼叫格式 > 被依的（例如proc、kernel）> 依它的（例如agent）> 再依的（例如eca）。
        同一個系列裡，版號晚的贏（照舊）。
        誰也不依誰的兩份（例如proc與kernel）說法不一樣時，沒有誰贏：兩邊都要合；合不了，要有一份盟約（第9條）寫明。
    3.領域與名字：
        領域名就是 X/<領域>/ 的那個名字（各規範標題的「領域爲…」）；一個領域名只歸一個系列（例如agent規範的原始碼、執行中的本體都是agent）。
        根基頂層的資料夾都是領域，除了呼叫格式第9條列給proc的（ctl、cwd擺成夾時）；連結不算。頂層能放的檔照呼叫格式第9條。暫存檔不放頂層。
        領域名不能用頂層已有的名字（state、status、log、src、ctl、cwd，與.開頭的）。
        東西取什麼名字不算數：名字裡有kernel、agent，不代表它合那份規範，只看它有沒有那個領域（例如llm kernel的領域是llm，不是kernel）。
    4.宣告：不用另外宣告。頂層有 X/<領域>/，就是說它合那個領域的規範；有 X/state（或收 X state）就是合proc規範。
        所以不合某領域規範的，不拿那個領域名當頂層的資料夾名。
        同一個系列有好幾份的（例如agent的原始碼與執行中的本體），看它是不是proc分。
        根基本身是檔案時沒得看，叫 X <領域> … 試。合哪一版，根基上不寫；以後要給程式讀再開一版。
    5.同名的檔與呼叫要一致：X/<a>/<b> 是可讀檔、X自己也收 X <a> <b> 這個呼叫時，兩邊印的要一樣（proc v0.1.3第1條對state、log的要求，各領域都照這樣；例如 X/agent/status 與 X agent status）。
        兩個檔要一起改時（例如盟約裡的狀態對照），保證的是改完之後一致，不保證中間那一下。
    6.兩個領域有同名的子指令（例如 X ctl pause 與 X agent ctl pause）：預設是兩件事，各照各的規範；是同一件事就要盟約寫明。
    7.一件事只歸一層：同一個根基上，一個設定、一份資料、一個動作，只由一份規範管；別份要用就寫「照某規範」，不自己再定一份（例如cwd只歸proc，agent規範v0.1.13・執行中的本體）。
        根基自己內部用的行程（例如agent的timer proc）是它自身的一部分，跟它一起起停，不算它「起的proc」，不必登記在它的kernel領域。
        env：一個env名只歸一份規範定。規範給的「你是誰、誰管你」這類env（AOS_PROC_SELF、AOS_KERNEL、AOS_AGENT_SELF、AOS_HOOK_EVENT）被起時拿到的不往下傳；給它起的、叫的東西什麼值，只照它自己那幾份規範寫明的給。其他env照呼叫格式第7條。
    8.狀態與停：
        每一層有自己的狀態，放自己的地方，不合成一份。上層的每個狀態詞要對得到下層的一個詞（盟約裡列對照），下層寫的就是對過去的那個詞。
        在不在跑以管它的kernel爲準（kernel ls -l）；X/state是proc自己寫的，行程沒了就不準。
        停只歸proc（X ctl stop，或被kernel kill、sleep、kernel停時收掉）。各層的收尾合起來要在kernel v0.1.6的5秒內：能同時做的同時做，順序由盟約定。
        暫停（pause）只停住被叫的那一隻，不往下傳；停往下傳（它起的一起停）。
    9.具體的盟約：哪幾份疊在一起、第5～8條各項怎麼定，寫成一份盟約，編號列在這份規範底下；疊上去的那份規範寫「照盟約N」。

    盟約一：跑著的agent（proc＋kernel＋agent・執行中的本體；eca再疊上去時照樣）【擬】
        a.各歸誰：
            停：proc（X ctl stop）。X agent ctl 沒有stop，kernel領域也沒有停自己的指令。
            停了再起：管它的那個kernel（start、sleep、wake）。再起之後agent是idle（v0.1.9），X/state是running；停之前paused的也一樣。
            cwd：proc。src：proc，值是原始碼S。log：照proc、kernel規範（log規範定了就照它）。
            cancel、history、system、llm、tools、hook、goal：agent。
            它起的proc：它的kernel領域（X/kernel/procs/）。timer proc是agent自身的一部分，不在裡面。
        b.pause、resume：X ctl pause、X ctl resume（proc v0.1.2）與 X agent ctl pause、resume（agent v0.1.1）是同一件事：兩個名字、一份狀態，叫哪個都一樣。
            X ctl pause 也收 -t S、逾時回3（agent加的，第1條）。
            只停住agent自己的那一輪；它起的proc、timer照跑（第8條）。
        c.狀態對照（agent status第一行 → X/state第一行）：idle、busy → running；paused → paused；stopping → stopping。
            先寫agent status、再寫X/state（第5條）。管它的kernel的名冊：這幾個都是running；行程沒了才是stopped或sleeping。
        d.停的順序（合起來最多4秒）：
            (1)不收新的呼叫；還在等的listen回 agent stopped（v0.1.12）；回完手上的。
            (2)跟(1)同時：先停timer proc，再收它起的proc（照kernel v0.1.8，最多3秒）。
            (3)正在跑的notify hook最多再等1秒；排著還沒跑的不跑了。
        e.env：叫工具時給 AOS_AGENT_SELF 與 AOS_KERNEL，兩個都是它自己的根基；工具用 $AOS_KERNEL kernel exec 起的，掛在它底下、跟它一起停。
            hook、llm不給AOS_KERNEL（hook用事件JSON的 "agent"）。
        f.錯誤說明開頭是 kernel <根基>: 的，是這個根基的kernel領域出的錯，不是agent領域的。

aos proc規範v0.1.5（依呼叫格式v0.0.11、盟約規範v0.1.0）【擬】：
    1.X/state 第一行這三個詞有固定的意思：running（在跑）、paused（ctl pause停住了，行程還在）、stopping（ctl stop之後在收尾）。要說這三個意思就用這三個詞；別的詞照舊可以用（例如idle），意思由它自己的規範說。
        有做ctl pause的proc，停住時寫paused，resume後寫回停住前的。
        行程沒了之後X/state停在最後寫的，不保證；在不在跑問管它的kernel。
    2.v0.1.2第1條「agent規範的 X agent ctl pause／resume 照舊，跟這兩個各管各的」：名字、參數、返回碼照舊各照各的規範；在跑著的agent上兩邊是同一件事（盟約一b）。

aos kernel規範v0.1.8（依盟約規範v0.1.0；改v0.1.6的「kernel停時」）【擬】：
    kernel自己也是被別的kernel管的proc時（被起時env有AOS_KERNEL，例如跑著的agent）：「kernel停時」收它起的proc，最多給3秒（不是5秒），其餘照v0.1.6。
        沒有上層kernel的照舊5秒。kill、sleep照舊5秒。
        一層套一層超過兩層時，裡面的仍可能被上層強制收掉；它來不及收的proc，照v0.1.4「自己處理」。

aos agent規範v0.1.15・執行中的本體（依盟約規範v0.1.0）【擬】：
    跑著的agent照盟約一。
    v0.1.1的「跟proc的X ctl各管各的」「跟proc的X/state各管各的」照舊，說的是名字與放的地方；兩邊怎麼搭照盟約一b、c。
    v0.1.10「agent停時，它起的一起停」的順序與時間照盟約一d；它叫工具時的AOS_KERNEL照盟約一e。
```

例子：上層 kernel K 起了 agent A（proc id 3），A 又起了子 agent B。

```
$ aoscall K/kernel/procs/3 ctl pause            # 等於 … agent ctl pause
$ cat K/kernel/procs/3/state                     # 以前是 running
paused
$ aoscall K/kernel/procs/3 agent status | head -1
paused
$ aoscall K/kernel/procs/3 kernel procs b1 agent status | head -1   # B 沒被停住
busy
$ aoscall K kernel kill 3                        # A：回完手上的、同時讓 B 睡（最多 3 秒）；整個 5 秒內回
```

## 方案比較

| 題 | 方案 | 新東西 | 現有根基要改 | 解掉的洞 | 跟已拍板的 |
|---|---|---|---|---|---|
| 寫在哪 | **甲 新開盟約規範（推薦）** | 一個新系列 | 否 | 66、92（兩層內）、85、96、97、99 的歸屬 | 合第 60 段「出一版新規範」 |
| | 乙 寫進呼叫格式 v0.0.12 | 無 | 否 | 同上 | 呼叫格式多出跟「怎麼叫」無關的 |
| | 丙 不寫總則，只補洞 | 無 | 否 | 66、92 | 誰贏、宣告仍空 |
| 誰贏 | **被疊的贏（推薦）** | 無 | 否 | — | cwd、src 都是這樣做的 |
| | 疊上去的可蓋 | 無 | 否 | — | 看 proc 規範的人不能再信它 |
| | 日期晚的贏 | 無 | 否 | — | 誰晚寫只是碰巧 |
| 宣告 | **看 `X/<領域>/`（推薦）** | 無 | 否 | 96 | 接得上檢查時呼叫擬稿 |
| | `X specs` | 一個呼叫 | 想被查的要加 | — | — |
| | `.aosm` 鍵 | 一個鍵 | 每隻多一個檔 | — | `.aosm` 原本只指路 |
| 狀態 | **pause 同一件事、`X/state` 有 paused（推薦）** | 三個有固定意思的詞 | 否 | 66 | 要重讀第 59 段 |
| | 維持現狀 | 無 | 原型 `X ctl pause` 改拒收 | 無 | 最貼第 59 段字面 |
| | `X/state` 多行 | 多行格式 | 否 | 66 | 同一份狀態寫兩處 |
| 停 | **給子 3 秒、同時做（推薦）** | 一個秒數 | 否 | 92（兩層內） | 守住 5 秒 |
| | 上層多等 | 無 | 否 | 92 | 推翻 kernel v0.1.6 的 5 秒 |
| | 期限往下傳 | env 或參數 | 每層要會扣 | 92（幾層都對） | 合 |
| env | **工具的 `AOS_KERNEL`＝agent 自己（推薦）** | 無 | 否 | 85 | 合 v0.1.10 |
| | 給上層 kernel | 無 | 原型要改 | 85 | 子 agent 不跟著停 |

次佳：第 1 題丙＋第 4 題乙（你覺得總則太早、或「各管各的」連效果也要分開時）。這樣只開 kernel v0.1.8（3 秒）與執行中的本體一小版（停的順序、`AOS_KERNEL`、「看 paused 去 `X agent status`」），約 10 行。

## 拍板題（6 題）

「第 N 段」指你這次回答的段號。

**第 1 題　盟約寫在哪**
- 甲【推薦】新開一份「盟約規範」：總則九條＋盟約一；proc、kernel、執行中的本體各補一小版。
- 乙　寫進呼叫格式 v0.0.12。不多一個系列；呼叫格式會多出跟「怎麼叫」無關的條文，各系列的「依」也要推一版。
- 丙　不寫總則，只補洞。約 10 行；下一個複合（eca、使用者專區）來時要再問一次。

理由：第 60 段原話是「再去出一版新規範」。

**第 2 題　兩份規範說法不一樣時以誰為準**
- 甲【推薦】被疊的贏（呼叫格式 > proc、kernel > agent > eca）；疊上去的只能加，要改就到被疊的那個系列開新版。
- 乙　疊上去的可以蓋掉，寫明蓋哪一條。之後看 proc 規範的人要先知道它上面疊了什麼。
- 丙　一律日期晚的贏。

理由：cwd 與 src 都是照甲做的：agent 想讓出 cwd，是自己開新版讓，不是去改 proc。

**第 3 題　一個根基合哪幾份規範，怎麼讓人與程式知道**
- 甲【推薦】不另外宣告：頂層有 `X/<領域>/` 就是合那個領域，有 `X/state` 就是 proc；版號根基上不寫。
- 乙　proc 多一個可選的 `X specs`，一行一份「規範名 版號」。
- 丙　寫在 `.aosm` 的一個鍵裡。

理由：現在沒有程式要讀版號；檢查時呼叫的擬稿也是先看領域夾、再叫那個領域的唯讀呼叫。

**第 4 題　跑著的 agent 上，`X ctl pause` 與 `X agent ctl pause` 是不是同一件事；`X/state` 要不要看得到 paused**
- 甲【推薦】是同一件事（兩個名字、各放各的地方、一份狀態）；agent paused 時 `X/state` 寫 paused。pause 只停 agent 自己，不停它起的。
- 乙　不是：agent 不收 `X ctl pause`；`X/state` 照舊只有 running／stopping，要看 paused 去 `X agent status`。最貼第 59 段字面。
- 丙　`X/state` 改成多行，每個領域一行（`agent: paused`）。

理由：proc v0.1.2 與 agent v0.1.1 講的 pause 是同一個動作。**這題決定第 59 段「必須各管各的」說的是「放的地方」還是連「效果」也要分開，請你自己定。**

**第 5 題　也是 kernel 的 agent 被上層收掉時，怎麼在 5 秒內停完（洞 92）**
- 甲【推薦】它收自己起的只給 3 秒，跟「回完手上的呼叫」同時做，合計最多 4 秒。兩層以內一定來得及，超過兩層條文寫明可能被強制。
- 乙　上層多等，等到它底下都停完（要改 kernel v0.1.6 的 5 秒）。
- 丙　期限往下傳，每層自己扣（多一個 env 或 `ctl stop` 的參數）。

理由：現在最深是 kernel → agent → 子 agent；proto8 也是「每層自己做、葉先根後」。

**第 6 題　agent 叫工具時，env 的 `AOS_KERNEL` 給誰**（UA「先放著的」那題）
- 甲【推薦】給它自己：工具起的子 agent 掛在它底下、跟它一起停。hook、llm 不給。
- 乙　給它的上層 kernel：工具起的變成它的兄弟，它停了那些不停。
- 丙　都不給，工具一律用 `$AOS_AGENT_SELF kernel exec`。

理由：甲是原型現在的行為，接得上 v0.1.10；before_shell 第 4 題也在等這題。

**不問，AI 取的（做了會報）**：
- 系列名「盟約規範」、具體的叫「盟約一」，沒有自己的領域。
- 頂層的夾都是領域（proc 的 `ctl`、`cwd` 夾除外）。領域名不能叫 `state`、`status`、`log`、`src`、`ctl`、`cwd`。
- layout-check 照 UA:40 放行頂層的 `status`、`ctl`、`cwd`，`status` 別名不拿掉（洞 97 的建議不採）。
- `X/state` 不限定詞表：只固定 running、paused、stopping 三個詞的意思，原型那支寫 `idle` 的光禿 proc 照樣合規。不加 `stopped`。
- pause 不往下傳，stop 往下傳。兩檔一起改時先寫 agent status、後寫 `X/state`。
- 不往下傳的 env 只有四個「你是誰、誰管你」的，`AOS_HOME` 這類照傳。
- notify hook 停時最多再等 1 秒。錯誤前綴 `kernel <根基>: ` 不改。
- eca 的畫面算 eca agent 自身的一部分。log 不綁還沒定的 log 規範。

全部細節見 [04-細化](04-細化.md) 第二、三、七節。

## 證據不足

- 你對盟約只說過三句（第 59、60 段，加上 proto8 11-02 的「以後可能弄契約」）。九條總則全是從現有條文歸納的，你要的也可能只是補洞（第 1 題丙）。
- 第 4 題甲等於重讀第 59 段，沒有你的原話支持。
- 3 秒、4 秒是算出來的，沒在原型跑過。超過兩層只是推理。
- 獨立的 kernel 沒有 `X/state`，不是 proc。這份把 proc 與 kernel 當成「誰也不依誰」，你若認為 kernel 也該是 proc，第 2 條要多一層。
- log、timer、llm kernel、使用者專區、檢查時呼叫的擬稿都還沒拍板，盟約一提到它們的地方要跟著改。mail 擬稿還沒寫到條文，沒對。
- 業界那份全憑記憶，沒上網查。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 兩份規範碰到同一根基的每一處條文；第 9 條與 layout-check（程式與補述不一致）；「依」「本身是」的寫法、沒有機器讀的宣告；原型 state／status／停的時間；開著的洞；各系列最高版號 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | proto8 只有一套 phase、paused 表外另標；兩條 ctl 路打架；巢狀停葉先根後、父等 10 秒；C-87「以後可能弄契約」；沒有優先序與宣告的先例 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | D-Bus、COM、Go、Rust、Java、K8s、systemd、OTP、docker、deb Provides 等（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F20、要回答的八個問題、約束、方案空間 | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估、比較表、推薦與次佳、條文擬稿、拍板題初稿、原型改動估計 | fable |
| [04-細化](04-細化.md) | 核對 03（補正 K1～K8）、邊緣 E1～E9、條文定稿、原型改動清單、拍板題定稿 6 題 | opus |
