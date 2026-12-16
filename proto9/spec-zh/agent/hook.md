這份是 agent 規範的支線「hook 與事件」：hook 掛在 agent 底下、同時是 llm kernel 時、內建事件、before_ 保留、被擋下時、emit、started。

# agent：hook 與事件

← [agent](readme.md)

hook 介面（掛上、拿掉、列出、只通知與擋得下的、事件 id、`AOS_HOOK_EVENT`）見 aos規範/proc/hook。一輪、沒問成、ask、chat、`ctl cancel`、`ctl retry`、status、「接著本體裡的東西」見主線。下面的 X 是一隻 agent 的根基。

## 掛 hook

### hook 掛在 agent 底下

照 aos規範/proc/hook，掛在 agent 這個領域名底下：`X agent hook <事件> add …`、`X agent hook <事件> rm <名字>`、`X agent hook <事件> ls`、`X agent hook ls [-a]`。

- 事件內容 JSON 裡一定有 `"agent"`：這隻的根基（絕對路徑）。hook 要回頭找它（say、status…）就用這個。工具被叫時不帶。
- 叫 hook 時 env 多的 `AOS_HOOK_EVENT`，內建事件與 emit 發的都帶。

### 一個物件同時是 agent 和 llm kernel

一個物件同時是 agent 和 llm kernel 時，兩邊用的是同一個 hook 介面，撞名的風險必須自己承擔。

## 事件

### 內建事件

事件 id 照 aos規範/proc/hook 的「事件」。agent 自己發的內建事件：

- `received`：一句話收下。
- `done`：一輪答完。
- `tool`：叫完一支工具。
- `llm_failed`：問模型沒問成。
- `status`：狀態變了。
- `cancelled`：話被丟掉。
- `started`：這隻起來時。
- `before_received`：收話之前。`before_tool`：叫工具之前。`before_llm`：問模型之前。

別的支線寫明是內建事件的，也算在內。

### done

一輪答完時發。沒答就結束的輪（例如沒問成、`ctl cancel`）不發 `done`。

事件 JSON 多帶：

- `"ids"`：`[這一輪答的話的id, ...]`，就是它收進來的話，包括跟著它一起送的、停著那一輪的話。
- `"answer"`：答的字，跟 ask、listen 拿到這幾句的答案一樣。
- `"tools"`：這一輪叫了幾次工具。
- `"pending"`：這一輪答完時，收下了、還沒進任何一輪的話有幾句，例如用 `--queue` 排著的、最後一次問模型開始之後才說的。

### cancelled

`ctl cancel`（不給 id、給 id）丟掉話時發，不管丟的是正在跑的那一輪還是停著的話。事件 JSON 帶 `"agent"` 與 `"ids": [被丟掉的話的id, ...]`；給 id 的，`"ids"` 只有那一個。

### llm_failed

事件 JSON 多帶返回碼：`{"agent", "exit": 這次呼叫llm的返回碼}`。

- `exit` 就是 llm 回的數。接 llm kernel 時各個數的意思見 aos規範/llm/kernel 的「llm call 的返回碼」：1 是晚點再試可能會好，2 是叫法不對，5 是被 llm kernel 的 hook 擋下、再試也沒用。
- 125 是 llm 那支程式自己發請求、對方沒收尾時回的（見 aos規範/base/req 的「返回碼與框」）。
- llm 回了 0、回覆卻不是一則 `{"text", "calls"}`：`exit` 是 0。
- 沒設 llm、llm 叫不起來（路徑不在、不能跑等，見 aos規範/base/req 的「叫不起來與跑了失敗」）：`exit` 是 null。

要重試的，在 `llm_failed` 掛一支 hook，自己看 `"exit"` 決定要不要叫 `"agent"` 的 `ctl retry`；隔多久、最多幾次都由那支 hook 定。

### before_ 保留給內建

`before_` 開頭的事件名保留給內建。掛在不存在的 `before_` 事件上（不管有沒有 `-b`）：返回碼非 0，stdout 用英文說明並列出現有的 `before_` 事件。

### 被擋下時

被擋下時，hook 的 stdout 當理由（見 aos規範/proc/hook 的「被擋下時的理由」）。

- 擋工具：理由當這次呼叫的結果回給模型，跟參數驗不過一樣。
- 擋收話：say、ask 返回碼非 0，理由在 stdout。
- 擋問模型：算主線的沒問成，這一輪停下、回到 idle，`ctl retry` 管得到。ask 照「沒問成時的 ask」以返回碼 3 結束，原因寫 `blocked`；chat 印一行 `(llm blocked: <原因>)`。

### hook 叫不起來時放行

hook 叫不起來：照 aos規範/proc/hook 的「hook 叫不起來」，放行，不算擋。

## emit

### emit

外面也能發事件。誰能對它 say，誰就能 emit，它自己的工具也行。

`X agent emit <事件>`：發一個事件。內容走 stdin，原樣交給掛在上面的 hook 當 stdin；不會替它加 `"agent"`，要的話發的人自己放。

- 事件 id 照 aos規範/proc/hook 的「事件」。內建事件名保留，emit 不能發；`before_` 開頭的也不能發。發不了：返回碼非 0，原因在 stdout。
- hook 可以掛在任何事件 id 上，不必是內建事件。

### emit 發的只通知

emit 發的事件只通知：掛在上面的 hook 都當 notify 跑（`-b` 只能掛在 `before_` 開頭的，所以碰不到）。

沒人掛也不算錯；返回碼 0 表示事件發出去了，不等 hook 做完。

### emit 的名字不保留

除了上面不准發的，名字不保留：擴充用 emit 發的事件，別人也能 emit，hook 要分真假自己看內容。新加的內建事件名跟別人在 emit 的撞了，也不管。

## started

### started

這隻起來時發的內建事件。每次起來都發一次：第一次起來，與每次被再起（kernel 的 start、wake，kernel 再起時的自動叫醒）。

事件 JSON：`{"agent", "init": true或false}`。

- true：第一次起來，從原始碼起。再起時存的東西讀不回來、只好從原始碼重來的，也算 true。
- false：停掉或睡著之後被再起，照主線「接著本體裡的東西」起來。
- 分不出是 start 還是 wake，也不帶上次是怎麼停的。

### started 什麼時候發

能收話之後，開始做事之前。hook 回頭叫它（say、emit、status…）叫得到。

不保證是這次起來的第一個事件；不等 hook 跑完。

### started 只通知

不是 `before_` 開頭，`-b` 掛不上。hook 失敗（返回碼非 0、當掉、逾時）不影響它起來；要它停，hook 自己叫 `"agent"` 的 `ctl stop`。

停的那一頭不另加事件：變成 stopping 時已經發 `status`。

### started 收得到的 hook

第一次起來時，收得到的只有原始碼預設掛的（`S/agent/hooks/started/notify/`，見支線 [source.md](source.md)）；跑著時才掛上的，下一次再起才收得到。

原始碼的一次性 `agent ask` 不發 started。
