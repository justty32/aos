# 一個 JSON Schema 檔當介面描述（fable 報告，12-05 早上，家機）

← 原話：[介面表示規範-1205](介面表示規範-1205.md)（第 9 段）｜main 照 fable 回覆全文存檔，內容未改；**全部是【擬】，使用者還沒回**。同時另一隻 fable 在做「JSON Schema 關鍵字對到 `.aos/`」。


依據：今天原話第 1～9 段、[第一行-1205]、12-04 第 30～34 段、原型 iface-tree-1204 第四版 README。repo 沒動；實驗只寫在 `/home/lorkhan/.aos/scratch/jsonschema-iface-1205/`。除了標「使用者說的／定的」，全部是【擬】。

## 一句話結論

**做得到，而且很省。** 把物件樹看成一個 JSON 值（資料夾＝object、檔案＝字串），介面就是一份普通的 JSON Schema 檔，補充的東西全收進一個叫 `".aos"` 的 key。現成的 python `jsonschema` 可以直接驗，自己只要補三小段、共約 30 行。「JSON 寫的介面沒有連結」用 `$ref` 寫介面名就解掉了，實跑過。

## 推薦方案

### 檔怎麼被認出來

- **副檔名 `.schema.json`**，放在 `iface/<名>.schema.json`。
- 只寫名字時，先找 `iface/<名>/`（資料夾），再找 `iface/<名>.schema.json`。資料夾優先，跟第四版同一個順序。
- 檔本身是一份合法的 JSON Schema（2020-12 版）。編輯器、`jq`、任何現成驗證器都讀得懂，只是不認得 `".aos"` 這個 key，會跳過。
- **不套「第一行」規則。** 第一行放一行 JSON、後面再接一份 JSON，整個檔就不是合法 JSON。這個檔的 `.aos` 改放在最上層的 `".aos"` key 裡，名字是同一套。

### 跟另外兩種寫法的關係

| 寫法 | 它是什麼 | 建議 |
|---|---|---|
| 資料夾 | 介面本體（使用者定的：介面是檔案系統內一棵樹） | 不變 |
| JSON Schema 檔（`<名>.schema.json`） | 一份「描述」，說合格的樹長怎樣 | 新增，就是第 9 段說的新規範 |
| 第四版的 `<名>.json`（key＝成員） | 一棵樹「換個載體寫」，不是描述 | **當介面寫法退休**，由 JSON Schema 檔接手（要使用者拍板，題 1） |

第四版那種 JSON 沒有白做：它的長相（資料夾＝object、檔案＝字串、`.aos` 是一個 key）正好就是下面「物件樹變成 instance」的長相。它從「介面的一種寫法」變成「一棵樹的 JSON 樣子」。

### 完整例子：kernel-a01 寫成 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "description": "The smallest kernel: a thing you can ask to start a target.",
  ".aos": { "name": "kernel", "all_required": true },
  "type": "object",
  "properties": {
    "exec": {
      "type": "string",
      "description": "exec it: K/exec <target> [args...] starts the target inside K and waits for it.\nResult: the target's exit code; 126 / 127 = cannot call / not found; 125 = the kernel is not answering.",
      ".aos": { "mode": "-??x??????" }
    }
  }
}
```

讀法：是一個資料夾；裡面必須有 `exec`；`exec` 是檔案，擁有者那一格要有 x。`type` 與 `mode` 是比第四版多查的，不想查就不寫。

kernel-a02（「先滿足 a01」加名冊）：

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "description": "A kernel that keeps a roster of what it runs. First fit kernel-a01.",
  ".aos": { "name": "kernel", "all_required": true },
  "$ref": "kernel-a01",
  "properties": {
    "procs": {
      "description": "read it (a folder): a roster, one member per live proc, under the name it was given.",
      "type": "object",
      "properties": { ".aos": true },
      "required": [],
      "additionalProperties": { "$ref": "proc-a01" }
    },
    "procs_ctl": {
      "description": "exec it, two uses only: K/procs_ctl kill <name>, K/procs_ctl add <name> <abs path>.",
      "type": "string",
      ".aos": { "mode": "-??x??????" }
    }
  }
}
```

- `"$ref": "kernel-a01"` 就是「先滿足 a01」。實驗裡 `kernel-a01` 是資料夾寫的，照樣指得到。
- `procs` 那段是「名字不固定，每一個都符合 proc-a01」，一行 `additionalProperties` 寫完。第四版要靠 `procs-a01/.aos/.meta/call` 那支 sh 才查得到的假名冊，這裡直接抓到（`procs/junk: is a file, want a folder`）。
- `"properties": {".aos": true}, "required": []` 的意思是：名冊夾自己的 `.aos/` 不算一隻 proc，可有可無。

