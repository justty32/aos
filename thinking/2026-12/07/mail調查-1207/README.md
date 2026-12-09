這夾是「mail：agent 之間寄信（也寄給你）」的調查與擬稿（搬移調查的介面 I9；agent 第 114、115 段定位、第 124 段「剩下的都得做」），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

**12-08 第 190、191 段改丙**：投遞從甲（寄件人寫檔進 `new/`）改成丙（對收件人叫 `R agent mail put`，停著、睡著時落到對方自己擺的 `R/agent/mail/.exec`），新開「agent規範v0.1.1・mail」、執行中的本體 v0.1.25，v0.1.0、v0.1.24 不動；壞信由 put 當場拒收；第 180 段大題二與第 181 段的決定都照留。全文、換掉的條、每句出處、拿不準的看 [07-第190到191段改丙](07-第190到191段改丙.md)。下面「已定案」那段是改丙之前（照甲）的。

**已定案（第 180、181 段）**：條文寫成「agent規範v0.1.0・mail」、執行中的本體 v0.1.24，在 `proto9/user-advice/20261207-aos呼叫格式.md`；全文、每條出處、【擬】的四處與拿不準的看 [06-第180到181段定案](06-第180到181段定案.md)。
- 大題一選**甲**（不照下面的推薦）：寄件人直接寫檔進 `R/agent/mail/new/`，夾名、檔名、格式寫進規範，跑著的定時去看；下面擬稿的 `put`、停著落到 `.exec` 都不用了。
- 大題二選**丙**（不照推薦）：預設讀完就沒，`show --keep`、`send --keep` 才留，不做 `ls --open`；「那三個毛病要自己用--keep處理」。
- 細節（第 181 段「都按你的推薦」）：`new_mail`＋出廠預設 hook；status 只收六種；壞檔「直接刪」；寄件人一律信箱主人，「規定必須是一個符合agent執行期規範的物件」；不寫「答案晚到建議寄信」；人的那副身體「先不管它」，條文不提。
- 下面 `--answer-to`（第 4 題）早被第 153 段答掉；`user verify` 專區 v0.1.0 沒有。

（以下是答題前的草擬，留著當想法。）

題目原話：
- 第 114 段（搬移第 6 題，選乙＝另開 `mail` 領域，每隻 agent 一個信箱、六種 status）：「另開mail領域。使用者專區這塊我要回家想想，我覺得這會是一個新版規範，關於使用者如何喬裝打扮混入agent群中」
- 第 115 段：「mail領域和timer領域我覺得是agent的子領域。…」
- 第 124 段：「…但剩下的都得做。」
- 第 125 段（專區擬稿）：「使用者專區那個我覺得好，就是把人類當llm，這樣之後有需要，可以無縫銜接讓AI做使用者這套。」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。網頁：[`proto9/docs/pages/drafts-1207/mail.html`](../../../../proto9/archive/docs/pages/drafts-1207/mail.html)（桌面 `aos-規範草擬-1207/` 也有一份）。

## 結論

1. **mail 跟 say 的分工**：say 是把話放進對方的腦，會進對話、開一輪，對方要在跑。mail 是把信放在對方桌上：不進對話，對方自己決定什麼時候看；停著、睡著也收得到；有 status、有回信；寄的和收的兩邊都留底。
2. **怎麼寄**：`X agent mail send --to R --status REQUEST`，標題與內文走 stdin。寄的時候是叫對方的 `R agent mail put`。對方停著時，這個呼叫照呼叫格式第 4 條往下找，落到對方自己擺的一支 `.exec`，照樣把信放好。所以信怎麼存不寫進規範，跑著的對方也當場就知道。
3. **腦怎麼知道有信**：收進新信時用 emit 發 `new_mail`。出廠的原始碼預設掛一支 hook，對自己說一行，寫號碼、status、誰寄的、標題。拿掉 hook 就是免打擾，這正是你 11-11 說的做法。
4. **寄給你**：你就是 U（專區擬稿的換腦身體），信寄到 U 的信箱。你直接用 `U agent mail show／send` 看信、回信。信的寄件人不驗，所以**信不能當授權**。
5. **晚到的回答**：專區擬稿留下一個洞，問你的 ask 都會馬上拿到 3，之後答案晚到也沒人通知。這裡補一個旗標：`ask --answer-to A`。答出來時如果沒人在等，就寄一封 DONE 信給 A。你照樣用 `answer` 回答，`verify` 驗得到。
6. **改動量**：新開「agent規範v0.1.0・mail」約 46 行，執行中的本體 v0.1.15（佔位）約 12 行；呼叫格式、kernel、proc、原始碼不用動。原型約 575 行（含測試）。

