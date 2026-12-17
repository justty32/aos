港口（peer）的程式：`~/aos/peer/<機器名>` 這個節點底下掛的那一支，把寄到門牌的信裝成貨櫃推到 hub、把對面來的貨櫃卸進各信箱；不裝，從 repo 直接跑。

# proto9/tool/peer：港口的程式

← [proto9/tool](../README.md)｜規範：[spec/other/peer](../../spec/other/peer/readme.md)（中文 [spec-zh](../../spec-zh/other/peer/readme.md)）｜規劃：[link-sandbox-1217](../../../thinking/2026-12/17/link-sandbox-1217/README.md)

兩台機器的樹之間只過信。這台代表另一台的夾叫港口；它底下 `root/` 裡一隻一個門牌（只有信門的小夾）；一次出港的那一包叫貨櫃；兩邊共用的 git repo 叫 hub（要用的那個叫 `aos-hub`，還沒開）。

## 用法

```sh
aos exec ~/aos/peer/manjaro/peer sync          # 現在出港一次：抓、卸、對門牌、公布清單、裝、推；印一行結果
aos exec ~/aos/peer/manjaro/peer ls            # 每個門牌一行：位址 TAB 等著幾封
aos exec ~/aos/peer/manjaro/peer status        # 上次出港與結果、連續失敗、等著幾封、擋著沒有
aos exec ~/aos/peer/manjaro/peer hold 30m 理由  # 延後 30 分鐘；不給時間就是暫停到 go（最久 hold_max）
aos exec ~/aos/peer/manjaro/peer go            # 放開；go 不開船，要馬上開再叫 sync
```

要 `AOS_HOME`（請求走 `$AOS_HOME/bin/aos`，放信用安裝裡的 `mailput`、`mailspool`）。返回碼：0 做了（被擋住、已經有一個在跑也是 0）、1 失敗或被拒、2 用法或設定不對。輸出都在 stdout、英文。

寄信的人不用學新東西：`mail send --to ~/aos/peer/manjaro/root/repo-aos/main`。

## 架一個港口（三步，都要手動）

港口是一隻 agent（N 是它的根，或連到它的連結）。

```sh
mkdir -p N/peer N/root
ln -s <repo>/proto9/tool/peer/peer N/peer/.exec
cat > N/peer/conf.json     # {"self": "comp-wsl", "addr": "/home/…/aos/peer/manjaro", "root": "/home/…/aos/run/root", "repo": "<hub 的網址>", "window": "<窗口的根>"}
aos req N agent timer add --name peer-clock --every 30m -t 600 -- '$AOS_HOME/bin/aos' exec <addr>/peer sync
```

`conf.json` 的鍵與預設值在規範的 `impl.md`「Settings」。只有 timer 跑的那一次（有 `AOS_TIMER`）而且有信要送，才會先跟港口那隻 agent 說一聲、等 `wait` 秒；手動叫的馬上開、不說。

## 檔

| 檔 | 做什麼 |
|---|---|
| `peer` | 入口：sync、ls、status、hold、go、help |
| `peersync.py` | 一趟出港從頭到尾 |
| `peerunload.py`、`peerload.py` | 卸（貨櫃 → 信箱，回 FAILED）；裝（門牌 → 貨櫃）與出港前那一句 |
| `peerhold.py` | 延後與暫停：`hold.json`、誰能下誰能放、上限 |
| `peerstub.py` | 門牌：建、列、拿掉、讀裡面等著的信；這台自己的清單 |
| `peeraddr.py` | 位址的三種寫法怎麼換（真路徑、hub 裡、別台上） |
| `peerwire.py` | hub 裡兩種檔的格式：貨櫃、清單 |
| `peergit.py` | 工作副本：每次先弄成跟 hub 一樣，最後推一筆 |
| `peernode.py` | 用港口的名義說話、寄信；發不出去的留到下次 |
| `peertrip.py` | 一趟出港帶著走的東西；找安裝裡的信模組 |
| `peerconf.py`、`peerfile.py` | 設定、狀態檔、log、鎖；共用的讀檔寫檔 |

只用 Python 標準庫與 git。

## 還沒做的

- 位址只會用算的（名字之間插 `kernel/procs`），不讀掛載；`kernel add` 收進來的寄不出去（要等 `aos_mnt.py`）。
- 港口那隻 eca 的原始碼夾 `eca-peer`（提示、殼只准跑這支程式的幾行）還沒做：要真的 CLI 才試得了。
- 一封信一直放不進去（收件人一直忙）時只會跟港口那隻 agent 說，沒有自動放棄。
