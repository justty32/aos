這夾是他 12-20 早要重新想 .decl（像 C++ requires：一串 shell 指令，過了就是那個東西）的調查：原話、簡報、fable 與 astra 的想法、審查。

# decl-require-1220：.decl 改成 `{envs, requires, use}`

← [12-20](../README.md)｜原話 [words](words.md)（原話檔[第 727、728 段](../../../quotes/aos-原話/第725段起.md)）｜簡報 [brief](brief.md)、[brief-2](brief-2.md)｜想的 [fable](fable.md)、[astra](astra.md)｜審 [review](review.md)｜原型 [proto](proto/README.md)

這一步只收事實、講清楚題目，不提設計。

## 他要的（一句）

`decl.json` ＝ `{envs:{}, requires:[]}`：每條 require 是 proto8 式 inst 物件或一個 argv 陣列；保留 `AOS_OBJ`（被描述的物件）、`AOS_SPEC`（spec 所在），可被 `envs` 蓋；字串可寫成陣列自動接；能用 directive；不寫具體輸入輸出格式；不認得的 key 隨意加。

## 收到的五點

1. 現在的 v1 是形狀表：頂層 6 key、每條 12 欄、include 位址 4 種、`--check` 發現 5 種，規範 6 頁 40 KB、程式 1313 行；手寫的 decl.json 只有 4 份 13 條，全是 `req`。
2. 方向反過來：v1 是 X 描述自己、用 include 宣稱（名義式、沒人驗）；新的是 spec 描述「滿足了就是」的條件，X 不必宣稱（結構式），正合 layers-1219 的「視角」。
3. 他的詞都有出處：inst 與 `envs` 是 proto8 的 inst 單子（17 key），directive 是 proto8 的 `$env`／`$ref`／`$path`，字串陣列是 wf 的慣例；`AOS_OBJ` 已有，`AOS_SPEC` 沒有。
4. 碰到的邊界：跑一般執行檔會拿掉 `AOS_OBJ`；require 可能有副作用；13 條都要 X 在跑；`aos call`／`cost`／`help` 與 timer 都在讀 v1 的 `calls`。
5. 照前例自己定了：退出碼 0 算過、全過才是、字串陣列直接接（像 C 相鄰字串）、stdin 接空、`AOS_SPEC` 指夾。

## 留給 fable、astra 的題（brief-2 §7）

副作用與在哪跑；要活行程才驗得了的怎麼算；v1 的 `calls` 去哪；`X/.decl` 還要不要；「是 Z」怎麼寫進 Y；保留字被蓋的意義；directive 用哪一套。

## 審完（review）

- 兩份都照他的 `{envs, requires, use}` 補，沒換掉；分歧九處照前例定掉（directive 用 proto8 N-45、繞圈算過、全跑報全部、`--check X --spec Y`、runner 叫 `aos-inst`…）。
- v1 的寫入端（proc、kernel、agent）每次啟動清掉 `X/.decl/` 的 `*.json`：`.decl/` 當題目位置前要先停或改名。
- 第一步：scratch 裡兩支小腳本（`decl-check`、`aos-inst`）＋幾個題目夾，不動 v1。
- 留給他兩題：v1 的 `calls` 退還是另存一張表；會動東西的檢查放 `S/test/` 還是 `proto9/test/`。

## 他的裁決（12-20）

選項框裡選的，review §6 兩題與第一步（1–3）；4–6 是同日稍後線 decl-proto-names-1220 的；7、8 是他中午玩過原型後說的（線 decl-v2-1220）：
1. **v1 `calls`（usage、help、args、cost）整個退場**。`aos help` 不再替沒在跑的物件從宣告印說明；`aos call` 兩側都答就請人明選；timer 的 usage 另放一檔。
2. **會動東西、要等時間的檢查**（timer「最多晚 1 秒」「名字不回收」）**放 spec 夾的 `test/`**，同格式，明下才跑。
3. **第一步：現在就做原型**。線 decl-proto-1220，成品在 [proto/](proto/README.md)。
4. 環境變數 `AOS_DECL_CHECK` 改名 **`AOS_DECL_CHECKER`**：子檢查靠它找檢查器，像 make 的 `$(MAKE)`。
5. 環境變數維持 **`AOS_DECL_BUSY`**（同 `AOS_MT_BUSY`）：鏈上已在查的（X、Y）對，再遇到算過。他先選改名 `AOS_DECL_BEENS`，同日又改回 BUSY（線 decl-proto-busy-1220）。
6. **硬條件：require 的結果只看退出碼**。要看別的（輸出、哪支指令答的），題目自己包一層（如自己的 `sh -c`）；管線吞掉退出碼也是題目的事。檢查器從不看輸出判定。
7. **require 盡量寫成 `["sh","-c", ["","",...]]`**，少用 `{"$env":...}`。他說：「decl我看了一下，["sh","-c", ["","",...]]我覺得這個好，盡量這樣寫，不然每個都要{$env:...}，太冗長了。能直接做的就去做。」
8. **加 `use_way`**：`"use_way":"shell"` 時 `use` 寫成殼（如 `"./bin/bash"`），每條 require 是字串或字串陣列，照 `<use> -c "…"` 跑。他說：「decl那邊幫我加個use_way，可以是"use_way":"shell"，這樣use可以寫成"use":"./bin/bash"，這樣requires的元素就可以是字串或字串陣列，他就是用/bin/bash "..."的方式去跑。」「這樣可以省下很多功夫。」
