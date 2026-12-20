這份說明 spec 裡的規範怎麼擺：支線與細項放哪、檔名與大小、什麼時候拆檔、什麼時候變成夾，以及入口檔、標題和大題的規則。能跑的檔見 structure-run.md；實作檔見 structure-impl.md。

# structure：規範怎麼擺

← [entry](readme.md)

## 支線與細項放哪

支線還小時，放在 `## Branches` 裡，每條支線各有一個標題。搬出去時，每條支線各有一個檔（見「檔名與大小」）。細項裡的每個鍵都對應到一條支線的標題。

- 細項跟著原本的檔：`<name>.md` 的細項放在檔尾的 `## Details`；搬出去時，放在 `<name>-detail.md`。
- 橫跨好幾條的主線和邊界情況細項（例如完整的返回碼清單），搬出去時放在 `main-detail.md`。
- 拆出去的 `<name>-<word>.md`，細項也放在 `<name>-detail.md`。
- 整份規範還只有一個檔時，所有細項都放在最後一節 `## Details`。

## 檔名與大小

### 檔名

| 檔 | 裡面放什麼 |
|---|---|
| `readme.md` | 入口：開頭介紹、`## Contents` |
| `index.md` | `## Contents` 太長時搬到這裡 |
| `usage.md` | 用量摘要，可有可無：只列用量，並指向定義這些用量的條；本身不放任何條 |
| `main.md` | 主線 |
| `<word>.md` | 一條支線，例如 `hook.md`；可以用連字號，例如 `as-kernel.md` |
| `<name>-<word>.md` | 從 `<name>.md` 按概念拆出來的檔，例如 `main-metatable.md` |
| `<name>-detail.md` | `<name>.md` 的細項，例如 `main-detail.md`、`hook-detail.md` |
| `impl.md` | 實作檔：別的實作可以在哪些地方做得不一樣；不算在四個區塊裡（見 [structure-impl.md](structure-impl.md)） |
| `decl.json` | 這個夾的介面 decl 檔：用 requires 判斷物件是否符合介面；手寫；只放在主樹 |
| `decl/` | 一個 `decl.json` 會超過 8 KB 時，用 `decl/<page>.json`，每個要檢查的頁面各一個 decl 檔；比 `decl.json` 先讀（見 aos規範/base 的 decl）；只放在主樹 |
| `test/` | 會改東西或等待的 decl 檔（`test/*.json`），加上搭配的腳本；只有 `aos decl --check --test` 會讀；只放在主樹 |

- 檔名用小寫英文字，越短越好。不用中文，也不加編號（不用 `NN-`）。
- `readme`、`index`、`usage`、`main` 不拿來當支線或子領域的名稱；`detail` 只用在細項；`impl` 只用在實作檔。

### 大小

建議上限：`readme.md` 是 4 KB，其他每個檔是 8 KB。

- 如果整份規範還小（四個區塊都放得進 4 KB 以內的 readme.md），就把四個區塊都留在 readme.md。
- 如果 readme.md 超過 4 KB，主線搬到 `main.md`，主線細項搬到 `main-detail.md`，每條支線各搬到自己的檔。readme.md 只留開頭介紹（「由來」算在開頭介紹的區塊裡）和 `## Contents`。
- 如果 `<name>.md` 超過 8 KB，細項搬到 `<name>-detail.md`；剩下的按概念拆成 `<name>-<word>.md`，必須先讀的部分留在 `<name>.md`。不要按長度切成兩半。
- 如果 `<name>-detail.md` 超過 8 KB，就用同樣的方式拆成 `<name>-detail-<word>.md`。如果對應到某個 `<name>-<word>.md`，就用同一個字。
- 如果 `## Contents` 超過 10 列，或會讓 readme.md 超過 4 KB，就搬到 `index.md`，在 readme.md 留一行指向它。
- 也可以合回去：東西變少時就合回去；`index.md` 不到 10 列時，就合回 readme.md。

### 什麼時候變成夾

拆出去的 `<name>-*` 檔可以留在 `<name>.md` 旁邊。檔多了就搬進 `<name>/` 夾：建議超過 5 個就搬。例如：有 6 個 `hook-*.md` 檔就變成 `hook/`。

夾裡的名稱：

