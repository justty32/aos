這份是 llm 介面的主線：llm 是什麼、叫的人；stdin、stdout、返回碼；stdin 與回覆可以多帶的鍵。

# llm：主線

← [llm](readme.md)

跑（exec）見 aos規範/base；請求、返回碼見 aos規範/base/req；tools 裡的一項是 tooldef，見支線 [tooldef.md](tooldef.md)。下面把叫 llm 的一方寫成「叫的人」。

## llm 是什麼

llm：模型，是照這份收 stdin、回 stdout 與返回碼的東西。

- 它可以是一支程式，跑它（見 aos規範/base 的「exec」）；也可以是收請求的，對它發請求（見 aos規範/base/req 的「請求是什麼」）。
- 登記成哪一種，由登記那一方的規範寫。例如 agent 的 llm 一律是程式。登記成程式的，那一串字照 aos規範/base/req 的「之後要跑的程式」寫。
- 要接哪一家模型，由那個 llm 自己轉換。

## 叫的人

這份只講叫的人與被叫的 llm 之間怎麼講話。叫的人拿到回覆或返回碼之後怎麼辦，寫在它自己的規範裡。

## stdin

```
{"system": "...", "history": [一則, ...], "tools": [tooldef, ...]}
```

一則是 `{"role": "user|assistant|tool", "text": "..."}`：

- assistant 那則可以多帶 `"calls": [{"id", "name", "args"}]`。
- tool 那則要帶 `"id"`，說是回哪一次呼叫。
- user 那則可以多帶 `"media"`，這一則附的圖（見支線 [media.md](media.md)）。

## stdout

一則回覆 `{"text": "...", "calls": [...]}`。沒有 `calls` 就是最後的回答。

## 返回碼

- 0 表示回了。
- 非 0 表示這次沒問成，原因在 stdout。
- 3 表示收下了，還沒有答案。3 有固定的意思，別的失敗不用 3。

## stdin 可以多帶別的鍵

stdin（含 history 裡的一則）可以多帶別的鍵，例如 agent 多帶的 `"round"`、`"ids"`、`"from"`。llm 用不到就不理。

`"media"` 不是用不到就不理的鍵，見支線 [media.md](media.md)。

## 回覆可以多帶別的鍵

llm 的回覆（stdout 那一則）可以多帶別的鍵，例如 `"usage": {"in": N, "out": N}`。

回覆不帶 `"media"`：模型不回圖。
