這份是段 a（metatable 先看 meta 的 "mapping"：`.exec`、`.ls`）與段 b（`aos req` 的 `.sock` 也看 "mapping"）的施工細節：改哪些函式、前後對照、條文草稿、邊（【擬】，審過、照 06 改了）。

# 段 a、b：.aosm 指路

← [入口](README.md)｜下一份 [02-段c-回覆分框](02-段c-回覆分框.md)

## 共同的一件事：X 的 meta 在哪、"mapping" 怎麼讀

照擴充通用規範第5條現成的找法，不另訂：

1. `X/.aosm` 不在 → meta 是 `X/meta.json`。
2. `X/.aosm` 在：不是普通檔、讀不成 JSON 物件 → 一行英文警告，照 1。
3. 沒有 `"meta"`、`{}`、`"meta"` 是物件（介面那種）→ 照 1。`"meta"` 是非空字串 → 它指的那份（從 X 算，絕對路徑照用）；指到的不在就是沒有，**不退回** `meta.json`。`"meta"` 是 `null`、`""`、數字 → 一行警告，沒有。
4. meta 不在、不是普通檔（FIFO、夾都算）、大於 1 MiB【擬】、讀不成 JSON 物件、沒有 `"mapping"` → 沒有，**不說話**（`meta.json` 是常見檔名，可能是別人的東西）。
5. `"mapping"` 不是物件 → 一行警告，沒有。某個認得的鍵的值不是非空字串 → 那一個不算、一行警告。不認得的鍵不看、不警告。
6. 值：相對路徑從 X 算，絕對路徑照用；`..`、連結都收（跟在 X 放一個連結能做到的一樣）。

只讀 X 自己的 `.aosm`，上一層的不替它指路。不快取（kernel、agent 是常駐的，meta 會改）。

## 段 a：`.exec`、`.ls`

### 程式

| 檔 | 函式 | 改什麼 |
|---|---|---|
| `proto9/aos/aosmt.py` | 新 `meta_of(d)` | 上面 1～3：回 (meta 路徑或 None, 警告) |
| 同 | 新 `meta_map(d)` | 上面 4～6：回 {`".exec"`／`".ls"`／`".sock"`: 絕對路徑}；警告交給模組變數 `warn`（沒設就丟掉：kernel、agent 用時不吵） |
| 同 | `candidates(d, op, env)` | 最前面先 yield mapping 指的那一個：exec 看 `".exec"`，read 看 `".ls"`；其餘操作沒有鍵，照舊 |
| 同 | 新 `mapped(d, op)` | 給 `which` 用：這個操作的 mapping 位置與它來自哪份 meta |
| `proto9/aos/aos` | `main` | 設 `aosmt.warn`：`aos: warning: …` 印到 stderr，同一句一次執行只印一次 |
| 同 | `which_one` | 中的是 mapping 指的那個時，行尾加 ` (mapping in <meta 的絕對路徑>)`；`-a` 那張表的第一行同樣加 |
| `proto9/aos/README.md` | — | `aosmt.py` 那行補「X 的 meta 裡 "mapping" 指的路」 |
| （選做）`experiments/agent-1207/extdom.py` | `read_ext` | 改用 `aosmt.meta_of`，免得兩份找法走散；順便修掉 `.aosm` 是 FIFO 會卡住 |

`find_mt`、`exec_target`、`obj_of_self`、`aosops.py`、特殊模式都不用改：它們都經 `candidates`。kernel 起 proc、agent 跑 `.exec` 經 `aoslib`→`aosmt`，自動跟上。

### 前後對照

| 情況 | 現在 | 之後 |
|---|---|---|
| `X/meta.json` 是 `{"mapping": {".ls": "bin/list"}}`，`aos ls X` | 跑 `X/.ls`，沒有就普通 `ls` | 跑 `X/bin/list`（`AOS_OBJ=X`、`AOS_OP=read`） |
| mapping 指的 `bin/list` 沒有執行權 | — | 當沒指，接著找 `X/.ls`… |
| `AOS_MTPP=.aos/` 再加上面那份 mapping | `X/.aos/ls` 先 | `X/bin/list` 先，再 `X/.aos/ls`… |
| `aos exec X a b`，mapping 有 `".exec"` | 跑 `X/.exec` | 跑 mapping 指的，argv `a b` |
| `kernel exec S`，`S/meta.json` 的 mapping 有 `".exec"` | 跑 `S/.exec` | 跑 mapping 指的 |
| `aos which --any X`（特殊模式的 `*`） | 看七個 metatable | mapping 指的也算 |
| 沒有 `"mapping"` 的樹 | — | 跟現在逐字一樣 |

### 條文草稿

**基礎通用規範・操作第5條**（0.5.0→0.6.0），在「前綴由環境變數AOS_MTPP決定」那行之前加：

