這夾是「用量與 compact」的調查與擬稿（搬移調查的 I7：一隻 agent 用了多少 token、對話太長怎麼壓），使用者第 178、179 段答完、已定案（執行中的本體 v0.1.22 compact、v0.1.23 用量）；這份是給使用者看的入口：答案、寫進 user-advice 的條文、用起來的樣子、各檔連結。

題目原話：
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」（eca-aos 列的「還缺」裡有「用量與 compact」）
- 第 129 段：「剩下的就一次全派出去吧」

## 使用者第 178、179 段已答完（12-07 晚上在家）

條文已寫進 `proto9/user-advice/20261207-aos呼叫格式.md`：**執行中的本體 v0.1.22**（compact，跟 v0.1.7 的 goal 同一類的語法糖）與 **v0.1.23**（用量），擺在 v0.1.21 後面。全文在下面「條文」。[05](05-對過今晚的決定.md) 的擬稿改了什麼、AI 取的與讀法、照「純語法糖」組不出來的幾處、其他草擬對不上的、程式清單，看 [06-第178到179段定案](06-第178到179段定案.md)。原型、程式都還沒動。

原話：
- 第 178 段（三個大題）：「1.甲，但這要放在跟goal同個版本。2.乙，但提供腳本做語法糖。3.甲，後續有需要再擴充更多功能。」
- 第 179 段（main 問「跟 goal 同個版本」怎麼讀〔甲 開新版、寫明跟 goal 同一類；乙 真的補進 v0.1.7〕與 5 個細節）：「1.那還是開新版吧。剩下五個細節：4.不留。7.不帶。8.不規定，各家自己處理。剩下按推薦」

| 題 | 答案 | 跟推薦一樣嗎 |
|---|---|---|
| 1 compact 做不做成指令 | 做成 `X agent compact [-k K] [指示]`，**開新版**（v0.1.22），照 goal 那版的寫法當語法糖：ctl pause＋問一次自己的 llm＋history summarize＋ctl resume＋emit | 一樣（甲）；「跟goal同個版本」讀成同一類、開新版，舊版不改字 |
| 2 自動壓 | 規範不做；要的人自己掛 hook 或用 timer 叫 `X agent compact`。**出廠附一支掛在 `llm` 事件上的 hook 腳本當語法糖**（不是條文） | **不一樣**（乙，加出廠腳本） |
| 3 agent 自己數用量 | 數：`X agent tokens` 印最近一次與累計，停了再起接著算；這版只做這些，以後有需要再擴充 | 一樣（甲） |
| 4 換掉的原文留不留 | **不留**（照 v0.1.2「換掉的內容不留」），`X/agent/compacted/` 不做 | **不一樣** |
| 5 摘要用哪個模型 | agent 自己的 llm，不加 `--llm` | 一樣 |
| 6 agent 要不要逐筆記帳 | 不記；`llm` 事件帶 `sec`、`usage`，`tool`、`llm_failed` 多帶 `sec` | 一樣 |
| 7 送給 llm 的要不要帶 `"compact": true` | **不帶**；使用者專區不補那一句。人當腦時被 compact 會開一題（寫成提醒） | **不一樣** |
| 8 in 算不算走快取的 | **不規定**，各家自己處理；llm kernel 不補句 | **不一樣** |

另外：
- **照「純語法糖」組不出來的幾處**，照實寫、標成 AI 的讀法（細節在 [06 第四節](06-第178到179段定案.md)）：問 llm 那一下走 agent 自己問模型的路（才發得出 before_llm、llm_failed、llm 事件）；還沒答到的話搬不動，改成「只壓到第一則還沒答到的話之前」；「被改了就不換」是先比再換；做的期間別人叫的 `ctl pause` 會被它 resume 掉。
- agent 自己的事件（before_llm、llm、llm_failed）在寫摘要那次帶 `"compact": true`，是 AI 取的（第 7 題只說送給 llm 的不帶）。
- 擬稿的 `-n`、`compact auto`／`compact check`、`compacted/` 備份夾、事件裡的 `"n"`、`"file"`、`"auto"` 跟著答案拿掉。

