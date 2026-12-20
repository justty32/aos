這份說明 spec 裡的規範怎麼擺：支線與細項放哪、檔名與大小、什麼時候要拆檔、什麼時候變成夾，還有入口檔、標題和大題的條。能跑的檔見 structure-run.md；實作的檔見 structure-impl.md。

# structure：規範怎麼擺

← [entry](readme.md)

## 支線與細項放哪

還小的時候，支線放在 `## Branches`，一條支線一個標題。搬出去後，每條支線各有自己的檔（見「檔名與大小」）。細項裡，每個 key 對應一條支線的標題。

- 細項跟著它所屬的檔：`<name>.md` 的細項放在檔尾的 `## Details`；搬出去後，放在 `<name>-detail.md`。
- 主線細項，以及跨好幾條的特殊情況（例如返回碼的完整清單），搬出去後放在 `main-detail.md`。
- 拆出去的 `<name>-<word>.md`，細項也放在 `<name>-detail.md`。
- 整份規範還是一個檔時，所有細項都放在最後一節 `## Details`。

## 檔名與大小

### 檔名

| 檔 | 放什麼 |
|---|---|
| `readme.md` | 入口：簡介、`## Contents` |
| `index.md` | `## Contents` 太長時搬來這裡 |
| `usage.md` | 用法總表，可有可無：只列出用法，並指向定義它們的條；自己沒有條 |
| `main.md` | 主線 |
| `<word>.md` | 一條支線，例如 `hook.md`；可以用連字號，例如 `as-kernel.md` |
| `<name>-<word>.md` | 按概念從 `<name>.md` 拆出來，例如 `main-metatable.md` |
| `<name>-detail.md` | `<name>.md` 的細項，例如 `main-detail.md`、`hook-detail.md` |
| `impl.md` | 實作檔：別的實作可以做得不一樣的地方；不在四塊之內（見 [structure-impl.md](structure-impl.md)） |
| `decl.json` | 夾的介面的 decl 檔：用來判斷一個物件合不合這個介面的 requires（見 aos規範/base 的支線 decl），手寫；只在 master tree 裡（見 [structure-run.md](structure-run.md)） |
| `test/` | 會改東西或會等的 decl 檔（`test/*.json`），加上它們跑的 script；只給 `aos decl --check --test` 讀；只在 master tree 裡 |

- 檔名用小寫英文字，越短越好。不用中文，不編號（不用 `NN-`）。
- `readme`、`index`、`usage`、`main` 不拿來當支線或子領域的名字；`detail` 只給細項用；`impl` 只給實作檔用。

### 大小

建議上限：`readme.md` 4 KB，其他每個檔 8 KB。

- 整份規範還小（四塊都放得進 readme.md，不超過 4 KB），四塊就都放在 readme.md。
- readme.md 超過 4 KB，主線搬到 `main.md`，它的細項搬到 `main-detail.md`，每條支線各搬到自己的檔。readme.md 只留簡介（「由來」算簡介那一塊）和 `## Contents`。
- `<name>.md` 超過 8 KB，細項搬到 `<name>-detail.md`；其餘的按概念拆成 `<name>-<word>.md`，要先讀的留在 `<name>.md`。不要照長度對半切。
- `<name>-detail.md` 超過 8 KB，用同樣的方法拆成 `<name>-detail-<word>.md`。如果它對得上某個 `<name>-<word>.md`，就用同一個 word。
- `## Contents` 超過十列，或會讓 readme.md 超過 4 KB，就搬到 `index.md`，readme.md 留一行指過去。
- 可以合回去：變小了就合回去；`index.md` 不到十列時，合回 readme.md。

### 什麼時候變成夾

拆出去的 `<name>-*` 檔可以留在 `<name>.md` 旁邊。多了就搬進夾 `<name>/`：超過五個是建議的時機；早一點也可以。例子：六個 `hook-*.md` 檔就變成 `hook/`。

夾裡面的名字：

| 以前 | 支線在 `<name>/` | 主線在 `main/` |
|---|---|---|
| `<name>.md` | `<name>/main.md` | `main/main.md` |
| `<name>-detail.md` | `<name>/main-detail.md` | `main/detail.md` |
| `<name>-<word>.md` | `<name>/<word>.md` | `main/<word>.md` |
| 某個 `<word>` 的細項 | `<name>/<word>-detail.md` | `main/<word>-detail.md` |

- 由支線變成的夾，裡面的擺法一樣。它還是那份規範的一條支線：引用它的條時，用那份規範加標題。
- `main/` 沒有 readme.md：入口還是上一層的 readme.md，它的 `## Contents` 列出 `main/` 裡的每個檔。

細項還要有自己的細項時（會出現 `<name>-detail-<word>-detail` 這樣的名字），`<name>` 就一定要變成夾。

- 有能跑的檔，或有子領域的規範，就算檔很少也是夾。
- 夾旁邊不放同名的 `.md`：`hook.md` 變成夾後，入口是 `hook/readme.md`。
- 最小的規範可以是一支小程式（三合一）：四塊放在程式最上面的註解裡。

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
├── test/                decl files that change things or wait, and their scripts, master tree only
├── .exec .aosm          runnable files and pointers
└── <subdomain>/         another spec, not a branch
```

## readme.md 與 index.md

readme.md 是最先讀的入口：一句話、簡介、`## Why`（可有可無），最後是 `## Contents`。整份規範還小的時候，四塊也放在這裡。

`## Contents` 為夾最上層除了 readme.md 以外的每一項各列一列，說明它是什麼。分組列：主線、支線、子領域；細項跟在它所屬的項後面。能跑的檔、`decl.json` 和 `test/` 另外列。`.exec` 在 `ls` 裡看不到，所以一定要列。

搬到 index.md 之後，readme.md 最後留一行「夾裡有什麼見 index.md」，加上連結。

整棵樹最上面的 readme.md 還可以有 `## How to read`，就在 `## Contents` 前面：從哪裡開始讀、讀哪些檔。

## 標題

條不編號「1. 2. 3.」；每一條有一個標題。

- 主線和支線裡的每一條都有標題；標題底下可以有小標題。
- 細項不另外取名：在 `## Details` 底下，用跟對應那一條一樣的標題文字當 key。key 只對標題文字，不管標題是幾級。
- 同一份規範裡（所有檔加起來），條的標題不能重複，這樣每個細項 key 剛好對到一條。兩條會同名時，把標題寫得更具體來分開；不要加編號或節名。
- 新的一條放在內容相近的條旁邊；帶 `(1)`、`(2)` 的標題要跟著重新編號。
- 從屬的條緊接在它所屬的那一條後面。新標題盡量用那一條的名字開頭；已有的標題不改名。同時屬於兩條的，跟在第一條後面；後面那條用標題文字提到它。例子：同時屬於 exec 和 add 的條，跟在 exec 後面。
- 要刪一條，就把整個標題和細項裡同名的那一節一起刪。不留空殼。
- 要改某一條的標題，細項裡同名的標題和所有提到它的地方都要一起改。
- 重寫時，不合併也不刪條：現有的每一條變成一個標題，只拆成它的主要句子和它的細項。

### 大題

大題是一組功能的名字；裡面只放條。

- 按檔數條：一個主線或支線檔超過八條，就按功能拆成大題；八條或以下，就不分大題。細項檔和 readme.md 不拆。
- 有大題的檔，大題用 `##`，條用 `###`；沒有大題的，條還是從 `##` 開始。
- 大題不是條，也不是細項的 key。
