← [入口](../testing.md)｜涵蓋：Done when ／ 驗證表 ／ proto9 ／ proto8｜下一份 [02-不碰跑著的樹](02-不碰跑著的樹.md)

## Done when

- 下表標「改完必跑」的指令回傳 0。
- 「誰跑」是使用者的列，已各當場問他，或由窗口 main/main、alt/main 寄一封到他的信箱（只有這兩個窗口可以寄，第 440 段；12-16 起沒有信箱，他不在就只記進度；見 [common/user.md](../common/user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）（寫明跑什麼、什麼算過）。

## 驗證表

| 驗證 | 指令 | 誰跑 |
|------|------|------|
| proto9 | `wf/tools/scratch up --line <線> --overlay-changed`，再 `proto9/test/run <env>/home`；改過的檔 `bash -n`／`python3 -m py_compile`，其餘手跑；見下面「proto9」 | agent |
| **proto8 cpp（改完必跑）** | 見下面「proto8」 | agent |
| 要真模型、外部 CLI agent、跨機的 | 照該實驗檔的步驟 | 使用者 → 新題當場問或由窗口寄他的信箱（只有窗口 main/main、alt/main 可以寄，第 440 段；12-16 起沒有信箱，他不在就只記進度；見 [user.md「什麼要先問他」](../common/user.md#什麼要先問他)），進度記在 [progress.json](../../progress.json)、標「等使用者」；本機 LM Studio 跑得動的部分我自己跑 |

「誰跑」只有兩種值：**agent**（本機跑得動）、**使用者**（要實機、外部服務、帳號、付費、目視；新題當場問或由窗口寄他的信箱（12-16 起沒有信箱，他不在就只記進度），進度記在 `wf/progress.json`、標「等使用者」）。判不準就當後者。

<a id="proto9"></a>

## proto9

12-19 晚起 proto9 的測試在 [proto9/test/](../../../proto9/test/README.md)（`aos decl` 讀法與連結器的固定輸出、新舊兩個家逐位元組比對；`--base <舊 home>` 才跑比對），一支 `proto9/test/run <home>` 跑全部、只印不過的與計數。在那之前，12-14 起 proto9 沒有測試：各夾的 `test*.sh`、`tests/`、原型的 `run.sh`、`run-webchat.sh`、`real.sh`、`eca.sh` 都刪了（使用者第 679 段「測試通通刪掉。」，選項框選「proto9 全部測試」）。改完只做 `bash -n`／`python3 -m py_compile`，要確認行為就照各夾 README 手跑（先清 `AOS_*`，見 [02「不碰跑著的樹」](02-不碰跑著的樹.md)）。換版、搬夾前後整體比一次，照 [03 整套驗法](03-整套驗法.md)（清單在 repo、腳本在各台暫存夾）。

<a id="proto8"></a>
<a id="proto8不在-ctest-裡"></a>

## proto8

要建的只有 `proto8/cpp/`，不用 CMake、vcpkg：在 proto8 跑 install.py，它先查相依、再用頂層 `cpp/Makefile` 編全家，裝進 `proto8/bin/`（C++ 執行檔與 Python 指令入口）、`proto8/lib/`、`proto8/include/`（不先清空：每檔寫成暫存檔再改名換上，C++ 執行檔與 `.so` 由 Makefile 先連結成 `.名字.行程號.tmp` 再改名，最後刪多出來的舊檔；在跑著的樹上裝也不會叫到半個檔；`bin/`、`include/`、`cpp/build/` 不進 git；log 在 `cpp/build/build.log`；細節見 cpp/docs/04）：

```sh
(cd proto8 && python3 install.py)
```

開發時只重編一支：`make -C proto8/cpp -j8 BINDIR=$AOS_HOME/bin aos-exec`（或直接重跑 install.py，C++ 沒改時幾秒）。

- **跑測試前**：測試跑的是安裝產物（`bin/`、`lib/`），先在要測的那份 proto8 跑過 `python3 install.py`（改了 `py/` 或 `cpp/` 都要重跑才生效）；很多 Python 測試靠 PATH 上有指令，先 `export AOS_HOME=<那份 proto8> && source $AOS_HOME/env.sh`（在 bash 裡；`env.sh` 不替你設 `AOS_HOME`，沒設報 `EnvBad`）。乾淨複本（`git archive`）不帶 `bin/ lib/ include/`，要在複本的 proto8 自己跑一次 install.py。
- **每個要跑測試的殼，先 `source "$AOS_HOME/env.sh"`**：下面每條指令都假設已經做過；沒做會冒一堆 `No such file or directory: 'aos-exec'`，看起來像程式壞了、其實是 PATH 上沒有 `bin/`（[重建步驟單「要知道的」](../../../thinking/2026-11/17/重建步驟單.md#要知道的)）。
- **測試夾在哪、怎麼跑**：共用模組與 install 的測試在 `proto8/py/tests/`（`python3 -m unittest discover -s proto8/py/tests`）；指令的測試在 `proto8/py/tests/apps/<名>/`，**不是套件、要逐夾跑**（`for d in proto8/py/tests/apps/*/; do python3 -m unittest discover -s "$d" -t "$d"; done`）；工具的測試在各工具夾的 `tests/`（`proto8/py/tools/…/<工具>/tests`）；C++ 的在 `proto8/cpp/<專案>/tests`；範本的在 `proto8/templates/tests/`（子夾名有 `-`，逐夾跑）。
- **frontend 測試**：走 `proto8/frontend/tests/run.sh`（它要求環境沒有 `AOS_*`）。`test_slash` 把暫存夾寫死成 `~/.aos/scratch/ok-pano-b`，夾不在會有 28 個 FileNotFoundError；先設 `VIEW_TEST_TMP=<自己的暫存夾>` 再跑就全綠（50 支、跳過 7 支）。
- **`check.py` 腳本**：`templates/tests/image-move-check`、`templates/kernels/tests/kernel-chain-check` 不是 unittest，discover 會顯示 0 支；直接跑 `python3 proto8/templates/tests/image-move-check/check.py`、`python3 proto8/templates/kernels/tests/kernel-chain-check/check.py`（成功退 0；用已裝的 aos 指令，不 build、不安裝）。

Python 的原始碼在 `proto8/py/`（套件 `py/aos/`、指令本體 `py/aos/apps/<名>/`、工具 `py/tools/{base,aos,agent}/`），`install.py` 把它抄成 `proto8/lib/`、照 `py/entries.json` 在 `proto8/bin/` 生指令入口；`proto8/templates/`（含 kernel 範本 `templates/kernels/`）不用裝、原地就是成品；agent-fsm 的格不在範本裡，在 `py/aos/apps/agent_fsm/`，跟其他 Python 一樣要 `install.py` 裝進 `lib/` 才生效。要確認就手跑（用法在各自的 README）。aos 的程式都不動 PATH，手跑時把 `proto8/bin/` 放進 PATH（`source $AOS_HOME/env.sh` 一次放好）。