## 擬稿（全部【擬】；版號、名字是 AI 取的）

另開一份「agent規範・mail」，跟「・原始碼」「・執行中的本體」「・timer【擬】」並排。執行中的本體那段佔位 v0.1.15（v0.1.12～v0.1.14 已被專區、tools call、before_shell、timer、llm kernel 的擬稿取了），進 UA 時照當時順序重排。

```
aos agent規範v0.1.0・mail（agent的子領域；依呼叫格式v0.0.11、執行中的本體v0.1.13）【擬】：
    mail：把一封信放進另一隻agent的信箱。信不進對話；對方自己決定什麼時候看、要不要做（信是情報與請求，不是命令）。
        say、ask是現在說、進對話，對方要在跑；mail是放著，對方停著、睡著也收得到，有status、有回信，兩邊都留底。兩種都能用。
    切法：X agent mail <子指令>、X/agent mail <子指令>。一隻agent一個信箱，東西都放 X/agent/mail/ 底下；信怎麼存是實作。
    1.信：一個JSON物件。
        必有："id"、"from"、"to"（根基，絕對路徑）、"at"（UTC，寫成 2026-12-07T14:46:38Z）、"status"、"title"（一行，不空）。
        可有："text"（內文）、"re"（回的是哪一封的id）、"reply_to"（回信改寄到這個根基）、"say_id"（本體v0.1.15第4條）。
        建議的鍵："outputs"（產出在哪）、"not_done"（沒做到的）、"decide"（要對方決定的）；沒內容就不寫。
        其他的鍵隨便加，信箱照留、不看。寄出去就不改；要補就再寄一封。
    2.status只收六種：REQUEST（請你做一件事）、PROGRESS（還沒完，報個進度）、DONE（做完了）、BLOCKED（卡住了）、NEEDS-USER（只有使用者能決定，我這邊到此為止）、FAILED（放棄了）。
        後四種是終局。接了REQUEST，最後要回一封終局的（帶re）；做得久不算BLOCKED。這句沒有東西檢查，只有 ls --open 看得出來。
    3.號碼：信箱裡每封信（收到的、寄出的）有一個號碼，1、2、3…同一串，接著編、不重用。
        寄出的信，"id"就是它在寄件人信箱裡的號碼；所以收到回信時，"re"就是自己當初寄的那封的號碼。
    4.send [--to <根基>] --status S [--re <號碼>] [-j] [標題...]：寄一封。
        stdin：第一行是標題，第二行起是內文。標題也可以直接寫在argv後面，這時stdin整份是內文。
        -j：stdin是一個JSON物件，放 "title"、"text" 與其他想帶的鍵。
        "id"、"from"、"at"由信箱填，不能自己給；"from"就是這隻agent的根基。
        --re <號碼>：回信箱裡收到的那一封："re"填那封的id；沒給--to，就寄給那封的reply_to，沒有就寄給它的from。
        --to、--re至少給一個。--to只收絕對路徑（照kernel v0.1.0那條認）。
        寄＝對收件人R叫 R agent mail put（第5條）；叫不動時再用 R/agent/mail put 試一次。成了才在自己信箱留一份。
        返回碼0表示放進對方信箱了，stdout最後一行爲這封的號碼。對方沒在跑也是0，stdout多一行英文說明。
        放不進去（對方不是agent、叫不動、拒收）：返回碼非0，stdout用英文說明；沒寄出、自己這邊不留，要的話再寄一次。
    5.put：收一封信，信的JSON走stdin。是給send叫的；沒有信箱的人也能直接叫，整封自己寫好。
        檢查第1條必有的鍵與第2條的status，不合就不收：返回碼非0，stdout用英文說明。"from"不驗，"to"不比對。
        收下：給它一個號碼、放進信箱、發事件（第7條）。返回碼0，stdout不輸出東西。
        停著、睡著時也收：agent在 X/agent/mail/ 擺一支自己執行的（呼叫格式第2條的.exec）。X叫不動時，X agent mail put 照呼叫格式第4條往下找到它，由叫的人自己執行，把信放好；等X起來才編號、發事件。
        所以put多一種切法 X/agent/mail put。其他子指令要X在跑。
        信不叫醒對方；要叫醒，自己去叫管它的kernel（kernel v0.1.4的wake、start）。
    6.ls：一行一封，號碼 TAB in|out TAB new|seen|- TAB status TAB 對方 TAB at TAB 標題。預設最後20封；-a 全部、-n K 最後K封。
            --new：只列收到還沒看過的。--in、--out：只列收到的、寄出的。-j：一行一個JSON（信原樣，多帶號碼、方向、看過沒）。
            --open：只列沒結的REQUEST。收到的：自己還沒寄出回它的終局信（to是它的from、re是它的id）；寄出的：還沒收到回它的終局信（from是它的to、re是它的id）。
                列的是「沒結」，不是「接了沒結」：決定不做的，rm掉才不列。
        show <號碼>：印那一封，一行一個「鍵: 值」，內文放最後；-j 印原樣。收到的信show過就算看過。
            有"re"而信箱裡有那一封，多印一行它的號碼與標題。
        rm <號碼>...：刪掉。信箱不自動刪信，沒有上限。
        沒有這個號碼：返回碼非0，stdout用英文說明。沒有信不算錯，返回碼0。
    7.事件 new_mail：信箱收進新信時用emit發（同goal，v0.1.7；不是內建事件）。內容JSON："agent"、"letters": [{"n": 號碼, "from", "status", "title", "re"}, ...]。
        跑著時收一封發一次；停著、睡著時到的，起來時合成一次。
        出廠的原始碼預設在new_mail掛一支notify hook（名字 mail_notify）：對agent自己say一句，例如
            [mail] 2 new: #7 REQUEST from /…/alice: <標題>; #8 DONE from /…/bob: <標題>. Read: mail show <n>. Reply: mail send --re <n>.
        最多列5封。不想被吵就 X agent hook new_mail rm mail_notify；要挑信，換成自己寫的hook。沒掛的agent要自己ls。
    8.誰能對它say，誰就能用它的信箱（同v0.1.6的emit）。所以用X的名義寄信的不一定是X的腦（例如它的子agent、它的timer）。
        信不是授權。要拿人的話當授權，照使用者專區規範問B（user verify）。
    9.log：不另開。信與信箱的紀錄不是log；出錯才往 X/log 記一行，行首寫 mail:，只寫號碼與對方，不寫標題與內文。
    成敗：看返回碼；失敗時stdout用英文說明原因，幾行都可以。mail的指令一律不往stderr印東西，也不用返回碼3。

aos agent規範v0.1.15・執行中的本體（接上mail；號碼佔位，進UA時照當時順序排）【擬】：
    1.有mail子領域（agent規範v0.1.0・mail）。
    2.v0.1.9「接著的設定」加一項：信箱（信、號碼、看過沒）。
        起來時先開好.sock，再把停著時落到.exec的信收進來、編號，合成一次發new_mail；之後每次有人叫mail的子指令也順便收一次。
    3.停的時候（proc v0.1.3第2條）：先拿掉 X/.sock 與 X/agent/.sock，之後來的put照mail第5條落到.exec；手上的send、put回完才停。
    4.say、ask可加 --answer-to <根基>：這句答出來時，沒有人正在等它（ask已經結束、沒有listen在等），就用自己的信箱把回答寄到<根基>。
        信：status DONE，"say_id"是這句話的id，title是回答的第一行（最多80字），text是回答全文。
        這句被丟掉（v0.1.8的ctl cancel）：寄FAILED，text寫cancelled。
        有人在等，就照舊交給等的人，不寄信；回答只到一個地方。寄不成記一行log，不重試；listen <id> 照樣拿得到。
        只收絕對路徑（照kernel v0.1.0那條認）。停了再起，還沒答的句子的answer-to一起留著（v0.1.9）。
        所以ask拿到返回碼3（v0.1.0第5條）之後不必守著listen：回答會到信箱。
    5.原始碼不用開新版：預設的通知hook就是 S/agent/hooks/new_mail/notify/mail_notify（原始碼v0.1.3的擺法）。
```

