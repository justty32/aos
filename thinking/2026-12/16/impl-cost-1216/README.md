這份是 12-16 `aos cost X [字…]` 的程式施工筆記：照 proto9/spec/base/cost.md、base/cmd/cost.md 做了什麼、測法、自己定的、規範沒寫清楚的。

# impl-cost-1216：aos cost

← [2026-12-16](../README.md)｜設計：[cost-decl-1216](../cost-decl-1216/README.md)（04 寫進規範）｜規範：proto9/spec/base/cost.md、base/cmd/cost.md、base/main-detail.md「mapping」的 `.cost`

依據：使用者 12-16（公司）cost-decl-1216 的裁定（「檔與程式都收」「如果是.json，那就整張表印出來。如果是程式那就隨意。」「回 1」）；經協調轉派。沒有 commit；proto9/spec、spec-zh 沒動。

## 改了什麼（proto9/aos、proto9/install）

| 檔 | 改動 |
|---|---|
| aoscost.py（新） | `aos cost X [字…]`：找 `.cost`；可執行就帶字跑（問的人自己跑，`AOS_OBJ`=X 的絕對路徑、`AOS_OP=cost`、不加 `AOS_MT_BUSY`、stdin 空、2 秒放棄）；其他的檔當 JSON 表：檢查每條都是「一條成本」，不帶字印整張（`.` 先、其他照鍵排），帶字整串先找、沒有就從後面拿掉一個字，`.` 只替自己答；印「鍵 TAB 一行 JSON」。沒宣稱（沒 `.cost`、沒中、表壞、X 是檔、等到放棄、程式回 1）：stdout 空、stderr 一句 `aos: X 字…: no cost declared (原因)`、回 1。沒給 X、X 不在回 2。程式的其他返回碼照傳 |
| aosquick.py（新） | 跑一支只答話的程式：stdin 空、收 stdout、`WAIT`=2 秒後整個 process group 砍掉。aos help 的 exec 那邊原本自己寫一份，改成共用這支（沒有重複的邏輯） |
| aosmt.py | `"mapping"` 多認 `.cost`（`MAPPED`、`KEYS`）；新 `find_cost`：照 metatable 的候選順序，第一個放著檔的位置就是（可不可執行都算，資料夾當沒有，只有資料夾才有）；`_json` 改名 `json_file` 給 aoscost 共用 |
| aoshelpobj.py | 跑程式改用 aosquick；行為不變 |
| aos | `cost` 子指令、`aos help` 清單多一列 `cost`、`aos help cost` 印那一列 |
| install/agent.md | 加一行 `aos cost <path> [exec\|req words...]` |
| aos/README.md | 檔表補 aoscost、aosquick、aoshelpobj |

特殊模式（aos-shell.zsh）只蓋 `req`、`call` 與七個操作的字，沒列子指令清單，所以沒加。

## 給 base/impl.md 的值

- `.cost` 程式等多久：**2 秒**（`aosquick.WAIT`，跟 aos help 跑 `.exec help`、發 `help` 請求同一個值）。

## 測試（~/.aos/scratch/cost-1216，`t.sh`，`env -i`，用 repo 的 proto9/aos）

- 表 T（`.`、`exec`、`req`、`req a say`、`req agent say`、粗的一個數）：不帶字整張、`.` 在最前；`exec`、`exec foo bar` → `exec`；`req a say hello` → `req a say`；`req a ls` → `req`；`stat` 回 1；`.` 只回 `.`；`. x` 回 1。
- 程式 P：env 拿到 X 的絕對路徑與 `cost`、stdin 是空的；不帶字隨它印；回 5 照傳（stdout 照印）；回 1 時它印的被丟掉、stderr 一句、回 1。
- 壞 JSON、不是物件、`[3, 1]`（低大於高）：整張不算、回 1、說哪個檔與原因。沒有 `.cost`、`.cost` 是資料夾、X 是檔：回 1。X 不在、沒給 X：回 2。
- meta 的 `"mapping"` 指的 `.cost` 先；`AOS_MTPP=.aos` 時 `.aos/cost` 比 `.cost` 先。
- 睡 30 秒的程式：2 秒放棄、回 1、`sleep` 有收掉。
- install 到 scratch 再跑一次可以；`doc/agent.md` 有那一行。aos help 改用 aosquick 後重跑定義夾、工具、卡住的 `.exec`，結果跟原本一樣。

## 自己定的

- 程式起不來（例如 `#!` 指的直譯器不存在）：stderr 印 `cannot run …`、回 126。規範沒寫這一種。
- 程式回 1 時它在 stdout 印的東西丟掉，好讓「stdout 空」這條成立。
- stderr 那句：`aos: <X 與字>: no cost declared (<原因>)`，表與程式回 1 用同一個開頭。

## 規範沒寫清楚的

1. 程式回 1 但 stdout 有東西：照 aos 這邊「stdout 空」丟掉，還是原樣傳？
2. 程式起不來：算沒宣稱（1）還是 126？
3. 表裡的數只檢查是不是數，沒擋 NaN、無限大（Python 的 json 會讀進 `NaN`）。
4. `AOS_OBJ` 寫的是絕對路徑（跟 metatable 一樣），規範寫的是「AOS_OBJ is X」。
