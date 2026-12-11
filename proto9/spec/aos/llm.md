這份是 aos llm介面的現在全文：叫一個 llm 時 stdin、stdout、返回碼怎麼寫；agent・執行中的本體、llm kernel、eca、wca都照它，出處看 [map/llm.md](map/llm.md)。

aos llm介面 0.2.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、tooldef ≥ 0.2.0；llm可以是跑的程式（基礎通用規範・操作的exec），也可以是收請求的（請求規範），這份加上問模型的stdin、stdout與返回碼）：

## llm 是什麼、誰照這份

    1.llm：模型，是照這份收stdin、回stdout與返回碼的東西（根基）。
        它可以是一支程式（跑它，基礎通用規範・操作第6、10條），也可以是收請求的（對它發請求，請求規範第1條）；登記成哪一種，由登記那一方的規範寫（例如agent・執行中的本體第14條：一律是程式）。
        要接哪一家模型，由那個llm自己轉換。
    2.這份只講叫llm的一方與被叫的llm之間怎麼講話；叫的一方拿到回覆或返回碼之後怎麼辦，寫在它自己的規範裡。以下把叫llm的一方寫成「叫的人」。
        現在照這份的：
            agent・執行中的本體：它用的模型（X agent llm 印的那個）就是一個llm，它是叫的人（agent・執行中的本體第14條）。
            llm kernel：它的 llm call 就是一個llm（llm kernel 開頭的「定位」、第3條）。
            eca：eca的llm（X agent llm印的那個）是一支CLI轉接，照這份被叫（eca 第5條）。
            wca：wca的llm（X agent llm印的那個）是一支webchat轉接，照這份被叫（wca 第1條）。

## stdin、stdout

    3.stdin：{"system": "...", "history": [一則, ...], "tools": [tooldef, ...]}
        一則 = {"role": "user|assistant|tool", "text": "..."}；assistant那則可多帶 "calls": [{"id", "name", "args"}]；tool那則要帶 "id"，說是回哪一次呼叫。
    4.stdout：一則回覆 {"text": "...", "calls": [...]}；沒有calls就是最後的回答。

## 返回碼

    5.返回碼：0表示回了；非0表示這次沒問成，原因在stdout。
        返回碼3：收下了，還沒有答案。
        llm的3有固定意思，別的失敗不要用3。

## 多帶的鍵

    6.stdin（含history裡的一則）可以多帶別的鍵，例如agent多帶的 "round"、"ids"、"from"（agent・執行中的本體第29、33、37條）；llm用不到就不理。
    7.llm的回覆（第4條的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（llm kernel 第11條）。