答題前的擬稿、方案比較與拍板題在 git 歷史 `0b5ceacd9` 這份 README 與 [05](05-對過今晚的決定.md)（對過今晚決定的版本）。網頁：[`proto9/docs/pages/drafts-1207/usage-compact.html`](../../../../proto9/archive/docs/pages/drafts-1207/usage-compact.html)（還是答題前的版本，還沒改）。

## 條文（已寫進 user-advice）

版號、名字、照純語法糖組不出來那幾處的寫法是 AI 取的，清單在 [06 第三、四節](06-第178到179段定案.md)與 UA「AI 自己加的或改的」最後一項。

```
aos agent規範v0.1.22・執行中的本體（依呼叫格式v0.0.12、proc規範v0.1.5；compact：跟v0.1.7的goal同一類）：
    compact：對話太長時，把前面一大段換成一則摘要。跟goal（v0.1.7）一樣是語法糖：ctl pause（v0.1.1）＋問一次自己的llm（v0.1.3）＋history summarize（v0.1.2）＋ctl resume（v0.1.1），再用emit（v0.1.6）發事件，沒有另外的機制。system不動。
        X agent compact [-k|--keep K] [指示]：壓一次，等做完才回。指示也可以走stdin（同goal set），是給寫摘要的模型看的（例如「檔案路徑與還沒做完的事都要留」）。
        1.停：先ctl pause，停在兩步之間（idle就馬上停；正在一輪中間，等到下一個兩步之間）。停著的期間新來的話照收，做完才收進來（就是pause）。
            叫的時候已經是paused（別人pause住的）：不再pause，做完也不resume，照樣停著。
            做的期間 X agent status 第一行是paused（就是ctl pause）；第二行之後多一行 compacting。
            同時只做一次：已經有一次在做，返回碼非0，stdout用英文說明。
        2.換掉哪一段：最後K則留著（預設6），前面的換成一則摘要。
            不拆開：切的地方落在一則帶calls的assistant與它的tool結果中間，往前移到那則assistant之前。
            還沒答到的話（正在做的這一輪的、v0.1.3停著的、v0.1.15擱著的）不換：要換的那段只到第一則還沒答到的話之前為止。
            之前的摘要落在那段裡的，一起重寫成新的一則。
            要換掉的不到2則：不做，返回碼0，stdout一行 nothing to compact，不發事件；照第5條接著做。
        3.寫摘要：問一次它自己的llm（X agent llm印的那個，帶著llm set記下的參數），照v0.1.3：
                stdin {"system": 它的system, "history": [要換掉的那一段..., 最後一則user：請它寫摘要的英文說明＋指示], "tools": []}
            不帶v0.1.15的 "round"（這不是一輪），也不另加記號：llm看到的就是一次普通的呼叫。最後那則請求不進history。
            這次跟它平常問模型走同一條路：照樣發before_llm（-b擋得下）、llm_failed，事件JSON多帶 "compact": true。
        4.換：照v0.1.2的history summarize，把那一段換成一則 {"role": "user", "text": "(summary of N earlier entries, compacted <時間>)\n<摘要>"}。
            第一行是固定的英文，看得出這是摘要；不另加鍵。時間照proc v0.1.4第5條，寫成 2026-12-07T15:02:11Z。
            換掉的原文不留（v0.1.2「被rm、set、summarize換掉的內容不留」）。
            換之前再讀一次那一段：跟問模型時不一樣（被history rm、set，或ctl cancel拿掉了一輪…），不換，算第6條的失敗。
                這是先比再換：比完到換之間又被改，照v0.1.2「改到一半接不上，自己處理」。
            成功時stdout一行，例如：
                compacted 58 entries into 1, kept 7
        5.接著做：ctl resume，從停住的地方接著做（第1條叫的時候已經是paused的除外）。
            做的期間別人也叫了ctl pause：分不出來（pause不記是誰叫的），照樣resume；要它停著的，等compact回了再pause。
        6.失敗：沒設llm、沒問成（llm回非0都算，3也是）、被before_llm擋下、摘要是空的、回覆帶了calls、history被改了——history一個字不改；返回碼1，原因在stdout（英文）；照第5條接著做原本的事。
            llm回3時不擱著、不發parked（v0.1.15第2條管的是一輪，這次不是一輪）。
            不自動重試（同v0.1.20第1條）：要再壓就再叫一次。掛在llm_failed上叫ctl retry的hook，看到 "compact": true 就別叫（沒有停著的輪，ctl retry會回非0）。
            做到一半碰到ctl stop：這次放棄，history不改；叫的人照v0.1.12第3條拿到 agent stopped。
            叫的人中途斷線：照樣做完，不因此放棄。
        7.compact用emit發兩個事件（同goal，名字不保留）：
                compacted：{"agent", "replaced": 換掉幾則, "kept": 留了幾則}
                compact_failed：{"agent", "reason": 原因}
            沒有before_compact：要擋，掛-b在before_llm，看 "compact": true。
        8.規範不做自動壓：要的人自己掛hook（看用量的，見v0.1.23的llm事件）或用timer（agent規範v0.1.0・timer）去叫 X agent compact。出廠附一支這樣的hook當語法糖；放哪、門檻怎麼帶、怎麼防重複觸發是實作，不在這份條文。
        沒有要存進本體的東西：停了再起時（v0.1.9）沒做完的compact不接著做，history照停時的樣子。
        提醒（不是禁令）：身體是人腦（使用者專區規範v0.1.0）時，寫摘要那次送去的跟平常一樣，人腦分不出來，會開一題給人；brain回3，這次compact馬上算失敗。那一題答了也送不回去（沒有停著的輪），不理它或drop掉就好。

aos agent規範v0.1.23・執行中的本體（依呼叫格式v0.0.12、proc規範v0.1.5；用量）：
    1.llm回覆的 "usage"（v0.1.18、llm kernel規範v0.1.2第1條）：從這版起agent讀它。
        不是物件、或in、out不是0以上的整數，當沒帶，不算錯（這則回覆照樣用）。別的鍵（例如 "cached"）原樣留著、不看。
        in含不含走快取的那部分不規定，各家自己處理；agent照llm回的數用。
        沒帶就是不知道：agent不自己估，不補0。
        用量不放進history的那一則：history ls -j、送給llm的history都跟以前一樣。
    2.agent自己記兩樣：
        last：最近一次問模型的usage，原樣；那一次沒帶就是不知道。v0.1.22的compact寫摘要那一次不算；compact換過對話之後也變成不知道，下一次問模型才又有。
        total：從這隻agent第一次起來到現在，問成了幾次（返回碼0、回覆讀得懂）、其中幾次帶了usage、in與out各加起來多少；compact那幾次也算。別的鍵不加。
        兩樣都存進本體，加進v0.1.9接著用的那一串：停了再起接著算。沒有歸零的指令。
    3.X agent tokens：印兩行。
            last TAB in TAB out
            total TAB 次數 TAB in TAB out
        不知道的寫 -（last不知道；total裡一次usage都沒有）。有幾次沒帶usage，多印第三行 (N calls without usage)。
        last的in大約就是現在這份對話有多大；total是總共花了多少。兩個不要混用。
        -j：印一行JSON {"last": usage原樣或null, "total": {"calls": N, "known": N, "in": N, "out": N}}。
        跟llm kernel規範v0.1.2第3條的 L llm tokens 同一個字，不叫usage（eca的peek usage是另一件事）。
        這版只有最近一次與累計；要看更多（例如按天、按模型）以後再開新版。
    4.內建事件 llm：問完一次模型（返回碼0、回覆讀得懂）就發。事件JSON：{"agent", "sec": 花了幾秒（可以有小數）}；回覆有usage就多帶 "usage": 原樣。
        加進v0.1.5的現有事件；v0.1.6的emit不能發它（同cancelled、started、parked）。
        v0.1.22的compact寫摘要那一次也發，事件JSON多帶 "compact": true（同那版的before_llm、llm_failed）。
        tool（v0.1.17第6條）、llm_failed（v0.1.20第1條）的事件JSON從這版起也多帶 "sec"；llm_failed的exit是null（根本沒叫出去）的不帶。
    5.每一次的紀錄（帳）規範不定，agent不自己記：要留的掛notify hook在llm、tool上自己寫。照proc v0.1.4第8條的建議，不叫log、不放X/log。
        用llm kernel的，L那邊本來就有流水帳（llm kernel規範v0.1.2第2條）。
```

