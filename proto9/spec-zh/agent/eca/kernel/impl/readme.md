這份是 eca kernel 規範實作檔的入口：標準的 eca kernel 與 eca-run 自己的選擇，規範不要求。

# kernel：實作

← [kernel](../readme.md)

這個夾裡的規範都不要求：別的 eca kernel 可以選別的、可以完全不設上限，也可以什麼都不量（見 aos規範/impl/std）。下面的 K 是標準的 eca kernel。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 原始碼夾與指令、K 底下的檔、key 與 scope 那行、停、標準的上限與 `limit set`、讀數、怎麼判、怎麼量、沒有硬上限、帳本、不做的事；細項在檔尾 |
| 支線 | [run.md](run.md) | `aos-eca-run`，每次起 CLI 前面套的那支：拿名額與拿著、那 30 秒、把 CLI 起在 systemd scope 裡、返回碼、訊號、`X/eca/slot`；細項在檔尾 |

會跑的：沒有。程式在 `proto9/lib/agent/eca/kernel`。
