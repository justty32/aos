proto9/aos：`aos` 指令（七個基礎操作照 metatable 轉派、`aos req`、`aos which`、特殊模式）的程式與它自己的測試（線 p9-impl-1211，12-11）。

# proto9/aos

`aos` 指令：用路徑找 metatable 的七個基礎操作（stat、read、write、create、remove、wstat、exec）、發請求（`aos req`）、只找不跑的 `aos which`。規範在 `proto9/spec/aos/aos-cmd.md`。特殊模式（不帶參數的 `aos`，stdin、stdout 都是終端機時）起一個 zsh：先讀使用者自己的 zshrc，再蓋上 `ls rm mv mkdir touch stat exec` 的 alias 與提示字；不是終端機時印用法回 2。

- `aos`：入口（分派、`req`、`which`、用法、出錯的收尾）。
- `aoswire.py`：請求的線上格式（第一行的引號、收尾 `\0exit N\n`）。
- `aosreq.py`：發請求（`.sock`、`.in`／`.out`）。
- `aosmt.py`：`AOS_MTPP` 前綴、metatable 候選與查找、防遞迴、exec 目標。
- `aosops.py`：七個操作的 plan（只找）與 main（找了再跑）。
- `aosshell.py`：特殊模式的 `enter()`（暫存 ZDOTDIR，起 `zsh -i`）。
- `aos-shell.zsh`：特殊模式裡 zsh 讀的檔（alias、`req`、提示字、不疊兩層）。
- `test.sh`：測試的開頭、共用函式與總數；各組在 `tests/NN-*.sh`。
- `tests/shell.sh`、`tests/shell_pty.py`：特殊模式的測試（自己的 pty；沒有 zsh 就跳過），由 `test.sh` 結尾跑，結果併進總數。
- `tests/sockfix.py`：測試用的 `.sock` server（echo、rc3、notrailer）。

跑測試（不需要 kernel）：`bash proto9/aos/test.sh`，最後一行 `TOTAL: n PASS, m FAIL`。暫存在 `~/.aos/scratch/aos-test/run-<時間>-XXXX`。
