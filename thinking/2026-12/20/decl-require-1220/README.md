這夾是他 12-20 早要重新想 .decl（像 C++ requires：一串 shell 指令，過了就是那個東西）的調查：原話、簡報，之後接 fable、astra 的想法與審查。

# decl-require-1220：.decl 改成 `{envs, requires}`

← [12-20](../README.md)｜原話 [words](words.md)（原話檔[第 727 段](../../../quotes/aos-原話/第725段起.md)）｜簡報 [brief](brief.md)、[brief-2](brief-2.md)｜想的 fable.md、astra.md（還沒寫）｜審 review.md（還沒寫）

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
