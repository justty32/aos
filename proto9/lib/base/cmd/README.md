`aos` 指令：路徑上的七個基礎操作、發請求、`call`、`which`、`help`，與不帶參數時的互動模式。

# lib/base/cmd

← [lib](../../README.md)｜規範：[spec/base/cmd](../../../spec/base/cmd/readme.md)

## 入口

- `aos`：裝好在 `bin/aos`。不帶參數、又不是終端機時印子指令清單、退 2；`aos help` 印同一張清單，`aos help <子指令>` 印那一行，`aos help X [字…]` 問 X 收什麼。
  - 七個操作（stat、read、write、create、remove、wstat、exec，與 `ls`、`cat`、`rm`、`mv` 這些別名）照 metatable 的找法轉派，找不到就做檔案系統原本的事；`aos exec X <字> …` 在 X 沒有 exec 的 metatable 時跑附的 `X/<字>/.exec`。
  - 沒有 metatable 時 `write` 不收任何選項（退 2、什麼都不寫；`-` 開頭的路徑放 `--` 後）；`req`、`call` 的 X 是空字串退 2，目前的夾寫 `.`。
  - `req`、`call`、`which`、`help` 見規範。發請求的那半在 [base/req](../req/README.md)，metatable 的找法在 `base/aos_mt.py`。
  - 不帶參數、stdin 與 stdout 都是終端機：進互動模式（下面兩個檔）。

## 模組

- `aos_ops.py`：七個操作的 plan（只找，什麼都不跑，`which` 用）與 main（找了再跑）。
- `aos_call.py`：`aos call`：看 X 一次，只看檔案：exec 那邊（附的程式、X 自己跑得動）與 req 那邊（收請求的地方）只有一邊在才照那邊做。兩邊都在退 2、說兩邊各憑什麼（請改用 `aos exec` 或 `aos req`），什麼都不送不跑；X 關在命名空間裡、附的程式的夾不見了退 126（不改當請求送）；都不在照 `aos exec`（夾退 126）。`choose()` 也給 `aos which call` 用。
- `aos_which.py`：`aos which`：一個操作會跑哪個 metatable（`-a`、`--any`），與 `aos which call`（`aos call` 會選哪一邊、憑什麼）；什麼都不跑。
- `aos_helpobj.py`：`aos help X [字…]`：兩邊都問（請求的 `help` 與 exec metatable 帶 `help` 跑），分組印；X 不收請求時沒有請求那組（照 exec 那邊與說明句）。
- `aos_helpatt.py`：`aos help` 對工具與 X 底下附的程式說的那幾行，只讀不跑。
- `aos_subcmd.py`：`aos` 的子指令表：`aos help` 的清單，也是用法。
- `aos_aspect.py`：一個夾是不是它上一層的面向（上一層的 `meta.json` 是 JSON 物件、有 `"ext-original"` 這個鍵、`"ext"` 列了它的名字；原始碼夾的清單沒有 `"ext-original"`，不算）；是的話，`req`、`exec`、`call` 走不通時與 `aos help` 答完後，多說一句該怎麼打（`aos req X N …` 那種字的寫法）；`aos help X` 列附的程式時，也看清單裡列了、`ls` 沒列出的名字（掛載裡的面向夾）。清單只拿來說話，不拿來決定跑什麼、送去哪。
- `aos_quick.py`：跑一支只答話的程式（stdin 空、收 stdout、時間到就放棄），`aos help` 的 exec 那邊用。
- `aos_shell.py`：互動模式的 `enter()`：建一個暫存的 `ZDOTDIR`（自己會刪），起 `zsh -i`，先讀使用者自己的 zsh 設定。
- `aos-shell.zsh`：互動模式裡 zsh 讀的檔：`[aos <夾>]` 提示字、`ls rm mv mkdir touch stat exec` 在有 metatable 時轉給 `aos`、`req`、`call`、不疊兩層。用法與蓋掉哪些字寫在 [tool/docs/04-aos-shell.md](../../../tool/docs/04-aos-shell.md)。

## 這夾自己的做法

- 入口開頭設 `sys.dont_write_bytecode`：裝好的 `$AOS_HOME` 裡不寫東西（安裝時已先編好）。
- 互動模式要 zsh，不支援 bash；沒有 zsh 退 127。
