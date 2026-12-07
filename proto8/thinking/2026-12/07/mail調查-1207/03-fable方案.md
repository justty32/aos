這檔是「mail 子領域」調查的 fable 設計稿：各題選項的評估、整包比較表、條文擬稿、例子、給使用者的拍板題、原型要改哪裡。

依據：[02-匯總](02-匯總.md)（F1～F24、Q1～Q14）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（12-07 晚的樣子：呼叫格式到 v0.0.11、執行中的本體到 v0.1.13）、專區／timer／log 三份擬稿的 README。全部是推薦與【擬】，沒有一條已定；沒有改別的檔，沒有動原型，沒有跑任何實驗。行數都是估的。

## 一、先結論

1. **形狀**：`X agent mail send／put／ls／show／rm`。一隻 agent 一個信箱，東西放 `X/agent/mail/`。不另開 proc（timer 要自己的鐘，mail 不用）。
2. **跟 say／ask 的分工**一句話：say 是把話放進對方的腦（進對話、開一輪、對方要在跑）；mail 是把信放在對方桌上（不進對話、對方自己決定看不看、停著也收、有 status 與回信、兩邊留底）。
3. **投遞我不照 02 的傾向**。02 傾向「寄件人直接寫檔進 `R/agent/mail/new/`」。我認為那樣會把別人本體裡的擺法變成公開約定，不合呼叫格式。推薦：**投遞一律是一次呼叫 `R agent mail put`**；R 停著時，這個呼叫照呼叫格式第 4 條往下找，落到 R 自己擺在 `R/agent/mail/` 的一支 `.exec`，由寄件人自己執行、把信放好。對外只有呼叫，信怎麼存仍是 R 的實作。跑著的 R 當場就知道，不用輪詢。
4. **通知**：收進新信時用 emit 發事件 `new_mail`（學 goal、timer，不加內建事件名）；出廠原始碼預設掛一支 notify hook，對自己 say 一行，帶號碼、status、寄件人、標題。拿掉 hook 就是免打擾。這正是 11-11 那句原話，proto8 當時沒有事件才改成輪詢。
5. **在人的身體 U 上，這支 hook 會吵**：一封信變成 B 的一題，人要多一個「丟掉這題」的動作；更糟的是人在那題打的回答到不了寄件人。這版推薦照舊（跟別隻一樣），在句子裡寫明怎麼回信；列成拍板題。
6. **晚到的回答要補，不能只說「慢的事用 mail」**。對 U 的每個 ask 都會馬上拿到 3，而 3 的意思是別重送，所以問的人改寄信也不行。推薦 say／ask 加 `--answer-to <根基>`：這句答出來時沒人在等，就寄一封 DONE 信過去。人的回答因此仍走 `B user answer`，授權驗得到。
7. **留底與沒結的**：收到的、寄出的都留，`rm` 才刪；`ls --open` 列沒結的 REQUEST。這跟 11-10「默認讀完就沒」相反，要問。
8. **版號**：「aos agent規範v0.1.0・mail」約 40 行，加執行中的本體 v0.1.15 佔位 5 條。原型約 560 行（含測試）。呼叫格式、kernel、proc、原始碼都不用動。

## 二、逐題評估

### Q1 mail 與 say／ask

| 選項 | 內容 | 評 |
|---|---|---|
| 甲 | 分工寫進條文，不禁止混用 | 規範沒寫的就是允許；一句話講得清 |
| 乙 | 慢的事一律用 mail，ask 只留短的 | 問的人事先不知道對方慢不慢（對方可能是人、可能額度用完）；條文變成管紀律 |
| 丙 | mail＝say 加欄位 | 第 114 段沒選的那個，排除 |

真正的差別不是快慢，是**進不進對話**。say 一定是一則 user、一輪模型。信只是放著；要不要讓腦知道，是 hook 的事。這樣「兩套投遞」的擔心也小了：信到了要通知腦，走的還是 say，只有一條進腦的路。

推薦甲。

### Q2 信的格式

- 一封一個 JSON 物件。必有 `id from to at status title`；內文 `text`；回信 `re`。
- proto8 的四段：`what` 就是 `text`；`outputs`、`not_done`、`decide` 當建議的鍵，沒內容就不寫（proto8 自動補 `"none"`，是多的字）。5 隻 agent 說請保留的是這幾欄的意思，不是「必填」。
- 多的鍵照留、不看（11-13「多的key，程式可以忽略」）。決策單以後就是多放幾個鍵，信箱不用改。
- `reply_to`：地址就是根基之後，回信寄給 `from` 就好。留成可選的鍵（回信想寄到別處時用），多一行條文。
- 號碼：say 的 id 是對方編的（`m<N>`）。信要兩邊都認得，我取「寄件人信箱裡的號碼就是信的 id」。好處：收到回信時，`re` 就是自己當初寄的那封的號碼，不用查表。收到的信在自己信箱另有一個自己的號碼；人與模型只打自己信箱的號碼。
- 標題與內文帶空白，走 stdin（呼叫格式第 7 條）：第一行標題、第二行起內文；`-j` 時 stdin 是 JSON。

