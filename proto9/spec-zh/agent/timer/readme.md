這份是 agent 的子領域 timer 的規範：時間到了，替 agent 去跑一支程式。

# timer：timer 規範

← [agent](../readme.md)

hook 是事件到了，timer 是時間到了。`X agent timer add` 排一個（每隔多久、多久之後、某個時刻），到點就跑一次目標；`rm`、`ls` 拿掉與列出。timer 是 agent 的一部分，到點替它跑目標；agent 停著、睡著時它也停著，錯過的照排法補或不補。

要讓 agent 定時做事的人，與做 agent 的人要讀。

## 由來

agent 只在有人說話、有事件時才動。要它每天、每隔一陣子做一件事，就要有個東西照時鐘去叫它；timer 是 agent 自己帶的那一個。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 跑在哪、接上 agent（設定、起停、timer 跑不了、agent 沒了）、`add`、`rm`、`ls` 的意思、到點、錯過、失敗、log、agent 忙時、叫醒、誰能用 |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：`add` 的時間寫法與目標、`ls` 各欄裝什麼 |
| 實作 | [impl.md](impl.md) | 規範不要求的：timer proc、它的起停與再起、它的數字、log 的行、名單放哪 |

宣告：`decl.json`（只在英文那棵樹），`add`、`rm`、`ls` 的形狀（用法、旗標、預設、stdin、stdout）；agent 把它掛在 `agent timer` 底下。

會跑的：沒有。
