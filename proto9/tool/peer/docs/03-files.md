peer 夾裡每個檔做什麼，與還沒做的。

← [README](../README.md)

## 檔

| 檔 | 做什麼 |
|---|---|
| `peer` | 入口：sync、ls、status、hold、go、expose、help |
| `peersync.py` | 一趟出港從頭到尾 |
| `peerunload.py`、`peerload.py` | 卸（貨櫃 → 信箱，回一封失敗信）；裝（門牌 → 貨櫃）與出港前那一句 |
| `peerhold.py` | 延後與暫停：`hold.json`、誰能下誰能放、上限 |
| `peerstub.py` | 門牌（小程式加 mapping）：建、列、拿掉、讀裡面等著的信 |
| `peerexpose.py` | 這個港口給對面看哪些 agent：`conf.json` 的 `expose`、同一個 hub 的合起來、`expose ls`／`add`／`rm` |
| `peeraddr.py` | 位址的三種寫法怎麼換（真路徑、hub 裡、別台上） |
| `peerwire.py` | hub 裡兩種檔的格式：貨櫃、清單 |
| `peergit.py` | 工作副本：每次先弄成跟 hub 一樣，最後推一筆 |
| `peernode.py` | 用港口的名義說話、寄信；發不出去的留到下次 |
| `peertrip.py` | 一趟出港帶著走的東西；找安裝裡的信模組 |
| `peerconf.py`、`peerfile.py` | 設定、狀態檔、log、鎖；共用的讀檔寫檔 |
| `peer-setup` | 架一個港口（上面那一節）；裝成 `bin/aos-peer-setup` |
| `eca-peer/` | 港口那隻 eca 的原始碼夾的檔：提示、llm 那一行的前半、三個 meta；小程式由 `peer-setup` 補。是樣板不是原始碼夾，所以裝在 `lib/peer/eca-peer/`、不在 `src/` |

只用 Python 標準庫與 git。

## 還沒做的

- 位址只會用算的（名字之間插 `kernel/procs`），不讀掛載；`kernel add` 收進來的寄不出去（要等 `aos_mnt.py`）。
- 對面還沒有清單時這邊沒有門牌，寄不出去；對面架好、各跑一次 `sync` 之後才有（上線的經過在規劃夾的 15）。
- 港口的模型現在用根 kernel 的環境，也就是跟別的 eca 同一個 Claude 帳號。
- 一封信一直放不進去（收件人一直忙）時只會跟港口那隻 agent 說，沒有自動放棄。