推薦甲（必有六鍵＋建議鍵）；次佳乙（八欄全必有，最像 proto8，模型每封多寫三個 none）。

### Q3 投遞（重點）

| 選項 | 做法 | 停著收得到 | 跑著的多久知道 | 對呼叫格式 |
|---|---|---|---|---|
| 甲 寫檔 | 寄件人寫 `R/agent/mail/tmp/` 再換名進 `new/` | 是 | 要輪詢（每秒看一次）或 inotify | 把 R 本體裡的夾名、檔名、格式變成別人要照做的約定 |
| 乙 只呼叫 | `R agent mail put`，R 不在跑就失敗 | 否 | 當場 | 合 |
| 丙 兩條都寫明 | 在跑就叫，叫不動就寫檔 | 是 | 當場 | 兩套都要定 |
| **丁 一次呼叫，停著時落到 `.exec`** | 一律叫 `R agent mail put`；R 叫不動時照第 4 條往下找到 `R/agent/mail/.exec`，寄件人自己執行它 | 是 | 當場 | 合；怎麼存仍是 R 的實作 |

甲的毛病，直說：

- 呼叫格式的精神是「對一個物件，只有呼叫」。UA 各處都寫「怎麼存是實作」（v0.1.9、kernel v0.1.4、timer 擬稿）。甲等於規定每隻 agent 的 `X/agent/mail/new/` 長什麼樣，還讓別人直接寫進去。以後換存法、本體接到 FUSE（kernel v0.1.3）、對方不是這份實作，全部要跟。
- R 沒機會檢查。壞信、status 不在六種裡的信，要等 R 看到才丟，寄件人早就拿到成功了（proto8 就是「壞信丟掉、不通知寄信人」）。
- 跑著的 R 要輪詢。一隻閒著的 agent 每秒掃一次資料夾；或用 inotify，那只有 Linux 有。
- 甲的好處是真的：寄件人最簡單，Maildir 換名不用鎖，proto8 用了一個月沒掉信。

丁為什麼成立：

- 已經有先例。停著的 proc，`X state` 照樣印得出來，靠的就是第 4 條往下找到可讀檔（proc v0.1.3 第 1 條有講）。丁是同一招，只是找到的是 `.exec`。
- 原型的 `aoslib.resolve` 現在就是這樣走：R 沒有 `.sock` → 看 `R/agent` → 看 `R/agent/mail` → 有 `.exec` 就自己執行。讀碼確認，沒實跑。
- `.exec` 是 R 自己的東西（agent 起來時擺的），裡面用 Maildir 換名也好、別的也好，別人不必知道。
- R 在跑時 put 進的是 R 的行程：當場檢查、當場編號、當場發事件。不用輪詢，沒有延遲要定。
- AF_UNIX 107 位元組的限制（洞 83）碰不到停著那條路。

丁的代價：

- 停著時是寄件人的行程在跑 R 的 `.exec`，用寄件人的 env 與 cwd（呼叫格式第 7 條）。同一個 Linux 帳號，沒有新的洞，但要知道。
- `.exec` 多半是連到安裝處的一支小程式；aos 搬家後連結斷了，停著的就收不到（寄件人拿到非 0）。
- 被 kill -9 的 R 留下沒人接的 `.sock`：往下找在第一層就停住，連不上。send 要再用深一層的切法（根基 `R/agent/mail`、argv `put`）試一次。
- 起停交界有一個小空隙（見第八節 3）。

推薦丁；次佳甲（最省事，代價是把擺法寫死）。

### Q4 通知腦

| 選項 | 內容 | 評 |
|---|---|---|
| 甲 | 事件＋出廠預設一支 notify hook，對自己 say 一行 | 11-11 原話；可關可換；不加機制 |
| 乙 | agent 收信時自己 say，`mail notify off` 關 | 多一個開關、多一種「agent 自己對自己說話」 |
| 丙 | 只發事件，預設沒人掛 | 新手的 agent 永遠不知道有信 |
| 丁 | 整封 `history append`，不起一輪 | 信進了對話，就不是「自己決定看不看」；長信吃 context |

細節：

