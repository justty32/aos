proto9 自己的固定 AOS_HOME：`tool` 連到 `../py`、`iface` 連到 `../iface`，把 `AOS_HOME` 指到這裡就能叫 `$AOS_HOME/tool/<工具>`、直接執行介面檔。

# proto9/home：proto9 的固定 AOS_HOME

使用者 12-06 原檔：「預期是會有一個$AOS_HOME環境變數，我們可以找到我們aos的標準實作，比如$AOS_HOME/tool/schema-check之類。」被問要不要真的有一個 `$AOS_HOME/tool/`：「E.我們這套是用來徹底替代proto8的，所以可以用AOS_HOME。」

## 怎麼用

另開一個殼（這個殼的 `AOS_HOME` 會被換掉，不要在裡面操作活樹）：

```sh
export AOS_HOME=~/repo/aos/proto9/home
$AOS_HOME/tool/iface-check proto9/experiments/iface-dir-1206/iface/kernel-demo <某個 kernel 夾>
proto9/experiments/iface-modules-1205/iface/agent-src-demo proto9/py/alice; echo $?   # 介面檔直接執行，0＝合
```

## 裡面有什麼

- `tool -> ../py`：整個 `proto9/py` 夾。標準實作（`schema-check`、`iface-check`、`aos-kernel`、`agent`…）都在那裡，以後加新工具不用再補連結。夾裡也有 `README.md`、`tests/`、`alice/`，它們不是工具，放著無妨。
- `iface -> ../iface`：aos 自己的介面（12-06 晚起：`tool`、`tools`，見 [`../iface/README.md`](../iface/README.md)）；`$AOS_HOME/iface/tool 某工具` 量一支工具。
- 沒有 `bin/`：`schema-check` 找 `aos-directive`（`$ref`、`$env` 要用）是先找 `$AOS_HOME/bin`、再找 `PATH`；repo 的 `.gitignore` 不收任何 `bin/`，所以這裡不放，靠你殼裡 `PATH` 上那支（proto8 編出來的）。

測試不用這個夾：各測試開頭用 `proto9/py/tests/aos-home.sh` 在暫存夾另做一個同樣佈局的 home，不靠殼裡的 `AOS_HOME`。
