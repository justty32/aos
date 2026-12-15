proto9/aos：`aos` 指令（七個基礎操作照 metatable 轉派、`aos req`、`aos which`、特殊模式）的程式與它自己的測試（線 p9-impl-1211，12-11），與起停最上層 kernel 的 `aos-boot`、`aos-shutdown`（12-14 晚）、把一棵樹攤平唯讀掛出來的 `aos-mount`（12-15）與它照名字找節點介面定義的 `aosiface.py`。

# proto9/aos

`aos` 指令：用路徑找 metatable 的七個基礎操作（stat、read、write、create、remove、wstat、exec）、發請求（`aos req`）、只找不跑的 `aos which`。規範在 `proto9/iface/other/aos-cmd/`。特殊模式（不帶參數的 `aos`，stdin、stdout 都是終端機時）起一個 zsh：先讀使用者自己的 zshrc，再蓋上 `ls rm mv mkdir touch stat exec` 的 alias 與提示字；不是終端機時印用法回 2。

- `aos`：入口（分派、`req`、`which`、用法、出錯的收尾）。
- `aoswire.py`：請求的線上格式（第一行的引號；回覆的框 `o`、`e` 與收尾 `x N`）。
- `aosreq.py`：發請求（`.sock`、X 的 meta 的 `"mapping"` 指的 `.sock`、`.in`／`.out`）。
- `aosmt.py`：X 的 meta 的 `"mapping"` 指的路、`AOS_MTPP` 前綴、metatable 候選與查找、防遞迴、exec 目標。
- `aosops.py`：七個操作的 plan（只找）與 main（找了再跑）。
- `aosshell.py`：特殊模式的 `enter()`（暫存 ZDOTDIR，起 `zsh -i`）。
- `aosiface.py`：照名字找節點介面的定義（`aos-mount --view` 用）：先找 `AOS_IFACE_DEFS` 列的夾（逗號分開、各是絕對路徑），再找 `$AOS_HOME/iface/`，每個夾只看第一層的 `<名>/`、`<名>.md`，`README`、`map`、`other` 不算（安裝佈局第16條；12-15，線 iface-defs-1215，計畫在 `thinking/2026-12/15/介面定義來源-1215/`）。
- `aos-shell.zsh`：特殊模式裡 zsh 讀的檔（alias、`req`、提示字、不疊兩層）。
- `aos-boot`、`aos-shutdown`：起停最上層 kernel（`aos-boot [--log <name>] <root>`、`aos-shutdown <root>`；12-14 晚，線 aosboot-1214，計畫在 `thinking/2026-12/14/aos-boot規劃-1214/`）。不在任何規範裡，是這份安裝自己的工具；install 連進 `bin/`。用法看 `--help`。
- `aos-mount`：把一個 kernel 的根攤平、唯讀掛出來逛（`aos-mount [--view <view>] <root> [<mount point>]`；`--view` 預設 `normal`、掛載點預設 `$XDG_RUNTIME_DIR/aos-mount/<根的名字>-<view>`，stdout 只印掛載點，所以 `cd "$(aos-mount R)"`；卸用 `fusermount3 -u`；12-15，線 mount-1215，計畫在 `thinking/2026-12/15/aos-mount施工-1215/`）。包 p9ft（`proto9/tool/p9ft/`），從自己旁邊的 `../p9ft/p9ft` 找，所以要裝好才能跑（`lib/aos/aos-mount` → `lib/p9ft/p9ft`）。`--view` 除了 `normal`，名字要是 `AOS_IFACE_DEFS` 或 `$AOS_HOME/iface/` 第一層定義了的節點介面（`aosiface.py`），找不到退 2；誰合照舊看節點自己的 `meta.json` 與同名的夾。用法看 `--help`。
