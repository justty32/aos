image-gen-1221：補 llm-iface-3 缺的生圖兩步——llm 那側 `openai-image-gen`（Responses＋生圖工具）、agent 那側收圖與 `src/fsm-image-gen`；規範不動，假端點測大部分，真端點只畫幾張。

← [日索引](../README.md)

| 檔 | 內容 |
|---|---|
| [01-計畫.md](01-計畫.md) | 前提、兩次交件各做什麼、真端點幾張、順序 |
| [02-審查採納.md](02-審查採納.md) | 計畫審查與程式審查，各條收不收 |
| [03-agent側.md](03-agent側.md) | 第二次交件：agent 收圖、fsm-image-gen、測試 |

## 進度

- 12-21：計畫寫好，送沒參與的 opus 審。
- 12-21：審查 14 條與提案全收（採納表在 01 檔尾）。兩隻 sonnet 施工（llm 側、agent 側同時）；之後 alt 轉他的話「opus 只指揮，事情給 sol」，審與修改改派 sol5。
- 12-21 真端點（`openai-image-gen` 直連 proxy 的 Responses 端點、`chatgpt-gpt-luna-low`、一次一張；訂閱那條，不按 token 計費）：
  1. 畫白底藍圓：0、18.2 秒，png 1254×1254、543 KB，字「Here's your blue circle.」；usage in 3921、out 52，`tool_usage.image_gen` out 515 另放。
  2. history 帶第 1 張當 assistant 的圖、請它改紅：0、19.1 秒，中心像素 (251,2,2)、角落白；`image_gen` 的 input 有 1521 個 image token＝緊跟那則的圖真的交到。
