這檔是「比佈局常用詞」調查的 fable 設計稿：各方案評估與比較表、推薦與次佳、條文擬稿、layout-check 用新詞怎麼寫、例子、拍板題初稿、原型要改哪裡。

依據：[02-匯總](02-匯總.md)（F1～F18、Q1～Q8）、三份蒐集、iface.md＝`proto9/spec/iface.md`、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`、`proto9/experiments/agent-1207/layout-check`。全部是推薦與【擬】，沒有一條已定；沒有改任何別的檔，原型沒動、下面的例子都沒跑過。

## 一、先結論

1. **寫在哪**：介面夾每一層自己的 `.aosm`，收在一個鍵 `"layout"` 裡（推薦）。次佳：`.aosm` 只指路，詞寫在 meta。
2. **四個詞變成三個鍵**：`"optional"`（可有可無）、`"others"`（沒點到的成員怎麼辦：不管／不准有／每個都合某介面）、`"callable"`（要叫得動）。「不准有多的」與「每個成員都合某介面」是同一個鍵的兩種值，意思照 JSON Schema 的 `additionalProperties`。
3. **可有可無用 `optional` 列例外**，這跟使用者 12-05 第 39 段選的「照抄 `required`」不一樣。理由在第二節 Q2，要他重新拍板（拍板題 2），他維持 `required` 也做得出來。
4. **「每個成員」只管沒點到的**（JSON Schema 讀法）。
5. **「要叫得動」只看得到的東西判**（照呼叫格式第 4 條的型態），不去叫對方，`--run=no` 照樣判。
6. **layout-check 變薄**：`$AOS_HOME/iface/root/` 是第 9 條的正本，頂層那一句用詞就寫完；詞說不出的三件事（`X/<領域>.sock` 寫法、kernel 留著的 proc 要往裡查、加進來的連結不查）各用一支十幾行的檢查程式補。
7. 沒寫 `"layout"` 的介面夾，判法跟 v0.1 一模一樣。唯一會讓舊介面變的是「介面夾的 `.aosm` 壞了」：從提醒改成回 2（拍板題 1 的後果）。

## 二、方案評估

### Q1　詞寫在哪

| 方案 | 資料夾介面說得出嗎 | 新檔、新格式 | 跟使用者的話合不合 | 條文 | 原型 |
|---|---|---|---|---|---|
| **A `.aosm` 的 `"layout"` 鍵** | 說得出 | 無（一個鍵） | 合 12-06「在aosm中做更進一步的詳細設定」、第 57 段「通用於很多領域，值得放在aosm」；跟 12-07「不管零散的東西」有出入 | 約 30 行 | 約 150 行 |
| B meta | 說得出 | 每個要用詞的子夾多一個檔；meta 的鍵名、格式、放哪都要先定 | 合 12-07「只指路」與呼叫格式第 8 條；但第 8 條自己說「目前還不需要meta」 | 約 30 行＋meta 那幾條 | 約 180 行 |
| C 名字上加記號 | 說得出 | 無 | 違反「保留字只有 `.aosm`」，還會撞真名字 | — | — |
| D 只用 schema-check | 說不出（那一格放 `.iface`） | 無 | 等於 A5 的乙，他沒選 | 2 行 | 約 10 行 |

- 推 A 的理由：
  - 任何資料夾都能拿來當介面，「這一夾拿去比的時候怎麼讀」不屬於哪一個領域，照第 57 段的標準算通用。
  - 只佔一個鍵，`.aosm` 沒有變零散；`"lookup"` 也是同一種「怎麼讀這一夾」的設定，已經放在 `.aosm`。
  - 介面夾的子夾很多只有一兩個成員，B 要每個子夾多一個檔，介面會比它描述的東西還囉唆。
- A 的代價（要說清楚）：iface.md §4.6 第 2 條「它不改變任何判斷結果」要改成「除了 `"layout"` 這一個鍵」；第 3 條「壞了只提醒」要改成介面這邊壞了回 2（不然壞掉的 `.aosm` 會讓「不准有多的」默默消失，答成合）。
- 次佳 B：如果他認定這些詞是「零散的」，就 `.aosm` 寫 `"layout": "<檔路徑>"`（字串＝去那個檔讀），檔的內容跟 A 的物件一樣。條文只多一句，可以兩種都收（物件＝直接寫、字串＝指過去）。
- D 不採，但 schema-check 要補 `callable`（第三節最後），兩邊同一個詞同一個意思。

### Q2　可有可無：`optional`（a）還是 `required`（b）

| | a `"optional": [名字…]` | b `"required": [名字…]`（12-05 第 39 段選的） |
|---|---|---|
| 沒寫 | 全部必須有（v0.1） | 全部必須有（v0.1） |
| 寫了 | 列到的可以缺，其他照舊 | 只有列到的必須有，**其他全部變成可以缺** |
| 介面夾事後多放一個成員 | 新成員必須有（預設） | 忘了補進名單就默默變成可有可無 |
| A 裡放不進去的名字（`.exec`、`.iface`，或「檔或夾都行」的 `ctl`） | 同一個名單就能列：准有、長相不管 | 要再多一個詞（例如 `"known"`）才點得到 |
| 全部可有可無的夾（第 9 條的頂層） | 名字全列一次 | `"required": []` 一句，但名字還是要在 `"known"` 列一次 |
| 跟 JSON Schema | 意思一樣（不進 required），字不一樣 | 字一樣 |
| 跟 schema-check | schema-check 用 `all_required` 補，本來就不是原樣 | 同左 |

- 推 a，誠實說這是**偏離他 12-05 的選擇**。偏離的理由有三個，第一個是那時還沒有的事實：
  1. 12-06、12-07 之後入口搬到 `A/.iface`、`A/.exec`，這兩個名字在介面夾裡放不進去（F4）；第 9 條又有「檔或夾都行」的名字。所以一定需要「點到一個 A 裡沒有的名字」的寫法。a 用同一個名單就做到，b 得多一個詞。
  2. 他一貫的話是「預設必須有，可有可無是例外」（12-05 第 1、9 段）。a 是把例外一個一個寫出來；b 是寫了一個詞之後整層的預設反過來。
  3. b 的失誤是安靜的（多放一個成員、忘了補名單、檢查變鬆、沒有人知道）；a 的失誤是吵的（忘了列、對方缺了就報 `missing`）。
- 留在 b 的理由也成立：他選過；字跟 JSON Schema 完全一樣，AI 不用記兩套。所以這題要拍板，不是 AI 自己改。
- 兩個都收不採：同一件事兩種寫法，而且同時寫時誰贏又要一條。

### Q3　每個成員都合：只管沒點到的，還是點到的也要合

- **只管沒點到的（推薦）**：跟 schema-check 的 `additionalProperties` 同義；第 9 條寫得出（`state` 是檔、領域是夾，兩種東西住同一層）。
- 點到的也要合（TypeScript 讀法）：第 9 條寫不出；`kernel-demo/procs` 這種純名冊兩種讀法結果一樣，沒有哪個現成例子需要它。
- 「點到」的定義照業界的教訓寫寬一點：A 這層的節點、`optional` 列的、`callable` 列的、都算；只看這一層。

### Q5　要叫得動：看得到就算（甲），還是真的叫一次（乙）

| | 甲 靜態 | 乙 動態 |
|---|---|---|
| 判法 | 可執行檔；或資料夾有可執行的 `.exec`、是 socket 的 `.sock`、兩個都是 FIFO 的 `.in`＋`.out` | 真的連上或執行 |
| 會動到對方 | 不會 | 會（撞 A4「檢查時准做哪些呼叫」，還沒定） |
| `--run=no` | 照樣判 | 只能跳過 |
| 判錯的情形 | `.sock` 檔還在、後面的程式已經死了，會判成叫得動 | 對方正忙、逾時，會判成叫不動 |
| 跟 schema-check「不開、不執行」 | 合 | 不合 |

- 推甲。「看起來叫得動」跟「現在活著」是兩件事，後者是 proc 規範的 `state` 在答的，不該塞進佈局。
- 乙等「檢查時呼叫」那版定了哪些呼叫是唯讀的，再開一個值（例如 `"callable-live"`），這版不留位置。

### Q7　layout-check

- **甲 變薄（推薦）**：`$AOS_HOME/iface/root/` 是正本，layout-check 只做「每個根基跑一次 `iface-check`」。以後 log、mail、使用者專區的規範讓第 9 條多名字時，改的是 `.aosm` 裡的名單，不是程式。
- 乙 程式自己判、介面當說明：兩份要同步，現在的程式已經漏 `status`、`ctl`、`cwd`（F13），就是兩份的下場。
- 丙 不相干：新詞沒有真實用戶。
- 次佳是乙：如果他不想讓 layout-check 依賴 iface-check（例如 kernel 以後要在沒有 `$AOS_HOME/bin` 的地方自己查）。

## 三、條文擬稿【擬】

版號是 AI 取的：「檢查時呼叫」那條線擬了 v0.2，A6（依格式自動配）也可能要號；進正本時照順序重排。只寫跟 v0.1 規則 5、§4.6 不同的地方。

    aos介面通用規範v0.3（依呼叫格式v0.0.11；同v0.1，比佈局多認幾個常用詞）【擬】：
        5.（v0.1的規則5照舊，再加：）
          比佈局時，介面夾A每一層資料夾自己的 .aosm 可以有一個鍵 "layout"，值是物件，只管這一層，不往下傳；子夾要用就寫在子夾自己的 .aosm。
          沒寫 "layout" 的那一層，照v0.1：A有的target必須有，A沒有的不管。
          "layout" 裡認三個鍵，名單裡寫的都是target那邊的名字：
            a."optional": [名字…]　可有可無。
                列到的名字，target缺了不算不合；有，就照A的那一格判（A那格是資料夾就往下比、是檢查程式就跑）。缺了，那一格底下的東西全部不判。
                可以列A這層沒有的名字：意思是「准有，是檔是夾都行，裡面不管」。
            b."others": true／false／"<介面路徑>"　沒被點到的成員怎麼辦。
                沒寫或true：不管（v0.1）。
                false：不准有。
                字串：每一個都要合那個介面，等於對每一個跑一次「拿這個介面判 target/<成員>」，規則1～5照順序。
                「被點到」＝A這層有這個節點，或列在 "optional"，或列在 "callable"。
                target的 .aosm 永遠不算多的；A有 .aosmi 時照§4.7判它。
                只看target這一層的名字，連結照著走，不往下。
            c."callable": [名字…]　要叫得動。
                列到的名字，target那邊要在，而且照呼叫格式第4條叫得動：
                  是可執行檔；
                  或是資料夾，裡面有可執行的 .exec、或是socket的 .sock、或都是FIFO的 .in 與 .out；
                  或旁邊有 <名字>.sock（是socket）、或 <名字>.in 與 <名字>.out（都是FIFO）。
                只看型態與執行權，連結照著走；不執行、不連線、不寫入。所以 --run=no 照樣判。
                「可讀檔＝印出內容」不算叫得動（第4條自己說那是「叫不動的普通檔」）。
                "." 表示target這一夾自己。此時讓它叫得動的 .exec、.sock、.in、.out 都算被點到。
                名字列進來時，旁邊的 <名字>.sock、<名字>.in、<名字>.out 也算被點到。
                可以列A這層沒有的名字：必須在、必須叫得動，是檔是夾都行。
                A這層有那個節點時，兩邊都要過（種類照A、再加叫得動）。
          三個鍵一起用時：
            同一個名字又在 "optional" 又在 "callable"：缺了不算不合，有就要叫得動。
            這一層先判完「缺的、種類不對的、不准有的、叫不動的」，全部列出來；都沒有，才跑檢查程式與 "others" 指的介面（順序同v0.1：先比佈局、再逐節點）。
            --run=no：三個鍵裡看得到就判得出的照判；"others" 指的介面要執行才判得了時，照v0.1跳過、印一行提醒、當作過。
          帶入口的資料夾（有 .iface 或 .exec）只跑入口（規則4），它的 "layout" 不生效：iface-check 印一行提醒，iface-ls 標 skip。
            要入口與詞一起用，就在入口程式裡自己叫 iface-check（v0.1就這樣）。
          介面那一格是檢查程式（v0.1的例外）時：列在 "optional" 而target缺了，檢查程式不跑、算過；列在 "callable"，先看叫不叫得動、再跑檢查程式。
          "others" 的介面路徑：絕對路徑照用；$AOS_HOME/ 開頭的換成環境變數；其餘從這份 .aosm 所在的資料夾算。
            那個介面可以是任何一種通用介面（檢查程式、資料夾、帶入口的資料夾）。
            繞回來時（"others" 指回自己的上層，target那邊又有連結繞圈）：同一對「介面、target」（都取真實路徑）正在判就不再進去，當作過；深度超過64層答 error。
          只讀介面這邊的 .aosm。target的 .aosm 裡寫什麼 "layout"，這次判斷不看：被檢查的不能自己放寬檢查。
          不合的原因，一行一個，句型同schema-check：
            T/x: missing
            T/x: not allowed (not in the interface)
            T/x: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)
            "others" 指的介面不合時，它印的原因原樣接上；它什麼都沒印，補一行 T/x: does not fit <介面路徑>
          介面寫錯（答 error: iface-check: <介面那邊的路徑>/.aosm: …，返回碼2）：
            介面這邊的 .aosm 不是JSON、不是物件（改v0.1 §4.6第3條；target的 .aosm 壞了照舊不管）。
            "layout" 不是物件；裡面有不認得的鍵（寫錯字不能當成沒寫）。
            "optional"、"callable" 不是字串陣列；名字是空的、含 /、是 ..；"." 出現在 "optional"；同一個名單裡重複。
            "others" 不是true、false、字串；字串指的路徑不在。
          .aosm 的其他鍵照v0.1：不認得的原樣保留，不報錯。"layout" 是 .aosm 裡唯一會改變判斷結果的鍵（改v0.1 §4.6第2條）。
        iface-ls 多三個字（不執行、不要target，照舊）：
            optional　例：state  optional  T/state may be absent; any kind (not a node here)
            others　　例：*  others  every other member of T/ must fit /…/iface/domain　或　*  others  no other member of T/ is allowed
            callable　例：ctl  callable  T/ctl must be callable (call format rule 4; looked at, never run)
          A的節點又列在 "optional" 時，那一行說明最後加 (optional)。寫錯的標 WRONG，返回碼2。
        schema-check 補一個key（同一個詞、同一個判法、同一句訊息）：
            ".aos": {"callable": true}　這一層的物件要照呼叫格式第4條叫得動；只看型態與執行權，照舊不開、不執行。
            其餘三個詞照舊用JSON Schema原字：不進 required、additionalProperties: false、additionalProperties: {"$ref": …}。

對照（寫進說明，不是條文）：`optional`＝不進 `required`；`others: false`＝`additionalProperties: false`；`others: "<介面>"`＝`additionalProperties: {"$ref": …}`；`callable`＝`".aos": {"callable": true}`。

## 四、layout-check 用新詞寫一遍

第 9 條（v0.0.10）要的是：頂層只准 12 個名字，一個都不強迫要有；其餘每個都要是領域；kernel 留著的 proc 也各自是根基，要往裡查。

    $AOS_HOME/iface/root/                【擬】
        .aosm          下面那份JSON
        kernel         檢查程式（可執行檔，約12行）：T/kernel/procs 是資料夾時，對裡面每個真的資料夾（不是連結）跑 iface-check $AOS_HOME/iface/root；其餘一律 ok
    $AOS_HOME/iface/root-member          檢查程式（約12行）：對方是資料夾 → ok；名字是 <領域>.sock 而且是socket、或 <領域>.in／.out 而且是FIFO → ok；其餘印一行原因

`iface/root/.aosm`：

```json
{"description": "call format v0.0.10 rule 9: what may sit at the top level of a root",
 "layout": {
   "optional": [".sock", ".in", ".out", ".exec", ".iface",
                "state", "status", "log", "src", "ctl", "cwd", "kernel"],
   "others": "$AOS_HOME/iface/root-member"}}