- 事件用 emit 發、名字不保留（同 goal 的三個事件、timer 的 `timer_failed`）。02 寫的是內建事件 `mail`；我認為不必。假的 `new_mail` 頂多讓腦多看一眼信箱（「這叫做feature」）。v0.1.5 的內建名單不用動。
- 一個事件帶一串信（`"letters": [...]`）。跑著時一封一次；停著時到的，再起時合成一次。hook 的那句因此也合成一句（11-11 選過「多封合成一句」）。
- 那一句帶號碼、status、寄件人、標題（proto8 最多人抱怨的就是只說「幾封、誰寄的」），腦看了就能決定要不要 show。
- 預設放在出廠原始碼的 `S/agent/hooks/new_mail/notify/mail_notify`（原始碼 v0.1.3）。自己寫的原始碼沒放就沒有通知，規範不管。
- 正忙時 say 照 v0.1.0 併進下一次問模型，所以連來 20 封不會開 20 輪。閒著時一封一輪，這是花錢的地方；要省就換 hook（PROGRESS 不說、15 分鐘說一次），11-13 已裁「自己調 hook」。

**在 U 上吵不吵（直說）**：吵，而且有一個陷阱。

- U 的腦是 B。hook 對 U say 一句 → U 開一輪問 B → B 開一題、回 3、擱著。專區擬稿寫「擱著的輪不跟之後的話併成一輪」，所以一晚 10 封就是 10 題。
- 每一題人都要處理：看信、回信（`U agent mail send --re`），再回頭 `drop` 那題。兩個動作。
- 陷阱：人順手在那題 `answer 好，去做`。這個回答只進 U 的 history，寄件人收不到。
- 好的一面：`aos-user ls` 變成人唯一要看的地方，題與信的通知都在那裡；`drop` 之後那一輪從 history 拿掉，很乾淨。而且 U 跟別隻完全一樣，換回模型不用改任何東西（第 125 段要的「無縫」）。
- 三條路：照舊／B 認得「身體自己說的」、不開題只列通知（要 `--from` 定案、專區擬稿補一句）／U 不掛 hook、人自己 `ls --new`。列成拍板題 3。

推薦甲；次佳丙。

### Q5 讀與清

- 收到的與寄出的都留。`show` 過算看過（new→seen）。`rm` 才刪。不自動刪、沒有上限。
- proto8 讀完即刪出的事：compact 後查不回原文、寄件人記錯時間、待辦的 REQUEST 蒸發。三件都是「沒留」造成的。
- 但使用者 11-10 說過「可選，默認讀完就沒」。這裡反過來，一定要問（拍板題 6）。
- 不做 `done` 歸檔夾：「辦完沒」由 `ls --open` 從回信算，不另記一個狀態。

### Q6 六種 status

- 白名單擋，send 與 put 都擋。意思照 proto8，終局四種。
- NEEDS-USER 的意思不變：「這件事只有使用者能決定，我這邊到此為止」，是回給交辦人的終局。要真的去問人，另外對 U 寄 REQUEST 或 ask。
- 不加 CANCELLED、FYI（11-13 已裁不加第七種）。交辦人想撤回，再寄一封說明，或 `rm` 自己那份。
- 「接了就要回終局」沒有東西檢查，照寫是自律。`ls --open` 讓它看得見。

### Q7 回信與 `ls --open`

- 不加 `reply` 子指令。`send --re <號碼>` 自動填 `re` 與收件人（那封的 `reply_to`，沒有就 `from`），已經是一步。
- 串：只有 `re` 一欄。`show` 多印一行「這封回的是幾號」。整串的樹這版不做。

`ls --open` 值不值得（直說）：

- 值得，因為便宜：兩邊都留底之後，它只是對現有的信做一次比對，約 20 行。
- 它補的是 proto8 被外部審查點名兩次的洞（「誰欠誰一封回信算不出來」）。compact 之後腦叫一次 `ls --open` 就找回自己欠的與別人欠的。
- 它算不出「已接未結」，只算得出「沒結」：信裡沒有「我接了」這一步。收到的 REQUEST 決定不做，會一直列著，直到 `rm`。這個要寫明，不然名字會誤導。
- 不做催：要催，自己在 done 上掛 hook 叫 `ls --open`，跟 goal 同一招，不進這版。

推薦做；次佳不做（之後加不會打破舊的）。

### Q8 使用者

- 人就是 U。寄給人＝`--to U`。人讀與回＝直接叫 `U agent mail …`。
- **信不是授權**：`from` 不驗。人從 U 寄出的信不經過 B，B 的留底沒有它，`B user verify` 驗不到。
- 所以要授權的問題不該用信問，該用 `U agent ask --answer-to A`（Q9）：人用 `B user answer` 答，留底有，回答由 U 寄成信，信裡帶那句話的 id，A 拿去 verify。
- 寄給 U 的信適合報告（DONE、PROGRESS）與不需要授權的請求。

### Q9 晚到的回答

