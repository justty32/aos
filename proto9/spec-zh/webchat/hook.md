這份是 webchat 介面的支線「hook」：掛在 W 的 webchat 領域名底下，事件只有 `before_send`，擋下時返回碼 5，hook 叫不起來時放行。

# webchat：hook

← [webchat](readme.md)

hook、事件、掛上、拿掉、列出、只通知的、擋得下的見 aos規範/proc/hook；`send`、`--session`、`--new`、`--throwaway`、`--from`、排隊、叫法不對、send 的返回碼見主線；可有可無的見支線 [optional.md](optional.md)。下面的 W 是一隻 webchat proc 的根基。

## hook 掛在 W 的 webchat 底下

hook 可有可無（見「可有可無的」）。照 aos規範/proc/hook，掛在 W 的 `webchat` 這個領域名底下：

```
W webchat hook <事件> add [-b|--blockable] [-t|--timeout S] [--] <target> [argv...]
W webchat hook <事件> rm <名字>
W webchat hook <事件> ls
W webchat hook ls [-a]
```

掛的 hook 存在 `W/webchat/` 底下，怎麼存是實作。W 停了再起照舊掛著。

## before_send

事件只有一個：`before_send`，一句話進隊伍之前問一次。叫法不對（返回碼 2）的直接回 2，不發。

- 沒有 emit。
- 掛在 `before_send` 以外的事件上：返回碼非 0，stdout 用英文說明並列出現有的事件。

## before_send 的事件 JSON

```
{"webchat": W的根基, "from": 報的名字（沒寫是 -）, "session": 對話id, "chars": 這一句幾個字元}
```

不帶話的內容。

`"session"` 只有明講 `--session` 的才有值。其餘（沒寫旗標、`--new`、`--throwaway`）一律是 null：這個事件在進隊伍之前發，那時還不知道輪到它時會接哪一段。hook 要分人，看 `"from"`。

## 被 hook 擋下

加 `-b` 的 hook 擋下的是這次 `send`：返回碼 5，stdout 寫出是哪個 hook 擋的，後面接它的理由。話沒送，這次 `send` 也不算進 W 起來之後收的 send 的上限。

返回碼 0 時，加 `-b` 的 hook 的 stdout 不看。

## W 的 hook 叫不起來

照 aos規範/proc/hook 的「hook 叫不起來」：放行，不算擋。W 往自己的 stderr 印一行英文警告，進 `W/log`。

## hook 只擋失手

名字是自己報的（`--from`）：換一個名字就躲得過看名字的 hook。這只擋失手。
