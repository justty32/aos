這夾是「比佈局常用詞」的調查與擬稿（agent 第 74 段選丙「這版先陽春，常用詞以後另出一版規範」，第 122 段派正規流程去擬，第 129 段「剩下的就一次全派出去吧」），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 74 段（題單頁 A5：比佈局要不要認得「可有可無」「每個成員都合某介面」「不准有多的」「要叫得動」——甲現在就寫進 `.aosm` 指過去的 meta；乙一直保持陽春、做不到的寫入口程式；丙這版先陽春，常用詞以後另出一版規範）：「丙。」
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」（這是六條裡的第五條）
- 第 129 段：「剩下的就一次全派出去吧」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。網頁：[`proto9/docs/pages/drafts-1207/layout-words.html`](../../../../../proto9/docs/pages/drafts-1207/layout-words.html)。

## 結論

1. **四個詞有三個早就有了**，在 schema-check 那邊（JSON Schema 原字）：沒進 `required`＝可有可無；`additionalProperties: false`＝不准有多的；`additionalProperties: {"$ref": …}`＝每個成員都合某介面。缺的是「要叫得動」，還有**資料夾寫的介面**一個都說不出來。這版要補的就是這兩件。
2. **推薦寫法**：介面夾每一層自己的 `.aosm` 多一個鍵 `"layout"`，裡面三個鍵：
   - `"optional": [名字…]` 可有可無。
   - `"others"` 沒點到的成員：不寫＝不管（跟現在一樣）；`false`＝不准有；寫一個介面路徑＝每一個都要合它。
   - `"callable": [名字…]` 要叫得動，`"."` 是對方自己。
3. **意思跟 schema-check 一樣**：「每個成員」只管沒點到的；schema-check 也補一個 `".aos": {"callable": true}`，兩邊同一個詞。
4. **「要叫得動」只看、不叫**：照呼叫格式第 4 條的定義（可執行檔、sock，或資料夾有 `.exec`、`.sock`、`.in`＋`.out`），所以不會碰到還沒定的「檢查時准做哪些呼叫」，`--run=no` 也判得出。
5. **沒寫 `"layout"` 的介面，判法跟現在一模一樣。** 唯一會變的是介面這邊的 `.aosm` 壞了：從只提醒變成回 2（不然寫錯字會讓「不准有多的」默默消失）。現有 6 份 `.aosm` 都是好的。
6. **layout-check（第 9 條）可以用這些詞寫出來**：`$AOS_HOME/iface/root/.aosm` 一份名單就是第 9 條的正本，layout-check 變成十幾行的殼。詞說不出的（`X/<領域>.sock` 那種寫法、連結、往 `kernel/procs/<id>` 裡查）用兩支十幾行的檢查程式補。順便補上現在漏的 `status`、`ctl`、`cwd`。
7. **改動量**：條文約 35 行（介面通用規範新版）；原型約 300 行，新開一支 `py/iface_layout.py` 守住每檔 300 行。

## 擬稿（全部【擬】；版號是 AI 取的：「檢查時呼叫」那條線擬了 v0.2，這份取 v0.3，進正本時照當時順序重排）

