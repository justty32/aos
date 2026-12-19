這份是 spec 裡的規範怎麼分、怎麼擺、怎麼寫：怎麼分見 main.md（四塊、先後順序），怎麼擺見 structure.md，怎麼寫見 writing.md。

# spec：規範怎麼分、怎麼擺、怎麼寫

← [spec](../readme.md)

寫或改 spec 裡的規範前要讀這幾份。這幾份是規則，自己不分四塊。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| [main.md](main.md) | 規範怎麼分：一份規範固定四塊、子領域不算支線、先後順序、領域自己的分法 |
| [structure.md](structure.md) | 規範怎麼擺：支線與細項放哪、檔名與大小、什麼時候變成夾、入口、標題與大題 |
| [structure-run.md](structure-run.md) | 從 structure.md 拆出來的「會跑的」：`.exec`、`.aosm` 各放什麼，一支程式的其他檔，兩個語言的樹共有什麼；檢查一個規範夾：檢查器怎麼答、答 `ok` 代表什麼 |
| [structure-impl.md](structure-impl.md) | 從 structure.md 拆出來的「實作檔」：什麼留在規範、什麼搬去 `impl.md`，`impl.md` 怎麼擺，標題搬走時原地留什麼，`impl/std/` 是什麼 |
| [writing.md](writing.md) | 規範怎麼寫：用字、作業系統、不放的、版面（含由來、用到的詞）、連結、用詞 |

會跑的：這棵樹沒有。檢查器在英文樹，是 `proto9/spec/spec/.exec`，旁邊還有它的 `speccheck.py`、`specsame.py`、`specread.py`：`.exec <target> [--same-as <other>]` 判 `<target>` 這個夾是不是照這幾份擺的，`<other>` 是另一個語言那棵樹的同一個夾。答法見 structure-run.md；用法、查哪些寫在它開頭的說明裡。
