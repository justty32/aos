這份是 wca 規範的實作檔：我們的轉接貼上去的版面怎麼排、工具怎麼說明、叫法怎麼讀、新的幾則後面那句提醒，與它寫的幾行英文。

# wca：實作

← [wca](readme.md)

這個檔裡的規範都不要求：別的實作可以用別的方式排頁面上的字、說明工具、寫那幾行。

轉接是 `$AOS_HOME/bin/aos-webchat-llm`；字的那半是 `$AOS_HOME/lib/agent/wca/` 裡的 `wcllmtext.py`。字數照 W 的算法，以 UTF-16 單位算。

## 整段貼

整段貼是下面這幾段，依序、中間空一行：

```
[aos]

[system]
<系統提示>

[tools]
<工具的說明，見「工具」>

<history 每則一段>

---
Above is a conversation. Reply to the last message above, as the assistant. Write the reply text only, without any [tag] lines.
```

- 系統提示是空的就沒有 `[system]`；沒有工具就沒有 `[tools]`。有工具時最後一行後面接：`To call an aos tool, end your reply with one ```aos-calls block, as agreed above.`
- 每則開頭一行：`[user]`、`[user from <名字>]`、`[assistant]` 或 `[tool result <id> <名字>]`，下面接它的字。
- 叫了工具的 assistant 那則，最後多一行 `(called tools: <{"name", "args"} 的 JSON 清單>)`。
- 替 wca 寫系統提示的人：那段字放在 `[system]` 底下、工具的說明前面。

## 工具

`[tools]` 那段說：工具由 aos 替它跑、不在頁面自己的工具清單裡、怎麼叫。接著是清單，放在 ```` ```text ```` 框裡，一支一行：`- <名字>: <說明>`，工具有 inputSchema 才在後面接 ` args: <inputSchema 的 JSON>`。

叫法是 `aos-calls` 框裡的一個 JSON 清單：

```
[{"name": "<tool name>", "args": {"<arg>": "<value>"}}]
```

不用框的那種寫法也算；哪些回答算叫工具，見主線的「頁面回的字怎麼讀」。

- 叫法編號 `w1`、`w2`、…。沒有對話的一次性問答（沒有 `AOS_AGENT_SELF`）每次從 `w1` 起。
- wca 的編號接著算：每則回答的第一個叫法，是 `X/wca/` 底下記的最後一號再加一。

### 工具的說明什麼時候貼

同一段對話接著送時，送出去的依序是：

```
<新的工具說明，清單變了才有>

<新的 history 每則一段>

---
Reply to the last message above, as the assistant, going on from this conversation.
The aos tools are still there (<names>). To call an aos tool, end your reply with one ```aos-calls block, as agreed above.
```

- 最後一行 agent 帶著工具才有。名字最多 300 字，超過就截。
- 清單變了，新的說明開頭是 `The tools have changed: this list replaces any list given before.`；變成沒有工具就說現在沒有工具了。

## 強制壓

給 `compact -k 0` 的那句指示：

```
This summary is all a new conversation will see of the entries above, so write it in full, even though the system text asks for short replies: keep every fact, the exact words of short replies, and the latest messages in most detail, since the next message may refer to them.
```

## 強制截斷前面的

截掉的地方插的那一行：

```
[aos: <k> earlier messages cut to fit the page limit]
[aos: the middle of this message was cut to fit the page limit]
```

第一行放在整則截掉的地方，有留摘要就在摘要後面。第二行放在最新那則留下的頭與尾中間。
