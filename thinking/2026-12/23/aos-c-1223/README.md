aos-c-1223：正規規劃 aos-C（文字經轉換器變成 aos 能跑的東西）：固定五個介面，從一隻 agent 做本 repo 的一件真事開始，第二步就做「文字變 aos 樹、樹變回文字」，量得出需要才長成多 agent；三方一致，沒有要他裁的設計題，開工等他點頭。

# aos-c-1223

← [12-23](../README.md)｜他的話：「派一條正規線去規劃aos C。」「用我早上說的那些」，之後陸續加的十句在 [pack](pack.md) 第 1 節

| 段 | 做什麼 | 狀態 |
|---|---|---|
| 1 | 收料：他的原話、現有的零件、這一路反覆手做的事 | 做完 |
| 2 | fable、astra、argon 各寫一份草稿（中途加進「以介面為重點。」） | 做完，三份都到 |
| 3 | 互看一輪，逐點回 | 做完，三份都到 |
| 4 | 合併、細化成計劃 | 做完 |
| 5 | argon 審計劃、採納表、給他看的一頁 | 做完，等他點頭開工 |

只讀檔、設計，沒跑 aos 程式，程式、規範、活樹都沒動。

- [給他看.md](給他看.md)：給他的一頁中文；圖版在桌面 `aos-待裁/aos-c-1223.html`。
- [plan.md](plan.md)、[interfaces.md](interfaces.md)、[samples.md](samples.md)：計劃、固定的介面、範例文字與畫面（英文）。
- [agreed.md](agreed.md)、[forks.md](forks.md)：三方同意的與主持人選的、要不要他裁（英文）。
- [review-argon.md](review-argon.md)、[adoption.md](adoption.md)：argon 的審查、逐點採不採納（英文）。
- [pack.md](pack.md) 與 `facts/`：給三方讀的料（英文）。
- draft-[fable](draft-fable.md)、[astra](draft-astra.md)、[argon](draft-argon.md)；reply-[fable](reply-fable.md)、[astra](reply-astra.md)、[argon](reply-argon.md)：草稿與互看（英文）。astra、argon 的草稿是加了「以介面為重點。」後改過的第二版，第一版沒留在 repo。

## 自己選了什麼（沒問他，都能改）

計劃裡的預設（文字的寫法、模型、判斷的程式、上限、兩個門檻、畫面）連同誰能改、在哪看，列在 [plan.md](plan.md)「Left open, with defaults」。另外主持人選的：

| 選了什麼 | 預設 | 誰能改、在哪 |
|---|---|---|
| 第一個題目 | `proto9/tool/blueprint`：小、測試齊、跟 aos-C 直接有關 | 窗口派工時，[plan.md](plan.md) 第 1 步 |
| 樹排第 2 步 | 三方同意；為了不變成一般的重構工具 | 窗口，[plan.md](plan.md) |
| 對照由誰切 | 帶隊的 agent，不花他的時間 | 窗口，[plan.md](plan.md) 第 1 步 |
| 停手的條件 | 五次裡過三次以下，或過了但四種讀數沒一樣贏對照 | 窗口或他，[plan.md](plan.md) 第 1 步 |
| 三方不一樣時取哪個 | 見表 | 窗口，[agreed.md](agreed.md)「Where they differed」 |
| 762「第一個 release」 | 只說它就是這個編譯器的裡面，還沒排 | 他 |

## 沒讀到、沒驗的

- 沒跑任何測試；`call_agent` 能不能照搬、luna 做不做得到第 1 步，都要做了才知道。
- Duet 的「吃隨便寫的文字」編譯器還沒有報告（12:05、12:17 各看一次），只知道信裡的數字，沒拿來當依據。它 12:17 新放的成本型別草稿讀過，沒跑。
- csv-decider-1223 還在做，只用了它的約定頁；約定改了，計劃第 4 個介面要跟著改。
- 10、11 月的紀錄大多只用搜尋看過；git 上只打開約十幾個 commit。
- argon 審完改過的計劃，沒有再請它看第二次。
