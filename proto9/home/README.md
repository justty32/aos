proto9 自己的固定 AOS_HOME：`bin` 連到 `../py`、`iface` 連到 `../iface`，把 `AOS_HOME` 指到這裡就能叫 `$AOS_HOME/bin/<指令>`、直接執行介面檔。

# proto9/home：proto9 的固定 AOS_HOME

使用者 12-06 原檔：「預期是會有一個$AOS_HOME環境變數，我們可以找到我們aos的標準實作，比如$AOS_HOME/tool/schema-check之類。」被問要不要真的有一個 `$AOS_HOME/tool/`：「E.我們這套是用來徹底替代proto8的，所以可以用AOS_HOME。」

12-07 下午（agent 第 112、113 段）改成照 apt 裝完的樣子：「我預期是$AOS_HOME就是一個有bin, lib, tool, src等等的東西，想想看，就是我們sudo apt安裝之後會長啥樣的」——`bin/`（人會打的指令，含 schema-check、iface-check 這類檢查器）、`lib/`、`src/`（出廠原始碼）、`tool/`（出廠工具包 `tool/<包>/<工具>/`）、`iface/`、`doc/`；執行中的東西不放這裡。條文在 [`../user-advice/20261207-aos呼叫格式.md`](../user-advice/20261207-aos呼叫格式.md)「aos安裝佈局（$AOS_HOME）v0.1.0」。所以原本的 `tool -> ../py` 換成 `bin -> ../py`；`tool/` 以後放出廠工具包，現在還沒有。

## 怎麼用

另開一個殼（這個殼的 `AOS_HOME` 會被換掉，不要在裡面操作活樹）：

```sh
export AOS_HOME=~/repo/aos/proto9/home
$AOS_HOME/bin/iface-check proto9/experiments/iface-dir-1206/iface/kernel-demo <某個 kernel 夾>
proto9/experiments/iface-modules-1205/iface/agent-src-demo proto9/py/alice; echo $?   # 介面檔直接執行，0＝合
```

## 裡面有什麼

- `bin -> ../py`：整個 `proto9/py` 夾。指令（`schema-check`、`iface-check`、`aos-kernel`、`agent`…）都在那裡，以後加新指令不用再補連結。夾裡也有 `README.md`、`tests/`、`alice/` 與 `*_lib.py`（照佈局該在 `lib/`），它們不是指令，原型階段放著無妨。介面檔第一行 `#!/usr/bin/env -S ${AOS_HOME}/bin/schema-check` 就是找這裡。
- `iface -> ../iface`：aos 自己的介面（12-06 晚起：`tool`、`tools`，見 [`../iface/README.md`](../iface/README.md)）；`$AOS_HOME/iface/tool 某工具` 量一支工具。
- `aos-directive`：`schema-check` 找它（`$ref`、`$env` 要用）是先找 `$AOS_HOME/bin`、再找 `PATH`；`proto9/py` 裡沒有它，所以靠你殼裡 `PATH` 上那支（proto8 編出來的）。`bin` 是連結、不是夾，repo 的 `.gitignore`（`bin/` 只擋資料夾）不會擋掉它。

測試不用這個夾：各測試開頭用 `proto9/py/tests/aos-home.sh` 在暫存夾另做一個同樣佈局的 home（`bin/` 底下逐支連到 `proto9/py` 的程式，外加 `aos-directive`），不靠殼裡的 `AOS_HOME`。
