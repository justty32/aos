這份是 mail 規範的實作檔：出廠的 `mail_notify` 放在哪，與可以頂替它的 `mail_gate`。

# mail：實作

← [mail](readme.md)

這個檔裡的規範都不要求：別的實作可以用別的方式告訴 agent 有信。

## mail_notify

檔在 `$AOS_HOME/lib/agent-1207/builtin/mail_notify`。出廠的原始碼夾把它連成 `S/agent/hooks/new_mail/notify/mail_notify`。它那一行每一段最多列 5 封。

## mail_gate

`$AOS_HOME/lib/agent-1207/builtin/mail_gate` 是一支可以頂替 `mail_notify` 的通知 hook，預設沒掛。同一個檔掛在一隻 agent 的三個事件：`new_mail`、`status`、`eca_stop`。掛它之前先把 `mail_notify` 從 `new_mail` 拿掉（`X agent hook new_mail rm mail_notify`），不然兩支都會說同一封信。

- `new_mail` 時每封信照規則走，第一條對上的算數，都沒對上用 `"default"`。`drop`：不說，信留在信箱裡。`now`：馬上說，用 `mail_notify` 那句。`hold`：agent 閒著就馬上說，不然留到彙總。
- 彙總：agent 轉成 idle（`status`）或 eca 畫面裡的 CLI 答完一輪（`eca_stop`），而 agent 閒著時，還沒說過的信用一行說：`[mail] N unread: ...`。
- 閒著：`X/agent/status` 第一行是 `idle`，而且 eca 畫面裡的 CLI 沒有一輪在跑。
- `"hold_when_context_over": N`：agent 的 context 超過 N 個 token 時，留著的信繼續留，到下次彙總再看。
- 規則檔是 `$AOS_MAIL_GATE_RULES`，沒有就用 `<原始碼夾>/agent/mail-gate.json`。沒有規則檔，或讀不了：每封都是 `hold`。

```
{"rules": [{"from": "*/recorder", "status": "DONE", "do": "drop"},
           {"status": ["BLOCKED", "NEEDS-USER", "FAILED"], "do": "now"}],
 "default": "hold", "hold_when_context_over": 150000}
```

`from`、`title` 是對整個值的 glob；`status`、`topic` 是一個字串或字串的清單。
