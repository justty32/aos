這份是 base 規範的實作檔：我們發行的 `aos` 指令和發行的 proc，在規範留白的地方怎麼選。

# base：實作

← [base](readme.md)

這份檔裡沒有一條是規範要求的：別的實作可以選不一樣的。

## aos help 不起任何東西

`aos` 兩邊各等 2 秒：一邊等請求的回覆，一邊等它用 `help` 叫起的程式。時間到就停掉那個程式，並把那一邊算失敗。

## 標準實作的 aos cost

給 [cost.md](cost.md) 的「.cost 是程式時」：

- `AOS_OBJ` 是 X 的絕對路徑。
- `aos` 最多等程式 2 秒。時間到就把程式連同它的子程式一起殺掉，並返回 1。
- 程式返回 1 時，它的 stdout 會丟掉。
- 起不來的程式，返回碼是 126。
- 表裡的數字不檢查 NaN 或無限大：不會因此拒絕。

## 跑著的物件怎麼寫

發行的檢查程式是 `bin/aos-decl-check`（原始碼在 `proto9/lib/base/decl-check`）；`aos decl --check` 會叫它。inst 方式的預設 `use` 是 `aos-inst`，在檢查程式旁邊找。

- 它一個接一個跑一個 decl 檔的 requires，每個檔只讀一次並解析一次 `$ref`。
- 它是 Python 程式；每個 require 起一個 process（shell 方式）或兩個（inst 方式，`aos-inst` 和它的指令）。
