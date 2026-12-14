這份是 aos agent・執行中的本體的現在全文（主線；goal、compact、tools-call 等擴充在 `agent/` 底下，as-kernel 在 `kernel/` 底下）；UA 哪條到這裡哪條看 [map/agent.md](map/agent.md)。

aos agent・執行中的本體 0.12.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、proc ≥ 0.2.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.3.0、agent・原始碼 ≥ 0.6.0、timer ≥ 0.2.0、mail ≥ 0.5.0；領域爲agent；本身是一個aos proc，有ctl stop、state、src）：

## 分件

條文本體在下面各份；照條號找。

| 分件 | 小節 | 條號 |
|---|---|---|
| [01-對話-ctl-history](agent/01-對話-ctl-history.md) | 對話：say、ask、listen、chat 與返回碼；agent ctl 與 status；history 與 system | 1～13 |
| [02-llm-tools](agent/02-llm-tools.md) | llm；tools | 14～18 |
| [03-hook與事件](agent/03-hook與事件.md) | hook 與事件 | 19～25 |
| [04-再起-擱著-發話者](agent/04-再起-擱著-發話者.md) | 停了再起、起別的 proc、cwd；擱著與重跑；發話者 --from | 26～37 |
| [05-用量-被停-timer-mail](agent/05-用量-被停-timer-mail.md) | 用量；被停時還在等的；接上 timer；接上 mail；接上 ext | 38～61 |
| [06-給圖](agent/06-給圖.md) | 給圖：--image、media、存與清、llm 不收圖 | 62～66 |
| [07-llm上限](agent/07-llm上限.md) | llm 的上限：問模型一次最多多久、逾時殺掉與再送時的提醒 | 67 |
