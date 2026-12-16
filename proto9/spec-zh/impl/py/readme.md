這份是實作規範 Python 部分的入口：aos 的 Python 程式碼怎麼擺、怎麼寫，疊在各語言共通的規矩上面。

# py：Python

← [impl](../readme.md)

Python 程式碼先照 aos規範/impl 的主線。這份補 Python 自己的：入口與模組長什麼樣、模組怎麼找與怎麼 import、失敗在程式裡怎麼往上傳、怎麼跑別的程式與寫檔、寫法、要跑的檢查。unix 與 Windows 不一樣的地方在支線 os.md。

例子取自 `proto9/aos`、`proto9/tool/speccheck`、`proto9/experiments/agent-1207`。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 入口與模組、import、錯誤、行程與檔案、寫法、檢查 |
| 支線 | [os.md](os.md) | 在 unix 與 Windows 上：不一樣的收在一個模組、sock、檔案、跑程式 |

會跑的：沒有。