## 用起來的樣子（還沒有實作；輸出是照條文寫的示意，英文字句是 AI 取的）

agent 接 llm kernel（`fast` 是登記過的 preset）：

```
$ X agent llm set /home/u/.aos/k/kernel/procs/2 llm call fast --from /home/u/.aos/k/kernel/procs/3
$ X agent tokens
last	41250	812
total	37	903211	20114
$ X agent compact 檔案路徑與還沒做完的事都要留
compacted 58 entries into 1, kept 7
$ X agent history ls 1-2
1	user	(summary of 58 earlier entries, compacted 2026-12-07T15:02:11Z) The user asked to move the timer code ...
2	user	順便看一下 run.sh 第 40 項為什麼慢
$ X agent tokens
last	-	-
total	38	944902	21377
```

掛在 `llm` 上的 hook 收到（env 的 `AOS_HOOK_EVENT=llm`）：`{"agent": "/home/u/.aos/k/kernel/procs/3", "sec": 8.4, "usage": {"in": 41250, "out": 812, "cached": 39000}}`；寫摘要那一次多 `"compact": true`。`cached` 是那個 llm 自己多帶的鍵，agent 不看；in 含不含它照各家。

自動壓：出廠那支 hook 掛在 `llm` 事件上，看 `usage.in` 到了門檻（`"compact": true` 的那次跳過）就叫 `X agent compact`。腳本叫什麼、放哪、門檻怎麼帶還沒定（實作，見 06 第七節）。也可以不用它，自己用 timer 定時叫 `X agent compact`。

