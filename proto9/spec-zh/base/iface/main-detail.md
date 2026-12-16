這份是介面通用規範的細項：「比佈局」的邊角；每一節的標題就是主線那一條的標題。

# iface：細項

← [iface](readme.md)

## 比佈局

比佈局用的詞寫在 iface 領域的 meta 裡，`.aosm` 照舊只指路。

### 怎麼指到 meta

- 介面夾 A 每一層資料夾自己的 `.aosm` 可以寫 `"meta": {"iface": "<路徑>"}`，指到這一層用的 iface 領域的 meta。
- `"meta"` 寫成字串，是只指這一夾自己的 meta（見 aos規範/base 的「.aosm 的 "meta"」），等於沒指 iface，不算寫錯。
- 這是 aos規範/base 的「.aosm 的 "meta"」的物件寫法：鍵是領域名、路徑怎麼算、只管那一層不往下傳，都照那一條。這份只看 `"iface"`。
- 這份 meta 照 aos規範/base 的「領域的 meta」。目前認一個鍵 `"layout"`（物件），收下面的詞；iface 領域以後別的設定也放這份 meta。
- 指到的 meta 就在這一層裡（跟這份 `.aosm` 同一個資料夾）時，它不算這一層的成員：同 `.aosm`，不算對 target 的要求，不照前四條判。
- iface 領域的 meta 沒有預設：沒指就是沒有，這一層的 `meta.json` 照舊是成員、照舊要比。
- 沒指 meta、或 meta 裡沒寫 `"layout"` 的那一層照舊：A 有的 target 要有，A 沒有的不管。

### layout 的鍵

`"layout"` 認五個鍵。名單裡寫的都是 target 那邊的名字（A 的 `.aosmi` 對到 `".aosm"`）。

必須有、可以缺：

- `"all_optional": true／false`：A 這一層有、又沒列在 `"optional"`、`"required"`、`"callable"` 的格，target 可不可以缺。不寫或 false：都要有（同沒寫 `"layout"`）。true：都可以缺；有，就照 A 的那一格判。
- `"optional": [名字…]`：列到的，target 可以缺；有，就照 A 的那一格判。
- `"required": [名字…]`：列到的，target 要有；照 A 的那一格判。
- 兩張名單不管 `"all_optional"` 是 true 還是 false 都能寫；寫的是例外還是重述一次，都照名單。
- 名單可以點 A 這層沒有的名字：optional＝准有，required＝要有；是檔是夾都行，裡面不管。所以介面夾放不進去的名字（`.exec`、`.iface`）、檔或夾都行的名字都點得到。
- 同一個名字同時在 `"optional"` 與 `"required"`，算介面寫錯。

`"others": true／false／"<介面路徑>"`：沒被點到的成員。

- 沒寫或 true：不管。false：不准有。介面路徑：每一個都要合那個介面（照這五條判 `target/<成員>`）。
- 被點到＝A 這一層有同名的格，或列在 `"optional"`、`"required"`、`"callable"`。target 的 `.aosm` 永遠不算。
- 介面路徑：絕對路徑照用；`$AOS_HOME/` 開頭換成 `AOS_HOME` 的值；其餘從這份 meta 所在的資料夾算。

`"callable": [名字…]`：要跑得動。列到的名字 target 要有（除非也列在 `"optional"`），而且是下面其中一種：

- 可執行檔。
- 資料夾，裡面有可執行的 `.exec`。

另外：

- 只看型態與是不是可執行檔（見 aos規範/base 的「可執行檔是什麼」），不執行；只能讀的普通檔不算。
- `"."` 是 target 這一夾自己。讓它跑得動的那個名字（`.exec`）算被點到。
- A 這一層也有那一格時，兩邊都要過。
- 「真的叫一次看看」目前不認。
- 別的規範可以替 `"callable"` 多認別的形狀，上面兩種不是全部。

### 判的順序

- 先判完這一層缺的、種類不對的、不准有的、跑不動的，全部列出；都沒有，才跑檢查程式與 `"others"` 的介面。
- 帶入口的資料夾只跑入口，它指的 meta 不生效，提醒一行。
- 只讀介面這邊的 `.aosm` 與 meta；target 的 `.aosm` 寫什麼都不影響判斷。

### 不合與寫錯

不合的原因一行一個：

```
T/x: missing
T/x: not allowed (not in the interface)
T/x: not callable (want an executable file, or a folder with .exec)
```

介面寫錯，答 `error:`、返回碼 2：

- 介面這邊的 `.aosm` 不是 JSON 物件；`"meta"` 是空字串、不是字串也不是物件，或 `"iface"` 不是字串。
- meta 不在、不是普通檔、不是 JSON 物件，或有不認得的鍵；`"layout"` 不是物件，或有不認得的鍵；`"all_optional"` 不是 true、false。
- 名單不是字串陣列、名字空的、含 `/`、是 `..`、同一張裡重複；同一個名字在 `"optional"` 與 `"required"`；`"."` 寫在 `"optional"` 或 `"required"`。
- `"others"` 不是 true、false、字串；介面路徑不在。

`.aosm` 裡會改變判斷結果的，只有 `"meta"` 底下的 `"iface"`；其他鍵照舊只讀、只列。