例子（A、B、U 實際要寫絕對路徑；在工具裡自己是 `$AOS_AGENT_SELF`）：

```
# A 交辦 B
$ printf '數一下 data/ 有幾個 csv\n數完回 DONE，數字寫在內文。\n' | aoscall A agent mail send --to B --status REQUEST
12
# B 收成 7 號，hook 對 B 說：[mail] 1 new: #7 REQUEST from A: 數一下 data/ 有幾個 csv. …
$ printf '數完了：37 個\n37\n' | aoscall B agent mail send --re 7 --status DONE
8
# A 收到的那封 re 是 12，就是自己寄的那封；A、B 的 ls --open 都不再列它

# 問你一件要授權的事，回答晚到
$ aoscall U agent ask --answer-to A 可以把 main push 上去嗎
… Use "U agent listen m42" to get the answer later.
m42                                   # 返回碼3：收下了，別重送
# 兩小時後你 aos-user answer q7 可以 → U 答完那一輪 → 沒人在等 → U 寄信給 A：{"status": "DONE", "say_id": "m42", "title": "可以", …}
$ echo 可以 | aoscall $AOS_USER user verify --body U --id m42     # A 驗過才動手

# timer 每天寄一封提醒給你（要 timer 第 1 題選甲）
$ printf '每日提醒\n看一下 wf/progress.json 有沒有等你的條目。\n' | \
  aoscall A agent timer add --name daily --at 09:00 --every 1d -- A agent mail send --to U --status PROGRESS
```