```
aos介面通用規範v0.3（依呼叫格式v0.0.11；同前一版，比佈局多認幾個常用詞）【擬】：
    5.（規則5照舊，再加：）
      比佈局時，介面夾A每一層資料夾自己的 .aosm 可以有一個鍵 "layout"（物件），只管這一層，不往下傳；子夾要用就寫在子夾自己的 .aosm。
      沒寫 "layout" 的那一層照舊：A有的target必須有，A沒有的不管。
      "layout" 認三個鍵；名單裡寫的都是target那邊的名字（A的 .aosmi 對到 ".aosm"）：
        a."optional": [名字…]　可有可無：列到的，target缺了不算不合；有，就照A的那一格判。
            可以列A這層沒有的名字：准有，是檔是夾都行，裡面不管。
        b."others": true／false／"<介面路徑>"　沒被點到的成員：
            沒寫或true＝不管；false＝不准有；介面路徑＝每一個都要合那個介面（照規則1～5判 target/<成員>）。
            被點到＝A這層有同名的格，或列在 "optional"、"callable"。target的 .aosm 永遠不算。
            介面路徑：絕對路徑照用；$AOS_HOME/ 開頭換成環境變數；其餘從這份 .aosm 所在的資料夾算。
        c."callable": [名字…]　要叫得動：列到的名字target要在，而且照呼叫格式第4條叫得動：
            可執行檔或sock；或資料夾裡有可執行的 .exec、sock的 .sock、或 .in 與 .out（兩個都是FIFO）；或旁邊有 <名字>.sock、<名字>.in 與 <名字>.out。
            只看型態與執行權，不執行、不連線、不寫入；可讀檔＝印出內容不算。
            "." 是target這一夾自己。讓它叫得動的那幾個名字（.exec、.sock、.in、.out、<名字>.sock…）都算被點到。
            A這層也有那一格時，兩邊都要過。
            「真的叫一次看看」這版不認，等檢查時准做哪些呼叫那版定了再說。
      先判完這一層「缺的、種類不對的、不准有的、叫不動的」，全部列出；都沒有，才跑檢查程式與 "others" 的介面。
      帶入口的資料夾只跑入口，它的 "layout" 不生效（提醒一行）。
      只讀介面這邊的 .aosm；target的 .aosm 寫什麼都不影響判斷。
      不合的原因一行一個，句型同schema-check：
        T/x: missing
        T/x: not allowed (not in the interface)
        T/x: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)
      介面寫錯，答 error:、返回碼2：
        介面這邊的 .aosm 不是JSON物件（v0.1只提醒，這版起回2）；"layout" 不是物件，或有不認得的鍵；
        名單不是字串陣列、名字空的、含 /、是 ..、重複；"." 寫在 "optional"；"others" 不是true、false、字串；介面路徑不在。
      "layout" 是 .aosm 裡唯一會改變判斷結果的鍵；其他鍵照舊只讀、只列。
    iface-ls：多 optional、others、callable 三個字；A的格又列在 "optional" 時說明最後加 (optional)；寫錯的標 WRONG。
    schema-check：".aos" 多一個 "callable": true（這一層的物件要叫得動，判法、訊息同上）；其餘三個詞照舊用JSON Schema原字（不進required、additionalProperties: false、additionalProperties: {"$ref": …}）。
```

例子：一個介面夾 A，`A/.aosm` 寫

```json
{"description": "…", "layout": {"optional": ["log"], "others": false, "callable": ["."]}}
```

A 裡另有說明檔 `state`、`log`。拿它量 target T：T 有可執行的 `.exec`、有檔 `state`、沒有 `log`、多一個 `notes.txt` → 不合，stdout 一行 `T/notes.txt: not allowed (not in the interface)`。拿掉 `notes.txt` 就合（`log` 可以缺；`.exec` 是 `"."` 點到的；T 的 `.aosm` 不算多的）。

### layout-check（呼叫格式第 9 條）用這些詞寫

```
$AOS_HOME/iface/root/
    .aosm         {"description": "call format rule 9: what may sit at the top level of a root",
                   "layout": {"optional": [".sock", ".in", ".out", ".exec", ".iface",
                                           "state", "status", "log", "src", "ctl", "cwd", "kernel"],
                              "others": "$AOS_HOME/iface/root-member"}}
    kernel        檢查程式（約12行）：T/kernel/procs 是資料夾時，對裡面每個真的資料夾（不是連結）跑 iface-check $AOS_HOME/iface/root
$AOS_HOME/iface/root-member   檢查程式（約12行）：真的資料夾＝領域，合；<領域>.sock／.in／.out 合；其餘（檔、連結）印一行
layout-check ROOT…   根基本身是檔算合；其餘 iface-check $AOS_HOME/iface/root ROOT
```

詞說不出、要靠檢查程式的：`X/<領域>.sock` 那種寫法（領域名字不固定）、連結算不算（第 9 條沒寫，原型與「檢查時呼叫」那條線都當檔看，照舊）、「`kernel/procs` 是資料夾才往裡看、連結不查」、整棵樹的規則（log 草稿的「頂層以外不准有 `log`」）、名字的樣式（`.` 開頭不算、`NAME.json` 配對）。

