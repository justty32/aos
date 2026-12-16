這份是 agent 的擴充 goal 的規範：給 agent 一個目標，它自己停下來時就提醒它，直到目標完成。

# goal：擴充 goal

← [agent](../readme.md)

goal 只當 agent 的擴充存在。`X agent goal set` 給一個目標，同時掛上一支 hook 與一支工具：agent 每做完一輪，hook 就叫 `goal remind` 催它；它自己用工具說做完了，就不再催。是 hook、工具、emit 的語法糖，沒有另外的機制。

要給 agent 目標、要寫叫 goal 的 hook 的人要讀。

## 由來

agent 答完一輪就停下來等下一句。要它朝一個目標一直做下去，就要有人在它停下來時再推它一下；goal 用 agent 現成的 hook 與工具做這件事。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 當擴充（誰能帶、帶上與拿掉、東西在哪、停與再起）、`goal`、`set`、`done`、`clear`、`remind`、三個事件 |
| 實作 | [impl.md](impl.md) | 規範不要求：`goal set` 掛上的 hook 與工具放在哪 |

會跑的：沒有。
