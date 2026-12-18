這份是 llm kernel 規範實作檔的入口：標準的 llm kernel 自己的選擇，規範不要求。

# kernel：實作

← [kernel](../readme.md)

這個夾裡的規範都不要求：別的 llm kernel 可以選別的、可以完全不設上限，也可以誰都不告訴（見 aos規範/impl/std）。下面的 L 是標準的 llm kernel。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 名單的檔與鍵、出廠約定的三個模型名字、上限（`llm limit`、`limit set`、`L/llm/limits.json`）、它的讀數、什麼時候判斷、寫一串模型的 preset、後面回的 5、停線的檔、誰按的怎麼顯示；細項在檔尾 |
| 支線 | [notify.md](notify.md) | 通知：告訴誰、看哪些狀況與門檻、給員工的通知、`llm quiet`、寄窗口的信、`notify.json`、`window.json`；細項在檔尾 |

會跑的：沒有。程式在 `proto9/lib/llm/kernel`。
