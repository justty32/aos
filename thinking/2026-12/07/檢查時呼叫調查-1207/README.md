這夾是「檢查時准做哪些呼叫」（題單頁 A4）的調查與擬稿，第 165～167 段改成先定「介面檢查程式規範」，使用者第 173、174 段答完、已定案（介面檢查程式規範 v0.1.0～v0.1.2，配套 proc v0.1.5、kernel v0.1.9、原始碼 v0.1.6）；這份是給使用者看的入口：答案、寫進 user-advice 的條文、用起來的樣子、各檔連結。

題目原話：
- 第 42 段（A4：甲〔推薦〕檢查時只准問描述的唯讀呼叫；乙不規定）：「甲。a4用乙，後續再來做另一個版本的規範」（「甲」答的是同段的 C1）
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」（這是六條裡的第三條）
- 第 165～167 段（換方向）：檢查程式也要合呼叫格式；iface-check 只是實作，先定規範；第一版維護一張表、從外面用類似增刪查改的方式看（例如 `readonly ls`）；第一版兩種規則 readonly 與認物件。原話見 [06 第一節](06-照新方向重擬.md#一方向怎麼換了)。

## 使用者第 173、174 段已答完（12-07 晚上在家）

條文已寫進 `proto9/user-advice/20261207-aos呼叫格式.md`：**介面檢查程式規範 v0.1.0～v0.1.2**（新系列，領域 `iface`，擺在介面通用規範 v0.2 後面），配套三小版 **proc v0.1.5、kernel v0.1.9、agent 原始碼 v0.1.6**（不認得的呼叫不做事）。全文在下面「條文」。06 的擬稿改了什麼、AI 取的與讀法、其他草擬對不上的、程式清單，看 [07-第173到174段定案](07-第173到174段定案.md)。`proto9/spec/iface.md` 與原型、程式都還沒動。

原話：
- 第 173 段（06 的 3 題與 `rules` 留不留）：「都按推薦，rules留著。然後關於timeout這塊我希望可以設置，預設3秒。」
- 第 174 段（timeout 兩個邊緣：合計還是每一步、怎麼設；同一則開始講盟約）：「agent ctl pause和proc ctl pause是不同的東西，不要混爲一談。timeout的時間差確實是問題，，幫我開fable想想複合領域盟約能不能規定這塊。…」——timeout 兩個邊緣這段沒回；「timeout的時間差」說的是盟約那邊停的時間差，不是這裡的 timeout（調度者的讀法）。

| 題 | 答案 | 跟推薦一樣嗎 |
|---|---|---|
| 1 問「它是不是 agent」怎麼叫 | 給種類名：`C iface check agent <target>`；以 `/` 開頭的是物件 A＝拿別人的介面來判，只保證 C 自己不叫 | 一樣 |
| 2 配套三小版 | 照開、跟這份分開進：proc v0.1.5、kernel v0.1.9、原始碼 v0.1.6 | 一樣 |
| 3 介面入口收不收 `.sock` | 這版不放寬：A 的入口照舊只認可執行檔 | 一樣 |
| `rules` | 留著 | — |
| timeout | 可以設、預設 3 秒：一次 `check` 合計最多 T 秒；`check -t S` 只管這一次；`C iface timeout [S]` 看與改預設值 | **新的**；「合計」與 `timeout` 子指令是 **AI 的讀法**（main 問了、他沒回，調度者當面說照推薦寫，他沒反對） |

另外：
- `rules` 不列 `timeout`（它是一個數，不是一張用 ls／add／rm 看的名單），是 AI 取的。
- 06 第四節「出廠那支的規則內容」（`readonly` 預設放哪些、六個種類怎麼認）只當參考，不進條文。
- 同一批寫進的還有執行中的本體 v0.1.21（agent 不做 proc 的 `ctl pause`），見 [複合領域盟約調查-1207/05](../複合領域盟約調查-1207/05-第174到175段定位.md)。

答題前的原草擬（介面通用規範 v0.2 加第 6 條、I11 六份介面檔、`iface-who`）已經不走了，README 舊版原文在 git 歷史 `a4969257b`；換方向後的擬稿在 [06](06-照新方向重擬.md)。網頁：[`proto9/docs/pages/drafts-1207/check-calls.html`](../../../../proto9/archive/docs/pages/drafts-1207/check-calls.html)（已改成定案版）。

## 條文（已寫進 user-advice）

名字、版號、timeout 的讀法是 AI 取的，清單在 [07 第四節](07-第173到174段定案.md#四ai-取的與-ai-的讀法)與 UA「AI 自己加的或改的」最後一項。

```
aos介面檢查程式規範v0.1.0（依呼叫格式v0.0.12、介面通用規範v0.2，領域爲iface；第一版：定位、check、答法、等太久、timeout、測試不算檢查、env）：
    介面檢查程式是做判斷的那個東西：有人問「target合不合這個介面」，它去判，它來答。以下根基寫成C。
        這份只定C對外長什麼樣：怎麼叫它、它怎麼答、它判的時候守什麼。用什麼寫、裡面怎麼做不管；換一支實作，叫法照舊。
        這份不取代介面通用規範：用物件A判target怎麼判，照舊是介面通用規範規則1～5（到v0.2）。這份定的是跑那五條規則的東西。
        C照呼叫格式叫得動就可以：自己執行的（可執行檔、.exec）、常駐的（.sock、.in/.out）都行。
            常駐的是一隻proc，state、log、ctl stop照proc規範，停時照呼叫格式v0.0.12第3條收拾。自己執行的沒有這些。
        切法：C iface <子指令>。C自己的檔都放 C/iface/ 底下（呼叫格式v0.0.10第9條）。
            C/iface/ 是C這支程式自己的東西；介面通用規範v0.2裡介面夾的 .aosm 指到的「iface領域的meta」是介面那邊的設定，兩個不是同一份。
    1.check [-t|--timeout S] <介面> <target>：判target合不合<介面>。
        <介面>是一個物件A：C照介面通用規範規則1～5判。A的入口照介面通用規範（可執行檔：A本身、A/.iface、A/.exec）；.sock、.in/.out 這版不認。
        <介面>、<target>只收絕對路徑（照kernel v0.1.0那條認）。C可能是交給對方執行的，相對路徑會照C的cwd算（呼叫格式第7條）。
        可自行加上參數與修正（例如只比佈局、介面那邊什麼都不執行的 --run=no），加的要說明。
    2.答法照介面通用規範：stdout第一行 ok 是符合；error: <英文說明> 是判不了或介面寫錯；其他是不合，一行一個原因（建議寫成 路徑: 原因）。第一行之後的行不影響答案。
        返回碼：0符合、1不合、2判不了。C的第一行一定是答案，不留空。
        叫法不對（少了參數、給了相對路徑、不認得的旗標）也答 error: …、返回碼2。
        iface領域的指令一律不往stderr印東西。
    3.等太久算判不了，不算不合。
        一次check從開始到答出來，合計最多等T秒；T預設3秒，可以改（第4條）。
            執行介面那邊的檢查程式、等介面通用規範規則3的答案、C自己對target的呼叫（v0.1.2），都算在這T秒裡。
        check -t S：只有這一次用S秒，不改預設值。
        到了就收手（還在跑的收掉），答 error: …，寫出等的是誰、等了幾秒。
    4.timeout：看與改T的預設值。
        C iface timeout：stdout一行，現在的預設值（秒）。
        C iface timeout S：改成S；之後沒給-t的check都用它。成功時返回碼0，stdout不輸出東西。
            C停了再起、下一次再執行，照舊是改過的值；怎麼存是實作。能叫C的都能改。
        S是大於0的秒數，可以有小數；不是的，返回碼非0，stdout用英文說明，不改。
    5.要會改東西的呼叫才判得出來的事（例如 ctl stop 是不是真的會停），不叫檢查，叫測試。
        測試只對自己起的那一隻做，不對別人交來的target做。check不做測試；這版沒有做測試的子指令。
        所以check的ok只代表：不改東西就看得到的部分是對的。
    6.env：C執行介面那邊的檢查程式時，env不帶 AOS_PROC_SELF、AOS_AGENT_SELF（kernel v0.1.0、agent v0.1.4・執行中的本體加的）。這兩個說的是C自己，不是被檢查的東西。
    介面通用規範照舊不規定判斷時准做哪些呼叫：寫介面的人不受這份限制。這份限制的是C自己（v0.1.2）。

aos介面檢查程式規範v0.1.1（規則：用增刪查的方式看與改；第一種規則 readonly）：
    規則：C判的時候照著走的東西。分成幾種，一種一個名字。每一種都用同一個樣子看與改，樣子照agent規範的tools、hook：
        C iface <規則名> ls：列出這一種現在有哪些。一行一條，欄用TAB分開；有哪幾欄由那一種規則自己定。一條都沒有就不印東西，返回碼0。
        C iface <規則名> add <…>：加一條。C iface <規則名> rm <…>：拿掉一條。<…>怎麼寫由那一種規則自己定。成功時返回碼0，stdout不輸出東西。
        ls一定要有。add、rm可以不支援：不支援時返回碼非0，stdout用英文說明這支不支援。
        add、rm成功之後，下一次check與ls就照新的。C停了再起、下一次再執行，照舊留著。怎麼存是實作。
        裡面怎麼存、是不是一張表都不管。只保證：ls印的就是它現在照著走的。
        能叫C的都能add、rm。成敗看返回碼；失敗時stdout用英文說明。
    1.rules：列出這支有哪幾種規則。一行一種：規則名 TAB 支援的動作（ls，或 ls,add,rm 這樣用逗號分開）TAB 一句英文說明。
        規則名只有英文小寫、數字、-。不能叫check、rules、timeout。
        v0.1.0第4條的timeout是一個設定值，不是規則，不列在rules裡。
        以後要多一種規則：照上面的樣子多一個名字，開一小版寫它的欄與add、rm的寫法。舊條文不改。看的人碰到不認得的規則名，可以不理。
    2.readonly：C認爲哪些呼叫是唯讀的。
        一條＝一個呼叫，寫成根基之後的整串argv（先領域、再子指令），至少一個字。例如 state、kernel ls -l、agent history ls。
            每個字不含空白、TAB、換行（呼叫格式第7條）。
            逐字比：agent goal 在上面，不代表 agent goal set 也在。
            帶會變的參數的（例如 agent tools get <名字>）這版寫不進來。
            不帶argv的呼叫寫不進來。
        readonly ls：一行一條，就是那串argv，字與字之間一個空白。
        readonly add <argv...>、readonly rm <argv...>：add、rm後面整串就是那個呼叫，不用引號。
            已經有的再add、沒有的去rm：返回碼非0，stdout用英文說明。
        唯讀的意思：不改對方讓人看得到的東西（不起、不停、不收話、不叫llm、不改設定、不寫對方的資料）；馬上回，不等別人做事；再叫一次結果一樣。
            對方爲了回答而執行程式、動它自己的雜檔，不算改。
        C不驗加進來的呼叫是不是真的唯讀（驗不了）。加了一條其實會改東西的，規範不擋，誰加誰負責。
            這只擋失手；要擋住，用執行環境。
        一條在readonly上，只是說「C認爲這樣叫是唯讀的」。C實際會對誰叫、叫哪幾個，看v0.1.2的kind。
            別的檢查程式、介面那邊的程式想照同一份，可以自己來 readonly ls 查；不查不算錯。

aos介面檢查程式規範v0.1.2（第二種規則 kind：認物件；check收種類名；承諾）：
    1.kind：C自己認得哪幾種物件，各是怎麼認的、認出來之後會叫什麼。
        kind ls：一行一種：名字 TAB 怎麼認 TAB 呼叫 TAB 呼叫…。第三欄起一欄一個呼叫，寫法同readonly的一條。一個都不叫的只有前兩欄。
            名字：這一種叫什麼（例如 proc、agent）。用字同規則名。
            怎麼認：一句英文（不含TAB、換行），寫給人與AI看。要寫出：叫之前它看什麼（哪些檔在不在、要不要先是別的種類）、什麼情況下不叫。寫法不定，每支實作自己寫。
            呼叫：問這一種時，它對target最多就做這幾個（含它先去認別的種類時叫的）。
        怎麼認由每支實作自己決定（例如先看檔、看得出來才叫），規範不定。但要寫在「怎麼認」那一欄，讓人從外面看得到。
        kind ls上列的，就是C自己的種類。不在上面的，C不認得。
        這版沒定kind的add、rm怎麼寫：照v0.1.1回不支援。要讓它少叫一個，用 readonly rm。
    2.check的<介面>可以是種類名：不以/開頭的，是kind ls上的一個名字；以/開頭的照v0.1.0，是物件A。
        給種類名時，C用自己的認法判target是不是這一種。沒有物件A，不走介面通用規範規則1～5。答法照v0.1.0第2條。
        名字不在kind ls上：error: …，並列出現有的種類。
        C對target的呼叫也算在v0.1.0第3條的合計裡。
        叫不到的也算判不了，不算不合：連不上、回覆沒有收尾（呼叫格式第6條的125）。
    3.承諾：check時，C自己對target做的呼叫只有一種：這次問的那個種類在kind ls上列的，而且那一條也在readonly上。其他的呼叫一律不做。
        kind上列了、readonly上沒有的：不做。少了它就判不出來時，答判不了（error: …），寫出缺的是哪一條。
        只看檔不算呼叫，不必列：看在不在、是哪一種檔、列資料夾、讀可讀檔。看了什麼，寫在「怎麼認」那一欄。
        對target自己執行的呼叫（呼叫格式第2條），env照v0.1.0第6條，不帶那兩個變數。
    4.承諾只管C自己的種類。<介面>是物件A時，C照介面通用規範做：讀介面這邊的 .aosm 與它指到的iface領域的meta（v0.2）、執行介面那邊的可執行檔、往介面那邊的可寫檔寫、比佈局（v0.2的 "callable" 只看不叫）。C自己只看target的檔，不對target做呼叫。
        介面那邊的程式自己會對target做什麼，C看不到，不在承諾內。信不過的介面，不要拿來check。
        所以一次check在不在承諾內，看<介面>：是kind ls上的名字，就在；是路徑，只保證C自己不叫。

aos kernel規範v0.1.9（依呼叫格式v0.0.12、proc規範v0.1.5；不認得的子指令不做事）：
    X kernel 後面的子指令不認得（含沒給子指令）：返回碼非0，stdout用英文說明，不做任何事（同proc v0.1.5）。
aos proc規範v0.1.5（依呼叫格式v0.0.12；不認得的呼叫不做事）：
    不認得的呼叫（含不帶argv，與自己沒做的可選項）：返回碼非0，stdout用英文說明，不做任何事。
        所以別人可以對已知是proc的X，叫別的領域的唯讀呼叫（例如 X agent status、X kernel ls）問它是不是那個領域的：不是的，照這條不做事。
aos agent規範v0.1.6・原始碼（依呼叫格式v0.0.12；不認得的呼叫不做事）：
    不認得的呼叫：返回碼非0，stdout用英文說明，不做任何事（同proc v0.1.5）。
    不帶argv、環境裡又沒有AOS_PROC_SELF（不是被kernel exec起的）：也一樣，不變成agent。
        被kernel exec起的（有AOS_PROC_SELF）照v0.1.0，起成一隻。
```

## 用起來的樣子（還沒有實作；輸出是照條文寫的示意，英文字句是 AI 取的）

```
$ C=/home/u/.aos/checker          # 檢查程式的根基；放哪是安裝的事，這版不定

$ aoscall $C iface rules
readonly	ls,add,rm	calls this checker treats as read-only
kind	ls	kinds of objects this checker knows: how it tells, what it calls

$ aoscall $C iface timeout
3
$ aoscall $C iface timeout 5          # 改預設值；不印東西，停了再起照舊是 5
$ aoscall $C iface timeout 3

$ aoscall $C iface check agent /home/u/.aos/k/kernel/procs/1 ; echo $?
ok
0
$ aoscall $C iface check agent /home/u/.aos/k/kernel/procs/3 ; echo $?   # 活著但卡住
error: iface: "agent status" on /home/u/.aos/k/kernel/procs/3: no answer, gave up after 3s in total
2
$ aoscall $C iface check -t 10 agent /home/u/.aos/k/kernel/procs/3 ; echo $?   # 只有這次等 10 秒
...

$ aoscall $C iface readonly rm agent hook ls                    # 不信這一條，拿掉
$ aoscall $C iface check agent /home/u/.aos/k/kernel/procs/1 ; echo $?
error: iface: kind agent needs "agent hook ls", which is not in readonly
2
$ aoscall $C iface readonly add agent hook ls                   # 放回去

$ aoscall $C iface check /home/u/.aos/home/iface/tool /home/u/t/echo ; echo $?   # 給路徑＝拿別人的介面來判
ok
0
```

`readonly ls`、`kind ls` 的出廠內容（參考）見 [06](06-照新方向重擬.md) 第三、四節。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與檢查器（中間稿已刪，看 git 歷史） | iface.md 跟「跑／叫 target」有關的條文逐字；iface-check、schema-check、iface-test 實際對 target 做了什麼；`--run`、`--wait`、`--with`；現有介面檔叫了什麼；16 條會動到 target 的缺口 | sonnet |
| 01-蒐集-呼叫面（中間稿已刪，看 git 歷史） | kernel、proc、原始碼、執行中的本體、eca、tooldef 每個呼叫唯不唯讀（原型驗過）；看似唯讀其實不是的；只看檔分得出什麼；layout-check 怎麼運作 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | HTTP safe、k8s probe、dry-run、MCP annotations、gRPC health、`file(1)`、沙箱（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F19、要回答的十個問題、約束、方案空間 | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 原方向（改介面通用規範）的評估、條文擬稿、I11 六份介面檔與 iface-who、拍板題初稿 | fable |
| [04-細化](04-細化.md) | 核對 03（K1～K10）、邊緣 E1～E9、原方向條文定稿、程式改動清單、拍板題 5 題（已不問） | opus |
| [06-照新方向重擬](06-照新方向重擬.md) | 第 165～167 段之後重擬：介面檢查程式規範 v0.1.0～v0.1.2【擬】、例子、出廠規則內容、原草擬的去留、AI 取的 19 點、3 題 | fable |
| [07-第173到174段定案](07-第173到174段定案.md) | 3 題與 timeout 怎麼答、擬稿改了什麼、AI 取的與讀法、跟今晚其他版對過的、其他草擬對不上的、程式清單 | opus |
