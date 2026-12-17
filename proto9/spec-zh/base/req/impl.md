這份是請求規範的實作檔：標準實作怎麼連到路徑很長的 unix socket，參數寫成 JSON 字串時怎麼寫。

# req：實作

← [req](readme.md)

這個檔裡的規範都不要求：別的實作可以用別的方法接長路徑，或多跳脫一些字。

## sock

unix socket 的路徑最多 107 位元組，根基又會一層層套下去（`K/kernel/procs/<id>/kernel/procs/<id>/…`）。路徑 100 位元組以上時，標準實作先開 socket 所在的夾，再經 `/proc/self/fd/<那個夾的 fd>/<檔名>` bind 或 connect。只有 Linux 上能這樣。

## 第一行怎麼寫

寫成 JSON 字串的參數，非 ASCII 的字照原樣寫：只跳脫 `"`、`\` 與控制字元。
