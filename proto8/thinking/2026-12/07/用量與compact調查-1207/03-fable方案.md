這檔是「用量與 compact」調查的 fable 設計稿：各方案評估與比較表、推薦、條文擬稿（用量一小版、compact 一小版）、例子、拍板題初稿、原型改動估計。

依據：[02-匯總](02-匯總.md)（F1～F22、Q1～Q11、C1～C11）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md` 159～313 行、[llm kernel 擬稿](../llm-kernel調查-1207/README.md)。全部是推薦與【擬】，沒有一條已定；沒有改任何別的檔，沒有跑任何程式。

## 先結論

1. **推薦 U2＋L1＋C-B**，跟匯總的傾向一樣。分兩小版：v0.1.15 用量（約 16 行）、v0.1.16 compact（約 30 行），可以只收第一版。
2. **用量**：llm 回覆的 `usage` 照 llm kernel【擬】的 `{"in","out"}`；沒帶就是不知道，不估、不補 0；不放進 history 那一則。agent 自己記「最近一次」與「累計」，`X agent tokens` 印兩行；停了再起接著算。新內建事件 `llm`（帶 `usage`、`sec`），`tool` 也多帶 `sec`。
3. **compact**：`X agent compact [-k K] [指示]`，agent 在兩步之間自己停下、叫自己的 llm（不給工具）寫摘要、換掉前面那一段、接著做。留最後 K 則、不拆 calls 與 tool 結果、還沒答完的話原樣留著。失敗就一個字不改。
4. **自動**：`compact auto <N>` 學 goal：掛一支 notify hook 在 `llm` 事件上去叫 `compact check`。N 是 token 數。壓完要等讀數低於 N 才會再觸發；compact 自己那次不觸發。
5. **原文**：compact 換之前先抄一份到 `X/agent/compacted/<第幾次>`（可讀檔，不是 log）。UA 197「summarize 換掉的不留」不動；這一點放拍板題 3。
6. **帳**：規範不定。要逐筆的自己掛 hook 寫；用 llm kernel 的，L 那邊本來就有。

## 一、各方案評估

### 用量

- **U1 只加鍵與事件**：條文 6 行，最小。但人要知道「這隻用了多少」得先裝一支 hook 自己加；自動 compact 也要自己存「最近一次」。每個人存的地方、算法都不同。
- **U2 U1＋agent 自己數（推薦）**：多一個指令、約 10 行條文。人一打就有；`compact auto` 有現成的讀數；llm 不是 llm kernel（直接接 litellm 小殼）時也查得到。要守的只有兩件：「最近一次」與「累計」分開印（F20），沒有用量時印「不知道」而不是 0（F19）。
- **U3 寫進 status**：不加指令，但 status 第二行之後是放警告的地方（F14），程式要讀用量就得解析一段「怎麼寫不管」的字。不採。

### 帳

- **L1 規範不定帳（推薦）**：有了 `llm`、`tool` 兩個事件帶 `sec` 與 `usage`，一支十行的 hook 就能寫 jsonl。proto8 的 `observed.jsonl` 真正在讀的只有「最後一次的 usage」與「加總」，這兩樣 U2 已經給了。
- **L2 agent 自己寫帳檔**：格式要進規範（約 6 行）、要定誰清、多大。跟 llm kernel 的 `L/llm/ledger` 重複一份。
- **L3 只靠 llm kernel**：agent 一行不加。但 llm 不是 L 時就沒有；L 的帳按「自己報的名字」分，不是按 agent。

### compact

- **C-A 只給零件＋出廠 hook**：規範零行。代價四個：人手動壓要自己跑那支腳本（不是 agent 的指令）；notify hook 60 秒會被收掉，一定要記得 `-t`；腳本要自己用 `history ls -a -j` 找「不拆配對」的切點；`pause` 到 `resume` 中間腳本死了，agent 就一直停著。
- **C-B 語法糖（推薦）**：條文約 30 行。人一行就壓（F21 是最常見的用法）；配對、防迴圈、失敗不改對話，都在 agent 裡顧一次；自動與手動走同一條路。新東西是「agent 替自己問一次不帶工具的 llm」這件事，其餘是現成的 pause、summarize、hook、emit。
- **C-C 內建門檻**：沒有 hook，策略換不了（例如「先叫它收尾再壓」），違反 C1。不採。
- **C-D 交給 llm 送出前自己縮**：agent 的 history 沒變，每次都重縮、每次都花錢；摘要藏在 llm 裡，`history ls` 看不到。不採。

### 比較表

| 方案 | 人手動壓 | 自動壓 | 不拆配對誰顧 | 防迴圈誰顧 | 中途死掉 | 換策略 | 條文 | 原型 |
|---|---|---|---|---|---|---|---|---|
| C-A | 跑一支腳本 | 腳本掛 hook（要 `-t`） | 每支腳本自己 | 每支腳本自己 | agent 停在 paused | 改腳本 | 0（只要 v0.1.15） | 腳本約 60 行 |
| **C-B** | `X agent compact` | `compact auto <N>` | agent | agent | 沒問成就不改、接著做 | 拿掉那支 hook、自己掛 | 約 30 行 | 約 130 行 |
| C-C | 同 C-B | 設定一個數 | agent | agent | 同 C-B | 不能 | 約 20 行 | 約 110 行 |
| C-D | 沒有 | llm 自己 | llm | 不用 | — | 換 llm | 0 | llm 小殼約 80 行 |

| 方案 | 查「現在多大」 | 查「總共花多少」 | 沒有 llm kernel 時 | 條文 |
|---|---|---|---|---|
| U1 | 自己掛 hook 存 | 自己掛 hook 加 | 要自己做 | 約 6 行 |
| **U2** | `tokens` 第一行 | `tokens` 第二行 | 照樣有 | 約 16 行 |
| U3 | 讀 status | 讀 status | 照樣有 | 約 6 行 |

## 二、推薦

**U2＋L1＋C-B。**

1. 用量這一半幾乎沒有代價：鍵名 llm kernel 已經取好，agent 只是把它留下來、發一個事件、多一個指令。
2. compact 選 C-B 的理由：F21（使用者自己就是「整理一下、我要 compact」這樣手動壓）；C8、C9、C10 三條約束在 C-A 都落到每支腳本頭上，在 C-B 只寫一次；goal 已經是「hook＋指令的語法糖」的前例，`compact auto` 跟它同一個樣子，hook ls 看得到、拿得掉。
3. 政策還是在 hook：什麼時候壓（門檻、時間、先收尾再壓）都可以拿掉出廠那支、自己掛一支去叫 `X agent compact`。規範管的只有「壓一次」怎麼做才不會壞。
4. 代價：agent 多了一個會自己問模型的地方；條文多約 30 行；摘要會失真（所以推薦留原文）。

**次佳：只收 v0.1.15（用量），compact 走 C-A**（出廠一支腳本）。使用者覺得 compact 還不急時選這個；v0.1.16 留著擬稿。

## 三、條文擬稿（全部【擬】；版號 AI 取的）

版號：別的擬稿已經取了 v0.1.12～v0.1.14，可能還有人取下一號；寫進 UA 時照當時順序重編。llm kernel 那份的 v0.1.14 佔位（「回覆可以多帶 usage、不認得的鍵不理」）併進下面 v0.1.15 第 1 條。

```
aos agent規範v0.1.15・執行中的本體【擬】（用量）：
    1.llm的回覆可以多帶 "usage": {"in": N, "out": N}（llm kernel規範v0.1.3）：這次送進去與吐出來的token數。可以再多帶別的鍵（例如 "cached"），agent原樣留著、不看。
        in是送進去的全部，走快取的也算在裡面；各家的數法怎麼換成這樣，由那個llm自己轉換（v0.1.3）。
        沒帶就是不知道：agent不自己估，不補0。回覆裡agent不認得的鍵一律不理，不算錯。
        用量不放進history的那一則：history ls -j、送給llm的history都跟以前一樣。
    2.agent自己記兩樣：
        last：最近一次問模型的usage，原樣（v0.1.16的compact那一次不算）。那一次沒帶usage，last就是不知道。
        total：從這隻agent第一次起來到現在，問成了幾次、其中幾次有usage、in與out各加起來多少（compact的那幾次也算）。只加in、out，別的鍵不加。
        兩樣都存進本體，加進v0.1.9接著用的那一串：停了再起接著算。沒有歸零的指令。
    3.X agent tokens：印兩行。
            last TAB in TAB out
            total TAB 次數 TAB in TAB out
        不知道的寫 -（last不知道；total裡沒有任何一次有usage）。有幾次沒帶usage，多印第三行 (N calls without usage)。
        last的in大約就是現在這份對話有多大；total是總共花了多少。兩個不要混用。
        -j：印一行JSON {"last": usage原樣或null, "total": {"calls": N, "known": N, "in": N, "out": N}}。
        查用量的子指令叫tokens，不叫usage（eca的peek usage是另一件事；跟 L llm tokens 同一個字）。
    4.內建事件 llm：問完一次模型（返回碼0、回覆讀得懂）就發。事件JSON多帶 "sec": 花了幾秒（可以有小數）；回覆有usage就多帶 "usage": 原樣。
        加進v0.1.5的現有事件；v0.1.6的emit不能發它。
        tool、llm_failed這兩個事件也多帶 "sec"。
    5.每一次的紀錄（帳）規範不定：要留的掛一支notify hook在llm、tool上自己寫。那不是log，不放X/log。用llm kernel的，L那邊本來就有流水帳。

