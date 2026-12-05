# JSON Schema 關鍵字對到 `.aos/`（fable 報告，12-05 早上，家機）

← 原話：[介面表示規範-1205](介面表示規範-1205.md)（第 8、9 段）｜main 照 fable 回覆全文存檔，內容未改；**全部是【擬】，使用者還沒回**。同時另一隻 fable 做的是 [JSON-Schema介面-1205](JSON-Schema介面-1205.md)。


## 一句話結論

**JSON Schema 管「成員」的那一組幾乎原樣搬得進 `.aos/`，只要一條規則：`.aos/` 裡的檔名就是 JSON Schema 的 key，看得見的成員就是 `properties` 加 `required`。** 小實驗 20 個案例裡有 3 個跟資料夾規則的意思對不上，原因都查到了，列在「小實驗結果」。

- **要改意思的只有一個**：`required` 換成 `.aos/optional`（列例外）。
- **要改名字的只有一類**：`$` 開頭的去掉 `$`（`$ref` 寫成 `ref`）。
- **自己加的**：`mode`、`owner`、`group` 三個已定的名字就夠；`mode` 的第一個字順便取代 `type`。
- **丟掉的**：管「值」的那一大組（數字、字串長度、陣列、`enum`）全部歸葉子正文。

下面除了標「使用者說的」，全部是【擬】。

## 總規則【擬】

**一個節點的 `.aos/`（資料夾）或第一行 JSON（檔案）就是「這個節點的 schema 物件」。** key 同一套，三種擺法（資料夾、第一行、JSON 寫的介面的 `".aos"`）照 [第一行-1205](/home/lorkhan/repo/aos/proto8/thinking/2026-12/05/第一行-1205.md) 那張表。

`.aos/K` 長什麼樣，看 K 的值在 JSON Schema 裡是哪一種：

| 值的種類 | `.aos/K` 是 | 例 |
|---|---|---|
| 字串 | 檔，內容就是那串字 | `name`、`mode`、`format`、`description`（可多行） |
| 數字 | 檔，一行 | `minProperties` |
| 一串名字 | 檔，一行一個 | `optional`、`ref` |
| 一個 schema | **一棵介面樹**（資料夾、檔案或連結） | `additionalProperties`、`not` |
| 好幾個 schema | 資料夾，裡面每一項是一棵介面樹，項目的名字只是標籤 | `anyOf`、`allOf`、`oneOf` |
| 名字對 schema | 資料夾，項目的名字就是 key | `patternProperties` |

- 「值是介面」的那幾個，底下放的就是普通的介面樹，套第一行規則。
- 其他的是純文字，不套（跟早上 fable 的小【擬】2 一致）。
- 不認得的名字不管，JSON Schema 本來也是這個態度。

## 對照表

