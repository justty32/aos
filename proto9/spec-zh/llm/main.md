這份是 llm 介面的主線：llm 是什麼、叫的人；argv 的 `--model`、stdin、stdout、返回碼；stdin 與回覆可以多帶的鍵。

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

## argv：用哪個模型

叫 llm 時可以帶 `--model <名字>`：這次用哪個模型。名字不以 `-` 開頭，不含空白與 TAB。

名字指誰，由那個 llm 定：

- 直接對接上游的 llm：上游的真名。叫的人自己知道要用哪個。
- 自己有一份模型名單的 llm：名單上它自己取的名字，例如只講能力的 `smart-good`。真名只在它那邊；有哪些名字、各會什麼，由它列。

叫錯名字一定要被看見：

- 給了這支 llm 不認得的名字，或它規定要給而沒給：叫法不對，返回碼非 0（不用 3），stdout 用英文說明。列得出認得的名字的，一起說怎麼列。
- 只有一個模型的 llm 可以不要求給。給了，就要是它自己的那個名字，不能當沒看到。

這份定的 argv 只有這一個。其他 argv（例如網址、金鑰、取樣）由各 llm 自己定，不算這份的。登記成程式的，`--model <名字>` 寫在登記的那一串字裡。

## stdin

```
{"system": "...", "history": [一則, ...], "tools": [tooldef, ...]}
```

一則是 `{"role": "user|assistant|tool", "text": "..."}`：

- assistant 那則可以多帶 `"calls": [{"id", "name", "args"}]`。
- tool 那則要帶 `"id"`，說是回哪一次呼叫。
- 一則可以多帶 `"media"`，這一則附的圖：user 那則的見支線 [media.md](media.md)，assistant 那則的見支線 [image-gen.md](image-gen.md)。

## stdout

一則回覆 `{"text": "...", "calls": [...]}`。沒有 `calls` 就是最後的回答。

一次呼叫回一份完整的回覆，不串流。

## 返回碼

- 0 表示回了。
- 非 0 表示這次沒問成，原因在 stdout。
- 3 表示收下了，還沒有答案。3 有固定的意思，別的失敗不用 3。

## stdin 可以多帶別的鍵

stdin（含 history 裡的一則）可以多帶別的鍵，例如 agent 多帶的 `"round"`、`"ids"`、`"from"`。llm 用不到就不理。

`"media"` 不是用不到就不理的鍵。不收圖的 llm 看到 history 裡有一則帶了它（清單不是空的），整次不問：返回碼非 0（不用 3），stdout 用英文寫是第幾則（從 1 算）、說這支 llm 只收文字。

- 看的是收到的整份 history，在自己裁掉任何一則之前。
- 叫的人多帶的欄位裡同一句話的副本也一樣算，例如 agent 的 `"round"` 那一項帶的 `"media"`。
- 收圖的 llm 照支線 [media.md](media.md)。

## 回覆可以多帶別的鍵

llm 的回覆（stdout 那一則）可以多帶別的鍵，例如 `"usage": {"in": N, "out": N}`。

`"media"` 是模型回的圖，見支線 [image-gen.md](image-gen.md)。不回圖的 llm 不帶這個鍵。
