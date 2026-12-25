---
name: ask-user
description: 要他拍板前：先分四類，只有第四類才問
walked: 2026-12-23 git log 3624c5fec
---

這頁寫問他之前先做什麼：每個還沒定的點先分四類，只有第四類才問他；題目怎麼寫；沒問的列在線的 README。

# 問他之前先分四類

← [aos-teams](../dispatch/team-card.md)｜涵蓋：原則、四類、派設計的任務書、題目怎麼寫、沒問的列哪裡

## 原則

aos 給機制和一個能用的預設，怎麼選留給用的人（kernel、呼叫的人、他），不用改程式就能換，也看得到現在用哪個。固定的只有兩種：兩邊要對得上的格式，和已經答應別人的事。第二種做法等真的有人要才做，在那之前第一種只叫「預設」，不寫「必須」。

出處：他 12-23「媽的，每次都訂死」「以後都不要寫死，就用預設」「不要訂死」；原則整理給他看，他選「甲 對，就這樣做」。全文見 [unfix-1223/agreed](../../../thinking/2026-12/23/unfix-1223/agreed.md)。

兩個判斷法：

- 該不該固定：兩邊選得不一樣時，會不會看錯對方，或丟掉已經答應的東西？會就固定；只是取捨不同就留著開放。
- 是預設還是訂死：不改程式，換一個值再叫一次，看得到不同的行為，也看得到現在不是出廠值，才算預設。

## 四類

寫任何選項之前，每個還沒定的點先放進一類。

| 類 | 什麼時候 | 怎麼做 |
|---|---|---|
| 1 格式或承諾 | 兩邊一定要一致 | 固定下來 |
| 2 開放 | 真的有人需要第二個值，而且能讓用的人選 | 做機制，並寫明四樣：預設是哪個、誰能選、在哪看現在用哪個、證明換一個值真的有用的測試 |
| 3 還不用 | 現在沒人需要第二個值 | 一個有名字的常數，不寫「必須」 |
| 4 給他 | 前三類都不行 | 寫一句為什麼前三類都不行，才問他 |

- 只有第 4 類到他那裡。
- 只寫「可以設定」、沒有預設、誰選和測試，不算第 2 類。
- 大家都同意某個預設，不等於它變成必須；「各 kernel 可以不一樣」不是缺點。
- 這張表分的是設計上的選擇。刪檔、對外送出的授權，開新工作，他會看到的新名字，照 [user.md「什麼要先問他」](../../user.md#什麼要先問他)；會蓋掉他舊裁定的改動，照 [設計與查證](../../notes/dev/design-and-verify.md)。這些不因為分了類就不問。

## 派設計的任務書

不寫「給幾個選項和你的推薦」（以前這樣寫，三方每次都選一個訂死）。改貼這段（給 agent 讀，英文）：

```text
Put every open point into one bin before writing any option. (1) Format or promise: parts must agree; fix it. (2) Open: build the mechanism; name the default, the chooser, how to see what is in force, and the test that another value works. (3) Not yet: nobody needs a second value; one named constant, no "must". (4) For him: one sentence on why 1 to 3 fail. Only bin 4 reaches him; write options only for bin 4. "Configurable" without default, chooser and test is no answer. "Kernels may differ" is not a defect.
```

## 問他的題目怎麼寫

他 12-23 的原話（[rulings 第 5 題](../../../thinking/2026-12/23/direction-1223/rulings.md)）：

> 「我要花時間看、花時間想、花時間給意見。要我做決定，就是丟一串描述給我、丟幾個選項給我。描述要盡量簡單讓我能看懂(並且要考量到是否有概念是我陌生的)、選項這塊最好是勾選，不然我還要花時間打字。」

1. 先寫一句「為什麼不能不訂死」：這件事為什麼一定要現在選定一個，不能留給用的人選。寫不出來就不問。
2. 描述短、白話；他可能不熟的詞先解釋。
3. 選項用勾的，不用他打字。
4. 每個選項一句後果。
5. 「不訂死」只在真的做得到時才列；做得到的多半是第 2 類，本來就不用問。

## 不問不等於瞞著

每條線的 README 要有一節「自己選了什麼（沒問他，都能改）」，一點一列：點｜預設｜誰能改｜在哪看、在哪改。還不能設的，「誰能改」寫「還不能設」；一個都沒有就寫「無」。例：[unfix-1223](../../../thinking/2026-12/23/unfix-1223/README.md) 的「主持人自己選的」。