## 方案比較

**寫在哪（第 1 題）**

| 方案 | 資料夾介面說得出嗎 | 多的檔 | 跟你的話 | 條文 | 原型 |
|---|---|---|---|---|---|
| **A `.aosm` 的 `"layout"` 鍵（推薦）** | 說得出 | 無 | 合 12-06「在aosm中做更進一步的詳細設定」、第 57 段「通用於很多領域，值得放在aosm」；跟 12-07「不管零散的東西」有出入（只佔一個鍵） | 約 35 行 | 約 300 行 |
| B 寫在 meta（`.aosm` 指過去） | 說得出 | 每個用詞的子夾多一個 | 合 12-07「只指路」；但 meta 還沒定、第 8 條說「目前還不需要」 | ＋meta 那幾條 | ＋約 30 行 |
| C 名字上加記號（`log?`、`*`） | 說得出 | 無 | 違反「保留字只有 `.aosm`」，會撞真名字 | — | — |
| D 只用 schema-check | 說不出 | 無 | 等於當時 A5 的乙 | 2 行 | 約 10 行 |

**可有可無（第 2 題）**

| | `"optional"` 列例外（推薦） | `"required"` 列必須的（12-05 第 39 段選的） |
|---|---|---|
| 沒寫 | 全部必須有 | 全部必須有 |
| 寫了 | 列到的可以缺 | 只有列到的必須有，其他全變可以缺 |
| 介面夾事後多放一格 | 新的那格必須有 | 忘了補名單就安靜變鬆 |
| 點到介面夾放不進的名字（`.exec`、檔或夾都行的 `ctl`） | 同一個名單 | 要再多一個詞 |
| 跟 JSON Schema | 意思同、字不同 | 字也同 |

**其餘三題**：「每個成員」只管沒點到的（推薦，同 schema-check）vs 點到的也要合（TypeScript）；「叫得動」只看不叫（推薦）vs 真的叫一次；layout-check 變薄（推薦）vs 兩份同步 vs 不相干。

## 拍板題（5 題）

「第 N 段」指你這次回答的段號。在終端說「比佈局第 1 題 甲」這樣就好，沒意見可以說「照推薦」。

**第 1 題　這幾個詞寫在哪**
- 甲【推薦】介面夾每一層自己的 `.aosm`，收在一個鍵 `"layout"`。介面這邊的 `.aosm` 壞了從提醒變成回 2；不用等 meta。
- 乙　`.aosm` 只寫 `"layout": "<檔路徑>"` 指過去，詞寫在那個檔（meta）。`.aosm` 維持只指路；每個用詞的子夾多一個檔，檔名、放哪要再定。
- 丙　資料夾介面不學，要用就在那一格放 schema-check 的 JSON。零新條文；資料夾介面照舊說不出、看不穿。

理由：任何資料夾都能拿來當介面，「拿去比時怎麼讀這一夾」不屬於哪個領域，照第 57 段的標準算通用；只佔一個鍵，跟 `"lookup"` 同類。

**第 2 題　可有可無怎麼寫（12-05 第 39 段你選過「照抄 required」）**
- 甲【推薦，跟那次不同】`"optional"` 列例外：沒列的照舊必須有；同一個名單也能點到介面夾放不進去的名字。
- 乙【維持那次】`"required"` 列必須的，寫了之後沒列的全變可有可無；字跟 JSON Schema 一樣；要再加一個名單點放不進去的名字；多放一格忘了補會安靜變鬆。

理由：那次之後入口搬到 `A/.iface`、`A/.exec`，這兩個名字放不進介面夾；第 9 條又有檔或夾都行的名字。甲出錯時會報 missing，乙出錯時沒人知道。

