這夾是「用量與 compact」的調查與擬稿（搬移調查的 I7：一隻 agent 用了多少 token、對話太長怎麼壓），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」（eca-aos 列的「還缺」裡有「用量與 compact」）
- 第 129 段：「剩下的就一次全派出去吧」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動，沒有跑任何模型。網頁：[`proto9/docs/pages/drafts-1207/usage-compact.html`](../../../../../proto9/docs/pages/drafts-1207/usage-compact.html)（桌面 `aos-規範草擬-1207/` 也有一份）。

## 結論

1. **現在規範裡完全沒有用量**。llm 的回覆只有 `text`、`calls`；agent 也沒有「問完模型」的事件。compact 要的零件（pause、`history summarize`、hook、emit）倒是都有了，缺的是「數字」。
2. **用量（幾乎沒分歧）**：
   - llm 的回覆可以多帶 `"usage": {"in": N, "out": N}`。這跟 llm kernel 擬稿同一個寫法。沒帶就是不知道，不估、不補 0。
   - agent 自己記「最近一次」與「累計」。`X agent tokens` 印兩行。不叫 `usage`，因為 eca 的 `peek usage` 是 Claude Code 的額度，是另一件事。
   - 新的內建事件 `llm`：問完一次模型就發，帶秒數和用量。
   - 每一次的帳不進規範，要記的掛 hook。帳也不是 log。
3. **compact（推薦做成像 goal 那樣的語法糖）**：
   - `X agent compact [指示]`：agent 自己停在兩步之間，叫自己的 llm 寫摘要，把前面一大段換成一則，再接著做。
   - 最後 6 則留著。assistant 的工具呼叫和工具結果不會被拆開。還沒答到的話原樣留著。
   - 失敗就一個字不改。
4. **自動壓**：`compact auto 120000` 會掛一支 hook 在 `llm` 事件上。最近一次送進去的 token 到了門檻就壓。壓完要先讀到低於門檻，才會再觸發；compact 自己那次不算。
5. **原文**：推薦 compact 換掉之前先抄一份到 `X/agent/compacted/<第幾次>`。`history summarize` 本身「不留」照舊（第 2 題）。
6. **改動量**：條文兩小版約 51 行（用量 17、compact 34），eca 約 3 行。原型約 210 行、新測項約 34 個；只做用量那一版約 60 行。

## 擬稿（全部【擬】；版號 AI 取的）

UA 的執行中的本體到 v0.1.13；別的擬稿已佔 v0.1.12～v0.1.14（使用者專區、tools call、before_shell、llm kernel、timer），可能還有人取下一號。這裡取 v0.1.15、v0.1.16、eca v0.1.1，寫進 UA 時照當時順序重編。

