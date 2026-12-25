agent 的信：信箱、收件口（mail door）、交信程式與新信通知的 hook。

# lib/agent/mail

← [lib](../../README.md)｜規範：[spec/agent/mail](../../../spec/agent/mail/readme.md)、實作在 [impl.md](../../../spec/agent/mail/impl.md)（mail_notify、mail_gate）

## 入口

- `mail-exec`：`X/agent/mail/.exec`，agent 第一次起來時連到這裡。只收 `put`（信在 stdin）與 `help`，由寄件的一方跑、不是 X 跑；X 在跑就交給它，沒在跑就放進 spool。
- `mail-put <R>`：寄件的一方自己把一封信（stdin）放進 R 的收件口，在自己的行程裡做、不跑 R 的任何東西；給測試與腳本用。
- `mail_notify`：`new_mail` 上的通知 hook（sh），出廠的原始碼夾預設掛著（`S/agent/hooks/new_mail/notify/mail_notify` 連到這裡），對 agent 自己說一行新信摘要。
- `mail_gate`：可以頂替 `mail_notify` 的通知 hook，預設不掛；掛法見 impl.md。

## 模組

- `agentmail.py`：agent 這邊的信（put、send、ls、show、rm）、存在 save.json 的信箱、`new_mail` 事件。
- `maildoor.py`：收件口 `X/agent/mail/door/`（`.sock` 一次收一封、收進 spool 裡的）。
- `mailput.py`：寄件的一方把信放進收件口（`put_to`），agent 的 mail send 與 `mail-put` 共用。
- `mailspool.py`：信的檢查、spool、大小上限與字樣，以上幾支共用。
- `mailgatetell.py`：`mail_gate` 對 agent 說什麼：新信時、agent 閒下來時的摘要（字樣同 `mail_notify`）。
- `mailgaterules.py`：`mail_gate` 的規則檔、記下說過哪些信、它的 log 行、每封信怎麼判。
- `mailgatefree.py`：`mail_gate` 看 agent 現在能不能說（閒著、eca 畫面裡沒有一輪在跑）、context 多大，與對 agent 發的請求。

## 這夾自己的上限

規範只說要有上限、超過怎麼拒，數字是這份程式的：

| 什麼 | 上限 | 常數 |
|---|---|---|
| 一封信 | 1 MiB（送來的與照信箱存的樣子重寫的都算） | `mailspool.MAIL_MAX` |
| 一個 spool | 2000 個項目或 32 MiB，滿了回 1；收件人的 `agent/mail/limits.json`（`{"letters": N, "bytes": N}`）可改 | `mailspool.SPOOL_LETTERS`、`SPOOL_BYTES`、`box_limits` |
| 一個寄件人 | 上面兩個數字各四分之一（至少 1 封、1 MiB），spool 與信箱都算；`sender_letters`、`sender_bytes` 可改。寄件人在盒子裡就看是誰的盒子（`maildoor.mail_who`、`aos_boxof`），不然看 `from` | `mailspool.SHARE`、`maildoor.mail_hold` |
| 信箱（沒讀的） | 2000 封或 32 MiB（同一個 `limits.json` 可改），滿了不收、spool 裡的等著 | 同上 |
| 交信 | 連上 5 秒，之後 20 秒內交完、回完，超過回 124 | `mailput.CONNECT_WAIT`、`REPLY_WAIT` |
| 收件人的回覆 | 最多讀 64 KiB；給人看的切成一行 200 字（根的路徑整條留著） | `mailspool.REPLY_MAX`、`SAID_MAX` |
| 收件口的 `.sock` | 同時 32 條、10 秒內送完、5 秒沒動靜就斷（`idle_seconds` 可改，最多 10）、滿了頂掉連了 1 秒以上還沒送完的最舊那條、第一行 4 KiB、之後最多 2 MiB | `maildoor.DOOR_*`、`mailspool.IDLE_WAIT` |
