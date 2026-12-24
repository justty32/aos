港口（peer）的程式：`~/aos/peer/<機器名>` 這個節點底下掛的那一支，把寄到門牌的信裝成貨櫃推到 hub、把對面來的貨櫃卸進各信箱；安裝程式把它裝進 `$AOS_HOME/lib/peer/`，港口跑的是安裝裡那一份。

# proto9/tool/peer：港口的程式

← [proto9/tool](../README.md)｜規範：[spec/other/peer](../../spec/other/peer/readme.md)
｜規劃：[link-sandbox-1217](../../../thinking/2026-12/17/link-sandbox-1217/README.md)

兩台機器的樹之間只過信。這台代表另一台的夾叫港口；它底下 `root/` 裡一隻一個門牌（只有信門的小夾）；一次出港的那一包叫貨櫃；兩邊共用的 git repo 叫 hub（用的是私人的 `aos-hub`）。

## 用法

```sh
aos exec ~/aos/peer/manjaro/peer sync          # 現在出港一次：抓、卸、對門牌、公布清單、裝、推；印一行結果
aos exec ~/aos/peer/manjaro/peer ls            # 每個門牌一行：位址 TAB 等著幾封
aos exec ~/aos/peer/manjaro/peer status        # 上次出港與結果、連續失敗、等著幾封、擋著沒有
aos exec ~/aos/peer/manjaro/peer hold 30m 理由  # 延後 30 分鐘；不給時間就是暫停到 go（最久 hold_max）
aos exec ~/aos/peer/manjaro/peer go            # 放開；go 不開船，要馬上開再叫 sync
aos exec ~/aos/peer/manjaro/peer expose ls     # 給對面看哪些 agent；expose add、expose rm 改（新港口一隻都不給）
```

要 `AOS_HOME`（請求走 `$AOS_HOME/bin/aos`，放信用安裝裡的 `mailput`、`mailspool`）。返回碼：0 做了（被擋住、已經有一個在跑也是 0）、1 失敗或被拒、2 用法或設定不對。輸出都在 stdout、英文。

寄信的人不用學新東西：`mail send --to ~/aos/peer/manjaro/root/repo-aos/main`。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言與「用法」，其餘各段逐字在 `docs/` 的分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-setup](docs/01-setup.md) | 架一個港口；讓對面看得到哪些 agent（`peerexpose.py`）（`peer-setup`；`.exec` 與門牌是小程式加 mapping，不是連結） |
| [docs/02-eca](docs/02-eca.md) | 那隻 eca、別的節點要它現在出港 |
| [docs/03-files](docs/03-files.md) | 檔、還沒做的 |
