這份是 mail 規範的實作檔：隨附的 `mail_notify` 和能代替它的 hook `mail_gate` 都在這裡。

# mail：實作

← [mail](readme.md)

規範沒要求照這份檔做：其他實作可以用別的方式通知 agent 有信。

## mail_notify

檔在 `$AOS_HOME/lib/agent/mail/mail_notify`。隨附的原始碼把它連結到 `S/agent/hooks/new_mail/notify/mail_notify`。它輸出的那一行，每一段最多列 5 封信。

## mail_gate

`$AOS_HOME/lib/agent/mail/mail_gate` 是個能代替 `mail_notify` 的通知 hook。預設不會註冊它。把同一個檔註冊到同一個 agent 的三個事件：`new_mail`、`status` 和 `eca_stop`。註冊前，先從 `new_mail` 移除 `mail_notify`（`X agent hook new_mail rm mail_notify`）；不然兩個 hook 都會通知 agent 有同樣的信。

- `new_mail` 發生時，每封信都會比對規則；以第一條符合的規則為準，沒有符合的就用 `"default"`。`drop`：永遠不通知，信留在信箱。`now`：馬上用 `mail_notify` 的說法通知。`hold`：agent 有空就馬上通知，沒空就留到摘要再通知。
- 摘要：agent 變成閒置（`status`），或它的 eca 畫面裡的 CLI 結束一輪（`eca_stop`）時，如果 agent 有空，就用一行通知還沒通知過的信：`[mail] N unread: ...`。
- 有空：`X/agent/status` 的第 1 行是 `idle`，而且 eca 畫面裡的 CLI 沒有正在跑的輪次。
- `"hold_when_context_over": N`：只要 agent 的上下文超過 N 個 token，擱著的信就繼續擱到下一次摘要。
- 規則放在 `$AOS_MAIL_GATE_RULES` 指定的檔，沒指定就用 `<source>/agent/mail-gate.json`。沒有規則檔，或規則檔讀不到時，每封信都當作 `hold`。

```
{"rules": [{"from": "*/recorder", "topic": "quotes", "do": "drop"},
           {"title": "NEEDS-USER*", "do": "now"}, {"title": "BLOCKED*", "do": "now"}],
 "default": "hold", "hold_when_context_over": 150000}
```

`from` 和 `title` 用 glob 比對整個值；`topic` 是一個字串或一串字串。
