這份是 llm kernel 的支線「hook」：掛在 L 的 llm 領域名底下，事件只有 `before_call`，擋下時返回碼 5，hook 叫不起來時放行；細項在檔尾。

# kernel：hook

← [kernel](readme.md)

hook、事件、掛上、拿掉、列出、只通知的、擋得下的見 aos規範/proc/hook；`llm call`、`--from`、叫法不對、返回碼見主線；流水帳、`llm tokens` 見支線 [tokens.md](tokens.md)。下面的 L 是 llm kernel 的根基。

## hook 掛在 L 的 llm 底下

hook 照 aos規範/proc/hook，掛在 L 的 `llm` 這個領域名底下：

```
L llm hook <事件> add [-b|--blockable] [-t|--timeout S] [--] <target> [argv...]
L llm hook <事件> rm <名字>
L llm hook <事件> ls
L llm hook ls [-a]
```

掛的 hook 存在 `L/llm/` 底下，怎麼存是實作。L 停了再起照舊掛著。

## before_call

事件只有一個：`before_call`，一次 `llm call` 進隊伍之前問一次。叫法不對（返回碼 2）的直接回 2，不發。

- 沒有 emit。
- 掛在 `before_call` 以外的事件上：返回碼非 0，stdout 用英文說明並列出現有的事件。

## before_call 的事件 JSON

```
{"llm": L的根基, "from": 報的名字（沒寫是 -）, "preset": preset名字或null, "model": 模型名字, "args": 合起來之後的旗標}
```

不帶對話內容（stdin 的 system、history、tools 都不帶）。

## hook 只擋不改

加 `-b`、不加 `-b` 照 aos規範/proc/hook 的「只通知與擋下」；加 `-b` 的擋下的是這次 `llm call`。

返回碼 0 時 stdout 不看：L 的 hook 只擋、不改參數。

## 被擋下

返回碼 5，意思是「被擋下，再試也沒用」，不是 1 那種晚點再試可能會好。主線「llm call 的返回碼」另有這一個數。

- stdout 用英文說明是哪個 hook 擋的，後面接它的理由。
- 被擋下的不進隊伍、不送。流水帳照記一行，`rc` 是 5，`in`、`out` 是 null。

## 用 hook 擋額度

要擋額度的，hook 裡自己叫 `L llm tokens` 看數字，自己決定擋不擋。

能叫 L 的都能掛、能拿掉 hook。名字是自己報的（`--from`），換一個名字就躲得過看名字的 hook。這只擋失手。

## L 的 hook 叫不起來

hook 指的那支程式不見了、或跑不起來，照 aos規範/proc/hook 的「hook 叫不起來」：放行，不算擋。L 往自己的 stderr 印一行英文警告，進 `L/log`。

放行的那次照常進隊伍、照常記流水帳。

## 細項

### before_call 的事件 JSON

`"args"` 的鍵是旗標名去掉前面的 `--`、中間的 `-` 換成 `_`，例如 `{"temperature": 0.2, "top_p": 0.9, "effort": "high"}`。`--model`、`--from` 不在裡面，各有自己的鍵。

### 被擋下

例如：

```
llm kernel /home/u/aos/run/root/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
```

### L 的 hook 叫不起來

後果：掛來擋額度的 hook，檔被刪了或搬走，大家照送，只有 L 的 log 多一行。
