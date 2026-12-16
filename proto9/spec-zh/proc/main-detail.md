這份是 proc 規範的細項：主線三條的邊角；每一節的標題就是主線那一條的標題。

# proc：細項

← [proc](readme.md)

## state

- X 本身是 sock 檔時，沒有 `X/state` 可讀：改對 X 發請求 `X state`，stdout 就是狀態。
- 結束了的 proc 讀不到 `X/state`；對它發請求 `X state` 也得不到，返回碼非 0。
- 來不及拿掉的（例如被 SIGKILL 收掉），由起它的那一方收拾。沒有人起它的，留下的照舊留著。

## 有 sock 的 proc 也收 state 與 log

- `X log` 印多少，照支線 [log.md](log.md) 的「讀法」。
- 沒有 `X/log`（不提供，見支線 [log.md](log.md) 的「log 是可選的」）時：`X log` 返回碼非 0，stdout 用英文說明。

## ctl 與 state 歸 proc

- 這是現在的規定；以後要不要開放，還沒定。
- 讀 `state`、叫 `X ctl stop` 停別人，照舊可以。
- 停的時候自己領域怎麼回完手上的呼叫，照「停之前先回完手上的呼叫」由各領域說。
