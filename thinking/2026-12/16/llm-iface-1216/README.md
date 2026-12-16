這份是 12-16 晚（家機）llm 介面開工的紀錄：現況核對、使用者的裁定、規範已寫的、程式要跟上的。

# llm-iface-1216：llm 介面開工

← [12-16](../README.md)

設計：[gpt-image-1215/06](../../15/gpt-image-1215/06-重排-介面三版.md)。fable 核對現況（[01](01-現況與計畫.md)）、寫規範；opus 做第一步程式、審。

## 使用者 12-16 晚的裁定

- `$AOS_HOME` 清單照裝；看圖做成擴充 `image`（甲）；生圖支線檔名 `image-gen.md`；litellm 留在範例 `defs/fsm`，直連程式照 12-15 改名 `openai-text` 等。
- 「OpenAI API 這種格式」是通用格式名，可以寫；沒帶 image 而模型回圖照 `not kept` 那樣分；`$AOS_LLM_KERNEL` 是相對路徑算叫不起來。

## 規範（已交）

兩棵樹整份：純文字是 llm 主線（多一條「argv：用哪個模型」）、給圖是 `llm/media.md`、生圖 `llm/image-gen.md`、我們的選擇在 `llm/impl.md` 與 `llm/kernel/impl.md`；agent 這側 `agent/image/` 子領域取代 `agent/image.md`。opus 審過，必修一處與七條建議已改。

## 程式

第一步（fsm 指 llm kernel、能力名、純文字）做完在審。之後二乙 → 三 → 四、五，要改的檔與行號在 [02](02-程式要跟上.md)。
