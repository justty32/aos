這份是 agent 規範的支線「llm 的上限」：問模型一次最多跑多久、怎麼設、逾時殺掉，與再送時的提醒；細項在檔尾。

# agent：llm 的上限

← [agent](readme.md)

呼叫 llm、沒問成、不自動重試、ask、chat、`ctl retry`、`ctl cancel`、「接著本體裡的東西」「停著的輪與答案也存」見主線；`llm_failed`、`before_llm` 見支線 [hook.md](hook.md)；`"round"` 見支線 [park.md](park.md)；`S/agent/` 的找檔規則見支線 [source.md](source.md)。下面的 X 是一隻 agent 的根基，S 是它的原始碼。

## llm timeout

問模型一次（主線的呼叫 llm）最多跑多久：上限，預設 300 秒。

- `X agent llm timeout`：印出現在的上限（秒），與它是設的還是預設。
- `X agent llm timeout <秒數>`：設一個（大於 0 的數）。`X agent llm timeout default`：回到預設。不合的返回碼非 0，stdout 印用法。
- 設的算主線「接著本體裡的東西」：停了再起還在。

## 上限從哪來

- 原始碼夾也可以先給：`S/agent/llm-timeout`，一行秒數，找檔照支線 [source.md](source.md)。讀不懂的不用，警告一行寫進 status。
- 別的規範可以給它的 agent 另一個預設。
- 設的（`X agent llm timeout <秒數>` 與原始碼給的）優先於預設。兩個都有時聽 `X agent llm timeout` 的：原始碼給的是起來時的值，指令設的蓋過它。

## 到了上限

到了上限還沒回：連同它起的整組行程一起殺掉，算主線的沒問成。這一輪停下、話留著、下一句來時一起送；不自動重試。

- 在 `X/log` 寫一行明講（例子見細項）。
- `llm_failed` 的 `exit` 是 124，事件 JSON 多帶 `"timeout"`：那時的上限（秒）。只有被上限殺掉的才帶；llm 自己回 124 不算逾時。
- ask、chat 照主線的沒問成：ask 馬上以返回碼 3 結束，原因寫 `llm failed: timed out after <秒數> s …`。

## 再送時的提醒

這樣停下的話再送給 llm 時（下一句來時一起送，或 `ctl retry`），在那一輪第一句的前面加一行英文提醒（原文見細項）。被殺的那一次可能已經做了一半（例如 CLI 已經改了檔），llm 再收到同樣的話會從頭再做一次。

- 只加在送出去的那份：stdin 的 `"round"` 那一項，與 stdin 的 history 裡那一則。history 本身不改：它不是誰說的話。
- 只有被上限切斷的輪才加；別的原因停下的（llm 回非 0、被 `before_llm` 擋下、agent 被停）不加。
- 那一輪答完或被 `ctl cancel` 丟掉就不再加；再送又沒問成，下次照樣加，被殺時做的一半還沒查過。
- 停了再起還記得：跟停著的輪一起存。

## 別人問模型也用這個上限

agent 的擴充替它問模型時（例如 compact 問摘要），用同一個上限；逾時同樣殺掉、寫那行 log、發 `llm_failed` 帶 `"timeout"`。那一次不是一輪，沒有要再送的，不加提醒。算不算失敗，照那個擴充的規範。

## 細項

### 到了上限

`X/log` 那一行例如：

```
llm timed out after 300 s (round m3 m4): killed
```

### 再送時的提醒

原文（N 是被殺時的上限）：

```
(the last try at this was cut off after N s; check what is already done before doing it again)
```