```
aos agent規範v0.1.15・執行中的本體【擬】（用量；依llm kernel規範v0.1.3【擬】的usage）：
    1.llm的回覆可以多帶 "usage": {"in": N, "out": N}：這次送進去與吐出來的token數。in是送進去的全部，走快取的也算在裡面；各家的數法由那個llm自己換成這樣（v0.1.3）。
        可以再多帶別的鍵（例如 "cached"），agent原樣留著、不看。不是物件、或in、out不是0以上的整數，當沒帶，不算錯。
        沒帶就是不知道：agent不自己估，不補0。回覆裡agent不認得的鍵一律不理，不算錯。（llm kernel擬稿佔的那一小版若先收，這段就是它。）
        用量不放進history的那一則：history ls -j、送給llm的history都跟以前一樣。
    2.agent自己記兩樣：
        last：最近一次問模型的usage，原樣；那一次沒帶就是不知道。v0.1.16的compact那一次不算；compact換過對話之後也變成不知道，下一次問模型才又有。
        total：從這隻agent第一次起來到現在，問成了幾次、其中幾次帶了usage、in與out各加起來多少；compact那幾次也算。別的鍵不加。
        兩樣都存進本體，加進v0.1.9接著用的那一串：停了再起接著算。沒有歸零的指令。
    3.X agent tokens：印兩行。
            last TAB in TAB out
            total TAB 次數 TAB in TAB out
        不知道的寫 -（last不知道；total裡一次usage都沒有）。有幾次沒帶usage，多印第三行 (N calls without usage)。
        last的in大約就是現在這份對話有多大；total是總共花了多少。兩個不要混用。
        -j：印一行JSON {"last": usage原樣或null, "total": {"calls": N, "known": N, "in": N, "out": N}}。
        叫tokens不叫usage：eca的peek usage是另一件事；跟llm kernel的 L llm tokens 同一個字。
    4.內建事件 llm：問完一次模型（返回碼0、回覆讀得懂）就發。事件JSON多帶 "sec": 花了幾秒（可以有小數）；回覆有usage就多帶 "usage": 原樣。
        加進v0.1.5的現有事件；v0.1.6的emit不能發它。
        tool、llm_failed也多帶 "sec"（llm_failed那次根本沒叫出去的，例如沒設llm，不帶）。
    5.每一次的紀錄（帳）規範不定：要留的掛notify hook在llm、tool上自己寫。那不是log（log規範【擬】第3條），不放X/log。用llm kernel的，L那邊本來就有流水帳。

aos agent規範v0.1.16・執行中的本體【擬】（compact）：
    compact：對話太長時，把前面一大段換成一則摘要。是pause＋問一次自己的llm＋history summarize＋hook＋emit的語法糖，沒有另外的機制。system不動。
    1.X agent compact [-k|--keep K] [-n|--no-wait] [指示]：壓一次。指示也可以走stdin（同goal set）。
        什麼時候做：在兩步之間（v0.1.1的pause停的地方）。idle或paused就馬上做；正在一輪中間，等到下一個兩步之間。
        預設等做完才回；-n 收下就回（返回碼0）。已經有一次在等或在做，返回碼非0。
        做的期間不往下做：新來的話照收，做完才收進來。原本idle的，status第一行是busy；第二行之後多一行 compacting。
        做完從停住的地方接著做。原本是別人pause住的，照樣停著，不替人resume。
        做到一半碰到ctl stop、ctl cancel：這次放棄，history不改（算第5條的失敗）。
    2.換掉哪一段：最後K則留著（預設6），前面的換成一則摘要。
        不拆開：切的地方落在一則帶calls的assistant與它的tool結果中間，往前移到那則assistant之前。
        還沒答到的話（正在做的這一輪的、v0.1.3停著的、擱著的）落在要換的那段裡：原樣拿出來，照原本的先後接在摘要後面，不算進摘要。
            正在做的這一輪已經換進摘要的部分（assistant、tool那幾則），之後ctl cancel這一輪拿不掉；拿得掉的只有還在history裡的。
        之前的摘要落在那段裡的，一起重寫成新的一則。
        要換掉的不到2則：不做，返回碼0，stdout一行 nothing to compact，不發事件。
    3.摘要誰寫：它自己的llm（X agent llm印的那個），照v0.1.3呼叫一次：
            stdin {"system": 它的system, "history": [要換掉的那一段..., 最後一則user：請它寫摘要的英文說明＋指示], "tools": [], "compact": true}
        "compact": true 是給llm看的（例如llm kernel可以照這個換便宜的模型）；不認得就不理。最後那則請求不進history。
        這次照樣發before_llm、llm、llm_failed，事件JSON多帶 "compact": true；用量加進total，不改last（v0.1.15）。
    4.成功：
        先把要換掉的原文抄一份到 X/agent/compacted/<第幾次>（可讀檔，一行一則JSON，同history ls -j）。次數從1算，停了再起接著編。
            這是讓人找回原文的，不是log；誰清、留幾份不管，刪掉不影響什麼。v0.1.2「換掉的內容不留」說的是summarize本身，照舊。
        再把那一段換成一則（就是history summarize）：{"role": "user", "text": "(summary of N earlier entries, compacted <時間>)\n<摘要>"}
            第一行是固定的英文，看得出這是摘要；不另加鍵。時間是UTC，寫成 2026-12-07T15:02:11Z。
        問模型之後、換之前，要換的那幾則被別人改了（history rm、set…）：不換，算第5條的失敗。
        stdout一行，例如：
            compacted 58 entries into 1, kept 7; originals in /home/u/.aos/k/kernel/procs/3/agent/compacted/1
    5.失敗：沒設llm、沒問成（llm回非0都算，含3、4）、被before_llm擋下、摘要是空的、回覆帶了calls、history被改了——history一個字不改，不留備份；返回碼1，原因在stdout（英文）；接著做原本的事。
    6.compact用emit發兩個事件（同goal，名字不保留）：
            compacted：{"agent", "n": 第幾次, "replaced": 換掉幾則, "kept": 留了幾則, "file": 備份的路徑, "auto": 是不是自動的}
            compact_failed：{"agent", "reason": 原因, "auto": 是不是自動的}
        沒有before_compact：要擋，掛-b在before_llm，看 "compact": true。
    7.compact auto <N> [-k K]：最近一次送進去的token數（llm事件的usage的in）到了N，就自動壓。同時掛上一個notify hook，hook ls看得到：
              llm事件 → 呼叫 X agent compact check，並把事件的in與 "compact" 交給它。
        compact auto：印目前的設定，一行：N TAB armed|fired|paused TAB K；沒設就不印。compact auto off：拿掉設定與那個hook。
        compact check [--in T] [--compact]：T到了N、而且是armed，就等於叫一次 compact -n -k K，並變成fired。
            沒給--in（不知道用量）或帶了--compact（那是compact自己那一次）：什麼都不做。
            fired之後，要等某一次T低於N才回到armed。壓完還是到N：不再壓，status第二行之後寫一行警告。
            壓失敗：回到armed，下一次再試；連續失敗3次變成paused（status也寫一行警告），compact auto <N> 重新開始。
        N是token數，不是百分比：模型的上限agent不知道，設的人自己算；設在上限七成以下，留位置給寫摘要那一次。
        compact check是給hook叫的，人也能叫。要換別的做法（先叫它收尾再壓、看時間壓），拿掉這個hook，自己掛一支（或用timer）去叫 X agent compact。
        hook在compact auto off之前已被別人拿掉，自己處理（同goal）。
    compact後面第一個字是auto、check就是子指令；指示剛好要用這兩個字開頭，走stdin。
    compact auto的設定與狀態、compacted的次數，加進v0.1.9接著用的那一串。

aos eca agent規範v0.1.1【擬】（用量與compact；eca那條線可以併走）：
    X agent tokens：eca拿不到每次問模型的用量，照「不知道」印（last - -、total 0 - -）；要看額度照舊 peek usage。
    X agent compact [指示]：等同 X agent ask /compact [指示]，由畫面裡的CLI自己壓，等它做完才回。
        -k、-n、auto、check不收：返回碼非0，stdout用英文說明。不留備份，不發事件。
```

