這份是基礎通用規範的實作檔：規範留給實作的地方，出廠的 `aos` 指令與出廠的 proc 選了什麼。

# base：實作

← [base](readme.md)

這個檔裡的規範都不要求：別的實作可以選別的。

## aos help 不起任何東西

兩邊 `aos` 各等 2 秒：請求的回覆，與它帶著 `help` 跑的那支程式。過了就把那支程式停掉，那一邊算失敗。

## 標準實作的 aos cost

補 [cost.md](cost.md) 的「.cost 是程式時」：

- `AOS_OBJ` 是 X 的絕對路徑。
- `aos` 最多等那支程式 2 秒。過了就連它的子程序一起收掉，回 1。
- 程式回 1 時，它的 stdout 丟掉。
- 程式起不來，回 126。
- 表裡的數不檢查 NaN、無限大：有也不擋。

## 跑著的物件怎麼寫

出廠的 proc 把 `X/.decl` 的每個檔寫成 include 加額外的條（見 [decl-include.md](decl-include.md)）：

- 寫的人認得 aos-spec 的幾份介面（proc、ext、timer）與各自掛在哪。檔裡的條蓋住那份介面給的每個鍵（`help` 鍵不算）時，才 include 它。
- 欄位都已在 include 進來的那條裡、而且相等的條不寫。其餘的寫成這個檔自己的條。
- 寫的時候讀不到的介面不 include：照舊把條全部寫出來。