## 物件樹怎麼變成 instance

| 檔案系統 | instance 裡 |
|---|---|
| 資料夾 | object，key 是裡面的名字 |
| 檔案（不是資料夾的都算） | 字串，**一律空字串，不讀內容** |
| 物件自己的 `.aos/` | 一個普通的 key `".aos"`，照資料夾處理 |
| 連結 | 跟著走；斷掉的當作不在（跟第四版一樣） |
| drwx、擁有者、群組 | **不放進 instance**，掛在節點旁邊，只有 `".aos"` 那個 key 的檢查會去看 |
| 修改時間、大小 | 不取（使用者說的） |

實跑的 `K` 長這樣：

```json
{"exec": "", "procs": {"alice": {".aos": {"proc": {"stat": ""}}}, "bob": {".aos": {"proc": {"stat": ""}}}}, "procs_ctl": ""}
```

三個要點：

- **`.aos` 不用疊兩次。** 在 schema 裡，成員名字住在 `properties` 底下，補充的 key 住在 schema 那一層，兩邊不會撞。資料夾寫法的 `.aos/.aos/proc`，這裡寫成 `"properties": {".aos": {"properties": {"proc": {}}}}`。
- **權限不放進 instance 的理由。** 放進去就得佔一個假名字，然後 `additionalProperties`、`minProperties`、`patternProperties` 全部會把它算進去，名冊那種寫法直接壞掉。
- **第一行 JSON 怎麼出現。** 物件那邊的檔不讀，所以不出現。介面那邊對得很整齊：資料夾寫法裡葉子的第一行，等於 schema 裡那個成員的 `".aos"`；第二行起的正文，等於 `description`。

## 補充 key 表

全部收在一個 key `".aos"` 裡，值是 object，可以出現在 schema 的任何一層。JSON Schema 自己的 key 沒有句點開頭的，所以不會撞；也不用另外定 vocabulary。

| `".aos"` 裡的 key | 意思 | 誰查 | 來源 |
|---|---|---|---|
| `all_required` | `true`：這一層以下，`properties` 裡寫到的名字全部必須有；哪一層自己寫了 `required`，那一層照它寫的 | 自己補（驗之前把 `required` 填好） | 使用者說的 `default_all_required`，名字【擬】 |
| `mode` | 十個字，照 `ls -l` 的樣子；`?` 表示不管。例 `-??x??????` | 自己補 | 名字使用者定；`?` 的寫法【擬】 |
| `owner`、`group` | 名字，要完全一樣 | 自己補 | 使用者定（第 7 段） |
| `name` | 這個介面的短名，一行 | 不查，只帶著 | 使用者定（第 6、7 段） |
| `format` | 檔案內容的格式，值是介面名 | 不查，交給那個介面 | 使用者定名字 |
| 不認得的 | 不管 | — | 跟 `.aos/` 同一個態度 |

不用新 key、直接用 JSON Schema 自己的：

| 要說的事 | 寫法 |
|---|---|
| 是資料夾／是檔案 | `"type": "object"`／`"type": "string"` |
| 可執行 | `".aos": {"mode": "-??x??????"}` |
| 說明 | `description` |
| 可有可無 | 不寫進那一層的 `required` |
| 名字不固定 | `patternProperties`、`additionalProperties` |
| 不准有別的 | `"additionalProperties": false` |
| 物件的 `.aos/` 裡要有什麼 | `"properties": {".aos": {…}}` |
| 先滿足別的介面 | `$ref` |

`all_required` 的別名候選：`must_all`、`strict`。我推 `all_required`，只是把 `default_` 拿掉。

一個好處：JSON Schema 檔沒有「介面檔自己的權限」，權限只來自 `".aos"`，沒寫就不查。所以早上那個「git 只記得 x」的洞在這種寫法裡不存在。

## 重用與 `$ref`