```

- `.aosm` 不用列（永遠不算多的），所以名單是 11 個＋`kernel`（`kernel` 是 A 的節點，列進來表示沒有 kernel 領域也合）。
- `layout-check ROOT…` 剩約 12 行：根基不在回 2；根基本身是檔（可執行檔、socket）沒有頂層，算合；其餘 `iface-check $AOS_HOME/iface/root ROOT`，把原因接起來。
- 不合時的樣子：`X/notes.txt: a file at the top level; move it into X/<domain>/`（root-member 印的）、`X/kernel/procs/p3/tmp: …`（kernel 那支轉出來的）。
- 以後 log 規範、mail、使用者專區讓頂層多名字：改 `"optional"` 那一行。

**詞說不出的地方（老實列）**

| 說不出的 | 為什麼 | 怎麼補 |
|---|---|---|
| `X/<領域>.sock`、`.in`、`.out` 是 `X/<領域>/.sock` 的另一種寫法 | `callable` 只替「點到的名字」認這種寫法；領域的名字不固定，沒被點到。也不能一律把 `*.out` 當成別人的一部分（`a.out` 是常見的真檔名） | `others` 指一支小檢查程式（root-member） |
| 是連結還是真的資料夾 | 比佈局一律照連結走（v0.1 §4.5 第 3 條） | 第 9 條其實沒說連結不行，那是原型自己加的；建議拿掉。要留就寫在 root-member 裡 |
| 往 `X/kernel/procs/<id>` 裡查，而且加進來的（連結）不查 | 純用詞可以寫成 `kernel/procs/.aosm` 的 `"others": "$AOS_HOME/iface/root"`，但那樣連結也會查，而且 `procs` 不是資料夾時會報種類不對 | 介面那一格放檢查程式（`iface/root/kernel`），不比檔夾（v0.1 的例外） |
| 「是資料夾才往裡看，是檔就算了」 | 詞只有「必須是這樣」，沒有「如果」 | 同上，檢查程式 |
| 「檔或夾都行」的 `ctl`、`cwd`、`src` | **說得出**：只列在 `optional`、A 裡不放節點。說不出的是「是夾的話裡面要長怎樣」 | 需要時那一格放檢查程式 |
| 根基本身是檔 | 介面夾對到檔一定是種類不對 | layout-check 那 12 行先擋掉 |
| 整棵樹的規則（log 規範草稿的「頂層以外不准有叫 `log` 的」） | 三個鍵都只管一層 | 檢查程式 |
| 名字的樣式（`.` 開頭不算、`NAME.json` 配對） | 這版沒有樣式這個詞（JSON Schema 的 `patternProperties`） | `others` 指檢查程式；真的常用再開一版 |
| 寫到一半的暫存檔短暫出現在頂層（洞 96） | 不是詞的問題 | 條文寫明暫存檔不准放頂層 |

## 五、其他例子（都沒跑過，路徑照 `experiments/iface-dir-1206/iface/`）

**1. kernel-demo 的名冊：每個成員都合 proc**。現在 `kernel-demo/procs/.iface` 是一份 schema-check JSON 的入口（約 400 字），改成 `kernel-demo/procs/.aosm`：

```json
{"description": "T/procs: every member fits proc-demo", "layout": {"others": "../../proc-demo"}}
```

`procs/` 沒有入口了，是一般的佈局節點，`iface-ls` 看得穿。不合時印 proc-demo 那邊的原因（`T/procs/p3/state: missing`）。

**2. agent-src-layout：原始碼夾自己要叫得動**。README「對不上的三處」裡 `Snoexec`（沒有 `.exec`）、`Snox`（`.exec` 不能執行）現在量回 0。`agent-src-layout/.aosm`：

```json
{"layout": {"callable": [".", "llm"]}}
```

兩個都會變成回 1：`S: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)`。`llm` 那個只為了說「可執行」的葉子可以拿掉（留著也行，兩邊都要過）。`tools/` 照舊是 A 的節點。

**3. proc-test：`ctl` 要叫得動，檔或夾都行**。proc v0.1.2 的 `ctl` 可以擺成檔或夾。`proc-test/.aosm` 寫 `{"layout": {"callable": ["ctl"]}}`，介面夾裡不放 `ctl` 節點（放了就會比檔夾）；`state` 留著當描述葉子（必須有、是檔）。對方 `ctl` 是可執行檔、是帶 `.exec` 的夾、或只有 `ctl.sock`，都合。要真的叫 `ctl` 試試，還是放檢查程式（現在的做法），兩種可以並存。

**4. 一支工具的夾：不准有多的**（示意，不是提議 tooldef 規範要這麼嚴）。介面夾 `tooldef-strict/` 放一個描述葉子 `tooldef.json`，`.aosm`：

```json
{"layout": {"callable": ["."], "others": false}}
```

對方有 `tooldef.json`、有 `.exec`（因為 `"."` 而算被點到）就合；多放一個 `notes.txt`：`T/notes.txt: not allowed (not in the interface)`。工具包夾「每支都合」則是 `{"layout": {"others": "$AOS_HOME/iface/tooldef"}}`；現在 `iface/tools` 那支程式裡的「`.` 開頭不算、`NAME.json` 配對」是名字樣式，詞說不出，那支程式要留。

## 六、拍板題初稿

**題 1　這幾個詞寫在哪？**
- 甲（推薦）：介面夾每一層自己的 `.aosm`，收在一個鍵 `"layout"`。後果：`.aosm` 多一個會改判斷結果的鍵；介面夾的 `.aosm` 壞了從「提醒」變成「回 2」；不用等 meta。
- 乙：`.aosm` 只寫 `"layout": "<檔路徑>"` 指過去，詞寫在那個檔。後果：`.aosm` 維持只指路；每個要用詞的子夾多一個檔；那個檔叫什麼、放哪要再定。
- 丙：資料夾不學這些詞，要用就在那一格放 schema-check 的 JSON。後果：零新條文；資料夾介面照舊說不出，`iface-ls` 看不穿。

**題 2　可有可無怎麼寫？（12-05 第 39 段你選過「照抄 required」）**
- 甲（推薦，跟那次不同）：`"optional"` 列例外。後果：沒列的照舊必須有；同一個名單也能列介面夾放不進去的名字（`.exec`、檔或夾都行的 `ctl`）；字跟 JSON Schema 不一樣。
- 乙（維持那次）：`"required"` 列必須的，寫了之後沒列的全部變成可有可無。後果：字跟 JSON Schema 一樣；介面夾多放成員忘了補名單會默默變鬆；要再加一個 `"known"` 名單來點介面夾放不進去的名字。

**題 3　「每個成員都合某介面」管不管有點到的成員？**
- 甲（推薦）：只管沒點到的（JSON Schema、schema-check 現在的讀法）。後果：一層裡可以同時有固定成員與名冊；第 9 條寫得出。
- 乙：點到的也要合（TypeScript 讀法）。後果：一層只能放同一種東西；第 9 條寫不出，要靠檢查程式。

**題 4　「要叫得動」怎麼判？**
- 甲（推薦）：只看得到的（可執行檔、`.exec`、`.sock`、`.in`＋`.out`），不去叫。後果：不動對方、`--run=no` 也判；`.sock` 還在但程式死了會判成叫得動。
- 乙：真的連一次。後果：判得準；會動到對方，要等「檢查時准做哪些呼叫」那版先定。
- 丙：這版甲，等那版定了再加一個「真的叫一次」的詞。後果：同甲，多留一個以後的工作。

**題 5　layout-check 跟這些詞的關係？**
- 甲（推薦）：`$AOS_HOME/iface/root/` 是第 9 條的正本，layout-check 只是替每個根基跑一次 iface-check。後果：以後多名字只改一行名單；layout-check 要靠 iface-check 才能跑；順便補上 `status`、`ctl`、`cwd` 與 `X/<領域>.sock`，連到資料夾的連結不再算違規。
- 乙：layout-check 照舊自己判，`iface/root/` 只當說明。後果：兩份要人工同步。
- 丙：兩邊不相干，這版不寫 `iface/root/`。

**AI 直接定的小細節（AI 取的，不問）**
- 鍵名 `"layout"`、`"optional"`、`"others"`、`"callable"`；`"."` 表示這一夾自己。
- 「不准有多的」與「每個都合」合成 `"others"` 一個鍵的兩種值。
- 介面路徑的算法（絕對、`$AOS_HOME/`、相對於 `.aosm` 所在的夾）。
- target 的 `.aosm` 永遠不算多的；`callable` 帶進來的 `.exec`、`.sock`、`.in`、`.out`、`<名字>.sock` 算被點到。
- 三句訊息的英文；先列完佈局的問題、再跑程式；行照路徑排。
- `"layout"` 裡不認得的鍵、名字寫錯、路徑不在，一律回 2。
- 帶入口的夾的 `"layout"` 不生效，只提醒。
- 繞圈的擋法（同一對不再進去、深度 64）。
- iface-ls 的三個字；schema-check 的 key 叫 `callable`。
- `tool_lib.callable_why` 現在只認 `.exec`，跟新條文統一成一支（工具也認 `.sock`、`.in`＋`.out`，照 tool.md 第 6 條本來就該認）。

## 七、原型改動估計（行數是粗估）

| 檔 | 現在 | 改動 | 做什麼 |
|---|---|---|---|
| `py/iface_layout.py`（新） | 0 | ＋約 90 | 讀與驗 `"layout"`；算「被點到」；`callable_why`（搬過來、補 `.sock`、`.in`＋`.out`、`<名字>.sock`）；介面路徑；繞圈的記錄 |
| `py/iface_lib.py` | 161 | ＋約 10 | `Aosm` 帶出 `layout`；壞了的 `.aosm` 分介面這邊與 target 那邊 |
| `py/iface-check` | 274 | ＋約 25 | `walk()` 叫新 lib：可缺的不記、列 target 這層找多的、叫不動的、`others` 的成員排進逐節點那一輪；要守 300 行，邏輯都放 lib |
| `py/iface-ls` | 156 | ＋約 25 | 三個字、`(optional)`、`WRONG` |
| `py/schema-check` | 285 | ＋約 8 | `".aos": {"callable": true}`（共用同一支 `callable_why`） |
| `py/tool_lib.py` | 257 | －約 10 | 改用共用的 `callable_why` |
| `experiments/agent-1207/layout-check` | 39 | 改成約 12 | 變薄 |
| `iface/root/`、`iface/root-member` | 0 | ＋約 30 | 一份 `.aosm`、兩支檢查程式 |
| `py/tests/iface-check.sh` | — | ＋約 70 | 每個鍵好例壞例、三鍵一起、寫錯回 2、`--run=no`、帶入口的夾、繞圈，約 35 項 |
| `py/tests/iface-ls.sh`、schema-check 測試 | — | ＋約 20 | 三個字、`callable` |
| `iface/root-cases`（ok／bad／why） | 0 | ＋約 15 項 | 第 9 條的夾具；agent-1207 `run.sh` 裡 layout-check 那幾項要照舊過（連結那一項的預期要跟著題 5 改） |
| `iface-dir-1206` 四個例子 | — | ＋約 15 | 第五節的 `.aosm`，README「對不上的三處」重量 |

合計約 300 行。題 1 選乙多約 30 行（多讀一個檔、多一種寫錯）；題 2 選乙多約 15 行（`"known"`）；題 4 選乙要等另一版，這版不估。