## 方案比較

| 整包 | 投遞 | 停著收 | 跑著多久知道 | 通知 | 留底 | 晚到的回答 | 條文 | 原型 |
|---|---|---|---|---|---|---|---|---|
| **P1（推薦）** | 叫 put，停著落到 `.exec` | 是 | 當場 | emit `new_mail`＋預設 hook | 兩邊都留、`--open` | `--answer-to` | 約 46＋12 行 | 約 575 行 |
| P2 寫檔 | 寫檔進 `new/` | 是 | 最多晚 1 秒（輪詢） | 同 P1 | 同 P1 | 同 P1 | 約 48＋12 行，信箱擺法進規範 | 約 560 行 |
| P3 最小 | 只叫 put | 否 | 當場 | 同 P1 | 兩邊都留 | 不做 | 約 30＋3 行 | 約 360 行 |
| P4 照搬 proto8 | 寫檔 | 是 | 每分鐘輪詢 | 只說幾封、誰寄的 | 讀完就刪 | 不做 | 約 30 行 | 約 400 行 |
| P5 不開領域 | say 加 `--from` | 否 | 當場 | — | — | — | 約 5 行 | 第 114 段沒選 |

次佳是 P2：你如果覺得「停著時落到 `.exec`」太繞，寫檔最直白，代價是信箱的夾名、檔名、格式要寫死在規範裡。

## 拍板題（6 題）

「第 N 段」指你這次回答的段號。表格、後果在 04 第五節（中間稿已刪，看 git 歷史）。

1. **信怎麼放進對方信箱**：甲 寄件人直接寫檔（proto8）／乙 只能叫 put（停著就寄不到）／丙【推薦】一律叫 put，停著時落到對方自己擺的 `.exec`。理由：停著的 proc `X state` 也是這樣印出來的，同一招；信怎麼存不寫進規範。
2. **信到了，腦怎麼知道**：甲【推薦】發 `new_mail`、出廠預設掛一支 hook 對自己說一行（號碼、status、誰、標題），拿掉就是免打擾／乙 內建 `mail notify on|off`／丙 只發事件、預設不掛。理由：你 11-11 的原話就是甲，proto8 那時沒有事件才改成每分鐘輪詢。
3. **你的身體 U 上要不要照掛那支 hook**：甲【推薦，先這樣】照掛，每批新信在 `aos-user ls` 多一題，看完 drop；在那題打的回答到不了寄件人／乙 B 認得「身體自己說的」，只列成通知不開題（要 `--from` 先定）／丙 U 不掛，你自己 `ls --new`。理由：U 跟別隻一樣，換回模型不用改；讓人方便的接口你說以後再做。
4. **ask 拿到 3 之後晚到的回答**：甲 不做，自己守 `listen`／乙【推薦】say／ask 加 `--answer-to <根基>`，答出來時沒人在等就寄一封 DONE 信／丙 帶 `--from` 就一律寄。理由：問你的 ask 都馬上拿 3，3 又不准重送；沒有這個，專區那套問了等於沒問。
5. **信留不留、要不要算「沒結的」**：甲【推薦】收寄都留、`rm` 才刪，`ls --open` 列沒結的 REQUEST／乙 都留、不做 `--open`／丙 照你 11-10「默認讀完就沒」，`--keep` 才留。理由：proto8 的查不回、寄件人沒底、待辦蒸發，都是「沒留」造成的；這跟你 11-10 說的相反，所以要問。
6. **status 與欄位**：甲【推薦】六種、別的不收；必有 `id from to at status title`、內文 `text`；`outputs`、`not_done`、`decide` 是建議的鍵，多的鍵照留／乙 照搬 proto8 八欄全必有／丙 六種只是建議。理由：你選的就是「六種」；5 隻說請保留的那幾欄留著，只是不逼著寫 none。

