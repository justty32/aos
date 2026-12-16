這份是 proc 規範的支線「cwd」：可選的 `cwd` 與 `cwd set`，看與換一隻 proc 的 cwd。

# proc：cwd

← [proc](readme.md)

起它的那一方、「絕對路徑怎麼認」見主線；跑（exec）見 aos規範/base。

## cwd 與 cwd set

可選。

- `cwd`：stdout 是它目前的 cwd（絕對路徑）。
- `cwd set <絕對路徑>`：換掉。之後它跑（exec）的東西在新的 cwd 底下跑。

## 細項

### cwd 與 cwd set

- `cwd set` 只收絕對路徑，照主線「絕對路徑怎麼認」認。
- 給的路徑不存在或不是資料夾：返回碼非 0，stdout 用英文說明。
- 成功時返回碼 0，stdout 不輸出東西。
- 起來時的 cwd 由起它的那一方定；各領域的規範可以再定。