| JSON Schema 關鍵字 | `.aos/` 寫法 | 歸類 |
|---|---|---|
| `properties` | 不寫，看得見的成員就是 | 直接搬（樹本身） |
| `required` | 不寫，看得見的都必須有（使用者說的）；例外列在 `.aos/optional`，一行一個名字 | **改意思** |
| `additionalProperties` | `.aos/additionalProperties` 是一棵介面樹，沒列名的成員每一個都要符合；預設不管多出來的（跟 JSON Schema、跟現在的原型一樣） | 直接搬 |
| `patternProperties` | `.aos/patternProperties/<正則>` 各是一棵介面樹 | 直接搬（建議晚點開） |
| `propertyNames` | `.aos/propertyNames`；等於 `patternProperties` 加「其他不准」 | 可搬，建議先不收 |
| `unevaluatedProperties` | `.aos/unevaluatedProperties` | 直接搬（只在「先滿足 X 又不准多」時用到） |
| `minProperties`／`maxProperties` | 檔，一行數字 | 直接搬（次要） |
| `allOf`／`anyOf`／`oneOf` | `.aos/anyOf/<標籤>` 各是一棵介面樹 | 直接搬 |
| `not` | `.aos/not` 一棵介面樹 | 直接搬（次要） |
| `$ref` | `.aos/ref` 一行一個介面名；整個成員就是別的介面時，用連結（原型已有） | **改名**（去 `$`） |
| `description` | `.aos/description`；葉子是第二行起的正文 | 直接搬（已定） |
| `type` | 不寫。資料夾對 `object`，檔案對 `string`；要跟自己不一樣就用 `mode` 第一個字（`d`、`-`、`?` 表示不管） | 丟，由 `mode` 取代 |
| `true`／`false` 當 schema | 葉子第一行寫 `true`（什麼都行）或 `false`（什麼都不行） | 直接搬（第一行多兩種長相） |
| `contentMediaType`＋`contentSchema` | 葉子第一行 `{"format":"json-schema-01"}`，正文是一份標準 JSON Schema | 改寫法 |
| `format`（JSON Schema 的） | 沒有對應；`.aos/format` 是另一個意思 | **撞名** |
| `dependentRequired`、`dependentSchemas`、`if`／`then`／`else` | 搬得動（檔或介面樹） | 先不收，要用時原名加進來 |
| `title` | 沒有。`.aos/name` 是「短名、一行、以後當表名」，不等於 `title` | 丟 |
| `$id` | 介面名就是資料夾名 | 丟 |
| `$defs` | 要共用就另立一個介面（使用者 12-04 第 29 段的做法） | 丟 |
| `$schema`、`$comment`、`$anchor`、`$dynamicRef`、`default`、`examples`、`deprecated` | — | 丟 |
| `readOnly`／`writeOnly` | `mode` 的 r、w 已經在說 | 丟 |
| `enum`、`const`、`minimum`、`maxLength`、`pattern`、`items`、`prefixItems`、`contains`、`uniqueItems`、`multipleOf` 等 | 樹上沒有這種東西；寫在葉子正文那份 JSON Schema 裡，管檔案內容 | 丟到葉子 |
| （沒有） | `mode`、`owner`、`group`（使用者定的） | **自己加** |
| （沒有） | `name`、`format`、`.aos/.aos/X`、`decl`、`.meta/`（已有） | 自己加 |

- `.aos/.aos/X` 轉成 JSON Schema 就是 `properties` 裡多一個叫 `".aos"` 的成員，不用新規則。
- 可執行不可執行、檔案還是資料夾，都在 `mode` 那十個字裡，不另外加名字。

## 重點題的推薦

### 1. 可有可無的成員：`.aos/optional`，列在上一層

```
kernel-a02/
├── .aos/optional      一行：notes
├── exec  procs  procs_ctl
└── notes              可有可無
```

- **推薦列在上一層**，不在成員自己身上標。成員常常是連到別的介面的連結（`procs -> ../procs-a01`），標在成員身上會改到別人的介面。
- 跟 `required` 互轉沒有損失：`required` ＝ 看得見的 − `optional`。
- `optional` 裡寫了沒有的成員：不算錯，給一行提醒。

### 2. 名字不固定的成員：`.aos/additionalProperties`

```
procs-a01/
└── .aos/additionalProperties -> ../../proc-a01     每個成員都要符合 proc-a01
```

- 這就是 main 早上說的 `.aos/each`，也是使用者 12-04 第 29 段「另外弄一個介面做描述」的那條連線。
- 「不准多出別的」：`.aos/additionalProperties` 是一個檔，內容一行 `false`。
- 「名字要長某個樣子」：`.aos/patternProperties/<正則>`。能用，但檔名是正則，在 shell 裡要加引號（例 `'^[a-z0-9]+\.txt$'`），正則裡不能有 `/`。建議先只開 `additionalProperties`。
- **物件自己的 `.aos` 永遠不算「其他成員」。** 不加這句，名冊資料夾自己一有 `.aos/` 就不合。

### 3. 組合與 `ref`

```
kernel-a02/.aos/ref        一行：kernel-a01        ＝使用者 12-04 第 24 段的「你要先滿足 a01」
box-a01/.aos/anyOf/kernel -> ../../../kernel-a01   符合其中一個就行
box-a01/.aos/anyOf/mail/inbox/
```