| 原本 | `<name>/` 裡的支線 | `main/` 裡的主線 |
|---|---|---|
| `<name>.md` | `<name>/main.md` | `main/main.md` |
| `<name>-detail.md` | `<name>/main-detail.md` | `main/detail.md` |
| `<name>-<word>.md` | `<name>/<word>.md` | `main/<word>.md` |
| 某個 `<word>` 的細項 | `<name>/<word>-detail.md` | `main/<word>-detail.md` |

- 支線變成夾後，裡面照樣擺。它還是原本那份規範的支線：引用裡面的條時，用那份規範和標題來指。
- `main/` 裡沒有 readme.md：入口還是上一層的 readme.md，那裡的 `## Contents` 會列出 `main/` 裡的每個檔。

細項也要有自己的細項時（也就是會出現 `<name>-detail-<word>-detail` 這樣的名稱），`<name>` 就一定要變成夾。

- 規範一旦有能跑的檔或有子領域，就算檔很少，也要用夾。
- 夾旁邊不能有同名的 `.md` 檔：`hook.md` 一旦變成夾，入口就是 `hook/readme.md`。
- 最小的規範可以只是一個小程式（三合一）：四個區塊放在程式開頭的註解裡。

最大的樣子：

```
<name>/
├── readme.md            always
├── index.md             when contents is too long
├── usage.md             usage summary, optional
├── main.md, main-<word>.md, main-detail.md
├── main/                main with many splits; no readme.md
├── <word>.md, <word>-<word>.md, <word>-detail.md   one branch
├── <word>/              a branch with many splits
├── impl.md              implementation file; impl/ when large
├── decl.json            the decl file, master tree only
├── decl/                decl files, one per page, when decl.json is big
├── test/                decl files that change things or wait, and their scripts, master tree only
├── .exec .aosm          runnable files and pointers
└── <subdomain>/         another spec, not a branch
```

## readme.md 與 index.md

readme.md 是先讀的入口：先放一句話，再放開頭介紹、`## Why`（可省略），最後放 `## Contents`。整份規範還小時，四個區塊也放在這裡。

`## Contents` 裡，除了 readme.md，夾最上層的每個項目各占一列，說明那是什麼。分成主線、支線、子領域來列；細項跟在對應的項目後面。能跑的檔、`decl.json`、`decl/`、`test/` 要分開列。`ls` 看不到 `.exec`，所以一定要列出來。

搬到 index.md 後，readme.md 最後留一行「夾裡有什麼見 index.md」，並附上連結。

整棵樹最上層的 readme.md 也可以在 `## Contents` 正前面放 `## How to read`，說要從哪裡開始、要讀哪些檔。

## 標題

條不用「1. 2. 3.」編號；每條各有一個標題。

- 主線和支線裡的每一條都有標題，底下可以有小標題。
- 細項不另外取名：在 `## Details` 底下，用對應那條的標題文字當鍵。鍵只對標題文字，不對標題層級。
- 同一份規範裡（所有檔一起算），每條的標題都不能重複，這樣每個細項的鍵才會剛好對應一條。如果兩條會同名，就把標題寫得更明確，好分得出來；不要加編號或節名。
- 新條放在內容相近的條旁邊；有 `(1)`、`(2)` 的標題要跟著重排編號。
- 附屬的條緊跟在它所屬的那條後面。新標題能用所屬那條的名稱開頭就用；原有的標題不改名。如果同時屬於兩條，就跟在先出現的那條後面，後出現的那條用標題文字提到它。例如：同時屬於 exec 和 add 的條跟在 exec 後面。
- 要刪掉一條，就把整個標題和同名的細項段落一起刪掉。不要留空殼。
- 要改一條的標題，就把細項裡的同名標題和所有提到這個標題的地方一起改掉。
- 重寫時，不要合併或刪掉任何條：原本每一條都各用一個標題，只拆成主要句子和細項。

### 大題

大題是一組功能的名稱，裡面只放條。

- 每個檔分開算條數：主線檔或支線檔超過 8 條，就按功能分成大題；8 條以下（含 8 條）就不分大題。細項檔和 readme.md 不分大題。
- 有大題的檔，大題用 `##`，條用 `###`；沒有大題時，條照樣從 `##` 開始。
- 大題不是條，也不是細項的鍵。
