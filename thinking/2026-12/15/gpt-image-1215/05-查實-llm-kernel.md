這檔是線 gpt-image-1215 對 llm kernel 的查實（12-15 下午）：agent 怎麼指 L 的 preset、模型名能不能只寫在 L 一處、圖過不過得了 L、對照使用者「llm 介面三版、每版兩個實作」的框架現況是什麼；只列事實，不選方向、不重排計畫。

← [README](README.md)｜細節分四份在 [05-查實-llm-kernel/](05-查實-llm-kernel/)

依據：使用者 12-15「對，走 llm kernel，派人去查實再重排」、原話第 714 段（llm 呼叫介面三版、每版兩個實作）、第 715 段（「模型名只寫在 llm kernel 一處」必須可以；fsm 指定哪個 L、用 `smart-and-can-see-image` 這種名字）。
暫存區 `~/.aos/scratch/llmk-check-1215/`（從 HEAD `d6e50de46` 的 archive 裝 home、自己的小樹，已全停、無殘留行程）。真模型呼叫 **5 次**（gpt astra 經本機 proxy），生圖 0 張。

## 結論表

| # | 題 | 結論 | 把握 | 證據 |
|---|---|---|---|---|
| 1 | agent 指 L 的 preset 怎麼寫 | 範本 `agent/llm` 一行：`<$AOS_HOME 的絕對路徑>/bin/aos req <L 的絕對根> llm call <preset> [--from 名]`。L 的位置**只能寫絕對路徑**（這行照空白切、不展開環境變數；`AOS_LLM_KERNEL` 是 proto8 的，proto9 沒有）。preset 登記在 L 原始碼夾的 `llm/conf.json`：`{"name","model","args"}`，只帶「L 的模型名＋旗標」（temperature、top-p、top-k、max-tokens、effort）；URL 或「另一支 llm」綁在**模型**那層不在 preset。agent 那行可再加 `--model`、旗標蓋掉 preset | 高（實測＋讀碼） | [01](05-查實-llm-kernel/01-寫法與模型名一處.md) |
| 2 | 模型名只寫在 L 一處 | **現在就做得到**：agent 只寫 L＋`smart-and-can-see-image`，問到圖、答對；改 `conf.json` 讓同一 preset 指到另一個上游模型、`kernel kill`＋`start` L，agent 一字不改、下一句就走新模型。上游真名在 agent 這側哪裡都沒出現；L 自取的模型名會出現在 agent 的錯誤訊息（status、save.json）。換模型一定要重起 L（conf 只在起時讀，沒有重讀） | 高（實測） | [01](05-查實-llm-kernel/01-寫法與模型名一處.md) |
| 3 | 圖經過 L | **收圖兩條路都通**（L 自己打 URL、L 後面接 `llm/litellm`），一路傳的是**路徑**，各段自己讀檔。L 用 `kernel/ns` 起時**讀不到** agent 的圖（實測證實審查說的限制）；ns 清單加 `ro <那隻 agent>/agent/media` 就讀得到，但要逐隻列、不能整棵樹（kernel 拒）。**出圖兩條路都不行**：介面第7條明寫回覆不帶 media；L 的 URL 路與 litellm 都只會 chat completions，而 proxy 的 chat completions 會丟圖 | 收圖高（實測）；出圖高（讀碼＋00 的實測） | [02](05-查實-llm-kernel/02-圖經過L.md) |
| 4 | 「三種」跟 L 的擺法 | 照使用者第 714 段改寫：三種＝介面三版，每版「直連 OpenAI 格式」與「排隊的 L」各一。擺法兩類（每版各一支 vs 一支照到某版），各自的檔數與「純文字那支簡單」落點見細節 | 事實高；檔數是估 | [03](05-查實-llm-kernel/03-使用者框架與擺法.md) |
| 5 | L 的現況 | 出廠 `src/llm` 只登記一個 `fake`（不連網、收圖）、沒有 preset、沒有金鑰；起一隻 L 是 3 步（抄夾到 `$AOS_HOME` 外、寫 conf、`kernel exec`）。走本機 proxy 不用金鑰；要金鑰時是 conf 的 `key_file`（0600、不在任何根下）或 `key_env`（L 自己的 env）。公司活樹沒起 L | 高 | [04](05-查實-llm-kernel/04-L現況與fsm-fix.md) |
| 6 | fsm-fix 在 L 路上生效沒 | **L 自己打 URL 那條路沒吃到**：「HTTP 200 的錯誤物件」「連線 10 秒上限」「一次列出所有壞圖的則與 history rm 順序」「帶圖失敗的提示」都寫在 `llm/litellm`，不在 `oailib.py`。L 後面接 litellm 那條路有（litellm 的字原樣轉回） | 高（讀碼＋實測錯誤字） | [04](05-查實-llm-kernel/04-L現況與fsm-fix.md) |
| 7 | 對照使用者框架的現況 | 介面現在是 **0.3.0，一份裡同時有純文字與看圖**（12-11 `ae7de1bc5` 從 0.2.0 升 Y 加進第3、8條）；純文字版 0.2.0 只在 git（`c080ba2a9`）。規範有「系列、版號、擴充、tag、分岔另取系列名」的規則，但**沒有一支 llm 說自己照哪一版的做法**，agent 也問不到；L 的 `llm presets` 不印收不收圖。介面定的參數只有 stdin（system、history、tools、一則的 media）；**`model` 不在介面裡**，是各實作的 argv；agent 每次照 `save.json` 那一整行叫，不能每次換參數。**agent 只有 exec 一條路**：指 L 時是 exec `aos`、argv `req <L> llm call …`，兩條路是同一個 define（第 717 段） | 高（git＋條文＋讀碼） | [03](05-查實-llm-kernel/03-使用者框架與擺法.md) |

## 重排的人最該先知道的三件事

1. 「agent 只寫 L＋能力名」今天的程式就做得到（實測），差的是：範本那行得寫死 L 的絕對位置與 `$AOS_HOME` 的絕對位置；能力（收不收圖）L 知道、但 agent 與人都問不到。
2. L 收圖有兩個坑：`kernel/ns` 起的 L 讀不到 agent 的抄本；L 自己打 URL 的那條路沒有 fsm-fix 的修正。
3. 出圖不管怎麼擺都要先動 llm 介面（第7條「回覆不帶 media」）與 L（第3條只講 stdin 的 media），再看是 L 學 `/v1/responses` 還是 L 後面接一支會的。
