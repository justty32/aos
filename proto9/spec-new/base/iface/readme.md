這份是 aos 介面通用規範：拿一個物件 A 描述另一個物件 target 該長什麼樣，並判 target 合不合。

# iface：介面通用規範

← [base](../readme.md)

A 可以是可執行檔、可讀的檔、可寫的檔或資料夾，照下面五條依序判；資料夾還可以直接拿佈局去比。寫介面的人與做檢查程式的人要讀。

aos 介面通用規範 0.3.3（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0）

## 主線

概念見 aos規範/base 的「介面」。

用物件 A 描述物件 target。A 至少要合下面其中一條，照順序一條一條判。

### 一、可執行檔

A 是可執行檔：跑 `A <target>` 判 target 合不合，`<target>` 是 unix 路徑。

答案看 stdout：第一行是 `ok` 就是合。stdout 是空的時，返回碼 0 就是合。

### 二、可讀的檔

A 是可讀的檔：用一支程式配著它判，跑法是 `<程式> <介面檔> <target>`。答案的看法同「可執行檔」。

### 三、可寫的檔

A 是可寫的檔：往它寫一行 `<target> <result>` 來判，`<result>` 是回覆路徑。

```
echo "<target> <result>" > <介面檔>
```

`>`（覆寫）與 `>>`（附加）支援其中一種就可以。

### 四、有入口的資料夾

A 是資料夾，有 `A/.iface`：拿它照「可執行檔」判。沒有 `A/.iface` 時，找 `A/.exec`（`.exec` 是 exec 的 metatable，見 aos規範/base 的「檔名與找法」）。

- `.iface`、`.exec` 都要是合「可執行檔」的可執行檔。不是的話，這一條判失敗，也不接著判「比佈局」。
- 以後可能有別的規範把 `.iface`、`.exec` 換到別的路徑，寫在 `.aosm` 指的 meta 裡（見「比佈局」）。

### 五、比佈局

A 是資料夾：直接拿它的佈局跟 target 比。

- A 有的 target 也要有；A 沒有的不管。
- 只比在不在、是不是資料夾；權限、檔案屬性、rwx 都不比。
- 比完，對整棵樹上每個節點（物件）照前四條判，全部過才算合。
- 可能會有類似跳脫字元的寫法，例如 `.aosm` 不算進判斷，要有它可能要用 `.aosma` 之類的名字。

## 細項

### 比佈局

比佈局用的詞寫在 iface 領域的 meta 裡，`.aosm` 照舊只指路。

#### 怎麼指到 meta

- 介面夾 A 每一層資料夾自己的 `.aosm` 可以寫 `"meta": {"iface": "<路徑>"}`，指到這一層用的 iface 領域的 meta。
- `"meta"` 是一個物件：鍵是領域名，值是那個領域的 meta 的路徑。這份只看 `"iface"`，別的鍵是別的領域的，不看。
- 路徑：絕對路徑照用；`$AOS_HOME/` 開頭換成環境變數；其餘從這份 `.aosm` 所在的資料夾算。
- meta 是一個普通檔，內容是一份 JSON 物件。這版認一個鍵 `"layout"`（物件），收下面的詞；iface 領域以後別的設定也放這份 meta。
- 只管指它的那一層，不往下傳。子夾要用，就在子夾自己的 `.aosm` 指（可以指同一份）。
- 指到的 meta 就在這一層裡（跟這份 `.aosm` 同一個資料夾）時，它不算這一層的成員：同 `.aosm`，不算對 target 的要求，不照前四條判。
- iface 領域的 meta 沒有預設：沒指就是沒有，這一層的 `meta.json` 照舊是成員、照舊要比。aos規範/ext-common 預設吃那一級的 `meta.json`，那只管 ext 清單。
- 沒指 meta、或 meta 裡沒寫 `"layout"` 的那一層照舊：A 有的 target 要有，A 沒有的不管。

#### layout 的鍵

`"layout"` 認五個鍵。名單裡寫的都是 target 那邊的名字（A 的 `.aosmi` 對到 `".aosm"`）。

