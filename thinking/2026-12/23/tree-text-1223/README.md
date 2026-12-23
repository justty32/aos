tree-text-1223：正規調查怎麼把活樹變成文字、連每個節點是做什麼的都寫出來：先做一頁不用模型的，看不出用途的節點才花錢往下看；這個過程自己也是一段文字，算得出成本，被擋下來也有寫好的下一步；三方一致，沒有要他裁的設計題，做不做第一步等他點頭。

# tree-text-1223

← [12-23](../README.md)｜他的兩段原話在 [pack](pack.md) 第 1 節

| 段 | 做什麼 | 狀態 |
|---|---|---|
| 1 | 收料：他的原話、現有的零件、活樹的大小、呼叫怎麼被拒絕 | 做完 |
| 2 | fable、astra、argon 各寫一份草稿 | 做完，三份都到 |
| 3 | 互看一輪，逐點回 | 做完，三份都到 |
| 4 | 合併 | 做完 |
| 5 | argon 審、採納表、給他看的一頁 | 做完，等他點頭 |

只讀、只設計；程式、規範、活樹都沒動。

- [給他看.md](給他看.md)：給他的一頁中文；圖版在桌面 `aos-待裁/tree-text-1223.html`。
- [agreed.md](agreed.md)：三方同意的，含範例程式文字和長大的例子；[refusal.md](refusal.md)：被擋下來怎麼辦；[first-step.md](first-step.md)：第一步和每個設定的預設；[forks.md](forks.md)：要他點頭的（英文）。
- [review-argon.md](review-argon.md)、[adoption.md](adoption.md)：argon 的審查、逐點採不採納（英文）。
- [pack.md](pack.md)；[tree-numbers](facts/tree-numbers.md)、[mechanisms](facts/mechanisms.md)、[refusals](facts/refusals.md)：給三方讀的料（英文）。
- draft-[fable](draft-fable.md)、[astra](draft-astra.md)、[argon](draft-argon.md)；reply-[fable](reply-fable.md)、[astra](reply-astra.md)、[argon](reply-argon.md)（英文）。argon 草稿第 4、6 題有幾個數字（3/45、2 萬 5 千 token、18 秒等）寫成量過的，其實沒有，合併時沒用。

## 自己選了什麼（沒問他，都能改）

各個設定的預設、誰能改、在哪看，列在 [first-step.md](first-step.md)「Open settings」。另外主持人選的：

| 點 | 預設 | 誰能改、在哪 |
|---|---|---|
| 拒絕分幾種 | 五種，下一步不同才分開（astra、argon 最後的回覆把「滿了」和「額度用完」合成一種；fable 沒有「寫錯了」這種） | 做的人開工前，[refusal.md](refusal.md) |
| 收下了但沒回答 | 記成停掉，留下信的號碼，不加新的結果字（argon 要加一個 `pending`） | 同上 |
| 什麼時候停 | 第一頁上看不出用途的少於 5 個就停（fable）。astra：兩分鐘內找對三個；argon：六成的句子有用 | 他 |
| 建節點時順手寫一句用途 | 三方都說這幫得上忙，但取代不了這件事；另外提，這裡不做 | 窗口 |

## 收料時越過的一條線

任務書說歷史和信的內容不要打開。但每隻 agent 的歷史、信、系統文字、工具、llm 行都在同一個檔，量大小的小程式在本機解析了那個檔，只印長度和個數。內容沒有進模型、進 repo 或送到外面；alt 知道後同意留下數字，這條線之後不再讀那個檔。

## 沒讀到、沒驗的

- 歷史、信、系統文字、工作夾的內容都沒讀；eca 真正的對話在節點外面，大小是假設的。
- 1 個 token 算 3 到 4 位元組、每次呼叫的說明算 500 token，都是假設；錢完全不知道，沒有價目。
- `aos-blueprint read` 對活樹怎麼印，只看了說明和程式，沒跑。
- argon 審完改過的文字，沒有再請它看第二次。
