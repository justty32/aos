藍圖工具：把一棵樹（哪些 proc、在哪一層、用哪個原始碼夾）寫成一支 Python 短腳本（藍圖），再用 `aos-blueprint` 看、建、讀回；藍圖本身放 `proto9/blueprints/`；不裝。

# proto9/tool/blueprint：藍圖工具

← [proto9/tool](../README.md)｜藍圖：[proto9/blueprints](../../blueprints/README.md)｜規劃：[template-portable-1217](../../../thinking/2026-12/17/template-portable-1217/README.md)

12-17 從 `proto9/blueprints/` 搬來（使用者 12-17：「~/repo/aos/proto9/blueprints底下的實作，應該是放在tool/blueprint，而proto9/blueprints/example才是他應該有的內容。」）；那一夾現在只放藍圖。

這層是給 AI 用的基礎接口：參數寫明、一個函式做一件事、不猜。人好寫的上層以後另做，接在這層上面。

## 用法

```sh
proto9/tool/blueprint/aos-blueprint show    work.py ~/aos/run/root --src /data/src --var work=/abs/dir   # 只印會做什麼，磁碟與樹都不看、不動
proto9/tool/blueprint/aos-blueprint build   work.py ~/aos/run/root --src /data/src --var work=/abs/dir   # 先整份檢查，再只補缺的
proto9/tool/blueprint/aos-blueprint build   work.py ~/aos/run/root --var work=/abs/dir --start               # 停著、睡著而跟藍圖一樣的叫起來再往下
proto9/tool/blueprint/aos-blueprint build   work.py ~/aos/run/root --var work=/abs/dir --skip-stopped        # 停著或睡著的不碰、底下不建，其他照建
proto9/tool/blueprint/aos-blueprint destroy work.py ~/aos/run/root --src /data/src --var work=/abs/dir   # 拿掉藍圖的 proc 與 src() 夾（只拿空的、是藍圖的）
proto9/tool/blueprint/aos-blueprint destroy work.py ~/aos/run/root --var work=/abs/dir --force               # 藍圖的 holder 連裡面別的一起拿掉
proto9/tool/blueprint/aos-blueprint read    ~/aos/run/root > tree.py                                      # 從跑著的樹寫出藍圖，起來後被改過的也列
```

`--var 名字=值` 可重複（`show`、`build`、`destroy` 用，`read` 不收）：藍圖裡 `var('名字')` 就是那個值；藍圖讀了沒給、或給了沒讀，都是藍圖的錯（退 2）。`--src` 只有藍圖用到 `src()` 才要，那個夾要先建好。

要 `AOS_HOME`；呼叫一律走 `$AOS_HOME/bin/aos`。退出碼（0 完成｜1 做到一半或有東西留下｜2 用法或藍圖不對）與細節看 `aos-blueprint --help`。藍圖檔放哪都可以：`from aos_blueprint import …` 那個模組由 `aos-blueprint` 自己從它所在的夾找，藍圖裡不用寫路徑。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言與用法，其餘各段逐字在 `docs/` 的分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-functions-and-files](docs/01-functions-and-files.md) | 藍圖裡的五個函式；檔 |
| [docs/02-how-it-works](docs/02-how-it-works.md) | 怎麼做的：載入、建、原始碼夾、讀回 |
| [docs/03-destroy](docs/03-destroy.md) | destroy 與 `--force` |
| [docs/04-changed-after-start](docs/04-changed-after-start.md) | 起來後被改過的：`read` 怎麼寫、`build` 怎麼報 |
