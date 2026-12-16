這份是請求規範的支線「callable 認收請求」：介面的 `"callable"` 名單除了跑得動，也認收請求的形狀。

# req：callable 認收請求

← [req](readme.md)

`"callable"` 是 aos規範/base/iface「比佈局」裡 `"layout"` 的一個鍵，那邊寫的是跑得動的形狀。這條替它多認收請求的形狀。寫介面的人與做檢查程式的人才要讀這條。

A、target、`"layout"` 的 `"optional"`、`"others"` 見 aos規範/base/iface；sock、`.in`、`.out` 見主線「發請求的兩種方式」。

## 收請求的形狀

一個名字是下面其中一種，就算收請求：

- 它是 sock。
- 它是資料夾，裡面有 sock 的 `.sock`，或 `.in` 與 `.out`（兩個都是 FIFO）。
- 它旁邊有 `<名字>.sock`，或 `<名字>.in` 與 `<名字>.out`。

## callable 也認收請求

`"callable"` 列到的名字，是「收請求的形狀」其中一種也算過。所以 `"callable"` 的意思是「要跑得動或收請求」：列到的名字 target 要有（除非也列在 `"optional"`），而且是下面其中一種：

- aos規範/base/iface 認的跑得動：可執行檔，或裡面有可執行 `.exec` 的資料夾。
- 「收請求的形狀」其中一種。

另外：

- 只看型態與是不是可執行檔（見 aos規範/base 的「可執行檔是什麼」），不執行、不連線、不寫入；只能讀的普通檔不算。普通檔是不是 sock（指標檔，見主線細項「sock」），讀它那一行來判。所以 `.sock` 檔還在、程式已經死了，也判成收請求。停的那一方要照主線「發請求的兩種方式」的「收拾」收乾淨。
- `"."` 是 target 這一夾自己。讓它跑得動或收請求的那幾個名字（`.exec`、`.sock`、`.in`、`.out`、`<名字>.sock`…）都算被點到。
- A 這一層也有那一格時，兩邊都要過。
- 「真的叫一次看看」目前不認。

## 細項

### callable 也認收請求

判的順序：先判完這一層缺的、種類不對的、不准有的、跑不動也不收請求的，全部列出；都沒有，才跑檢查程式與 `"others"` 的介面。

不合時那一行：

```
T/x: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)
```