例子：

```
$ X agent tokens
last	41250	812
total	37	903211	20114
$ X agent compact 檔案路徑與還沒做完的事都要留
compacted 58 entries into 1, kept 7; originals in /home/u/.aos/k/kernel/procs/3/agent/compacted/1
$ X agent history ls -n 2
1	user	(summary of 58 earlier entries, compacted 2026-12-07T15:02:11Z) The user asked to move the timer code ...
2	user	順便看一下 run.sh 第 40 項為什麼慢
$ X agent tokens
last	-	-
total	38	944902	21377
$ X agent compact auto 120000
$ X agent compact auto
120000	armed	6
```

掛在 `llm` 上的 hook 收到：`{"event": "llm", "agent": "/home/u/.aos/k/kernel/procs/3", "sec": 8.4, "usage": {"in": 41250, "out": 812, "cached": 39000}}`；寫摘要那一次多 `"compact": true`。

## 方案比較

用量：

| 方案 | 查「現在多大」 | 查「總共花多少」 | 沒有 llm kernel 時 | 條文 |
|---|---|---|---|---|
| U1 只加 `usage` 與 `llm` 事件 | 自己掛 hook 存 | 自己掛 hook 加 | 要自己做 | 約 6 行 |
| **U2 再加 agent 自己數＋`tokens`（推薦）** | `tokens` 第一行 | `tokens` 第二行 | 照樣有 | 約 17 行 |
| U3 寫進 status 第二行之後 | 讀 status | 讀 status | 照樣有 | 約 6 行；那裡是放警告的 |

compact：

| 方案 | 人手動壓 | 自動壓 | 不拆配對、未答的話誰顧 | 防重複觸發誰顧 | 中途死掉 | 條文 | 原型 |
|---|---|---|---|---|---|---|---|
| **C-B 語法糖 `X agent compact`（推薦）** | 一行 | `compact auto <N>` | agent | agent | 沒換就不改、接著做 | 約 34 行 | 約 150 行 |
| C-A 只給零件＋出廠腳本（搬移稿原樣） | 跑腳本 | 腳本掛 hook（要 `-t`） | 每支腳本 | 每支腳本 | agent 一直 paused | 0 | 腳本約 60 行 |
| C-C agent 內建門檻、沒有 hook | 一行 | 設一個數 | agent | agent | 同 C-B | 約 20 行 | 約 110 行 |
| C-D 交給 llm 送出前自己縮 | 沒有 | llm 自己 | llm | 不用 | — | 0 | history 看不到摘要；每次重縮 |

