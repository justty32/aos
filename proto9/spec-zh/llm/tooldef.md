這份是 llm 介面的支線「tooldef」：一支可以拿來當工具的東西怎麼描述自己、怎麼被叫。stdin 的 tools 裡一項就是一份 tooldef。

# llm：tooldef

← [llm](readme.md)

stdin、tools 見主線；exec、「檔名與找法」見 aos規範/base 的主線（metatable 與 exec）。下面的 X 是要拿來當工具的那個物件。檢查一個物件是不是工具的程式還在 `proto9/iface/other/tooldef`。

## 描述

X 是資料夾時，讀 `X/tooldef.json`：只認這個名字，不照「檔名與找法」找；而且 X 要找得到 exec 的 metatable。

X 是檔案時，跑 `X tooldef`，stdout 就是那份描述，stderr 不算。不是可執行檔（見 aos規範/base 的「可執行檔是什麼」）的檔，例如純文字檔，不算工具。

## 描述的內容

```
{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
```

- name 只用英文字母、數字、`_`、`-`，1 到 64 個字；不必跟資料夾同名。
- description 可以是空字串。

## 呼叫

照 exec 跑 X，參數的 JSON 走 stdin。stdout 是結果，交給模型看。返回碼 0 是成功，非 0 是失敗；失敗時結果照樣交給模型，stdout 寫什麼不另外定。

## 結果只算 stdout

stderr 不交給模型。工具要讓模型看到錯誤，就自己把錯誤印到 stdout。stderr 接到哪裡不在這裡定。
