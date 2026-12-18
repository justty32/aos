這份是 aos 基礎通用規範：所有領域都要遵守的規範，講物件、領域、七個基礎操作與 metatable。

# base：基礎通用規範

← [spec](../readme.md)

aos 面向的是檔案系統：能用 unix 路徑指到的檔或資料夾就是物件。基礎操作有七個，六個取自 9P，加上 exec。資料夾可以替某個操作放一支程式，叫 metatable。物件、七個基礎操作、metatable 怎麼找，合起來叫 aoslua。`.aosm` 是保留字。`AOS_HOME` 是裝好的 aos 所在的資料夾。

所有領域都要遵守這份，其他規範都建立在它的操作上。

夾裡有什麼見 [index.md](index.md)。
