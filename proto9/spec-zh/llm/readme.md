這份是 aos llm 介面：叫一個 llm（模型）時 argv、stdin、stdout、返回碼怎麼寫。

# llm：llm 介面

← [spec-zh](../readme.md)

llm 是照這份收 stdin、回 stdout 與返回碼的東西。它可以是一支程式，也可以是收請求的。叫的人在 argv 說用哪個模型，在 stdin 給系統提示、對話紀錄與工具，llm 在 stdout 回一則回覆；返回碼 0 是回了，3 是收下了、還沒有答案。

介面分三層，一層比前一層多一樣：

- 純文字：主線。只做純文字的 llm，讀完主線就夠。
- 給圖：對話裡可以附圖給模型看，交不到模型就整次不問。加讀支線 media。
- 生圖：模型的回覆可以帶它畫的圖。再加讀支線 image-gen。

做 llm 的人，與要叫 llm 的人要讀。

## 由來

叫模型的地方有好幾種，模型也有好幾家。這份把叫的一方與 llm 之間的話定成一套：要接哪一家，由那個 llm 自己轉換，叫的人不用跟著改。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | llm 是什麼、叫的人；argv 的 `--model`、stdin、stdout、返回碼；stdin 與回覆可以多帶的鍵 |
| 支線 | [media.md](media.md) | 給圖：一則附的 `"media"`、不准偷偷丟掉、交不到時；細項在檔尾 |
| 支線 | [image-gen.md](image-gen.md) | 生圖：回覆帶的 `"media"`、那個檔誰寫誰清、assistant 那則的圖、要畫沒畫成；細項在檔尾 |
| 支線 | [tooldef.md](tooldef.md) | tooldef：一支工具怎麼描述自己、怎麼被叫、結果只算 stdout |
| 子領域 | [kernel/](kernel/readme.md) | llm kernel：擋在模型端點前面排程的 kernel，另一份規範 |
| 實作 | [impl.md](impl.md) | 規範不要求：標準實作出的幾支 llm，直接對接上游的三支與它們的旗標、圖寫在哪、`human-llm` 與小幫手 `hu` |

會跑的：沒有。