- **`"$ref": "<介面名>"`**，名字的找法跟別處一樣。實跑：指到資料夾寫的（`kernel-a01`、`proc-a01`）與 JSON Schema 寫的（`kernel-b01`）都通。
- 指到資料夾寫的介面時，檢查程式當場把那個資料夾翻成 schema（實驗裡 25 行）。所以 12-04 第 34 段之後沒解的「JSON 寫的介面沒有連結，只能抄」**解掉了**，a01 改了 a02 會跟著變。
- 指到別的介面裡的一段：`"kernel-a02#/properties/procs"`（實跑通）。檔內重用：`"#/$defs/x"`。指回自己：`"$ref": "#"`，可以寫「每一層都要有 README」這種遞迴的（實跑通）；資料夾寫法做不到這個。
- 擋掉的（回 2）：找不到的名字、網址（不上網）、帶 `/` 或句點開頭的（防止讀到 `iface/` 外面）。
- **反方向沒做**：資料夾寫的介面想指到一個 JSON Schema 檔。連結連過去只會被當成「一個檔」。要做的話，最順的是葉子第一行寫 `{"format":"…"}`、正文放 schema，那屬於另一隻 fable 的範圍，這裡只提。
- `all_required` 不跨檔：每個檔自己說，被 `$ref` 的那個檔照它自己的。

## 小實驗結果

機器上有 python `jsonschema` 4.26.0，沒裝任何東西。`aosschema.py` 156 行，`run.sh` 54 個案例，答案我逐條對過。沒有寫成自動比對的測試。

**現成驗證器直接能用的**（原封不動交給它）：`type`、`required`、`properties`、`patternProperties`、`additionalProperties`、`minProperties`、`anyOf`、檔內的 `$ref`、遞迴、「這份 schema 自己有沒有寫壞」（`"type": "folder"` 被抓到，回 2）。

**它不認、要自己補的三樣**（共約 30 行）：

| 補的東西 | 不補會怎樣（實跑） |
|---|---|
| `all_required`：驗之前把 `required` 填好 | 只有 `exec` 的 K1、甚至空資料夾，都「符合」kernel-b01 |
| `".aos"` 裡的 `mode`／`owner`／`group`：掛一個自訂關鍵字 | `procs_ctl` 沒有 x、擁有者不對，都「符合」 |
| `$ref` 寫介面名：給它一個「照名字去 `iface/` 找」的函式 | 直接報錯 `Unresolvable: kernel-a01` |

前兩樣不補時錯的方向是「放過」，不會誤殺。自訂關鍵字放在 `$ref`、`anyOf`、`additionalProperties` 裡面都照常運作（實跑）。

**其他實跑到的：**

- 對照第四版的洞：`procs` 是普通檔，抓到；假名冊，抓到；沒有 x，抓到。
- `proj`（成員放在 `.aos/kernel/` 那張表裡的普通資料夾）回 `exec: missing`。表的查找沒做，因為第 6 段說先不管。
- **一定要「用到才看」。** 真的 proc 夾裡 `.aos/proc` 連到 `/proc/<PID>`，那底下的 `root` 連到 `/`。整棵先轉成 JSON 會把整台機器走一遍。實驗改成驗證器問到哪一層才列哪一層，連到 `/proc/self` 的物件正常回 0。
- 速度：一次檢查 0.9 ms，但整支指令 52 ms，其中載入 python 與函式庫佔絕大部分。第四版 `aos-fits` 是 1～5 ms。

## 邊緣狀況

- **JSON Schema 的坑：沒寫 `type` 時，檔案什麼都符合。** `required`、`properties` 只對 object 有效。實跑：`{"properties":{"exec":{}}}` 加 `all_required`，拿一個普通檔 `K/exec` 去驗，回 0。兩條路：(a) 規定作者自己寫 `"type":"object"`；(b) `all_required` 順便表示「有 `properties` 的那一層就是資料夾」。實驗裡 (b) 做成開關，打開後同一個檔回 1。我推 (b)，少一個會忘的地方。
- **跟另一隻 fable 的衝突點：資料夾寫的介面，葉子不能翻成「是檔案」。** `proc-a01/.aos/.aos/proc` 在介面裡是一個檔，可是物件上的 `.aos/proc` 是連到 `/proc/<PID>` 的資料夾。我第一版翻成 `"type":"string"`，結果所有真的 proc 都不合。所以互轉時葉子只能翻成「要在」。反過來，schema 裡的 `"type":"string"` 翻回資料夾寫法時沒有對應的字，除非用 `mode` 的第一個字。
- **另兩個要對齊的點：**
  - JSON Schema 自己有一個 `format`（查字串是不是日期之類），跟 `.aos/format`（值是介面名）不是同一件事。我放在 `".aos"` 裡避開；另一隻如果把 `.aos/format` 對到原生 `format`，兩邊就撞。
  - 同理 `name`：我放 `".aos"` 裡，沒有對到 `title`。
