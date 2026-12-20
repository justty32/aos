這份是 eca kernel 規範：eca 的子領域，是一個 proc，決定一台電腦上同時跑幾個 coding CLI，並量它們的 cpu 和 memory。

# kernel：eca kernel 規範

← [eca](../readme.md)

eca kernel 是一個 proc，一台電腦一個。任何東西要替 eca 起一個 coding CLI，不管在背景還是在畫面上，都要先向它要一個位子，CLI 跑著時一直佔著：一個開著的請求就是一個位子，連線斷了就還回去。沒有空位時，叫的人排隊，先來先給；不能等的，馬上回答。它量每個位子的 cpu 和 memory，只在門口判斷，從不碰 CLI。替 eca 起 CLI 但 llm 那行沒寫 eca kernel 的，什麼都不問，也不算進去。

要做 eca kernel、要透過它起 CLI、或要看誰佔著位子，就讀這份。

## 由來

每個 eca 都自己起自己的 CLI，而一個 CLI 加上它的工具，可能吃掉一台電腦很多 cpu 和 memory。eca kernel 在同一處算這台電腦上每棵樹的 CLI，讓它們輪流起，不要一起起。

## 夾裡有什麼

| Group | Name | What it is |
|---|---|---|
| 主線 | [main.md](main.md) | 角色（它是什麼、K 是 proc、在哪收請求、問哪個 eca kernel、`eca-kernel status`、log）、位子（`take`、位子佔多久、`orphan`、`adopt`、沒空位時、它不管什麼）、停、再起、連不上時、Windows 上的 CLI、返回碼 |
| 細項 | [main-detail.md](main-detail.md) | K 自己的清單（`K/meta.json`、`K ext`）、問哪個 eca kernel、過期的 status 檔、`<cli>` 的各種寫法、`--from` 和 key、返回碼 1 和 2 的原因、stdout 範例 |
| 支線 | [queue.md](queue.md) | 位子編號、`eca-kernel queue` 的每一行、`drop`、`move_to`、誰按的；細項在最後 |
| 實作 | [impl/](impl/readme.md) | 規範不要求：原始碼夾、K 底下的檔、標準上限（`eca-kernel limit`、`limits.json`）、讀數 `running`、`mem`、`cpu`、判斷、在 `aos-eca.slice` 底下的 systemd scope 裡量、沒有硬上限、帳本、它不做什麼；`aos-eca-run` 和它的返回碼、signal、`X/eca/slot` |

可跑的檔：沒有。實作在這個夾外面：`eca-kernel`、`eca-run` 和它們的模組 `ecak*.py`，在 `proto9/lib/agent/eca/kernel`。
