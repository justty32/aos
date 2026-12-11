這份是 aos llm kernel 的現在全文：llm 領域的 kernel，擋在模型端點前面排程，管模型名單、preset、call、排隊、返回碼、金鑰、用量與 hook。

aos llm kernel 0.4.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.1.0、kernel ≥ 0.2.0；領域爲llm）：

## 分件

條文本體在下面各份；照條號找。

| 分件 | 小節 | 條號 |
|---|---|---|
| [01-定位與模型名單](llm-kernel/01-定位與模型名單.md) | 定位；模型名單、preset、call、排隊、返回碼 | 1～5 |
| [02-金鑰-用量-hook](llm-kernel/02-金鑰-用量-hook.md) | 金鑰；用量（只記不擋）；hook | 6～19 |
