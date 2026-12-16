這份是 agent 規範的支線「擱著與重跑」：問模型時帶上這一輪要答哪幾句，llm 回 3 時這一輪擱著，擱著的輪怎麼重跑、丟掉、停了再起。

# agent：擱著與重跑

← [agent](readme.md)

llm 的「返回碼」「stdin 可以多帶別的鍵」見 aos規範/llm。一輪、ask、chat、返回碼 3、`ctl cancel`、`ctl retry`、沒問成、「停著的輪與答案也存」見主線；內建事件見支線 [hook.md](hook.md)。下面的 X 是一隻 agent 的根基。

## 呼叫 llm 時帶 round

呼叫 llm 的 stdin 多一欄 `"round": [{"id": "m42", "text": "…"}, …]`：這一輪要答的是哪幾句話（一輪可以好幾句）。llm 用不到就不理。

## 答完時帶 ids

一輪答完時，history 裡那一輪最後的 assistant 那則多帶 `"ids": [這一輪答的話的id, ...]`，好幾輪擱著、亂序答完時對得上。llm 用不到就不理。

## llm 回 3 時擱著

llm 的返回碼 3（見 aos規範/llm 的「返回碼」：收下了，還沒有答案）：這一輪擱著。

- 回到 idle，那幾句留在 history，`listen` 照樣等。
- 不發 `llm_failed`，改發內建事件 `parked`：`{"agent", "ids": [這一輪的話的id, ...], "reason": llm的stdout}`。emit 不能發它。
- llm 的 3 有固定意思，別的失敗不要用 3。別的失敗用了 3，那一輪就被擱著，只有 `ctl retry` 救得回。

## 擱著的輪不併

擱著的輪不跟之後的話併成一輪（不照主線「沒問成」的下次有人說話時一起送），之後的話自己開新的一輪；只有 `ctl retry` 才重跑它。可以同時擱著好幾輪。

## 擱著時的 ask

ask（沒加 `-k`）：馬上以返回碼 3 結束。stdout 用英文寫原因（照原樣，是 llm 的 stdout），說明這句擱著、不會跟下一句併、之後可以 `listen <id>`，最後一行是這句的 id。同主線「沒問成時的 ask」，只是不併。

加 `-k` 照樣等到被答到或 `-t` 逾時。

## 擱著時的 chat

chat：印一行 `(parked: <原因>)`，接著讀下一句；下一句自己開新的一輪，不跟擱著的併。

chat 結束時最後一句停在擱著的輪，算主線說的「停在沒問成的那輪」，返回碼 3。

## 擱著的輪也算停著

擱著的輪算停著：`ctl retry` 重跑得到，`ctl cancel`（不給 id）、`ctl cancel <id>` 也管得到，照樣發 `cancelled`。

不給 id 的 `ctl cancel` 全丟：正在跑的那一輪，加上所有停著、擱著的。

## 停了再起時擱著的

停了再起：擱著的照樣擱著，不併進下一輪，`listen <id>` 照樣接得上。

agent 被切斷時 `ctl retry` 正在重跑的擱著的輪，再起後照樣擱著。