aos agent規範v0.1.16・執行中的本體【擬】（compact）：
    compact：對話太長時，把前面一大段換成一則摘要。是ctl pause＋問一次自己的llm＋history summarize＋hook＋emit的語法糖，沒有另外的機制。
    1.X agent compact [-k|--keep K] [-n|--no-wait]：壓一次。額外的指示走stdin，也可以直接寫在argv後面（同goal set）。
        什麼時候做：跟ctl pause停的是同一個地方——兩步之間。idle或已經paused就馬上做；正在一輪中間，等到下一個兩步之間。
        預設等到做完才回；-n 收下就回。已經有一次在等或在做，返回碼非0。
        壓的期間它不做別的：新來的話照收，壓完才進這一輪。status第二行之後多一行 compacting；原本idle的，這段期間第一行是busy。
        壓完從停住的地方接著做。原本是別人pause住的，照樣停著，不替人resume。
        壓到一半碰到ctl stop、ctl cancel：這次compact放棄，history不改（算第5條的失敗）。
    2.換掉哪一段：最後K則留著（預設6），前面的全部換成一則。
        不拆開：切的地方落在一則帶calls的assistant與它的tool結果中間，就往前移到那則assistant之前。
        還沒答完的話（正在做的這一輪收進來的、v0.1.3停著的）原樣留著，接在摘要後面。
        之前的摘要也在換掉的那一段裡，一起重寫成新的一則。
        要換掉的不到2則：不做，返回碼0，stdout一行 nothing to compact，不發事件。
    3.摘要誰寫：它自己的llm（X agent llm印的那個），照v0.1.3呼叫一次：
            stdin {"system": 它的system, "history": [要換掉的那一段..., 最後加一則user：請它寫摘要的話＋額外的指示], "tools": []}
        這次呼叫照樣發before_llm、llm、llm_failed，事件JSON多帶 "compact": true。用量加進total，不改last（v0.1.15）。
    4.成功：把那一段換成一則（就是history summarize）：
            {"role": "user", "text": "(summary of N earlier entries, compacted <時間>)\n<摘要>", "summary": true}
        換之前，原文先抄一份到 X/agent/compacted/<第幾次>（可讀檔，一行一則JSON，同 history ls -a -j）。次數從1算，停了再起接著編。
            這不是log。誰清、留幾份不管，刪掉什麼都不影響。v0.1.2「換掉的內容不留」說的是summarize本身，照舊。
        last變成不知道（那個數字講的是壓之前的對話），下一次問模型才又有。
        stdout一行，例如：
            compacted 58 entries into 1, kept 7; originals in /home/u/.aos/k/kernel/procs/3/agent/compacted/1
    5.失敗：沒問成、被before_llm擋下、摘要是空的、回覆帶了calls——history一個字不改，不留備份；返回碼非0，原因在stdout；接著做原本的事。
    6.compact用emit發兩個事件：
            compacted：{"agent", "n": 第幾次, "replaced": 換掉幾則, "kept": 留了幾則, "file": 備份的路徑, "auto": 是不是自動的}
            compact_failed：{"agent", "reason": 原因, "auto": 是不是自動的}
    7.compact auto <N> [-k K]：最近一次送進去的token數（v0.1.15事件llm的usage裡的in）到了N，就自動壓。同時掛上一個notify hook，hook ls看得到：
              llm事件 → 呼叫 X agent compact check，並把事件的in與 "compact" 交給它。
        compact auto：印出目前的設定，一行：N TAB armed|fired|paused TAB K；沒設就不印。compact auto off：拿掉設定與那個hook。
        compact check [--in T] [--compact]：T到了N、而且是armed，就等於叫一次 compact -n -k K，並變成fired。
            沒給--in（不知道用量）或帶--compact（那是compact自己的那一次）：什麼都不做。
            fired之後，要等到某一次T低於N才回到armed。壓完還是到N：不再壓，status第二行之後寫一行警告。
            壓失敗：回到armed，下一次再試；連續失敗3次變成paused（status也寫一行警告），compact auto <N> 重新開始。
        N是token數，不是百分比：模型的上限agent不知道，設的人自己算。
        compact check是給hook叫的，人也能叫。要換別的做法（先叫它收尾再壓、看時間壓），拿掉這個hook，自己掛一支去叫 X agent compact。
        hook在compact auto off之前已被別人拿掉，自己處理（同goal）。
    compact後面第一個字是auto、check就是子指令；指示剛好要用這兩個字開頭，走stdin。