```
        找前綴之前，先看X的meta有沒有替這個名字指路：
            X的meta：X/.aosm 的 "meta" 是字串時就是它指的那份；其餘（沒有.aosm、沒有 "meta"、{}、"meta" 是物件）就是 X/meta.json。跟擴充通用規範第5條找那一級的meta同一套。
            meta裡的 "mapping" 是一個JSON物件：鍵是X底下的名字，值是那個名字實際在哪（從X算，不是從meta所在的夾算，跟介面路徑不同；絕對路徑照用）。
            這一版認 ".exec"（exec）與 ".ls"（read）；請求規範第3條另認 ".sock"。別的鍵留給以後，不看、不算錯。
            指到的照下面「算數的條件」判；不算數就當沒指，接著照前綴找。
            meta不在、不是普通檔、讀不成JSON物件、沒有 "mapping"：當沒指，不說話。"mapping" 或某個值寫錯、.aosm讀不成JSON物件：用一行英文說明，寫錯的那個當沒指。
            例：X/meta.json 是 {"mapping": {".ls": "bin/list"}}、AOS_MTPP=.aos 時，read依序找 X/bin/list、X/.aosls、X/.aos/ls、X/.aosread、X/.aos/read、X/.ls、X/.read。
```

**aos指令**（0.1.0→0.2.0，需要基礎通用規範 ≥ 0.6.0）：
- 第4條末加：「meta寫錯的說明照第2條印：aos: warning: <說明>，同一句一次只印一次，不影響返回碼。」
- 第11條：有metatable那行改成「<操作> <路徑>: <metatable檔的絕對路徑>，是X的meta指的再加 (mapping in <meta的絕對路徑>)」；`-a` 補「meta指的排第一，行尾同上」；`--any` 補「meta指的也算」。

**擴充通用規範第6條**（0.11.0→0.11.1）：「一個檔四個鍵（不另外存在別的檔）」後加「；檔裡別的鍵（例如基礎通用規範・操作第5條的 "mapping"）不歸這份管，寫檔時照留」。（`extdom.write_meta` 現在就照留。）

**出處表**：`map/base.md` 第二節第5條、`map/aos-cmd.md` 第4、11條、`map/ext-common.md` 第6條各加一列：他 12-14 晚第1、2題原話；鍵名 `"mapping"`、值從 X 算、大於 1 MiB 不讀、不說話與警告的分法是 AI 擬的。`base/README.md` 檔頭與 `spec/aos/README.md` 版號表跟著改。

### 邊（擬好的做法）

- `"mapping"` 寫在本體（跑著的 X）的 `X/meta.json` 也有效；`ext add` 寫檔會照留。
- mapping 指到夾外的程式：`AOS_OBJ` 照舊是 X（第6條「被找到metatable的那個夾」）。程式靠 `$0` 找自己的夾會找錯，跟前綴是 `.aos/` 時一樣，規範早就叫它用 `AOS_OBJ`。
- 防遞迴（第7條）記「操作＋夾」，不看是哪裡指的，不用改。
- `".read"`、`".stat"` 等其餘五個操作現在不認；`.stat` 這些 metatable 檔照舊有效（他說的「先做常用的」讀成「mapping 先認這三個」，不讀成拿掉其他 metatable）。

## 段 b：`.sock`

### 程式

| 檔 | 函式 | 改什麼 |
|---|---|---|
| `proto9/aos/aosreq.py` | `find(x)` | 順序變成：x 本身是 sock → **x 是夾時 `aosmt.meta_map(x)` 的 `".sock"`，是 sock 才算** → `x/.sock` → `x.sock` → `x/.in`＋`x/.out` → `x.in`＋`x.out` |
| 同 | 沒收尾那句英文的 log 位置 | 走 mapping 時用叫的人給的根（x），不從 sock 路徑倒推 |

經 `aosreq.find` 的全部跟上：`aos req`、kernel procs 轉發、`aos-boot`／`aos-shutdown` 的 `capture`、`eca-attach`、`eca-usage`、`wcllmcall`。**不跟的（照設計，不改）**：`mailput.py` 投信（mail 規範把門的位置定死在 `R/agent/mail/door/.sock`，而且刻意不跟連結）；p9ft 節點夾的 `.sock` 連結（aos-mount 那條要的話改用 `aosreq.find`）；`layout-check`。

### 條文草稿

**請求規範第3條a**（0.1.1→0.2.0，需要基礎通用規範 ≥ 0.6.0）：「N爲資料夾時，使用N/.sock」→「N爲資料夾時，先看N的meta的 "mapping" 有沒有 ".sock"（meta與 "mapping" 照基礎通用規範・操作第5條），指到的是sock就用它；沒指、或指到的不是sock，使用N/.sock」。

**aos指令第10條**：找的順序改成「X本身是sock；X的meta指的 .sock（請求規範第3條a）；X/.sock；X.sock；X/.in加X/.out；X.in加X.out」。

`map/req.md` 第3條、`map/aos-cmd.md` 第10條各加一列（他 12-14 晚第2題「給req用的.sock」）。

### 邊

- `.in`／`.out` 這一版不能指路（他點的只有 `.sock`）。
- 收請求的那一方不受影響：它照舊在自己開 sock 的地方開、停時收拾；mapping 只是叫的人找的路。
- 指到的 sock 路徑長過 107 bytes：`unix_addr` 已經會繞。