| 選項 | 內容 | 評 |
|---|---|---|
| 甲 | 不做；慢的事一開始就用 mail | 對 U 行不通（見下） |
| 乙 | say／ask 加 `--answer-to <根基>`：答出來時沒人在等，就寄一封 DONE 信 | 約 35 行；回答只走一條路 |
| 丙 | 只在 B 做（人答完 B 寄信） | 模型慢、額度用完再起的那種晚到沒補到 |

甲為什麼不夠：

- 對 U 的 ask，照專區擬稿一秒內就回 3。3 的固定意思是「收下了，別重送」。問的人這時改寄一封信，就是重送。
- 不重送就只能守著 `listen`。問的人是模型時，那是一個卡住幾小時的工具呼叫；U 停了再起，原型的 `listen` 還會回 `unknown id`（洞 89）。
- 「一開始就用信問人」可以，但人的回信驗不到（Q8）。

乙的規則只有一條：**答出來那一刻，有人在等（ask 還沒結束、有 listen）就照舊交給他；沒人在等才寄信**。回答只會到一個地方，不會像 proto8 `listen --mailbox` 那樣兩條路都可能（F23）。

- 旗標自己帶地址，不靠 `--from`（那還是擬稿）。以後 `--from` 定了，可以讓 `--answer-to` 不給值時用它。
- 被 cancel 的句子寄 FAILED。
- 另一條做法是在 done 事件多帶回答全文、再出一支 hook 來寄，不加旗標。我沒選：done 事件會變很大，而且「有沒有人在等」只有 agent 自己知道。

推薦乙；次佳甲（先不做，專區那個洞照留）。

### Q10 停著、睡著

- 信不叫醒對方（proto8 也是）。要叫醒，寄件人自己叫 `kernel wake`。
- send 成功但對方沒在跑時，stdout 多一行英文說它沒在跑。寄的人當場知道，不必另外查。
- 再起時把停著時到的信收進來，合成一次事件。

### Q11 地址、Q12 身分

- 地址＝根基的絕對路徑。第 128 段的 FUSE 樹出來後，地址就是那棵樹上的路徑，條文不用改。
- 同一個 id 砍掉重起：舊信會寄到新的那隻。不擋。它收到的回信 `re` 對不到自己寄過的信，`show` 看得出來。
- `from` 由信箱填＝這隻的根基，send 不能改。直接叫 put 的人整封自己寫，`from` 寫什麼都收。
- 誰能對 X say，誰就能用 X 的信箱（同 emit）。子 agent 用主 agent 的名義寄＝叫 `$AOS_KERNEL agent mail send`，正是 11-13 的裁定。

### Q13 log、timer

- 信與信箱的紀錄不是 log（log 擬稿第 3 條）。出錯才往 `X/log` 記一行，行首 `mail:`。
- timer 到點寄信＝目標寫 `X agent mail send …`，內文在 add 時走 stdin 存下。11-10「時鐘改成寄信」現在字面上做得到。這要 timer 拍板題 1 選甲（任何呼叫）；選乙就要經一支 hook。

### Q14 模型怎麼用

不進規範（第 124 段）。出廠工具包之後補三支（看、讀、寄），都是包 `$AOS_AGENT_SELF agent mail …`。

## 三、方案比較表

| 整包 | 投遞 | 停著收 | 跑著多久知道 | 通知 | 留底 | 晚到的回答 | 條文行 | 原型行（含測試） |
|---|---|---|---|---|---|---|---|---|
| **P1（推薦）** | 呼叫 put，停著落到 `.exec` | 是 | 當場 | emit `new_mail`＋預設 hook | 兩邊都留、`--open` | `--answer-to` | 約 40＋5 | 約 560 |
| P2（02 的傾向） | 寫檔進 `new/` | 是 | 最多晚 1 秒（輪詢） | 內建事件 `mail`＋預設 hook | 同 P1 | 同 P1 | 約 42＋6 | 約 540 |
| P3 最小 | 只呼叫 put | 否 | 當場 | 同 P1 | 兩邊都留、沒有 `--open` | 不做 | 約 28＋2 | 約 360 |
| P4 照搬 proto8 | 寫檔 | 是 | timer 每分鐘看 | 輪詢的 hook，只說幾封 | 讀完即刪 | 不做 | 約 30 | 約 400 |
| P5 不開領域 | say 加 `--from` | 否 | 當場 | — | — | — | 約 5 | 約 40（第 114 段沒選） |

P1 與 P2 對使用者看起來幾乎一樣，差在「信怎麼存」是不是寫進規範。

## 四、條文擬稿

版號、名字都是 AI 取的。