- **`ref` 跟 `format` 用同一種找法**（都是介面名），差在講誰：`ref` 講物件要符合哪個介面，`format` 講這段說明用哪種格式寫。
- 寫 `ref` 有三個長相，意思一樣：
  - 成員是連結，連到整個介面；
  - 葉子第一行 `{"ref":"X"}`；
  - 資料夾的 `.aos/ref`。
- `ref` 可以寫好幾行，等於全部都要符合，不用為這個開 `allOf` 資料夾。
- 去掉 `$` 的理由：在 sh 裡 `.aos/$ref` 沒加引號會變成 `.aos/`，`rm -r` 會出事。
- 有了 `.aos/ref`，原型裡「把 a01 的成員一個個連過來」就不用了，JSON 寫的介面「沒有連結只能抄」的洞也一起補上。

## 小實驗結果

位置：`/home/lorkhan/.aos/scratch/aos-jsonschema-1205/`。repo 沒動。

- `t2s.py`：資料夾介面轉 JSON Schema。
- `s2t.py`：JSON Schema 轉回資料夾介面。
- `inst.py`：把物件樹看成 JSON 值。
- `mk.sh`：造 8 個介面、15 個物件；`run.py`：驗證加來回轉。
- 驗證器用機器上現成的 python `jsonschema` 4.26，沒裝東西。

**來回轉**：8 個介面走「樹 → schema → 樹 → schema」，前後兩份 schema 全部相同。樹本身會變的只有兩處：`anyOf` 的標籤變成 `0`、`1`，連結照舊是連結。

**驗證**：20 個案例，17 個跟資料夾規則的意思一致。

- 原型的兩個洞順便補上了：
  - 假名冊 `procs/junk` 被抓到（`is not of type 'object'`）；
  - `procs` 是普通檔被抓到。
- 3 個不一致：

| 案例 | 現象 | 原因 |
|---|---|---|
| `ctl` 權限不對 | 驗證器說合 | JSON 值裡沒有權限；`mode`／`owner`／`group` 只能我們自己的檢查看 |
| `letter.json` 內容不合正文那份 schema | 驗證器說合 | `contentSchema` 在 2020-12 只是註記，驗證器不查；要查得自己開檔再驗一次 |
| 「先滿足 a01」加 `additionalProperties=false` | 連 `exec` 都被拒 | JSON Schema 的老坑：`additionalProperties` 看不到 `ref` 那邊的成員。換成 `unevaluatedProperties` 就對（實跑過） |

**拿一份普通的 JSON Schema 轉成樹**（`plain.schema.json`），掉了這些：

- `$schema`、`$id`、`title`、`$defs`、`dependentRequired`、`if`／`then`、`maxLength`、`propertyNames` 裡的 `pattern`。
- `$defs` 掉了之後，`#/$defs/tool` 那個 `ref` 變成指不到東西。
- `integer`、`array`、`enum` 的成員變成「一個檔，正文是那份 schema」。轉回去是 `contentSchema`，不是原來那句。
- `required` 裡有、`properties` 裡沒有的名字（`ghost`），變成第一行 `true` 的檔。
- 沒寫 `type` 的成員，變成 `{"mode":"??????????"}`。

**另一個漏**：`minProperties` 會把物件的 `.aos` 算進去（實跑：`inbox/` 裡只有 `.aos` 也算「至少一個」）。`propertyNames`、`patternProperties` 同理。自己的檢查照「`.aos` 不算」做就好，但標準驗證器不知道這條。

## 邊緣狀況

- **葉子第一行有 `ref` 時不能再說「這是檔案」**，不然 `ref` 指到資料夾介面就自相矛盾。我的 `s2t.py` 就踩到了，會多出 `type: string`。
- **介面是資料夾、`.aos/mode` 卻以 `-` 開頭又有成員**：算介面寫壞。
- **介面是檔案但要求物件是資料夾**：第一行 `{"mode":"d?????????"}`，可以，只是說不了裡面有什麼。
- **成員名字跟關鍵字同名**（成員叫 `mode`、`optional`）：不衝突，關鍵字只在 `.aos/` 裡，實跑過。
- **`optional` 的名字帶換行**：寫不了，不處理。
- **`anyOf` 的錯誤訊息很籠統**（`is not valid under any of the given schemas`），自己的檢查要另外印是哪幾條不合。
- **正則的方言**：JSON Schema 說的是 JavaScript 那種，sh 工具用的是 ERE。建議只准兩邊都有的寫法。
- **`.meta/call`、`decl` 進不了 JSON**（裡面是程式或另一棵樹），轉換時只給提醒。這是原型 README 已知的洞。
- **`mode` 要寫幾個字、`?` 這個記號、介面檔自己的權限算不算要求**（git 只記得 x）：不在這題，實驗只當成十個字原樣帶過去。
- **第一行裡放「值是 schema」的 key**（例如葉子上的 `anyOf`）：裡面寫的是 JSON 寫的介面，會有點醜（`{"anyOf":[{".aos":{"ref":"a"}}]}`）。很少用到。