**第 3 題　「每個成員都合某介面」管不管有點到的成員**
- 甲【推薦】只管沒點到的（JSON Schema、schema-check 現在的讀法）。一層裡可以同時有固定成員與名冊；第 9 條寫得出。
- 乙　點到的也要合（TypeScript 的讀法）。一層只能放同一種東西；第 9 條寫不出。

**第 4 題　「要叫得動」怎麼判**
- 甲【推薦】只看得到的：可執行檔、sock，或資料夾有 `.exec`、`.sock`、`.in`＋`.out`（呼叫格式第 4 條）；不去叫。`--run=no` 也判得出；`.sock` 檔還在、程式已死時會判成叫得動（活不活著是 proc 的 `state` 在答）。
- 乙　真的叫一次。判得準；會動到對方，要等「檢查時准做哪些呼叫」那版先定。

**第 5 題　layout-check 跟這些詞的關係**
- 甲【推薦】`$AOS_HOME/iface/root/` 是第 9 條的正本，layout-check 只替每個根基跑一次 iface-check。以後頂層多名字只改一行名單；順便補上 `status`、`ctl`、`cwd`、`X/<領域>.sock`；連結照舊算違規、add 進來的照舊不查；layout-check 要有 iface-check 才能跑。
- 乙　layout-check 照舊自己判，`iface/root/` 只當說明。兩份要人工同步（現在的程式已經漏了三個名字）。
- 丙　兩邊不相干，這版不寫 `iface/root/`。新詞沒有第一個真用戶。

**不問，AI 取的（做了會報）**：
- 鍵名 `"layout"`、`"optional"`、`"others"`、`"callable"`，`"."`＝這一夾自己；「不准多」與「每個都合」合成 `"others"`（值照 JSON Schema 的 `additionalProperties`）。
- 名單寫 target 那邊的名字、只管一層；target 的 `.aosm` 永遠不算多的；`callable` 帶進來的 `.exec`、`.sock`、`<名字>.sock` 等算被點到。
- 介面路徑：絕對、`$AOS_HOME/` 開頭、其餘相對於 `.aosm` 所在的夾。
- 三句英文訊息；寫錯一律回 2；帶入口的夾 `"layout"` 不生效、只提醒；繞圈時同一對不再進去、深度 64。
- `iface/root`、`iface/root-member` 兩個名字；`root-member` 照舊把連結當檔看。
- 版號 v0.3、條文寫「同前一版」。

全部細節見 [04-細化](04-細化.md) 第三、六節。

## 證據不足

- 你對這題只說過「丙。」。你當時沒選題單篩改過的甲（寫在 meta），也沒說為什麼；第 1 題就是在問這個。
- 第 2 題推薦偏離你 12-05 的選擇，理由是那之後才出現的事實；你看重「字跟 JSON Schema 一樣」的話，乙也做得出。
- 業界那份全憑記憶，沒上網查。只拿了大方向：預設開放、「多的」要定義成「沒被點到的」、不認得的詞不能默默放行。
- 原型沒改、例子都沒跑過；行數是讀程式估的。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | iface.md 規則 4、5、`.aosm`、`.aosmi`、iface-check、schema-check 逐字；呼叫格式第 4、8、9 條；iface_lib／iface-check 怎麼比佈局、掛點在哪；iface-dir-1206 的例子；layout-check 全部邏輯與缺口；同日草稿 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | 你的原話（12-05 第 8、9、39 段，12-06 加 i、`.aosm`，12-07 第 57、73～76、94、103、104 段）；題單頁 A5 原題；fable／Argon／Neon 12-06 的報告；12-04「拆成另一個介面」的舊做法 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | JSON Schema、TypeScript、CUE、Nix、mtree、OCI、`command -v`、Go／Python 的「叫得動」（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F18、要回答的 8 個問題、約束、方案空間 | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估與比較表、條文擬稿、layout-check 用詞寫一遍與「說不出的」表、四個例子、拍板題初稿、原型改動估計 | fable |
| [04-細化](04-細化.md) | 核對 03（K1～K10：連結那條跟檢查時呼叫線對齊、版號、`.exec` 的洞順手補上…）、邊緣 E1～E10、條文定稿、拍板題定稿 5 題 | opus |
