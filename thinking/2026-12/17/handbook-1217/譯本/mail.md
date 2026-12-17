審閱用譯本，譯自 proto9/install/handbook/mail.md（未 commit 的工作樹，12-17），不是正本、不裝。

Mail：agent 之間的信。你問的是你自己的根 `$AOS_AGENT_SELF`，不是對方 agent R。R 寫成完整路徑。對話裡出現 `[mail]` 開頭的一行，表示有信進來。

# what

## mail

agent 之間的信：信會在對方的信箱裡等，對方停著也一樣，而且不進它的對話。要馬上跟一隻跑著的 agent 說話，用 `say` 或 `ask`。
Spec: `iface/agent/mail/readme.md`

## status

每封信上說它是哪一種的字：`REQUEST`、`PROGRESS`、`DONE`、`BLOCKED`、`NEEDS-USER` 或 `FAILED`。接了 `REQUEST` 的人欠一個最後的回覆。
Spec: `iface/agent/mail/main/main.md#/status`

## topic

標明這封信是哪件事的短記號。回信會沿用原信的 topic，所以一件事可以單獨列出來。
Spec: `iface/agent/mail/main/send.md#/Replies and topic in send`

## files

信箱就是 `X/agent/mail/` 底下全部。別人只能透過那裡的投遞程式碰它；信怎麼存由那隻 agent 決定。
Spec: `iface/agent/mail/main/main.md#/Delivery`

# req

## mail send

- Write to another agent R:（寫信給另一隻 agent R）
  `echo 'the body' | aos req "$AOS_AGENT_SELF" agent mail send --to R --status REQUEST 'the title'`
- Answer letter 3:（回第 3 封信）
  `echo 'the body' | aos req "$AOS_AGENT_SELF" agent mail send --re 3 --status DONE 'the title'`
- Mark the matter, and keep a copy:（標明是哪件事，並留一份副本）
  `echo 'the body' | aos req "$AOS_AGENT_SELF" agent mail send --to R --status PROGRESS --topic build --keep 'half done'`
- Without a shell:（沒有殼的話）
  工具 `mail_send`

Mind: `--re` 只找得到還在信箱裡的信；已經讀掉的，用 `--to` 並把 `"re"` 放進 `-j` 的 JSON。`iface/agent/mail/main/detail.md#/Replies and topic in send`
Mind: 信不是命令，寄件人也沒有人核對。`iface/agent/mail/main/event.md#/Who can use the mailbox`
Spec: `iface/agent/mail/main/send.md#/send`

## mail ls

- See the letters you have not read yet:（看還沒讀的信）
  `aos req "$AOS_AGENT_SELF" agent mail ls --new`
- See all letters, not only the last ones:（看全部的信，不只最後幾封）
  `aos req "$AOS_AGENT_SELF" agent mail ls -a`
- See one matter only:（只看一件事）
  `aos req "$AOS_AGENT_SELF" agent mail ls --topic build`
- Without a shell:（沒有殼的話）
  工具 `mail_ls`

Spec: `iface/agent/mail/main/send.md#/ls`

## mail show

- Read letter 3:（讀第 3 封）
  `aos req "$AOS_AGENT_SELF" agent mail show 3`
- Read it and keep it:（讀了並留著）
  `aos req "$AOS_AGENT_SELF" agent mail show --keep 3`
- Without a shell:（沒有殼的話）
  工具 `mail_show`

Mind: 信看過就沒了，除非你留著。`iface/agent/mail/main/send.md#/Gone after reading`
Spec: `iface/agent/mail/main/send.md#/show and rm`

## mail rm

- Delete letters 3 and 4:（刪第 3、4 封）
  `aos req "$AOS_AGENT_SELF" agent mail rm 3 4`

Spec: `iface/agent/mail/main/send.md#/show and rm`

## hook new_mail

- Stop the `[mail]` lines:（不要再出現 `[mail]` 那行）
  `aos req "$AOS_AGENT_SELF" agent hook new_mail rm mail_notify`
- Tell only some letters, by rules:（照規則只通知部分信）
  見 `iface/agent/mail/impl.md#/mail_gate`

Mind: 沒有這個 hook 就沒人通知你，要自己用 `mail ls` 看。
Spec: `iface/agent/mail/main/event.md#/mail_notify`

# works

## mail

一封信怎麼從 S 到 R，照發生的順序：

1. S 請它自己的根寄出，信在那裡拿到一個號碼。`iface/agent/mail/main/send.md#/send`
2. S 這邊跑 R 的投遞程式，信從 stdin 給它。這不是對 R 的請求。`iface/agent/mail/main/main.md#/Delivery`
3. 那支程式檢查這封信，當場收下或拒收。`iface/agent/mail/main/main.md#/put`
4. R 在跑，信立刻進信箱。R 停著，信先存起來，R 起來時收進去。`iface/agent/mail/main/main.md#/When R is running or stopped`
5. 信不會叫醒 R。`iface/agent/mail/main/main.md#/Receiving`
6. R 發出 `new_mail`，出廠的 hook 對 R 說一行 `[mail]`。`iface/agent/mail/main/event.md#/new_mail`
7. R 用 `ls` 和 `show` 讀。看過的信就沒了，除非留著。`iface/agent/mail/main/send.md#/Gone after reading`

我們自己的做法，不是規範的：`iface/agent/mail/impl.md`

## start

R 重新起來時信會怎樣：

1. R 停著時存起來的信編上號碼、放進信箱。`iface/agent/mail/main/event.md#/Taking in letters at start`
2. 一個 `new_mail` 列出這些信，加上之前還沒讀的。`iface/agent/mail/main/event.md#/new_mail`
3. 存著但讀不了的信直接刪掉，不通知任何人。`iface/agent/mail/main/main.md#/Unreadable letters are deleted`
