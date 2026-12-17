proto9/aos：`aos` 指令（七個基礎操作照 metatable 轉派、`aos req`、`aos call`、`aos which`、特殊模式）的程式與它自己的測試（線 p9-impl-1211，12-11），與起停最上層 kernel 的 `aos-boot`、`aos-shutdown`（12-14 晚）、把一棵樹攤平唯讀掛出來的 `aos-mount`（12-15）與它照名字找節點介面定義的 `aosiface.py`。

# proto9/aos

`aos` 指令：用路徑找 metatable 的七個基礎操作（stat、read、write、create、remove、wstat、exec）、發請求（`aos req`）、先看再選一次的 `aos call`、只找不跑的 `aos which`、`aos help`（`aoshelpobj.py`）、只讀 X 宣稱的成本的 `aos cost`（`aoscost.py`）。規範在 `proto9/spec/base/cmd/` 與 `base/call.md`（12-16 起；舊的 proto9/iface 已刪）。`aos exec X <字> …` 在 X 自己沒有 exec 的 metatable 時，跑 `X/<字>/.exec`（附的程式，只看第一個字）。特殊模式（不帶參數的 `aos`，stdin、stdout 都是終端機時）起一個 zsh：先讀使用者自己的 zshrc，再蓋上 `ls rm mv mkdir touch stat exec` 的 alias 與提示字；不是終端機時印用法回 2。

- `aos`：入口（分派、`req`、`which`、用法、出錯的收尾）。
- `aoswire.py`：請求的線上格式（第一行的引號；回覆的框 `o`、`e` 與收尾 `x N`）。
- `aosreq.py`：發請求（`.sock`、X 的 meta 的 `"mapping"` 指的 `.sock`、`.in`／`.out`）。
- `aossock.py`：連 sock 的兩種：unix socket，或指標檔（一行 `tcp 127.0.0.1:<埠> <密碼>`，連上先送密碼那行、1 秒內要收到一行 `ok`，不然 125；連線最多等 1 秒，等不到 126）。
- `aosmt.py`：X 的 meta 的 `"mapping"` 指的路、`AOS_MTPP` 前綴、metatable 候選與查找、防遞迴、exec 目標。
- `aoslater.py`：「之後才跑的程式」（`spec/base/req/later.md`）：`<target> [argv...]` 存沒換的字，每次跑時把 `$AOS_…` 開頭的字照跑的那方的 env 換掉；分字、相對路徑、列出時的寫法、「叫不起來」的英文。用的有 agent 的 llm 那行（12-16，llm-iface-3 第一步）與 tools、hook（agent、llm kernel、webchat）、timer、llm kernel 名單裡的模型（12-17，later-1216 的 12 處落差）。
- `aosquick.py`：跑一支只答話的程式（stdin 空、收 stdout、等 2 秒就放棄），`aos help` 與 `.cost` 程式共用。
- `aoscost.py`：`aos cost X [字…]`：照 metatable 的找法找 `.cost`，表就挑條目印「鍵 TAB 一行 JSON」，可執行就帶字跑（12-16）。
- `aoshelpobj.py`：`aos help X [字…]`：兩邊都問、分組印（12-16）。
- `aosops.py`：七個操作的 plan（只找）與 main（找了再跑）。
- `aosshell.py`：特殊模式的 `enter()`（暫存 ZDOTDIR，起 `zsh -i`）。
- `aosiface.py`：照名字找節點介面的定義（`aos-mount --view` 用）：先找 `AOS_IFACE_DEFS` 列的夾（逗號分開、各是絕對路徑），再找 `$AOS_HOME/iface/`（裝的是 spec 原樣）；每個夾整棵找有 readme.md 的 `<名>/`，同一個夾裡找到不只一個就退 2、列出各處，要寫路徑（`--view proc/kernel`；kernel 在 proc/ 與 llm/ 都有）（12-16，線 impl-aos-1216，使用者裁定）。
- `aos-shell.zsh`：特殊模式裡 zsh 讀的檔（alias、`req`、`call`、提示字、不疊兩層）。
- `aos-boot`、`aos-shutdown`：起停最上層 kernel（`aos-boot [--log <name>] <root>`、`aos-shutdown <root>`；12-14 晚，線 aosboot-1214，計畫在 `thinking/2026-12/14/aos-boot規劃-1214/`）。不在任何規範裡，是這份安裝自己的工具；install 連進 `bin/`。用法看 `--help`。
- `aos-mount`：把一個 kernel 的根攤平、唯讀掛出來逛（`aos-mount [--view <view>] <root> [<mount point>]`；`--view` 預設 `normal`、掛載點預設 `$XDG_RUNTIME_DIR/aos-mount/<根的名字>-<view>`，stdout 只印掛載點，所以 `cd "$(aos-mount R)"`；卸用 `fusermount3 -u`；12-15，線 mount-1215，計畫在 `thinking/2026-12/15/aos-mount施工-1215/`）。包 p9ft（`proto9/tool/p9ft/`），從自己旁邊的 `../p9ft/p9ft` 找，所以要裝好才能跑（`lib/aos/aos-mount` → `lib/p9ft/p9ft`）。`--view` 除了 `normal`，名字要是 `AOS_IFACE_DEFS` 或 `$AOS_HOME/iface/` 裡定義了的節點介面（`aosiface.py`），找不到退 2；誰合照舊看節點自己的 `meta.json` 與同名的夾。用法看 `--help`。