```
aos agent規範v0.1.0・mail（agent的子領域；依呼叫格式v0.0.11、執行中的本體v0.1.13）【擬】：
    mail：把一封信放進另一隻agent的信箱。信不進對話；對方自己決定什麼時候看、要不要做（信是情報與請求，不是命令）。
        say、ask是現在說、進對話，對方要在跑；mail是放著，對方停著、睡著也收得到，有status、有回信，兩邊都留底。兩種都能用。
    切法：X agent mail <子指令>、X/agent mail <子指令>。一隻agent一個信箱，東西都放 X/agent/mail/ 底下；信怎麼存是實作。
    1.信：一個JSON物件。
        必有："id"、"from"、"to"（根基，絕對路徑）、"at"（UTC，寫成 2026-12-07T14:46:38Z）、"status"、"title"（一行，不空）。
        可有："text"（內文）、"re"（回的是哪一封的id）、"reply_to"（回信改寄到這個根基）、"say"（本體v0.1.15第4條）。
        建議的鍵："outputs"（產出在哪）、"not_done"（沒做到的）、"decide"（要對方決定的）；沒內容就不寫。
        其他的鍵隨便加，信箱照留、不看。寄出去就不改；要補就再寄一封。
    2.status只收六種：REQUEST（請你做一件事）、PROGRESS（還沒完，報個進度）、DONE（做完了）、BLOCKED（卡住了）、NEEDS-USER（要使用者決定）、FAILED（放棄了）。
        後四種是終局。接了REQUEST，最後要回一封終局的（帶re）；做得久不算BLOCKED。這句沒有東西檢查，只有 ls --open 看得出來。
    3.號碼：信箱裡每封信（收到的、寄出的）有一個號碼，1、2、3…同一串，接著編、不重用。
        寄出的信，"id"就是它在寄件人信箱裡的號碼；所以收到回信時，"re"就是自己當初寄的那封的號碼。
    4.send [--to <根基>] --status S [--re <號碼>] [-j] [標題...]：寄一封。
        stdin：第一行是標題，第二行起是內文。標題也可以直接寫在argv後面，這時stdin整份是內文。
        -j：stdin是一個JSON物件，放 "title"、"text" 與其他想帶的鍵。
        "id"、"from"、"at"由信箱填，不能自己給；"from"就是這隻agent的根基。
        --re <號碼>：回信箱裡收到的那一封："re"填那封的id；沒給--to，就寄給那封的reply_to，沒有就寄給它的from。
        --to、--re至少給一個。--to只收絕對路徑（照kernel v0.1.0那條認）。
        寄＝對收件人叫 put（第5條），成了才在自己信箱留一份。
        返回碼0表示放進對方信箱了，stdout最後一行爲這封的號碼。對方沒在跑也是0，stdout多一行英文說明。
        放不進去（對方不是agent、叫不動、拒收）：返回碼非0，stdout用英文說明；沒寄出、自己這邊不留，要的話再寄一次。
    5.put：收一封信，信的JSON走stdin。是給send叫的；沒有信箱的人也能直接叫，整封自己寫好。
        檢查第1條必有的鍵與第2條的status，不合就不收：返回碼非0，stdout用英文說明。"from"不驗。
        收下：給它一個號碼、放進信箱、發事件（第7條）。返回碼0，stdout不輸出東西。
        停著、睡著時也收：agent在 X/agent/mail/ 擺一支自己執行的（呼叫格式第2條的.exec）。X叫不動時，X agent mail put 照呼叫格式第4條往下找到它，由叫的人自己執行，把信放好；等X再起才編號、發事件。
        所以put多一種切法 X/agent/mail put。其他子指令要X在跑。
        信不叫醒對方；要叫醒，自己去叫管它的kernel（kernel v0.1.4的wake、start）。
    6.ls：一行一封，號碼 TAB in|out TAB new|seen|- TAB status TAB 對方 TAB at TAB 標題。預設最後20封；-a 全部、-n K 最後K封。
            --new：只列收到還沒看過的。--in、--out：只列收到的、寄出的。-j：一行一個JSON（信原樣，多帶號碼、方向、看過沒）。
            --open：只列沒結的REQUEST：收到的REQUEST，自己還沒寄出回它的終局信；寄出的REQUEST，還沒收到回它的終局信。
        show <號碼>：印那一封，一行一個「鍵: 值」，內文放最後；-j 印原樣。收到的信show過就算看過。
            有"re"而信箱裡有那一封，多印一行它的號碼與標題。
        rm <號碼>...：刪掉。信箱不自動刪信，沒有上限。
        沒有這個號碼：返回碼非0，stdout用英文說明。沒有信不算錯，返回碼0。
    7.事件 new_mail：信箱收進新信時用emit發（同goal，v0.1.7；不是內建事件）。內容JSON："agent"、"letters": [{"n": 號碼, "from", "status", "title", "re"}, ...]。
        跑著時收一封發一次；停著、睡著時到的，再起時合成一次。
        出廠的原始碼預設在new_mail掛一支notify hook（名字 mail_notify）：對agent自己say一句，例如
            [mail] 2 new: #7 REQUEST from /…/alice: <標題>; #8 DONE from /…/bob: <標題>. Read: mail show <n>. Reply: mail send --re <n>.
        最多列5封。不想被吵就 X agent hook new_mail rm mail_notify；要挑信，換成自己寫的hook。沒掛的agent要自己ls。
    8.誰能對它say，誰就能用它的信箱（同v0.1.6的emit）。所以用X的名義寄信的不一定是X的腦（例如它的子agent、它的timer）。
        信不是授權。要拿人的話當授權，照使用者專區規範問B（user verify）。
    9.log：不另開。信與信箱的紀錄不是log；出錯才往 X/log 記一行，行首寫 mail:。
    成敗：看返回碼；失敗時stdout用英文說明原因，幾行都可以。mail的指令不用返回碼3。

aos agent規範v0.1.15・執行中的本體（接上mail；號碼等合併時排）【擬】：
    1.有mail子領域（agent規範v0.1.0・mail）。
    2.v0.1.9「接著的設定」加一項：信箱（信、號碼、看過沒）。再起時先開好.sock，再把停著時到的信收進來、編號，合成一次發new_mail。
    3.停的時候（proc v0.1.3第2條）：手上的send、put回完才停。
    4.say、ask可加 --answer-to <根基>：這句答出來時，沒有人正在等它（ask已經結束、沒有listen在等），就把回答寄成一封信到<根基>的信箱。
        信：status DONE，"say"是這句話的id，title是回答的第一行（最多80字），text是回答全文。
        這句被丟掉（v0.1.8的ctl cancel）：寄FAILED，text寫cancelled。
        有人在等，就照舊交給等的人，不寄信。寄不成記一行log，不重試。
        只收絕對路徑（照kernel v0.1.0那條認）。停了再起，還沒答的句子的answer-to一起留著（v0.1.9）。
        所以ask拿到返回碼3（v0.1.0第5條）之後不必守著listen：回答會到信箱。
    5.原始碼不用開新版：預設的通知hook就是 S/agent/hooks/new_mail/notify/mail_notify（原始碼v0.1.3的擺法）。
```

