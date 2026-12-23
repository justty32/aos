me-merge-1223：hu 併進 me 做完了，只打 me 一個指令，hu 已拿掉；加了 me mode，擱在佇列外的當面問會補進來並報數。換版後生效。

# me-merge-1223

← [12-23](../README.md)｜[計畫](plan.md)、[活樹與順序](plan-order.md)（英文）｜從哪來：[me-hu-1223](../me-hu-1223/README.md)、[me-fix-1223](../me-fix-1223/README.md)

## 以前打 hu，現在打什麼

| 以前 | 現在 |
|---|---|
| `hu wait` | `me ls` |
| `hu answer m1 話` | `me answer m1 話` |
| `hu cancel m1` | `me drop m1` |
| `hu mode ack`、`hu mode park` | `me mode ack`、`me mode park`；只打 `me mode` 會說現在是哪一種 |
| `hu afk`、`hu back` | `me afk`、`me back` |
| `X=<根> hu …` | `me -x <根> …` |

- `ack`：有人直接問你這個節點，馬上回它一句固定的話，說明這不是回答。`park`：先擱著，等你回。
- 有選項的題，最後一行會寫好要打的那句，例如 `me answer u2 a`，不用自己寫字。

## 換版時

- `~/.zshrc` 第 132 行 `alias hu=…` 要刪，開著的殼要重開（或 `unalias hu`）。家機的殼設定也看一下。
- 其他不用做：補進來由節點起來後自己做一次。12-23 看到的 user 節點是 park、沒有擱著的題，所以補不到東西。

## commit

| 哪一件 | commit |
|---|---|
| 上限把這一筆自己算進去（接 duet-apply-1223） | `943e82ca4` |
| 計畫 | `8215866be` |
| 換成 ack 後，擱著的題照樣收到你的回答 | `b04036e18` |
| `me drop` 而問的那隻已經不在：直接拿掉，說沒通知到人 | `4675219d8` |
| 佇列外的當面問：補進來一次，其餘報數 | `1a95fc754` |
| `me` 認得 `m3` 這種號碼、`me mode`、選項 | `6de435d21` |
| 拿掉 `hu` | `0948f90a5` |
| 整份重讀後挑出的八處 | 這份 README 同一筆 |

動手前一個 opus 挑計畫的漏洞（17 條），做完另一個 opus 沒看過計畫過程、整份重讀（8 條），都已改或列在下面。最後一版的檢查項數寫在 commit 訊息裡，全套沒跑。

## 看到、沒修

- 正在 `listen` 的那隻若已經死了，仍算有人在等。
- `parked` 事件比真的停下早一點點發出：那一瞬間回會被退、說沒送到，再回一次就好；`agentround.py` 由別條線拿著，沒動。
- 節點的 `agent/save.json` 被刪掉重來時，`m1` 會從頭數，跟 `attention/` 裡舊的 `m1` 混在一起；要清就兩個一起清。
- 網頁（meweb）還沒顯示佇列外有幾個。
- 直接用 `agent ctl cancel` 取消的，桌上的檔留著；不會列出來，也不礙事。
- `proto9/spec-zh/`（不進 repo）還寫著 `hu`，要看中文頁時再同步。