aos eca agent規範v0.1.1【擬】（用量與compact）：
    X agent tokens：eca拿不到每次問模型的用量，照「不知道」印（last - -、total 0 - -）；要看額度照舊 peek usage。
    X agent compact [指示]：等同 X agent say /compact [指示]，由畫面裡的CLI自己壓，等它做完才回。-k、-n、auto不收：返回碼非0，stdout用英文說明。不留備份，不發llm事件。
```

### 對照：C-A 的版本（不加指令）

條文只有 v0.1.15，再加一句：「compact 規範不管：出廠 `$AOS_HOME/hook/compact` 一支腳本，人可以直接跑，也可以掛在 llm 事件上。」腳本大意（約 60 行，這裡只列步驟）：

```
#!/bin/sh   # 用法：compact <X> [門檻]；掛成hook時X從stdin的 "agent" 拿，一定要 hook llm add -t 600
X=$1; N=$2
[ -n "$N" ] && [ "$(aoscall $X agent tokens | sed -n 1p | cut -f2)" -lt "$N" ] && exit 0   # 沒到門檻；讀到 - 也離開
[ -e $X/agent/compact.lock ] && exit 0                    # 防自己那次問模型又觸發自己（腳本自己放的記號）
aoscall $X agent ctl pause -t 60 || exit 1
aoscall $X agent history ls -a -j > /tmp/h.$$              # 要留原文就自己搬去別處
CUT=$(python3 pick_cut.py /tmp/h.$$ 6)                     # 自己找切點：留最後6則、不拆calls與tool、未答的話怎麼辦自己想
LLM=$(aoscall $X agent llm)                                # 自己讀出llm的路徑與參數，自己組stdin去叫
SUM=$(python3 ask_summary.py "$LLM" /tmp/h.$$ "$CUT") || { aoscall $X agent ctl resume; exit 1; }
printf '%s' "$SUM" | aoscall $X agent history summarize 1-$CUT
aoscall $X agent ctl resume                                # 腳本在這之前死掉，agent就一直paused
```

差在哪：切點、防迴圈、失敗收尾、60 秒逾時，在 C-A 都是腳本的事；自己那次問模型不經過 agent，所以不進 `tokens` 的累計、也沒有 `llm` 事件；別人原本 pause 住的會被它 resume 掉。

## 四、例子

```
$ X agent tokens
last	41250	812
total	37	903211	20114
$ X agent tokens -j
{"last": {"in": 41250, "out": 812, "cached": 39000}, "total": {"calls": 37, "known": 37, "in": 903211, "out": 20114}}
$ X agent compact 檔案路徑與還沒做完的事都要留
compacted 58 entries into 1, kept 7; originals in /home/u/.aos/k/kernel/procs/3/agent/compacted/1
$ X agent history ls -n 8 | head -2
1	user	(summary of 58 earlier entries, compacted 2026-12-07T15:02:11Z) The user asked to move the timer code ...
2	user	順便看一下 run.sh 第 40 項為什麼慢
$ X agent tokens
last	-	-
total	38	944902	21377
$ X agent compact auto 120000
$ X agent hook llm ls
compact_check	notify	/home/u/.aos/k/kernel/procs/3/agent/compact-check
$ X agent compact auto
120000	armed	6
$ X agent compact
nothing to compact
```

llm 沒回 usage 時（例如還沒改的 litellm 小殼）：

```
$ X agent tokens
last	-	-
total	12	-	-
(12 calls without usage)
```

掛在 `llm` 上的 hook 收到的 stdin：`{"event": "llm", "agent": "/home/u/.aos/k/kernel/procs/3", "sec": 8.4, "usage": {"in": 41250, "out": 812, "cached": 39000}}`；compact 那一次多 `"compact": true`。

## 五、拍板題初稿（7 題）

**第 1 題　compact 給到哪**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 語法糖 `X agent compact [-k K] [指示]`，agent 自己停、自己問 llm 寫摘要、自己換 | 人一行就壓；不拆配對、失敗不改對話，都只寫一次 | 條文約 30 行；agent 多一個會自己問模型的地方 |
| 乙 | 規範不加指令，出廠一支腳本（pause → ls → 問 llm → summarize → resume） | 規範零行 | 切點、防迴圈、逾時、中途死掉都是腳本的事；那次問模型不進 `tokens` |
| 丙 | 這版只做用量，compact 先放著 | 最少 | 長對話只能人手動 `history summarize` |

理由：你自己就是手動「整理一下、我要 compact」；goal 已經是同一種語法糖。

**第 2 題　agent 自己數不數用量**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 數：`X agent tokens` 印最近一次與累計；停了再起接著算 | 一打就有；沒有 llm kernel 也有 | 一個指令、約 10 行條文；本體多存幾個數 |
| 乙 | 數，但停了再起從 0 算 | 不用存 | 「這隻總共花多少」重起就沒了 |
| 丙 | 不數，只發 `llm` 事件，要數的自己掛 hook | 條文最短 | 自動 compact 也得自己存讀數 |

理由：v0.1.9 已經定「再起接著原本體」，用量跟著走最不意外。

**第 3 題　compact 換掉的原文留不留**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | compact 換之前抄一份到 `X/agent/compacted/<第幾次>`；`history summarize` 本身照舊不留 | 摘要寫壞了找得回原文 | 佔磁碟，沒人清；跟第 197 行「不留」看起來不一致（條文寫明只是 compact 先抄） |
| 乙 | 不留（照 197） | 最一致 | 摘要失真（數字抄錯、「先不要修」變「已修」）就救不回 |
| 丙 | 預設不留，`compact --keep-originals` 才留 | 兩邊都行 | 自動壓的那次通常沒人記得加 |

理由：摘要是模型寫的，會錯；人手動 summarize 是自己寫的，不一樣。

**第 4 題　自動壓**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | `compact auto <N>`：N 是 token 數，掛 hook 在 `llm` 事件上；壓完要低於 N 才再觸發 | 長的一輪中間也壓得到；hook 拿得掉、換得了 | 門檻要人自己照模型算；llm 沒回用量就永遠不觸發 |
| 乙 | 不做自動，要的人自己掛 hook 去叫 `X agent compact` | 條文少 8 行 | 防重複觸發每個人自己寫 |
| 丙 | 門檻用百分比 | 換模型不用改數字 | 要先有「模型上限」的來源（llm kernel 的 `models` 要多一欄），現在沒有 |

理由：token 數是手上唯一真的數字。

**第 5 題　摘要誰寫**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | agent 自己的 llm，不給工具 | 不用多設東西；同一個模型最懂這段對話 | 用貴的模型寫摘要 |
| 乙 | 可以另外指定：`compact --llm <路徑> [參數]` | 能用便宜的模型 | 多一個修正；便宜模型的摘要比較會漏 |

理由：proto8 最後也是從「便宜模型分段」改回「自己的腦寫」。

**第 6 題　每一次的帳**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 規範不定，`llm`、`tool` 事件帶 `sec`、`usage`，要記的自己掛 hook | 規範零行 | 沒掛就沒有逐筆紀錄 |
| 乙 | agent 自己寫 `X/agent/ledger`，格式進規範 | 每隻都有 | 跟 llm kernel 的帳重複；要定誰清 |

理由：proto8 的 observed.jsonl 真正被讀的只有「最後一次」與「加總」，`tokens` 已經有了。

**第 7 題　eca 上的 compact**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | `X agent compact [指示]` 等同 `say /compact [指示]`，等它做完；`-k`、`auto` 不收 | 同一個指令兩種 agent 都能用 | 兩邊做的事不完全一樣（eca 不留備份、沒有 K） |
| 乙 | 不收，返回碼非 0，說請改用 `X agent say /compact`（同 peek 那條的做法） | 不假裝一樣 | 寫腳本的人要分兩種 agent |

理由：peek 不自動轉是因為 peek 的意思是「馬上、不排隊」；compact 本來就是排進去做的。

**不問，AI 取的（做了會報）**

1. 用量鍵 `in`、`out`，照 llm kernel【擬】；別的鍵原樣留在 last 與事件裡，不加總。
2. 用量不進 history 那一則。
3. 指令名 `tokens`；兩行、TAB 分隔、不知道寫 `-`；`-j` 一行 JSON。
4. 事件名 `llm`；秒數的鍵叫 `sec`（跟 L 的流水帳同字）；`tool`、`llm_failed` 也帶。
5. compact 預設留最後 6 則；要換掉的不到 2 則就不做、返回碼 0。
6. 摘要那一則：角色 user、第一行固定英文、多帶 `"summary": true`。
7. 沒有 before_compact、after_compact：要擋，掛 `-b` 在 before_llm、看 `"compact": true`；要知道壓完了，掛 `compacted`。
8. compact 那次 llm 回 3（使用者專區【擬】的擱著）算失敗。
9. 自動壓連續失敗 3 次就 paused（學 goal 的 3）。
10. 備份夾叫 `compacted`，不叫 `compact`（免得 `X/agent/compact` 跟指令的切法撞）。
11. 沒有歸零累計的指令；手動 `history rm／set／summarize` 之後 last 不動（下一次問模型就更新）。
12. agent 不替 llm 加 `--from`；agent 的累計跟 L 的帳不對帳（L 按天、連沒問成的也記）。
13. 版號 v0.1.15、v0.1.16、eca v0.1.1。

## 六、原型改動估計（`proto9/experiments/agent-1207`，只估、沒動）

| 檔／地方 | 動什麼 | 約幾行 |
|---|---|---|
| `agent.py` `EVENTS`、`check_emit` 訊息 | 加 `'llm'` | 2 |
| `agent.py:653～673` 問模型那段 | 計時；讀 `reply['usage']`（只收 in、out 是整數的物件，否則當沒帶）；更新 last、total；`fire('llm', …)`；`llm_failed` 加 `sec` | 20 |
| `agent.py:697～716` `run_tool` | 計時，`tool` 事件加 `sec` | 4 |
| `agent.py` `SAVED` | 多存 `tokens`、`compact`（auto 設定、狀態、次數） | 3 |
| `agent.py` 新子指令 `tokens` | 兩行輸出、`-j` | 20 |
| `agent.py` 新子指令 `compact` | 排進兩步之間（接在 `step()` 檢查 paused 的地方）、找切點（K、配對、未答的話）、組 stdin 問 llm、檢查回覆、抄備份、換一則、status 行、emit 兩個事件、`-n` | 85 |
| `agent.py` `compact auto／check` | 掛與拿掉 hook（照 `goal set／clear` 的寫法）、armed／fired／paused、連續失敗數 | 40 |
| `llm/litellm` | 把上游的 `usage.prompt_tokens／completion_tokens`（與 cached）轉成 `"usage": {"in","out","cached"}` | 8 |
| `fake-llm`、`run.sh` 的 `fakeoai.py` | 可以設定回不回 usage、回多少 | 10 |
| `run.sh` 新測項約 32 個 | tokens：有、沒有、部分沒有、`-j`、再起接著算；`llm` 事件的欄位、emit 發不了；`tool` 有 `sec`；compact：idle 時、一輪中間、已 paused 不 resume、不拆配對、未答的話留著、太短不做、llm 失敗不改、空摘要不改、被 before_llm 擋、備份檔內容、兩個事件、再壓一次吃掉舊摘要、`-n`、同時兩次被拒；auto：到門檻觸發、沒 usage 不觸發、compact 那次不觸發、壓完仍高不重壓、低於後重新武裝、失敗 3 次 paused、off 拿掉 hook | — |

程式合計約 190 行（用量約 50、compact 約 130、小殼與假模型約 18）。只做 v0.1.15 的話約 60 行、測項約 10 個。

## 七、證據不足／風險

1. **使用者對這題沒說過一句設計上的話**，只有「剩下的都得做」。C-B、留原文、`compact auto` 全是 AI 推的；他心裡的可能就是搬移稿的 C-A。
2. **業界那份全憑記憶**。尤其 `in` 含不含快取：OpenAI 的 prompt_tokens 含、Anthropic 的 input_tokens 不含。條文寫「in 是送進去的全部」，這句 llm kernel【擬】沒寫，要兩邊對一次；沒對齊的話 `compact auto` 的門檻在某些模型會低估很多。
3. **compact 自己那次可能就爆窗**：對話已經比模型上限大時，寫摘要那次也問不成，結果是 compact_failed、什麼都沒變。這版沒有對策（只能人手動 `history rm` 或 `summarize`）；門檻設低一點可以避開。
4. **一則超大的工具輸出**壓不掉：它在最後 K 則裡就原樣留著。proto8 的「先把舊工具輸出換成一行佔位」這版沒搬。
5. **摘要的摘要會越來越失真**：之前的摘要每次都被重寫。留原文只能事後查，不能防。
6. **`"summary": true` 是 history 一則的新鍵**：會跟著送給 llm、出現在 `history ls -j`。使用者專區【擬】也在加 `"from"`、`"ids"`；「一則可以多帶哪些鍵、llm 不認得就不理」到現在沒有一條總的條文。
7. **compact 期間的狀態**（idle 變 busy、第二行 compacting）、跟 `ctl cancel`、`ctl stop`、`ask -t` 逾時的交互只推理過，沒在原型上跑。特別是「一輪中間、assistant 剛回了 calls、工具還沒跑」那個點壓，切點規則對不對要測。
8. **notify hook 是排隊的**：`compact check` 到的時候可能已經過了好幾步，讀數是舊的。影響只是晚一點壓；但若 hook 列被別的慢 hook 塞住，自動壓會晚很多。
9. **eca 第 7 題甲**：eca 的 `/compact` 做完沒做完，要靠畫面那邊的 hook 才知道（proto8 上限等 120 秒）；「等它做完才回」做不做得到沒驗。
10. **版號與行號**：UA 行號是 12-07 傍晚讀的，別的線正在改；v0.1.15、v0.1.16 寫進 UA 時要重編。原型行數是讀蒐集稿估的，沒有打開 agent.py 逐行對。
