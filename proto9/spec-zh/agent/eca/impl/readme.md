這份是 eca 規範實作檔的入口：標準的 eca 自己的選擇，規範不要求。

# eca：實作

← [eca](../readme.md)

這個夾裡的規範都不要求：別的 eca 可以用別的方式留住畫面、選別的數字。補某一條的那一節用那一條的標題。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 每個 CLI 前面套 `aos-eca-run` 與怎麼認出它的拒絕、畫面是 tmux（名字、按鍵、環境變數）與畫面的名額怎麼交給窗格、怎麼關與發現畫面不在了、peek 印的行、話怎麼中途接進正在跑的一輪（`X/eca/interject/`）、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標 |
| 支線 | [eca-usage.md](eca-usage.md) | 怎麼叫 `eca-usage`、怎麼讀閒著的畫面、怎麼送 `/usage`、印什麼 |
| 支線 | [guard.md](guard.md) | Claude Code 每一次起動時護欄怎麼掛、判到的每一步記在哪些檔 |

會跑的：沒有。實作是 `proto9/lib/agent/eca` 的 eca。