被 compact 時的人腦：身體是人的 agent 被 compact，`aos-user ls` 會多一題「請寫摘要」（送去的沒有記號，分不出來）；那次 compact 已經算失敗，這題答了也送不回去，不理或 drop 掉就好。

## 證據不足

- 業界那份全憑記憶：各家 in 含不含快取、LiteLLM 回的 usage 欄名，要對一次真的回覆。現在條文不規定，換一家時門檻的意思可能跟著變（例如 Anthropic 的 input 不含快取，in 會小很多），出廠那支腳本的門檻要照用的那家設。
- 對話已經比模型上限大時，寫摘要那次自己也問不成，這版沒有對策。一則超大的工具輸出在最後 6 則裡壓不掉。一輪中間很長的那一串工具呼叫，這版也壓不到（還沒答到的話之前才壓）。
- 「純語法糖」那幾處、切點、跟 cancel／stop 的交互只推理過，原型沒改、沒跑。
- 寫摘要的提示詞沒寫進條文；proto8 那份（誰要什麼、做到哪、下一步、檔案路徑、要續守的規則）可以照搬當出廠文字。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | 各系列最高版號；llm、history、事件、pause、goal、eca peek 條文逐字；原型怎麼解析回覆、summarize、事件欄位、litellm 丟掉 usage；今天各擬稿佔的版號與欄位；接點與空白 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | context_wrap（35% 門檻、防重複）、agent-fsm 的 /compact（自己的腦寫摘要、先清工具輸出、原文搬走、before／after_compact）、observed.jsonl、/usage 與 eca peek usage、可帶走與不必帶走的 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | 各家 usage 欄位與坑、「現在多大」與「花了多少」、Claude Code／Codex／Aider／LangChain／Letta／Cline／Gemini 的 compact、失敗模式（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F22、要回答的 11 題、約束 C1～C11、方案 U1～U3、L1～L3、C-A～C-D | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 各方案評估、比較表、推薦 U2＋L1＋C-B、兩小版擬稿、C-A 腳本對照、例子、拍板題初稿 7 題、原型估計 | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 核對 03（補正 K1～K12）、邊緣 E1～E12、條文定稿、原型改動清單、拍板題定稿 7 題 | opus |
| [05-對過今晚的決定](05-對過今晚的決定.md) | 跟今晚已定的條文對過：被答掉或作廢的、對過之後的擬稿、重編的 8 題、拿不準的 | opus |
| [06-第178到179段定案](06-第178到179段定案.md) | 第 178、179 段怎麼定案：逐題答案、05 擬稿改了什麼、AI 取的與讀法、純語法糖組不出來的幾處、跟今晚其他版對過的、其他草擬對不上的、程式清單（含出廠腳本） | opus |
