unfix-do-1223：「不要訂死」的前兩步做完：問他之前先分四類寫進做事的規矩，上限規範改成「現在的做法是預設，kernel 可以另選」；只改字，程式沒動。

# unfix-do-1223

← [12-23](../README.md)｜依據：[unfix-1223 的改動清單](../unfix-1223/agreed.md)第 1、2 項；原則他選「甲 對，就這樣做」

| 項 | 改了什麼 | 在哪 |
|---|---|---|
| 1 | 先分四類、題目怎麼寫、沒問的要列出來 | [aos-teams/11](../../../../wf/workflows/dispatch/aos-teams/11-問他之前.md)，別頁都指過去 |
| 1 | 規範的漏洞：留給我們選的，要寫誰能改、預設、在哪看，或寫「還不能設」 | `proto9/spec/spec/structure-impl.md` 的 Implementation files |
| 1 | 找 Argon 的舊指令改成今天的做法 | [aos-teams/05](../../../../wf/workflows/dispatch/aos-teams/05-同機session與Argon.md) |
| 2 | 今天的規則是出廠上限表的預設；四件事由 kernel 選，寫明哪些還沒做 | `proto9/spec/impl/std/limit/main.md` 的 What a kernel chooses、`ways.md` |

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、在哪改 |
|---|---|---|---|
| 四類的全文放哪 | 新開一頁 11，08、09 只指過去（08 已經滿了） | 窗口 | aos-teams/11 |
| 授權、開新工作、新名字、蓋掉他舊裁定的，要不要也分類 | 不分，照 user.md 原來的規矩問 | 他 | aos-teams/11「四類」最後一條 |
| 舊的實作頁要不要一次補齊「誰能改」 | 不用，改到那一段時才補 | 窗口 | structure-impl.md |
| 用預估來擋的 kernel | 建議它在擋下的那行說明「這是預估」；是建議，不是規定 | 各 kernel | ways.md 的 Rules for judging |
| 跑著的 proc 超過上限 | 建議的預設照舊是讓它睡 | 各 kernel | ways.md 的 Limits on running things |

## 沒有順手定掉的

[agreed](../unfix-1223/agreed.md) 的「Still different」照舊開著：判斷的用字、要不要現在就定義另一支判斷程式、收掉前等幾秒、壞改動之後信任怎麼算。第 2 項這次先做了，第 3 項還沒做。

## 留給後面的

- `proto9/spec/agent/attention/standard.md`（me-merge-1223 在改，這條線沒碰）：「The order」寫成固定的順序，要改稱預設；「The limits」的 `then: wait` 當成 `refuse`，要寫明是 attention 的選擇；「The rules are fixed」要說清楚固定的是判法，不是使用者的標準；題目規則（為什麼不能不訂死、一個選項一句後果）還沒寫進去。
- `impl/std/limit/main.md` 的「limit」說有上限的 manager 都收 `limit set`，attention 只有 `limit ls`，兩邊要對齊（原本就這樣，沒改）。
- `proto9/spec/llm/kernel/main.md` 把先來先送寫成每個 llm kernel 都要守；不在這兩項裡，沒動。
- `aos-teams/07/01` 寫「新名字審過就用、不做成選項」，user.md 寫新名字要先問他；本來就對不上，沒動，窗口定。
- 中文鏡像過時了，沒重產：`spec/structure-impl.md`、`impl/std/limit/main.md`、`impl/std/limit/ways.md`、`impl/std/limit/readme.md`。
