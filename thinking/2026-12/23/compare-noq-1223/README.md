compare-noq-1223：不先變成數字也能比；一不一樣、合不合規範、型別自己的先後現在就行，「哪個比較好」只差多一種問法（五個字，含「各有輸贏」「看不出來」），上限表還只吃數字；三方一致，沒有要他裁的，做不做第一步等他點頭。

# compare-noq-1223

← [12-23](../README.md)｜他的話：「另一個去幫我想想，我們現在都說要量化，再來比對，那是否可以不量化就去比對呢？介面能提供支援嗎？」

| 段 | 做什麼 | 狀態 |
|---|---|---|
| 1 | 收料：他的原話、aos 現在哪裡已經不用數字就在比、哪裡非數字不可 | 做完 |
| 2 | fable、astra、argon 各寫一份草稿，互相不看 | 做完，三份都到 |
| 3 | 互看一輪，逐點回；主持人先跑小試驗補事實（[probes](facts/probes.md)） | 做完，三份都到 |
| 4 | 合併成 [agreed.md](agreed.md) | 做完 |
| 5 | argon 再審、[採納表](adoption.md)、[給他看的一頁](給他看.md) | 做完，等他點頭 |

- [pack.md](pack.md) 與 `facts/`（[cost-limit](facts/cost-limit.md)、[existing](facts/existing.md)、[his-words](facts/his-words.md)）：給三方讀的料（英文）。
- draft-[fable](draft-fable.md)、[astra](draft-astra.md)、[argon](draft-argon.md)：三份草稿（英文）。
- reply-[fable](reply-fable.md)、[astra](reply-astra.md)、[argon](reply-argon.md)：互看一輪（英文）。
- [agreed.md](agreed.md)、[forks.md](forks.md)：三方同意的、介面最小的樣子、三個例子；要他裁的沒有（英文）。
- [facts/probes.md](facts/probes.md)：主持人跑的四個小試驗（英文）。
- [review-argon.md](review-argon.md)、[adoption.md](adoption.md)：argon 的審查、逐點採不採納（英文）。
- [給他看.md](給他看.md)：給他的一頁；圖版在桌面 `aos-待裁/compare-noq-1223.html`。

## 自己選了什麼（沒問他，都能改）

介面裡的預設（誰來判斷、要不要左右對調再問、`if` 沒寫後路時怎麼辦、勾選頁、重用、上限）連同誰能改、在哪看、怎麼測，列在 [agreed.md](agreed.md)「Open, with defaults」。都還沒做，現在「還不能設」。另外主持人選的：

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 問法的名字 | `prefer`（三方兩票） | 窗口，做之前 | [agreed.md](agreed.md) |
| 「各有輸贏」的英文字 | `incomparable`，aos 已有這個字 | 窗口，做之前 | 同上 |
| 20 對裡要對 18 對 | 粗篩，不是證明 | 窗口或他 | 同上 |
| 多跑模型小試驗 | haiku 48 次，只用編出來的東西 | 做完了 | [probes](facts/probes.md) |
| 進度條目 | `compare-noq`，放「等使用者：要他裁」 | 窗口 | `wf/progress/user-decide.json` |

## 沒讀到、沒驗的

- Duet 的上限表提案只看過 alt 的摘要，原文不在 repo。
- `aos-c2-1223` 的 `tree check` 沒有自己跑，只看那條線的說明和它交件時寫的測試結果。
- 小試驗只有一個模型、幾對編出來的東西；真的東西、他自己的偏好都還沒比過。
- tree-text-1223 的設計沒讀（同時在做）；它定案後，例子 (b) 要對一次。
- argon 審完改過的 agreed.md 沒有再請它看第二次。
- 他以前的話用關鍵字找，沒有整份讀完；沒找到他以前說過要不量化就比。