英文說明的例子（AI 取的）：

```
mail: --status must be one of REQUEST PROGRESS DONE BLOCKED NEEDS-USER FAILED, got "OK".
mail: --to must be an absolute path, got "../bob". Use an absolute path, e.g. $(realpath ../bob).
mail: could not deliver to /a/bob: nothing to call at /a/bob (is it an agent with a mailbox?). Nothing was sent; send again if you still want to.
mail: put refused the letter: "title" is missing.
mail: no letter numbered 9. Use "X agent mail ls -a" to see them all.
delivered; /a/bob is not running, it will see the letter when it is started.
```

## 五、例子

A、B、U 都要寫絕對路徑；在工具裡自己是 `$AOS_AGENT_SELF`。

**1. A 交辦 B，B 回 DONE**

```
$ printf '數一下 data/ 有幾個 csv\n數完回 DONE，數字寫在內文。\n' | aoscall A agent mail send --to B --status REQUEST
12
```
B 這邊：信箱編成 7 號，發 `new_mail`，hook 對 B 說 `[mail] 1 new: #7 REQUEST from A: 數一下 data/ 有幾個 csv. …`。B 的腦叫工具：

```
$ aoscall B agent mail show 7
$ printf '數完了：37 個\n37\n' | aoscall B agent mail send --re 7 --status DONE
8
```
A 收到的那封 `re` 是 12，就是自己當初那封。之前 `A agent mail ls --open` 列著 12 號；現在不列了。B 那邊的 7 號也不列了。

**2. 寄報告給人（U），人回一句**

```
$ printf '夜間整理做完了\n改了 14 個檔，清單在 /…/report.md\n' | aoscall A agent mail send --to U --status DONE
13
```
U 的 hook 對 U 說一句 → U 問 B → B 開一題（q9）、擱著。人：

```
$ aos-user ls                     # q9  new  U  -  [mail] 1 new: #3 DONE from A: 夜間整理做完了…
$ aoscall U agent mail show 3
$ aoscall U agent mail send --re 3 --status PROGRESS 收到，明天看
$ aos-user drop q9                # 那一輪從U的history拿掉
```
注意：在 q9 用 `answer` 打的字到不了 A。這封回信也不能當授權。

**3. 問人、拿到 3、回答晚到**

```
$ aoscall U agent ask --answer-to A 可以把 main push 上去嗎
no answer yet: queued as q7 (1 waiting).
… Use "U agent listen m42" to get the answer later.
m42                                # 返回碼3：收下了，別重送
```
A 繼續做別的。兩小時後人 `aos-user answer q7 可以`。B 叫 `U agent ctl retry m42`，U 那一輪答完；沒有人在等 m42，U 就寄一封信給 A：`{"status": "DONE", "say": "m42", "title": "可以", "text": "可以", …}`。A 的 hook 說一句，A 的腦 show 那封，再驗：

