執事（butler）這一側不叫模型的程式：把寄給使用者的信抄一份給執事的 hook、使用者寄信時頭尾那段固定的字、叫翻譯員翻一封信的工具程式、記下班時間並在下班前叫港口出港的程式。

# lib/agent/butler

← [lib](../../README.md)｜計畫：[user-butler-1217](../../../../thinking/2026-12/17/user-butler-1217/README.md)（03 信怎麼走、13 再確認、14 翻譯、16 翻譯員、19 下班前出港）｜沒有對應的規範夾：這一夾只用到 agent、mail、hook 現有的呼叫

執事與翻譯員本身是兩個出廠的原始碼夾 `src/eca-butler`、`src/eca-translator`（系統提示在 `install/eca-butler-system.md`、`install/eca-translator-system.md`）；這裡是它們旁邊固定的程式，同樣的輸入每次結果一樣。

## 入口

| 入口 | 誰叫 | 做什麼 |
|---|---|---|
| `mail_copy <執事的根> <topic> [<每小時幾封>]` | 掛在使用者那一隻的 `new_mail` 上（通知用的 hook） | 每封收到的信抄一份寄給執事，記一行 |
| `mail_copy --mark-seen <使用者的根>` | 掛 hook 之前人打一次 | 把信箱裡現有的信都記成處理過，不抄 |
| `mail_wrap [--title-line] [--confirm <檔>]` | 使用者寄信的那個指令（`me mail send`） | stdin 的內文頭尾各接一段 `confirm.txt` 的字，印到 stdout |
| `mail_translate <抄本號碼>` | 執事的工具 `tool/base/mail_translate`（`AOS_AGENT_SELF` 是執事） | 叫翻譯員翻那一份抄本、檢查、存檔、記帳 |
| `leave_set [HH:MM \| clear]` | 執事的工具 `tool/base/leave_set`；使用者的 `me leave` | 記今天的下班時間（使用者設定了何時會關機離開），換掉執事身上只跑一次的 timer `leave-sail`；`clear` 清空（`none` 同義），不給字是看 |
| `leave_sail` | 那個 timer（下班前 5 分鐘） | 每個港口出港一次，經 attention 告訴使用者 |
| `leave_ask` | 執事身上每 30 分鐘的 timer `leave-ask`（人掛一次） | 今天沒說下班時間就問一次 |

掛 hook 的那一行（對跑著的使用者那一隻發請求）：

```sh
aos req $U agent hook new_mail add --name mail_copy -- $AOS_HOME/lib/agent/butler/mail_copy $U/kernel/procs/butler butler-in
```

## 模組

- `butlerio.py`：共用的小東西：發一個 `aos req`、讀信箱（`mail ls --in -a -j`，看不算讀）、一行一筆的 JSON 檔、夾的鎖、一個根在不在這棵樹裡、長路徑印短、寫給使用者的字。
- `mailcopy.py`：`mail_copy` 的本體。
- `butlerwrap.py`：`wrap(text, title_line=False, path=None)`，`mail_wrap` 與替使用者寄答案信的程式共用。
- `mailtranslate.py`：`mail_translate` 的本體；`translatecheck.py`：不問模型檢查一份譯文。
- `butlerleave.py`：`leave_set`、`leave_ask` 的本體（`leave_sail` 的 `sail` 由這裡轉出）。
- `butlersail.py`：`leave_sail` 的本體：每個港口出港一次、經 attention 告訴使用者。
- `butlerleavestate.py`：下班那三支共用的：今天的 `leave.json`、`leave-conf.json`。
- `confirm.txt`：那段固定的字：頭、單獨一行 `---`、尾。英文（收信的是 agent）。回話的不是使用者時用 `confirm-named.txt`、`confirm-unsaid.txt`。
- `butler-words.json`：程式寫給使用者看的中文字樣（譯本檔第一行、「只譯了開頭」那一行、下班前出港的幾句）；程式裡不寫死；執事的夾裡放同名的檔，寫了的鍵蓋過這份。

## 規則

- `mail_copy`（用 `mail ls -j` 拿全文、紀錄 `copies.jsonl`、略過名單、抄本格式、冒充條子）：[docs/mailcopy.md](docs/mailcopy.md)
- `mail_translate`（翻譯員在哪、不叫模型的情形、超長只送開頭、檢查譯文、`ledger.jsonl`）：[docs/mailtranslate.md](docs/mailtranslate.md)

## 下班前出港

`leave_set`、`leave_sail`、`leave_ask` 的檔、設定、規則與掛 timer 的那一行在 [leave.md](leave.md)。

## 這夾自己的做法、怎麼試

見 [docs/notes.md](docs/notes.md)。
