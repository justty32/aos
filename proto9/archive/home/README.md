proto9 以前的固定 AOS_HOME（`bin -> ../py`、`iface -> ../iface` 兩條連結），12-09 原型第十四輪已退場：兩條連結拿掉了，要一個 `$AOS_HOME` 改用安裝程式 `proto9/install/install` 裝一份。

# proto9/home：已退場（12-09）

**現在怎麼做**：`proto9/install/install <一個新的空夾>` 裝出一份照 [安裝佈局](../../spec/aos/home.md) 的 `$AOS_HOME`（`bin/ lib/ src/ tool/ iface/ doc/`，全部複製、不連回 repo），再 `export AOS_HOME=<那個夾>`、把 `$AOS_HOME/bin` 加進 `PATH`。用法見 [`../install/README.md`](../../install/README.md)。測試裝到 `~/.aos/scratch/` 底下的暫存夾，不寫 `~/aos-home`。

**為什麼退場**：這個夾的 `bin` 連到整個 `proto9/py`（舊的 kernel、agent 與檢查器混在一起，`*_lib.py` 也在 `bin/` 裡），不合 12-07 之後的安裝佈局；新的 kernel、agent 在 `experiments/agent-1207`，安裝程式把它與檢查器照佈局擺好。使用者 12-08 當場確認兩條連結可以拿掉（HANDOFF 有記），第十四輪照做。夾裡只剩這份說明。

## 當初的由來（原話照原字）

使用者 12-06 原檔：「預期是會有一個$AOS_HOME環境變數，我們可以找到我們aos的標準實作，比如$AOS_HOME/tool/schema-check之類。」被問要不要真的有一個 `$AOS_HOME/tool/`：「E.我們這套是用來徹底替代proto8的，所以可以用AOS_HOME。」

12-07 下午（agent 第 112、113 段）改成照 apt 裝完的樣子：「我預期是$AOS_HOME就是一個有bin, lib, tool, src等等的東西，想想看，就是我們sudo apt安裝之後會長啥樣的」——`bin/`（人會打的指令）、`lib/`、`src/`（出廠原始碼）、`tool/`（出廠工具包）、`iface/`、`doc/`；執行中的東西不放這裡。那時把原本的 `tool -> ../py` 換成 `bin -> ../py`。條文後來成了規範 [安裝佈局](../../spec/aos/home.md)。

## 以前寫的「export AOS_HOME=…/proto9/home」

12-06～12-08 的筆記、教學頁（`proto9/docs/pages/` 底下幾頁）、`experiments/try-1205/README.md` 與 `thinking/` 裡的調查寫著 `export AOS_HOME=~/repo/aos/proto9/home`；那些是當時的紀錄，不改。照著做現在會找不到 `$AOS_HOME/bin/…`：改裝一份（上面），或在 `proto9/py` 的測試裡照舊用 `tests/aos-home.sh` 在暫存夾另做一個。
