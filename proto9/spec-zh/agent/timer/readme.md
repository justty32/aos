這份是 agent 的子領域「timer」的規範：agent 排定的時間一到，就替它跑一支程式。

# timer：timer 規範

← [agent](../readme.md)

hook 在事件發生時觸發；timer 在排定的時間觸發。`X agent timer add` 排定一個目標，可以每隔一段時間跑、延遲後跑，或在指定的時間跑；`rm` 和 `ls` 是刪除和列出排程。timer 是 agent 的一部分，時間到了就跑每個目標。agent 停了或睡著時，timer 也停；錯過的那幾次，照排程補跑或略過。

要替 agent 排工作，或要做一個 agent，就讀這份。

## 由來

agent 只有在有人跟它說話或有事件發生時才會動。要它每天做事或隔一段時間做事，就得有東西照時鐘去叫它。timer 在 agent 裡做這件事。

## 夾裡有什麼

| Group | Name | What it is |
|---|---|---|
| 主線 | [main.md](main.md) | 在哪裡跑、怎麼接上 agent（設定、停和起、timer 不能跑的時候、agent 不見了）、`add`、`rm`、`ls` 的意思、到期、錯過、失敗、log、agent 忙著、叫醒、誰能用 |
| 細項 | [main-detail.md](main-detail.md) | 主線某些條的邊角情形：時間格式和 `add` 的目標、`ls` 各欄放什麼 |
| 實作 | [impl.md](impl.md) | 規範不要求的部分：timer proc、它的起、停和再起、它的數字、它的 log 行、清單放在哪 |

宣告：`decl.json`，唯讀的檢查，看 agent 合不合這份規範（`add` 的 `help`、沒有 `--` 的 `add` 返回碼 2、`ls` 的各行）；`test/`，加一個 timer 再等它的檢查（`late.json`、`late.sh`），只在 `--test` 時跑。

可跑的檔：無。
