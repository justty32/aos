這份是 agent 的擴充 compact 的規範：對話太長時，把前面一大段換成一則摘要。

# compact：擴充 compact

← [agent](../readme.md)

compact 只當 agent 的擴充存在。`X agent compact` 壓一次：先 `ctl pause`，問一次自己的 llm 寫摘要，用 `history summarize` 換掉前面那一段，再 `ctl resume`，用 emit 發事件。是語法糖，沒有另外的機制；system 不動。

要壓 agent 的對話、要寫自動壓的 hook 的人要讀。

## 由來

對話越長，每次問模型送的越多，最後會超過模型收得下的。compact 用 agent 現成的 pause、llm、history summarize 把舊的一段濃縮成一則，讓對話能接著用。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 當擴充（誰能帶、帶上與拿掉、東西在哪、停與再起）、停、換掉哪一段、寫摘要、換、接著做、失敗、事件、自動壓、用量 |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：status 那一行、切的地方、問 llm 的 stdin、摘要那則的樣子、失敗時 |
| 實作 | [impl.md](impl.md) | 規範不要求：出廠的兩支自動壓的 hook `compact_auto`、`compact_idle`，放在哪、門檻怎麼設 |

會跑的：沒有。
