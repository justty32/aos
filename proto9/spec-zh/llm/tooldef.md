這份是 llm 介面的「tooldef」支線：工具怎麼描述自己，以及怎麼被呼叫。stdin 的 tools 裡每一項是一個 tooldef。

# llm：tooldef

← [llm](readme.md)

stdin、tools 見主線。exec、「檔名與找法」見 aos規範/base 的主線（metatable 與 exec）。以下 X 是要拿來當工具用的物件。

## 描述

執行 `X tooldef`；它的 stdout 就是描述，stderr 不算。不管 X 是檔還是夾，都先做這一步。

夾 X 也可以放 `X/tooldef.json`（只用這個檔名，不照「檔名與找法」去找）。只有在 `X tooldef` 返回碼非零或沒印出東西時才讀它。兩者都給出描述時，以 `X tooldef` 為準。實作若沒先執行 `X tooldef` 就去讀 `tooldef.json`，風險自負。

夾 X 必須找得到 exec metatable。不是可執行檔的檔（見 aos規範/base 的「可執行檔是什麼」），例如純文字檔，不是工具。

## 描述的內容

```
{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
```

- name 有 1 到 64 個字元，只用英文字母、數字、`_` 和 `-`；不必跟夾名一樣。
- description 可以是空字串。

## 呼叫

依 exec 執行 X，把參數以 JSON 經 stdin 傳入。stdout 是要送給模型的結果。返回碼 0 表示成功；非零表示失敗。失敗時，仍要把結果送給模型；stdout 的內容沒有其他規定。

## 結果只算 stdout

不要把 stderr 送給模型。工具若想讓模型看到錯誤，必須印到 stdout。stderr 去哪裡這裡不規定。