次佳：只收 v0.1.15（用量），compact 走 C-A 出廠腳本（第 1 題乙）。你覺得 compact 還不急時選這個，v0.1.16 留著擬稿。

## 拍板題（7 題）

「第 N 段」指你這次回答的段號。在終端說「用量 第 1 題 甲」這樣就好；沒意見的可以說「照推薦」。

**第 1 題　compact 給到哪**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 語法糖 `X agent compact [-k K] [指示]`：agent 自己停、問自己的 llm 寫摘要、換掉、接著做 | 人一行就壓；不拆配對、未答的話不丟、失敗不改，都只在 agent 裡顧一次 | 條文約 34 行；agent 多一個「自己問模型」的地方 |
| 乙 | 規範不加，出廠一支腳本（pause → ls → 問 llm → summarize → resume） | 規範零行 | 切點、防重複、60 秒逾時、腳本死掉 agent 一直 paused，都是腳本的事；別人 pause 住的會被它 resume 掉 |
| 丙 | 這版只做用量，compact 先放著 | 最少 | 長對話只能人手動 `history summarize`，摘要自己寫 |

理由：你在 Claude Code 上就是「整理一下，我要compact」一行手動壓；goal 已經是同一種語法糖。

**第 2 題　compact 換掉的原文留不留**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 換之前抄到 `X/agent/compacted/<第幾次>`；`history summarize` 本身照舊不留 | 摘要寫錯（數字抄錯、「先不要修」變「已修」）找得回原文 | 佔磁碟、沒人清 |
| 乙 | 不留（照 v0.1.2「換掉的內容不留」） | 一致 | 寫壞就救不回 |
| 丙 | 預設不留，`--keep-originals` 才留 | 兩邊都行 | 自動壓那次沒人記得加 |

理由：手動 summarize 的內容是人自己寫的；compact 的摘要是模型寫的，會錯。proto8 一直都留。

**第 3 題　自動壓**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | `compact auto <N>`，N 是 token 數，hook 掛在 `llm` 事件；壓完要低於 N 才再觸發 | 一輪叫很多工具的中間也壓得到；hook 拿得掉、換得了 | 門檻要人照模型自己算；llm 沒回用量就永遠不觸發 |
| 乙 | 不做自動，要的人自己掛 hook 或用 timer 叫 `X agent compact` | 條文少約 10 行 | 防重複觸發每個人自己寫 |
| 丙 | 門檻用百分比 | 換模型不用改數字 | 要先有「模型上限」的來源（llm kernel 的 `models` 多一欄），現在沒有 |

理由：token 數是手上唯一真的數字；proto8 的 context_wrap 也是 hook、也有「壓完要低於門檻才再武裝」。

**第 4 題　agent 自己數不數用量**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 數：`X agent tokens` 印最近一次與累計；停了再起接著算 | 一打就有；沒有 llm kernel 也有 | 一個指令、約 10 行條文 |
| 乙 | 數，但停了再起從 0 算 | 不用存 | 「這隻總共花多少」重起就沒了 |
| 丙 | 不數，只發 `llm` 事件 | 條文最短 | 第 3 題甲就做不成，要自己存讀數 |

理由：v0.1.9 已經定「再起接著原本體」，用量跟著走最不意外。

**第 5 題　摘要誰寫**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | agent 自己的 llm、不給工具；stdin 多帶 `"compact": true`，要換便宜模型交給 llm kernel 看這個 | 不用多設東西 | 預設用貴的模型寫摘要 |
| 乙 | `compact --llm <路徑> [參數]` 另外指定 | 能直接指便宜的 | 多一個修正，auto 也要帶；便宜模型比較會漏 |

理由：proto8 最後也從「便宜模型分段摘要」改回「自己的腦寫」。

**第 6 題　每一次的帳（取代 observed.jsonl）**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 規範不定；`llm`、`tool` 事件帶 `sec`、`usage`，要記的自己掛 hook | 規範零行 | 沒掛就沒有逐筆紀錄 |
| 乙 | agent 自己寫 `X/agent/ledger/<日期>`，格式進規範 | 每隻都有 | 用 llm kernel 時跟 L 的帳重複；要定誰清 |

