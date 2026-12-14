← [入口](../pitfalls.md)｜涵蓋：乾淨複本要帶齊依賴：wf/tools 測試連 proto8 一起抄，cpp 測試連 lib 一起抄、乾淨複本的標準跑法：git archive＋疊檔、執行檔自己編、PATH 不撿到活樹的、資料列多了新鍵：既有斷言連新鍵的值一起比，不要剝掉再比、暫存 git 的 commit 會吃進 `.orig`、`__pycache__`、試真東西別碰原件｜上一份 [01-隊長的shellBash工具](01-隊長的shellBash工具.md)

## 乾淨複本要帶齊依賴：wf/tools 測試連 proto8 一起抄，cpp 測試連 lib 一起抄

在 repo 外的乾淨複本跑測試，只紅一兩支、又是 ModuleNotFoundError 或找不到檔，先懷疑複本抄得不夠全：只抄 `wf/tools` 時 test_quiet 借不到 `proto8/py/tools/agent/kernel_gate/tests` 的 test_kernel_gate；只抄 `cpp` 和 `knowledge` 時 aos-llm 的 test_full 找不到 `proto8/py/tools/base/llm_fake`。wf/tools 的測試用 `git archive HEAD wf/tools proto8 | tar -x -C <複本>`（要在複本的 proto8 跑 install.py，測試跑的是裝好的 `bin/ lib/`）；cpp 的測試整個 `proto8` 一起抄；再經清環境腳本跑（06 第 2 條）。

## 乾淨複本的標準跑法：git archive＋疊檔、執行檔自己編、PATH 不撿到活樹的

交 commit 前驗自己的改動（main 已往前走、暫存樹落後時尤其要）：

1. `git archive HEAD proto8 | tar -x -C <新夾>`，再只把要交的檔 cp 上去；別人沒交的改動不會混進來。
2. `env -i PATH=/usr/bin:/bin HOME=$HOME PYTHONDONTWRITEBYTECODE=1 TMPDIR=<新夾>/tmp python3 -m unittest discover -s <tests>`，或經自己的 clean.sh（它會換 cwd，`-s`、`-t` 一律給絕對路徑）。
3. 乾淨複本不帶 `proto8/bin`、`lib`、`include`（06 第 6 條）。用複本自己的原始碼裝：在 `<複本>/proto8` 跑 `python3 install.py`（只寫複本自己的 `bin/`、`lib/`、`include/`、`cpp/build/`）；**不從別處抄 bin、lib 進去**，交件信寫明從哪來。Python 也只從 `lib/` 跑，沒裝就整片紅。
4. PATH 不撿到 `~/.local/bin` 的舊執行檔：run.sh 把 PATH 換成「暫存樹的 `proto8/bin`＋`/usr/bin:/bin`」（或在 bash 裡 `export AOS_HOME=<複本>/proto8 && source $AOS_HOME/env.sh`；沒設 `AOS_HOME` 它只報錯）；會把 `~/.local/bin` 排最前的測試（wf 測試、test_daily）再給一個假 HOME，它的 `.local/bin` 連到暫存樹的 bin。
5. `templates/tests` 從上層 discover 不會進 `agent-fsm` 子夾，要另外跑；`proto8/py/tests/apps/<名>/` 也不是套件，要逐夾跑。
6. 改前、改後各一份複本，用同一支腳本逐夾跑、各出一份 SUMMARY，`diff` 兩份看多紅哪幾支；一個 commit 動幾十個檔時只接受「測試數變多且 OK」這種差異。
7. commit 訊息裡的測試數字，在「真的要交的那個 commit」的 archive 上再跑一次才寫。

## 資料列多了新鍵：既有斷言連新鍵的值一起比，不要剝掉再比

資料列多了一個鍵（例：history 列的 `aos`）、既有測試斷言整列相等時：斷言改成連新鍵的正確值一起比，不寫「先 pop 掉再比」，既有測試順便鎖住新行為。

## 暫存 git 的 commit 會吃進 `.orig`、`__pycache__`

在暫存樹用 `git add -A` 留存檔點、之後從那裡匯出補丁或點名檔案交件時，`patch` 留下的 `.orig`、測試產生的 `.pyc` 會被夾帶：跑測試帶 `PYTHONDONTWRITEBYTECODE=1`；交件只點名真正的檔；匯出補丁照 [patch-and-commit「匯出補丁」](../patch-and-commit.md) 排除 `__pycache__`。

## 試真東西別碰原件

要在使用者的試驗場（或任何活的 stack）上驗某個改動（例如換身體）：`cp -a` 整份到暫存夾；把複本裡用不到的 stack 改名成 `.orig`，只起要驗的那隻；驗完 `aos-daemon-ctl -d <複本>/.stack shutdown`。原件一行不動。