**不問，AI 取的（做了會報）**：
- 名字：子指令 send／put／ls／show／rm；事件 `new_mail`；hook `mail_notify`；鍵 `re`、`reply_to`、`say_id`；旗標 `--answer-to`。
- 號碼從 1 編，收寄同一串；信的 id＝寄件人那邊的號碼；`--open` 比對方與 id 兩樣。
- stdin 第一行標題、其餘內文；`-j` 收 JSON；時間用 UTC。
- 不加 `reply`（`send --re` 已經是一步）、`done`、歸檔夾、整串檢視、收信前能擋的事件、第七種 status（11-13 已裁不加）。
- 信不叫醒對方；對方沒在跑時 send 多印一行英文。寄不成不留底、不自動重寄。put 不驗 `from`、不比對 `to`。
- 起來時收一次、之後每次有 mail 呼叫順便收；停的時候先拿掉 `.sock`；被 kill -9 的再用 `R/agent/mail put` 試一次。
- mail 不另開 proc、不用返回碼 3、log 行首 `mail:` 只寫號碼與對方。
- 給模型的工具不進規範（第 124 段），之後出廠工具包補三支（看、讀、寄）。
- 版號：「agent規範v0.1.0・mail」＋執行中的本體 v0.1.15（佔位）。

## proto8 的換成什麼

| proto8 | proto9（擬） |
|---|---|
| `mailbox_peek` | `X agent mail ls --new` |
| `mailbox_read`（讀最舊、讀完刪） | `X agent mail show <號碼>`（指定哪封、留著） |
| `mailbox_send`（兼回信） | `X agent mail send`（`--re` 回信） |
| `letter.json`（信封＋body 八欄） | 一個 JSON：必有六鍵＋`text`、`re`，三個建議鍵 |
| 六種 STATUS | 照留，意思不變 |
| `mail_notify`（每分鐘輪詢、只說幾封） | `new_mail` 事件＋`mail_notify` hook（當場、帶標題） |
| `brain_notify`（腦出事寄 BLOCKED） | 不搬成機制：在 `llm_failed` 掛一支 hook 叫 `mail send --status BLOCKED` |
| `listen --mailbox`（答案可能走兩條路） | `--answer-to`（沒人在等才寄，只走一條） |
| 專區 `aos-user send`（寄給人） | 寄給 U；要授權用 `ask --answer-to`＋`B user verify` |
| `aos-clock` 時鐘信 | timer 到點叫 `mail send`（或 `say`） |

## 證據不足

- 你對 mail 只說過第 114、115 段的定位；細節全是這次擬的。「六種 status」是那個選項自帶的，你沒單獨說要不要。
- **沒有做實驗**。「停著時落到 `.exec`」是讀原型的查找程式推的；被 kill -9 留下的 `.sock`、起停交界的小空隙，都只在紙上補。
- `--answer-to` 跨重起要靠 v0.1.9「沒答的話留著」，原型現在停了再起會丟（洞 89、90），要先修。
- U 上的通知（第 3 題甲）是將就的；人在通知那題打回答的陷阱，只靠句子裡一行字提醒。
- 人從 U 寄出的信驗不到，不能當授權；要讓人的信也能當授權，專區那邊得加東西，這次沒設計。
- 信箱沒有上限，亂寄的人能塞滿對方；照 11-13 當紀律問題。
- 業界那份全憑記憶，沒上網查；只用了大方向（信箱在收件人那邊、送的人不等、通知跟信分開）。
- 專區、timer、log、tools call、llm kernel 也都還是擬稿；這份照它們現在的樣子對齊，它們改了要回頭對。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | 各系列版號與別的擬稿佔的號；呼叫格式、agent 條文逐字；使用者原話；搬家 I9 與第 6 題；原型怎麼收話、事件、存檔；別的擬稿怎麼提 mail；17 個洞 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | proto8 信箱：格式、工具、六種 STATUS、投遞、通知演變、串、專區、時鐘信、出過的毛病、你保留的 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | Maildir、mbox、SMTP 信封與標頭、串接、Erlang／Akka 信箱、Matrix、A2A、biff、追蹤器（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F24、要回答的 15 個問題、約束、方案空間 | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 逐題評估（投遞不照 02 的傾向、改推「停著落到 `.exec`」）、整包比較、條文擬稿、例子、拍板題初稿 7 題、原型改動估計 | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 核對 03（K1～K12）、邊緣 E1～E14、條文定稿、原型改動補項、拍板題定稿 6 題 | opus |
