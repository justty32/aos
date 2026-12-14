← [入口](../testing.md)｜涵蓋：Done when ／ 驗證表 ／ proto9 ／ proto8｜下一份 [02-不碰跑著的樹](02-不碰跑著的樹.md)

## Done when

- 下表標「改完必跑」的指令回傳 0。
- 「誰跑」是使用者的列，已各當場問他，或由窗口 main/main、alt/main 寄一封到他的信箱（只有這兩個窗口可以寄，第 440 段；見 [common/user.md](../common/user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）（寫明跑什麼、什麼算過）。

## 驗證表

| 驗證 | 指令 | 誰跑 |
|------|------|------|
| proto9（改到哪一夾跑那一夾的） | 見下面「proto9」 | agent |
| **proto8 cpp（改完必跑）** | 見下面「proto8」 | agent |
| 要真模型、外部 CLI agent、跨機的 | 照該實驗檔的步驟 | 使用者 → 新題當場問或由窗口寄他的信箱（只有窗口 main/main、alt/main 可以寄，第 440 段；見 [規矩卡「問他的題目」](../common/rules-card.md)），進度記在 [progress.json](../../progress.json)、標「等使用者」；本機 LM Studio 跑得動的部分我自己跑 |

「誰跑」只有兩種值：**agent**（本機跑得動）、**使用者**（要實機、外部服務、帳號、付費、目視；新題當場問或由窗口寄他的信箱，進度記在 `wf/progress.json`、標「等使用者」）。判不準就當後者。

<a id="proto9"></a>

## proto9

指令照各夾 README 與腳本檔頭。proto9 是 Python 與 sh，沒有要 build 的；改到哪一夾就跑那一夾的測試。每支都自己清掉 `AOS_*`、用假模型、不連網、不花額度，暫存留在 `~/.aos/scratch/` 底下不刪，最後一行 `TOTAL: N PASS, M FAIL`（`py/test.sh` 印 ok／NO）。

| 改到哪 | 跑什麼 | 備註 |
|------|------|------|
| 原型 `proto9/experiments/agent-1207/` | `cd proto9/experiments/agent-1207 && ./run.sh > out.txt 2>&1` | 一定要在那一夾用 `./run.sh` 跑；約 3 分鐘、上限 900 秒；節與節相依，不能只跑一節。webchat 那幾節另跑 `./run-webchat.sh`；接真 CLI 的 `./eca.sh` 花額度，要跑才跑（[原型 README「怎麼跑」](../../../proto9/experiments/agent-1207/README.md#怎麼跑)） |
| 安裝程式 `proto9/install/` | `proto9/install/test.sh > out.txt 2>&1`；`proto9/install/test-down.sh` 另跑 | 裝到暫存夾，只用裝出來的那份起 kernel 與 agent（[install README「驗收」](../../../proto9/install/README.md#驗收)） |
| 工具包 `proto9/tool/` | `proto9/tool/test.sh <原型夾> [工具包] [暫存夾] > out.txt 2>&1` | 原型夾用 `git archive HEAD proto9/experiments/agent-1207` 抄出的乾淨複本（[tool README「怎麼測」](../../../proto9/tool/README.md#怎麼測)）；掛樹的 `proto9/tool/p9ft/test.sh` 它最後也會叫，也能單獨跑 |
| `aos` 指令 `proto9/aos/` | `bash proto9/aos/test.sh` | 不用 kernel |
| 介面檢查器 `proto9/py/` | `proto9/py/test.sh [工作夾]` | |

**家機的坑（沒修）**：`/usr/bin/codex` 在，`run.sh`、`install/test.sh`、`tool/test.sh` 開頭 source 的 `tests/nocli.sh` 會把整個 `/usr/bin` 從 PATH 拿掉而拒跑——繞法是另做一個夾，放 `/usr/bin/*` 的連結但少了 codex，拿它當 PATH；`run.sh` 要加 `LC_ALL=C`，不然 14.8、17.1 會因排序錯；27.6 會錯。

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
- **`wf/tools/tests`**：`python3 -m unittest` 跑 53 支。`test_commit_queue.sh` 不在 unittest 裡，另外跑：`bash wf/tools/tests/test_commit_queue.sh <來源 repo> <暫存夾>`（後半 T10～T14 在 `test_commit_queue_part2.sh`，由它 source 進來，不單獨跑）；要有當天的 `thinking/<年-月>/<日>/README.md`（沒有就 SKIP、退 1），git 身分要寫在 `.gitconfig`（它不吃 `GIT_AUTHOR_*` 環境變數）。
- **`check.py` 腳本**：`templates/tests/image-move-check`、`templates/kernels/tests/kernel-chain-check` 不是 unittest，discover 會顯示 0 支；直接跑 `python3 proto8/templates/tests/image-move-check/check.py`、`python3 proto8/templates/kernels/tests/kernel-chain-check/check.py`（成功退 0；用已裝的 aos 指令，不 build、不安裝）。

Python 的原始碼在 `proto8/py/`（套件 `py/aos/`、指令本體 `py/aos/apps/<名>/`、工具 `py/tools/{base,aos,agent}/`），`install.py` 把它抄成 `proto8/lib/`、照 `py/entries.json` 在 `proto8/bin/` 生指令入口；`proto8/templates/`（含 kernel 範本 `templates/kernels/`）不用裝、原地就是成品；agent-fsm 的格不在範本裡，在 `py/aos/apps/agent_fsm/`，跟其他 Python 一樣要 `install.py` 裝進 `lib/` 才生效。要確認就手跑（用法在各自的 README）。aos 的程式都不動 PATH，手跑時把 `proto8/bin/` 放進 PATH（`source $AOS_HOME/env.sh` 一次放好）。
