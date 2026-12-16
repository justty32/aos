這份是 proc 規範的支線「ctl pause 與 ctl resume」：可選的停住與接著做。

# proc：ctl pause 與 ctl resume

← [proc](readme.md)

`ctl stop`、起它的那一方見主線；領域見 aos規範/base。

## ctl pause、ctl resume

可選。返回碼 0 表示成功。

- `ctl pause`：做完手上這一步就停住，行程還在。
- `ctl resume`：從停住的地方接著做。

跟主線的 `ctl stop`（讓自身停止）不同。

把停掉的再起來、收掉之後再叫醒，不歸 proc，歸起它的那一方。

各領域自己的 pause、resume（`X <領域> ctl pause`、`X <領域> ctl resume`）照那個領域的規範，跟這兩個各管各的。
