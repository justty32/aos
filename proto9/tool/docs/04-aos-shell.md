給人用的 aos 特殊模式：怎麼進出、蓋掉哪些字、程式在哪；從 tool/README 拆出來，內容逐字。

# proto9/tool：aos 特殊模式

← [proto9/tool](../README.md)

## 給人用的：`aos` 特殊模式（12-11，取代 12-09 的舊介面；規範見 [spec/base/cmd/shell.md](../../spec/base/cmd/shell.md)）

在終端機直接打 `aos`（不帶參數）會進一個**還是你自己的 zsh**；`exit` 或 Ctrl-D 出來。提示字前面多一段 `[aos <最後兩層>]`，這一夾有任何 metatable 時是 `[aos* …]`。

```sh
cd ~/aos/run/root/kernel/procs/eca-claude    # 一隻跑著的 agent 的根（樹裡一隻跑著的 eca）
aos                                    # 進去
req . agent say "hello world"          # = aos req . agent say "hello world"
aos exec eca open -a                   # 接畫面（跑這一夾的 eca/.exec；不用寫 ./eca）
ls; git status; cd ..                  # 這一夾沒有 metatable，照你原本的
exit
```

- **你的 zsh 設定照樣讀**：先讀你的 `.zshenv`、`.zshrc`，再加 aos 的東西；你的檔沒被改，暫時夾在讀你的 `.zshrc` 之前就刪掉。
- **蓋掉的字**：`ls rm mv mkdir touch stat exec` 七個，多一個 `req`（＝`aos req`）。打這些字時先看這一次會不會經過 metatable（`aos which`）：會就是 `aos <字> …`，不會就跑你原本的那個字（你的 alias、函式或外部指令）。同名時沒有開關：經過 metatable 時固定 aos 贏。只蓋在指令列打的字，你的 zshrc、外掛裡的函式照舊用原本的。要用原本的：`command ls`、`builtin exec`。
- **不蓋的**：`cat`、`read`、`write`、`cd`、`which`。
- **不認得的字**：不轉給資料夾，照 zsh 原本的 `command not found`（含 Ubuntu 的 command-not-found）。要對這一夾發請求打 `req . agent say hi`，要跑它打 `exec . …`。
- **Tab**：zsh 原本的補全，不對 sock 送東西、不跑任何人的程式。
- 在裡面再打一次不帶參數的 `aos`：不會再進一層，印一行 `aos: already inside (exit or Ctrl-D leaves)`、退 0。不是在終端機上（腳本、管線、`< /dev/null`）不帶參數：印用法、退 2。沒裝 zsh：印 `aos: zsh not found …`、退 127。
- 程式在 `proto9/lib/base/cmd/`（`aos`、`aos_shell.py`、`aos-shell.zsh`，安裝後在 `$AOS_HOME/lib/base/cmd/`）。不支援 bash。