- **`".aos"` 裡打錯字沒人知道。** `all_requierd` 實跑回 0。這跟 `.aos/.aoss` 是同一個洞。便宜的補法是不認得的 key 印一行提醒。
- **寫不進 JSON Schema 檔的：程式。** 介面自己的檢查（`.meta/call`）沒地方放。不過名冊那個例子已經不需要它了；真的要程式的介面用資料夾寫。
- **兩份 schema 互比做不到。** 第四版的 `aos-fits -i`（拿 decl 對標準）是兩棵樹互比。decl 用資料夾寫就還能比，因為它能當成一棵物件樹去驗。decl 本身寫成 JSON Schema 就沒辦法，「這份 schema 是否比那份嚴」一般來說算不出來。
- **檔案內容不查。** 檔案在 instance 裡是空字串，所以對檔案寫 `minLength`、`pattern` 會查到空字串上。要查內容走 `format` 那個介面。JSON Schema 原生有 `contentMediaType`＋`contentSchema` 可以表達「這個檔的內容是 JSON、長這樣」，寫法現成，但驗證器預設不查，這版沒做。
- **mode 是「完全一樣」還是「至少要有」。** 我用 `?` 表示不管，其餘要一樣。這條兩種寫法應該共用，不只是這裡的事。
- **錯誤訊息。** `anyOf` 不合時只說得出「`anyOf` failed」，說不出是哪一邊的哪一條。`required`、`type`、`mode` 都改成 `路徑: 原因` 一行一個了。
- **依賴。** 基礎實作會多一個 python 加 `jsonschema`。第四版是 Lua 加 sh，要不要兩套並存、或資料夾寫的也統一翻成 schema 來驗，是之後原型第五版的事。

## 要使用者拍板的題

### 大題（一次一題）

**題 1：第四版那種 `<名>.json`（key 就是成員）還算不算介面的寫法？**
- (a) 退休，JSON 寫介面一律用 JSON Schema 檔；那種 JSON 只當「一棵樹的 JSON 樣子」（推薦，少一種寫法）。
- (b) 兩種都留，靠副檔名 `.json`／`.schema.json` 分。
- (c) 兩種合成一種：`.json` 裡有 `$schema` 就當 JSON Schema。

題 2、3 等題 1 回了再問：

**題 2：`all_required` 沒寫時算什麼？**
- (a) 照 JSON Schema，沒寫就是可有可無，要全部必須有就寫這個 key（推薦，檔拿去別處意思不變；也是我對「添加額外的 key」的讀法）。
- (b) 在 aos 裡預設就是全部必須有，要放寬才寫 key。

**題 3：資料夾寫的介面，葉子是不是要求物件那邊也是檔案？** 這題卡住互轉，也是另一隻 fable 會碰到的。
- (a) 葉子只說「要在」，不管是檔還是夾（第四版現況；`proc-a01` 的 `.aos/proc` 才過得了）。
- (b) 葉子就是檔案，那 `proc-a01` 得改寫。

### 小【擬】（三條一批）

1. 認檔：副檔名 `.schema.json`，放 `iface/<名>.schema.json`；只寫名字時資料夾優先。
2. 補充的 key 全收在一個 `".aos"` 裡，名字跟 `.aos/` 同一套；不認得的不管。
3. 物件樹的看法：資料夾＝object、檔案＝空字串（不讀內容）、連結跟著走、斷的算不在、用到才看。

第二批（第一批回了再問）：

4. `$ref` 直接寫介面名，可指資料夾寫的或 JSON Schema 寫的；網址與帶 `/` 的擋掉。
5. `all_required` 順便表示「有 `properties` 的那一層是資料夾」；哪一層自己寫了 `required` 就照它的。
6. `mode` 十個字、`?` 表示不管；檔案還是資料夾用原生的 `type`。

## 檔案

- `/home/lorkhan/.aos/scratch/jsonschema-iface-1205/aosschema.py`（檢查本體）
- `/home/lorkhan/.aos/scratch/jsonschema-iface-1205/aos-schema-fits`（指令：`<物件> <介面名或 .schema.json>`，回 0／1／2）
- `/home/lorkhan/.aos/scratch/jsonschema-iface-1205/run.sh`、`out.txt`（54 個案例與實跑輸出）
- `/home/lorkhan/.aos/scratch/jsonschema-iface-1205/stock.py`（同樣的 schema 交給沒加料的驗證器）
- `/home/lorkhan/.aos/scratch/jsonschema-iface-1205/iface/`（3 個資料夾寫的、14 個 JSON Schema 寫的）、`obj/`（測試用物件）