理由：proto8 的 observed.jsonl 真正被讀的只有「最後一次」與「加總」，`tokens` 已經給了。

**第 7 題　eca 上的 `X agent compact`**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 等同 `X agent ask /compact [指示]`；`-k`、`-n`、`auto` 不收 | 同一個指令兩種 agent 都能用 | 做的事不完全一樣（不留備份、沒有 K、不發事件） |
| 乙 | 不收，返回碼非 0，請改用 `X agent say /compact`（同 peek 的做法） | 不假裝一樣 | 寫腳本的人要分兩種 agent |

理由：peek 不自動轉，是因為 peek 的意思是「馬上、不排隊」；compact 本來就是排進去做的。eca 那條線還沒擬，可以併過去再定。

**不問，AI 取的（做了會報）**：
- 名字：指令 `tokens`、`compact`（`auto`、`check`、`-k`、`-n`）；事件 `llm`；emit 的 `compacted`、`compact_failed`；秒數鍵 `sec`；備份夾 `compacted`（不叫 `compact`，免得跟子指令撞）。
- 用量鍵 `in`、`out`，in 含走快取的；寫壞的當沒帶；不進 history。
- compact 預設留最後 6 則；要換的不到 2 則就不做（返回碼 0）。摘要那則角色 user、第一行固定英文、不加新鍵。
- 一輪中間可以壓；還沒答到的話搬到摘要後面；已換進摘要的，cancel 拿不掉。
- 寫摘要那次 stdin 多 `"compact": true`；llm 回非 0（含使用者專區的 3、llm kernel 的 4）都算失敗；換之前對一次那幾則沒被別人改。
- 沒有 before_compact、after_compact：要擋掛 `-b` 在 before_llm 看 `"compact"`。
- 自動壓連續失敗 3 次就 paused（學 goal）；門檻建議上限七成以下。
- 版號 v0.1.15、v0.1.16、eca v0.1.1（佔位）。

全部細節見 [04-細化](04-細化.md)：補正 K1～K12 在第二節、邊緣 E1～E12 在第三節、選了別的選項擬稿怎麼改在第四節末。

跨擬稿要跟著補的（這次沒動那幾份檔）：
- llm kernel v0.1.3 第 1 條補「in 含走快取的」。
- tools call 寫明的 tool 事件欄位多一個 `sec`。
- 使用者專區的人腦 B 看到 stdin 有 `"compact": true` 就直接回非 0，免得替人開一題「請寫摘要」。

## 證據不足

- 你對這題沒說過設計上的話，只有第 124、129 段。語法糖、留原文、`compact auto` 全是推的；你心裡的也可能是搬移稿那樣「出廠 hook 拼」（第 1 題乙）。
- 業界那份全憑記憶。in 含不含快取、LiteLLM 回的 usage 欄名，要對一次真的回覆。
- 對話已經比模型上限大時，寫摘要那次自己也問不成，這版沒有對策。一則超大的工具輸出在最後 6 則裡也壓不掉（proto8「先清舊工具輸出」沒搬）。
- 一輪中間壓、切點規則、跟 cancel／stop 的交互只推理過，原型沒改、沒跑；行數是讀程式估的。
- 寫摘要的提示詞沒寫進條文；proto8 那份（誰要什麼、做到哪、下一步、檔案路徑、要續守的規則）可以照搬當出廠文字。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 各系列最高版號；llm、history、事件、pause、goal、eca peek 條文逐字；原型怎麼解析回覆、summarize、事件欄位、litellm 丟掉 usage；今天各擬稿佔的版號與欄位；接點與空白 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | context_wrap（35% 門檻、防重複）、agent-fsm 的 /compact（自己的腦寫摘要、先清工具輸出、原文搬走、before／after_compact）、observed.jsonl、/usage 與 eca peek usage、可帶走與不必帶走的 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | 各家 usage 欄位與坑、「現在多大」與「花了多少」、Claude Code／Codex／Aider／LangChain／Letta／Cline／Gemini 的 compact、失敗模式（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F22、要回答的 11 題、約束 C1～C11、方案 U1～U3、L1～L3、C-A～C-D | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估、比較表、推薦 U2＋L1＋C-B、兩小版擬稿、C-A 腳本對照、例子、拍板題初稿 7 題、原型估計 | fable |
| [04-細化](04-細化.md) | 核對 03（補正 K1～K12）、邊緣 E1～E12、條文定稿、原型改動清單、拍板題定稿 7 題 | opus |