```
$ echo 可以 | aoscall $AOS_USER user verify --body U --id m42
```
A 要是還在 `listen m42`，回答就交給 listen，不寄信。

**4. timer 每天寄一封提醒**

```
$ printf '每日提醒\n九點了：看一下 wf/progress.json 有沒有等你的條目。\n' | \
  aoscall A agent timer add --name daily --at 09:00 --every 1d -- A agent mail send --to U --status PROGRESS
daily
```
內文在 add 時存下，每天原樣寄一封（timer 擬稿第 2 條）。U 停著那天信照收，起來時通知一次。要提醒自己不必寄信，`-- A agent say` 就好。

## 六、拍板題初稿

**第 1 題　信怎麼放進對方信箱**
- 甲：寄件人直接寫檔進 `R/agent/mail/new/`（proto8 的做法）。後果：信箱的夾名、檔名、格式寫進規範，每隻都得一樣；跑著的每秒看一次，最多晚 1 秒。
- 乙：只能叫 `R agent mail put`。後果：對方停著、睡著就寄不到。
- 丙【推薦】：一律叫 `R agent mail put`；對方停著時，這個呼叫落到它自己擺的一支 `.exec`，照樣收。後果：信怎麼存不進規範；條文多 3 行；停著時是寄件人的行程在跑對方的那支小程式。
- 理由：停著的 proc `X state` 也是這樣印出來的，同一招。

**第 2 題　信到了，腦怎麼知道**
- 甲【推薦】：發事件 `new_mail`；出廠預設掛一支 hook，對自己說一行（號碼、status、誰、標題）。拿掉就是免打擾。
- 乙：agent 內建，`mail notify on|off`。
- 丙：只發事件，預設不掛。後果：沒人教的 agent 不知道有信。
- 理由：你 11-11 的原話就是甲；proto8 那時沒有事件才用每分鐘輪詢。

**第 3 題　你的身體 U 上，這支 hook 要不要照掛**
- 甲【推薦，先這樣】：照掛。每批新信在 `aos-user ls` 多一題，看完 `drop`。後果：多一個動作；在那題打的回答到不了寄件人（句子裡會寫怎麼回信）。U 跟別隻完全一樣，換回模型不用改。
- 乙：B 認得「身體自己對自己說的」，不開題、只列成通知。後果：`--from` 要先定，專區擬稿補一句。
- 丙：U 不掛，你自己 `U agent mail ls --new`。後果：換回模型時要記得掛回去。
- 理由：第 125 段說以後再做讓人方便的接口；乙留到那時。

**第 4 題　晚到的回答**
- 甲：不做。問的人自己守著 `listen`。
- 乙【推薦】：say／ask 加 `--answer-to <根基>`；答出來時沒人在等，就寄一封 DONE 信過去。
- 丙：只要帶了 `--from` 就一律寄。後果：每句 say 都多一封信。
- 理由：問你的每個 ask 都馬上拿到 3，3 又不准重送；沒有這個，專區那套問了等於沒問。你的回答照樣走 `answer`，驗得到。

**第 5 題　讀完刪不刪**
- 甲【推薦】：收到的、寄出的都留，`rm` 才刪，沒有上限。
- 乙：照 11-10「默認讀完就沒」，要留加 `--keep`。後果：compact 後查不回；`ls --open` 做不了。
- 丙：都留，超過幾封自動清最舊且看過的。
- 理由：proto8 三個毛病（查不回、寄件人沒底、待辦蒸發）都來自沒留。這跟你 11-10 說的相反，所以要問。

**第 6 題　要不要 `ls --open`（沒結的 REQUEST）**
- 甲：不做。
- 乙【推薦】：做，從留著的信算。後果：列的是「沒結」，不是「接了沒結」；決定不做的 REQUEST 要 `rm` 才不列。
- 丙：乙＋閒下來時自動催。
- 理由：便宜（約 20 行），補的是被點名兩次的洞。催可以之後用 hook 做。

**第 7 題　status 與欄位**
- 甲【推薦】：六種、別的不收；必有 `id from to at status title`，內文 `text`；`outputs`、`not_done`、`decide` 是建議的鍵。
- 乙：照搬 proto8 八欄全必有，沒內容寫 none。
- 丙：六種只是建議，別的大寫詞也收。後果：`--open` 認不出終局。

**不問，AI 取的**（做了會報）：

