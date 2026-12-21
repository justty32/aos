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
- 12-21 第一次交 `10a9d6065`（llm 側）。agent 側 sonnet 寫、sol5 審與修四處。
- 12-21 真端點 3、4（暫存樹：llm kernel 登記 `smart-and-can-draw-image`（`media` 與 `media_out` 都登）→ `openai-image-gen`，`fsm-image-gen` 一行起、`--env AOS_LLM_KERNEL`）：
  3. 「畫白底綠方塊」：0、16 秒；答案只有圖行（模型沒說話），圖抄進 `agent/media/`，`history ls` 記號沒檔名；ledger in 5469、out 52。
  4. 「把方塊改紅」：0、17 秒；中心像素由 (1,142,4) 變 (225,1,3)；ledger in 7433＝上一張圖交回模型。
  四次共 4 張圖、預算上限 5 張；都走訂閱那條，不按 token 計費，美元成本不可得。
- 部署限制（審查第 6 條）：llm kernel 若關在 ns 箱子裡跑 `openai-image-gen`，箱子的 /tmp 是自己的，叫的人讀不到路徑；出廠的不關，沒改程式。
- 留給窗口（別線佔著的檔）：`lib/llm/README.md` 要列 `openai-image-gen`、`install/handbook/source.md` 的 src 清單加 `fsm-image-gen`（都是 human-ack-1221 的） ；`proto9/README.md` 的 src 清單（本來就超過 4 KB，沒加）；`lib/agent/README.md`、`docs/modules.md` 補 agentmedia 新方法（agent-clear-1221 的）。
- 接著能做：status-pictures 第 3 步（這條線不做）。
- 12-21 整套 `test/run`（兩次交的改動都疊上）：2745 過、9 不過，9 個全是 fit 的格子 2000ms 逾時（負載高）；低負載重跑 fit 1608 過、4 不過，掛的格子不同、同樣全是逾時（`hook.json`、`source.json` 的 requires），跟這條線無關。
- sol5 表現：兩次審都抓到真毛病（各收 3 條），也有幾條過度防禦的；以 ask 修三處加寫 4 項回歸測試一次就過，但把空 arguments 的舊行為改壞一處（我補回）；以 goal 修四處，乾淨、只動該動的。每次約 3～6 分鐘。沒調它的 effort、沒加工具。
