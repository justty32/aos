This file is the implementation file of the mail spec: where the shipped `mail_notify` is, and `mail_gate`, a hook that can stand in for it.

# mail: implementation

← [mail](readme.md)

Nothing in this file is required by the spec: another implementation may tell an agent about its mail in other ways.

## mail_notify

The file is `$AOS_HOME/lib/agent/mail/mail_notify`. The shipped sources hold `S/agent/hooks/new_mail/notify/mail_notify`, a small program that runs it through `$AOS_HOME`. Each part of its line lists at most 5 letters.

## mail_gate

`$AOS_HOME/lib/agent/mail/mail_gate` is a notify hook that can stand in for `mail_notify`. It is not registered by default. Register the same file on three events of one agent: `new_mail`, `status`, and `eca_stop`. Before registering it, remove `mail_notify` from `new_mail` (`X agent hook new_mail rm mail_notify`); otherwise both tell the agent about the same letters.

- On `new_mail` each letter goes through the rules; the first rule that matches wins, else `"default"`. `drop`: never told; the letter stays in the mailbox. `now`: told at once, in the words of `mail_notify`. `hold`: told at once when the agent is free, else kept for the summary.
- The summary: when the agent turns idle (`status`) or the CLI in its eca screen ends a turn (`eca_stop`), and the agent is free, the letters not told yet are told in one line, `[mail] N unread: ...`.
- Free: line 1 of `X/agent/status` is `idle`, no line starts with `yielded:` (a person has the screen), and no turn of the CLI in an eca screen is running.
- `"hold_when_context_over": N`: while the agent's context is over N tokens, held letters stay held until the next summary.
- The rules are in `$AOS_MAIL_GATE_RULES`, else `<source>/agent/mail-gate.json`. No rules file, or one that cannot be read: every letter is `hold`.

```
{"rules": [{"from": "*/thinking-recorder", "topic": "quotes", "do": "drop"},
           {"from": "*/argon", "do": "now"}, {"title": "*urgent*", "do": "now"}],
 "default": "hold", "hold_when_context_over": 150000}
```

`from` and `title` are globs on the whole value; `topic` is a string or a list of strings.
