llm kernel 的 preset 多一句說明：conf.json 的 preset 可寫 "about"，llm presets 與 L/llm/presets 印成第四欄（沒寫就空著）；規範、decl、手冊、help 一起跟上。

# preset-about-1221：preset 的說明欄

← [12-21](../README.md)

依據：他 12-17 裁 cost-llm-1217 第 6 題甲（名單多 `"about"`、`llm presets` 多第四欄）；12-21「照你建議做」（alt 轉派）。進度條 llm-kernel-tails。

## 做了什麼

- 程式：`lib/llm/kernel/llmkconf.py` 讀 preset 的 `"about"`（跟模型一樣，TAB、換行換成空白），`presets_text` 印第四欄；`llmkbase.py` 的 help 那列寫出四欄。
- 規範：`spec/llm/kernel/main.md`「llm presets」多第四欄；`impl/main.md`「Model list」補一段 preset 的鍵（`name`、`model`、`args`、`about`）。兩頁原本就貼著 8 KB，為了放得下，`impl/main.md` 第一行與「A 5 from behind」第二段改短、意思不變，`main.md` 的例子拿掉 `--temperature 0.2`。
- decl：`decl/main.json` 第 6 條從三欄改四欄。
- 手冊：`install/handbook/llm.md` 那一句說會印哪幾欄。
- 測試：`test/llm/from.sh` 加三個 preset（有說明、說明裡有 TAB 與換行、沒說明），比對 `llm presets` 與 `L/llm/presets` 逐字相同。

## 原先說「規範有」不對

進度與 llm-carry-1218 寫「規範有、程式沒有」，實際上規範也還沒改（只在 cost-llm-1217 的計畫裡）。這次照 12-17 的裁決把規範、程式一起補上。

## 怎麼驗

- 新的 from.sh 對改前的安裝：33 過 2 不過（兩個新檢查，沒有第四欄）；對改後的暫存複本：`test/run --only llm-from llm-help` 64 過 0 不過。
- `test/run --only fit`：llm/kernel 的 48 格全過；不過的 23 格都在 agent 那邊，原因是已知的 2000 ms 逾時，跟這條無關。
- `end-check`：7 檔 ok。

## 流程

opus 帶隊，sol8 寫（用 goal 使喚）。第一次交回時順手改了三處無關的字（其中一處把 help 的「until quiet off」改成錯的「until go」），退回後照原樣改回；兩頁超過 8 KB 的縮字由 opus 給定字、sol8 寫入。測試由 opus 在暫存複本跑。等換版。
