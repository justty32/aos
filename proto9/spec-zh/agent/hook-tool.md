這份是 agent 規範的支線「hook 與事件」切出來的 before_tool：掛在 before_tool 的 -b 怎麼改參數、誰看到哪一份、會跑指令的工具，與 before_tool、tool 的事件 JSON。

# agent：before_tool

← [agent](readme.md)

hook 介面、擋得下的、好幾支擋得下的見 aos規範/proc/hook。叫工具、inputSchema 見主線「叫工具」；內建事件、「被擋下時」見支線 [hook.md](hook.md)。下面的 X 是一隻 agent 的根基。

## before_tool 的 -b 能改參數

掛在 `before_tool` 的 `-b` 能改這次呼叫的參數，不另加旗標。順序：驗 inputSchema（驗的是模型給的那一份）→ `before_tool` 的 `-b` → 執行。

看那支 hook 的返回碼與 stdout：

- 非 0、當掉、逾時：擋，照「被擋下時」：stdout 當理由，當這次呼叫的結果回給模型。
- 0，stdout 是空的（只有空白也算）：放行，不改。
- 0，stdout 是 `{"args": {...}}`：放行，這次呼叫的參數整份換成它。
- 0 但 stdout 是別的：放行，照進這支 hook 之前的參數，當成它沒改；風險由掛 hook 的人自己承擔。怎麼算「別的」與警告見細項。

## 改過的參數不再驗

改過的參數不再驗 inputSchema：直接交給工具，工具自己要防。

只能換參數；工具名、id 換不了。

## 好幾支 -b 一支接一支改

同一個事件上好幾支 `-b`，照 aos規範/proc/hook 的「同一個事件上好幾支擋得下的」一支接一支，任何一支擋下就停。後一支拿到的 `"args"` 是前一支改過的。

- 排在前面的 hook 只看到它之前改過的那一份，後面的 hook 可以把參數改成它本來會擋的樣子。要看最後那一份，就最後掛；調順序就 rm 再 add。
- 只通知的 hook 照舊：事件一發生就排進去，拿到的是改之前的。

## 誰看到改過的參數

- 工具：收到改過的。`tool` 事件的 `"args"` 是改過的，有改過時多帶 `"orig_args"`。
- 模型：不知道被改過。回給它的照工具的輸出，不加說明；history 裡它那次呼叫照它原本給的。

## 只有 before_tool 看 stdout

只有 `before_tool` 的 `-b` 看 stdout。別的 `before_` 事件（`before_received`、`before_llm`）照 aos規範/proc/hook：`-b` 返回碼 0 時 stdout 不看，改不到。emit 發的事件不經過 `before_tool`。

## before_tool 叫不起來時

`before_tool` 的 `-b` 叫不起來時放行（見「hook 叫不起來時放行」），那支當成沒改參數。

## 會跑指令的工具在 before_tool 擋

能執行任意指令的工具（像 run、把 kernel exec 包成工具），規範不限。要擋就在 `before_tool` 掛 `-b` 的 hook，由它決定放行哪些；要看指令、改指令也在這裡。

哪支工具會跑指令、指令在參數的哪一欄，由那支 hook 自己認，tooldef 不動。這種 hook 規範不管；出廠可以附一支當範例，預設不掛。

## before_tool 與 tool 的事件 JSON

- `before_tool`：`{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}`；前面有 hook 改過時多帶 `"orig_args"`：模型原本給的那一份。
- `tool`：同樣帶 `"agent"`、`"name"`、`"id"`、`"args"`（有改過時多帶 `"orig_args"`），再多帶 `"ok"`：成功與否、`"exit"`：工具的返回碼、`"result"`：結果文字。
- 工具叫不起來時（見 aos規範/base/req 的「叫不起來與跑了失敗」），`tool` 的 `"ok"` 是 false、`"exit"` 是 null，`"result"` 用英文說原因。

模型叫的，id 就是 calls 裡的 id。

## 細項

### before_tool 的 -b 能改參數

算「別的」：不是 JSON 物件、有 `"args"` 以外的鍵、`"args"` 不是物件。

這時 agent 往自己的 stderr 印一行英文警告（照 aos規範/proc 的 log「內容從哪來」進 `X/log`），不告訴模型。例如：

```
<時間> agent: before_tool hook <名字> printed something other than {"args": {...}}; ignored it
```

agent 跑 hook 時，把 hook 的 stderr 跟 stdout 接在一起（這是 agent 自己的規定）：接起來的輸出裡，除了那一份改寫還有任何字（stderr 印的也算），就算上面的「別的」，這支的改寫不算數。要印別的東西，自己導開。