## 跟另一隻 fable（JSON Schema 檔當介面）要對齊的地方

1. **物件樹怎麼看成 JSON 值**：我用的是資料夾＝object、檔案＝string、內容不看、物件的 `.aos` 是一個叫 `".aos"` 的成員。它如果把檔案內容當成數字或陣列（`"port": {"type":"integer"}` 直接管檔案內容），兩邊就轉不回來，要統一成 `contentSchema`。這是最大的一處。
2. **`format` 撞名**：JSON Schema 的 `format` 講的是物件那個值，`.aos/format` 講的是說明用什麼格式寫。同一個字出現在它的 JSON Schema 檔裡會有兩種讀法。
3. **`default_all_required` 的例外清單**：建議也叫 `optional`、內容一樣，這樣 `.aos/optional` 可以直接抄。我轉出去一律寫明 `required`，所以它那個開關開或關都對得上。
4. **`$ref` 的值是介面名**，不是網址，也沒有 `$defs`。它的檔如果用了 `#/$defs/…`，轉成樹要先把每個 def 搬出來當一個介面。
5. **`type` 與 `mode` 第一個字**：兩個都寫又不一致時聽誰的，要有一句。我建議聽 `mode`。

## 要使用者拍板的題

### 大題（一次一題）

**題 1：`.aos/` 裡這些名字，照抄 JSON Schema 還是另取短名？**

- (a) 照抄：`additionalProperties`、`patternProperties`、`anyOf`…，只去掉 `$`。**推薦**：不用對照表，會 JSON Schema 的人和 AI 直接看得懂，跟 JSON Schema 檔互轉是原樣抄。代價是名字長。
- (b) 取短名（`each`、`match`、`any`）：好看，但每個短名永遠多一列對照表，轉換程式要帶那張表。
- (c) 兩個都收：不推薦，同一件事兩種寫法。

**題 2（題 1 回了再問）：`format` 撞名怎麼辦？**

- (a) 照舊叫 `format`，規範寫明「值是介面名，講的是說明的格式」；JSON Schema 原本那個 `format` 不收。**推薦**。
- (b) `.aos/format` 改名。
- (c) 在 JSON Schema 檔那邊另取名字。

### 小【擬】第一批（三條）

1. 可有可無寫在上一層的 `.aos/optional`，一行一個名字。
2. `ref`（不帶 `$`）：一行一個介面名，多行＝都要符合；找法跟 `format` 一樣；成員連到整個介面的連結是同一個意思。
3. 物件自己的 `.aos` 永遠不算「其他成員」，也不算進個數。

### 第二批（第一批回了再問）

4. 名字不固定先只開 `additionalProperties`（一棵介面樹，或一行 `false`）；`patternProperties`、`propertyNames`、`dependent*`、`if/then/else` 先不收，要用時原名加進來。
5. 葉子第一行多兩種長相：`true`、`false`。
6. `type` 不收，由節點自己是檔案還是資料夾決定，要改就用 `mode` 第一個字（`d`、`-`、`?`）。

### 第三批

7. 「先滿足 X 又不准多」用 `unevaluatedProperties`，規範裡點名這個坑。
8. `anyOf`／`allOf`／`oneOf` 是資料夾，項目名字只是標籤，轉成 JSON 時照名字排序。
9. 數字、陣列、`enum` 這些一律寫在葉子正文（`format` 是 `json-schema-01`）；基礎檢查不開物件的檔，要查內容另外跑。