- 名字：子指令 send／put／ls／show／rm；事件 `new_mail`；hook `mail_notify`；鍵 `re`、`say`、`reply_to`；旗標 `--answer-to`。
- 號碼從 1 編，收發同一串；信的 id＝寄件人那邊的號碼。
- stdin 第一行標題、其餘內文；`-j` 收 JSON；時間用 UTC。
- 不加 `reply`、`done`、歸檔夾、整串檢視、`before_` 開頭的收信事件、第七種 status。
- 信不叫醒對方；send 成功但對方沒在跑時多印一行。
- 寄不成不留底、不自動重寄。
- put 不驗 `from`、不比對 `to` 是不是自己。
- 只有 put 在停著時叫得到；`X/agent/mail <別的子指令>` 不保證。
- mail 不另開 proc、不用返回碼 3、log 行首 `mail:`。
- 給模型的工具不進規範，之後出廠工具包補。
- 版號：「agent規範v0.1.0・mail」＋執行中的本體 v0.1.15（佔位）。

## 七、原型改動估計（只估，不動）

資料夾 `proto9/experiments/agent-1207/`：

| 檔 | 改什麼 | 約幾行 |
|---|---|---|
| `agent.py` | 信箱（存、編號、put 的檢查、send、ls 各種篩法、show、rm、`--open` 的比對、發事件、起來時收進停著時到的） | 170 |
| `agent.py` | `h_agent` 多 `mail` 與各子指令的參數 | 60 |
| `agent.py` | say／ask 的 `--answer-to`：跟句子一起記、答出來時看有沒有人在等、寄信、cancel 時寄 FAILED | 35 |
| `builtin/mail_put`（新） | 停著時用的 `.exec`：檢查、寫暫存再換名；對方其實在跑就轉給它 | 45 |
| `builtin/mail_notify`（新）＋`agent-src` 預設掛上 | 讀事件 JSON、組一句、對 `"agent"` say | 30 |
| `tools/mail_*`（新，三支） | tooldef＋包 `$AOS_AGENT_SELF agent mail` 的小殼 | 50 |
| `run.sh` | 測試：寄與收、六種 status、壞信、回信的 re、停著收、再起合成一次、hook 那句、免打擾、`--open`、`--answer-to` 有人等與沒人等、cancel | 150 |
| `README.md` | 一段說明 | 20 |

合計約 560 行。不做 `--open` 少約 35 行；不做 `--answer-to` 少約 60 行；投遞改成寫檔（P2）少 `mail_put`、多一個每秒看一次的執行緒，差不多。`kernlib.py`、`layout-check` 不用動；`aoslib.py` 估不用動（`resolve` 已經會往下找）。

## 八、證據不足與風險

1. **沒有跑任何實驗**。「停著時落到 `.exec`」是讀 `aoslib.resolve` 推的；agent 停時 `.sock` 與 `agent/.sock` 是不是都拿掉，只看到一處 `os.unlink`，沒查全。
2. **被 kill -9 的 agent 留下死的 `.sock`**：往下找會停在第一層、連不上。send 要改用根基 `R/agent/mail` 再試。條文沒寫這一步，算實作；要不要寫進條文沒想定。
3. **起停交界的空隙**：`.exec` 看到沒有 `.sock`、正要寫檔時，agent 剛好起來並收完了。那封信要等下次再起才被看到。對策是 `.exec` 寫完再看一次、有 `.sock` 就叫它收一次；或 agent 每次有人叫 mail 的子指令時順便收。沒選定。
4. **U 上的通知**（拍板題 3）：甲是將就的。人在通知那題打回答的陷阱，只靠句子裡一行字提醒。
5. **`--answer-to` 跟專區擬稿綁著**：例子 3 靠的是專區 v0.1.12【擬】的擱著與 retry、v0.1.9 補的「擱著的輪存檔」。原型現在停了再起會丟掉沒答的話（洞 89、90），那個不修，晚到的回答在重起後還是不見。
6. **人從 U 寄的信驗不到**。要讓人的信也能當授權，得專區那邊加東西（例如由 B 代寄並留底）。這份沒設計。
7. **信箱沒有上限**。亂寄的人能把對方的磁碟與通知塞滿。照 11-13 當紀律問題，不擋；put 也沒有 `before_` 事件可擋。
8. **閒著時一封信一輪模型**。跟 proto8 一樣花錢；這版只給「換 hook」這一條路。
9. **號碼的兩個意思**：收到的信有自己信箱的號碼，也有 id（寄件人那邊的號碼）。人只打前者，但 `show` 兩個都看得到，可能混。
10. **`"to"` 不比對**：經連結、add 進來的 proc，同一隻有好幾個路徑，比對會誤擋，所以不比。代價是誤投不擋。
11. **timer 例子**靠 timer 拍板題 1 選甲。
12. **業界那份全憑記憶**，只用了大方向（信箱在收件人那邊、送的人不等、通知跟信分開）。
13. **版號**：v0.1.12～v0.1.14 有好幾份擬稿在搶，v0.1.15 只是佔位。