必須有、可以缺：

- `"all_optional": true／false`：A 這一層有、又沒列在 `"optional"`、`"required"`、`"callable"` 的格，target 可不可以缺。不寫或 false：都要有（同沒寫 `"layout"`）。true：都可以缺；有，就照 A 的那一格判。
- `"optional": [名字…]`：列到的，target 可以缺；有，就照 A 的那一格判。
- `"required": [名字…]`：列到的，target 要有；照 A 的那一格判。
- 兩張名單不管 all_optional 是 true 還是 false 都能寫；寫的是例外還是重述一次，都照名單。
- 名單可以點 A 這層沒有的名字：optional＝准有，required＝要有；是檔是夾都行，裡面不管。所以介面夾放不進去的名字（`.exec`、`.iface`）、檔或夾都行的名字（例如 `ctl`）都點得到。
- 同一個名字同時在 `"optional"` 與 `"required"`，算介面寫錯。

`"others": true／false／"<介面路徑>"`：沒被點到的成員。

- 沒寫或 true：不管。false：不准有。介面路徑：每一個都要合那個介面（照這五條判 `target/<成員>`）。
- 被點到＝A 這一層有同名的格，或列在 `"optional"`、`"required"`、`"callable"`。target 的 `.aosm` 永遠不算。
- 介面路徑：絕對路徑照用；`$AOS_HOME/` 開頭換成環境變數；其餘從這份 meta 所在的資料夾算。

`"callable": [名字…]`：要跑得動或收請求。列到的名字 target 要有（除非也列在 `"optional"`），而且是下面其中一種：

- 可執行檔或 sock。
- 資料夾，裡面有可執行的 `.exec`、sock 的 `.sock`，或 `.in` 與 `.out`（兩個都是 FIFO）。
- 旁邊有 `<名字>.sock`，或 `<名字>.in` 與 `<名字>.out`。

另外：

- 只看型態與執行權，不執行、不連線、不寫入；只能讀的普通檔不算。所以 `.sock` 檔還在、程式已經死了，也判成收請求；停的那一方要照 aos規範/req 收拾乾淨。
- `"."` 是 target 這一夾自己。讓它跑得動或收請求的那幾個名字（`.exec`、`.sock`、`.in`、`.out`、`<名字>.sock`…）都算被點到。
- A 這一層也有那一格時，兩邊都要過。
- 「真的叫一次看看」這版不認。

#### 判的順序

- 先判完這一層缺的、種類不對的、不准有的、跑不動也不收請求的，全部列出；都沒有，才跑檢查程式與 `"others"` 的介面。
- 帶入口的資料夾只跑入口，它指的 meta 不生效，提醒一行。
- 只讀介面這邊的 `.aosm` 與 meta；target 的 `.aosm` 寫什麼都不影響判斷。

#### 不合與寫錯

不合的原因一行一個：

```
T/x: missing
T/x: not allowed (not in the interface)
T/x: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)
```

介面寫錯，答 `error:`、返回碼 2：

- 介面這邊的 `.aosm` 不是 JSON 物件；`"meta"` 不是物件，或 `"iface"` 不是字串。
- meta 不在、不是普通檔、不是 JSON 物件，或有不認得的鍵；`"layout"` 不是物件，或有不認得的鍵；`"all_optional"` 不是 true、false。
- 名單不是字串陣列、名字空的、含 `/`、是 `..`、同一張裡重複；同一個名字在 `"optional"` 與 `"required"`；`"."` 寫在 `"optional"` 或 `"required"`。
- `"others"` 不是 true、false、字串；介面路徑不在。

`.aosm` 裡會改變判斷結果的，只有 `"meta"` 底下的 `"iface"`；其他鍵照舊只讀、只列。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 子領域 | 介面檢查程式（iface-check） | 照這五條判的檢查程式，另一份規範；還在 `proto9/iface/other/iface/iface-check` |

題目、擴充：沒有。會跑的：沒有。
