這份說明 spec 裡的規範怎麼分、怎麼擺、怎麼寫：main.md 說怎麼分（四塊和順序），structure.md 說怎麼擺，writing.md 說怎麼寫，writing-decl.md 說宣告檔怎麼寫。

# spec：規範怎麼分、怎麼擺、怎麼寫

← [spec](../readme.md)

要在 spec 裡寫或改規範，先讀這幾份檔。這幾份檔是規則，本身不分成四塊。

## 夾裡有什麼

| 檔 | 說什麼 |
|---|---|
| [main.md](main.md) | 規範怎麼分：四塊、子領域不是支線、順序、一個領域本身怎麼分 |
| [structure.md](structure.md) | 規範怎麼擺：支線和細項放哪裡、檔名和檔的大小、什麼時候把檔改成夾、入口檔、標題和主題 |
| [structure-run.md](structure-run.md) | 從 structure.md 拆出來，說能跑的檔：`.exec` 和 `.aosm` 裡放什麼、程式的其他檔、兩種語言的檔案樹共用什麼；也說怎麼檢查規範夾：檢查工具會回什麼，還有 `ok` 是什麼意思 |
| [structure-impl.md](structure-impl.md) | 從 structure.md 拆出來，說實作檔：什麼留在規範裡、什麼放到 `impl.md`、`impl.md` 怎麼擺、移走標題時原地留什麼、`impl/std/` 是什麼 |
| [writing.md](writing.md) | 規範怎麼寫：怎麼措辭、作業系統、什麼不用寫、怎麼編排（包括原因和用到的術語）、連結、怎麼選字 |
| [writing-decl.md](writing-decl.md) | 從 writing.md 拆出來，說宣告檔：和文字說明擺在一起、放哪裡、所有 `requires` 的返回碼都是 0、先探測、有條件才做的反向檢查、可選項目、文字要完全一樣、各級用字、測試、證明 |

能跑的檔：檢查工具 `.exec`，以及它的其他檔 `speccheck.py`、`specsame.py` 和 `specread.py`。`.exec <target> [--same-as <other>]` 會告訴你 `<target>` 夾有沒有照這幾份檔說的方式擺；`<other>` 是另一種語言的檔案樹裡對應的夾。它會回什麼，見 structure-run.md；怎麼用、會檢查什麼，見檔頭的註解。
