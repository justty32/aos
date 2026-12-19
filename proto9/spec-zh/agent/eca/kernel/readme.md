這份是 eca 的子領域 eca kernel 的規範：一隻 proc，決定一台電腦上同時跑幾個寫程式的 CLI，並量它們的 cpu 與記憶體。

# kernel：eca kernel 規範

← [eca](../readme.md)

eca kernel 是一隻 proc，一台電腦一隻。替 eca 起寫程式 CLI 的（畫面外或畫面裡），起之前先向它拿一個名額，CLI 跑著時一直佔著：一條開著的請求就是一個名額，連線斷了就還。沒有空名額時，來拿的排隊，先到先給；不能等的當場回。它量每個名額的 cpu 與記憶體，只在門口判，從不碰 CLI。起 CLI 的那一方環境裡沒有 `AOS_ECA_KERNEL`，就不問、不算。

做 eca kernel 的人、要經它起 CLI 的人、要看名額被誰佔著的人要讀。

## 由來

每隻 eca 都起自己的 CLI，一個 CLI 連同它的工具可以吃掉一台電腦不少 cpu 與記憶體。eca kernel 把這台電腦上每棵樹的 CLI 算在同一個地方，讓它們輪流起，不會一次全起來。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 定位（是什麼、K 是一隻 proc、在哪收請求、`AOS_ECA_KERNEL`、`eca-kernel status`、log）、名額（`take`、名額佔多久、`orphan`、`adopt`、沒有空名額時、不碰的）、停、再起、連不上、Windows 上的 CLI、返回碼 |
| 細項 | [main-detail.md](main-detail.md) | K 自己的清單（`K/meta.json`、`K ext`）、整棵樹帶 `AOS_ECA_KERNEL`、舊的 status 檔、`<cli>`、`--from` 與 key 的樣子、回 1 與 2 的原因、stdout 的例子 |
| 支線 | [queue.md](queue.md) | 名額的號碼、`eca-kernel queue` 的每一行、`drop`、`move_to`、誰按的；細項在檔尾 |
| 實作 | [impl/](impl/readme.md) | 規範不要求：原始碼夾、K 底下的檔、標準的上限（`eca-kernel limit`、`limits.json`）、讀數 `running`、`mem`、`cpu`、怎麼判、在 `aos-eca.slice` 底下的 systemd scope 裡量、沒有硬上限、帳本、不做的事；`aos-eca-run` 與它的返回碼、訊號、`X/eca/slot` |

會跑的：沒有。實作在夾外，是 `proto9/lib/agent/eca/kernel` 的 `eca-kernel`、`eca-run` 與它們的模組 `ecak*.py`。
