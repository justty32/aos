← [入口](../dev-env.md)｜涵蓋：流程（proto8，fresh clone 後） ／ 指令表｜上一份 [04-DoneWhen與proto9](04-DoneWhen與proto9.md)｜下一份 [06-git佈局與跨機及交接](06-git佈局與跨機及交接.md)

## 流程（proto8，fresh clone 後）

1. **相依**：在 proto8 跑 `python3 install.py --check`（Python ≥ 3.11、只用標準庫）：必需 g++ ≥ 10、gcc、make、ar，缺了退 1；選配工具（git、tmux、bwrap、s6…）只列表、不擋。不用 CMake、vcpkg（nlohmann json 是收進 repo 的單檔 `proto8/cpp/third_party/nlohmann/json.hpp`）。Python 選用模組清單在 `proto8/py/requirements-optional.txt`（現在只有 jsonschema；install.py 只檢查、不 pip）。
2. 在 proto8 跑 `python3 install.py` 建一次（見 [testing「proto8」](../testing/01-驗證表與proto9及proto8.md#proto8)）：填 `proto8/bin/`（9 支 C++ 執行檔＋19 支 Python 指令入口）、`proto8/lib/`（`py/` 的抄本＋C++ 函式庫）與 `proto8/include/`，都不進 git。**執行期只認這三夾**：改了 `py/` 或 `cpp/` 要重跑 `install.py` 才生效。
3. 一台設一次 `export AOS_HOME=<這份 proto8 的絕對路徑>`（寫進 `~/.bashrc`；`install.py` 最後一行會印），之後每個視窗先 `source $AOS_HOME/env.sh`（或在樹裡 `source env.sh`，那份轉去家裡這份）把指令放進 PATH（見下表）。殼設定檔的完整寫法照[每台設定說明書](03-換機.md)，這裡不重寫。
4. 內容 json 的 diff：跑一次 `python3 wf/tools/json_text.py --setup`（Windows 可能叫 `python`；重跑無妨，`--setup --check` 只看；`--help`／`--setup` 由同夾的 `json_text_cli.py` 做，抄到別的 repo 要兩支一起抄）——在這個 clone 的 `.git/config` 設 `diff.json_text.textconv`，`git diff`／`show`／`log -p` 碰到 `.gitattributes` 點名的知識庫與 `_index.json`／`_description.json` 就展開成逐行文字再比；沒設照原檔比。`--stat`／`--numstat`／`--shortstat` 不吃這個設定，數的是原檔的行（要看展開後改了幾行就數 `git diff` 本身的 +／- 行）。`git blame` 預設也吃這個設定（要原檔行號加 `--no-textconv`）；要做成 patch 給 `git apply` 用時加 `--no-textconv` 或用 `format-patch`。

## 指令表

| 做什麼 | 指令 | 備註 |
|--------|------|------|
| 建 proto8 的 C++ 實作 | 在 proto8 跑 `python3 install.py`（`--check` 只查相依；見 [testing「proto8」](../testing/01-驗證表與proto9及proto8.md#proto8)） | proto8 的 aos-exec／loop／fsm／daemon 只有 C++ 版，手跑前要先建；重跑＝全新安裝，C++ 沒改時幾秒；log 在 `proto8/cpp/build/build.log`；開發時只重編一支：`make -C proto8/cpp -j8 BINDIR=$AOS_HOME/bin aos-exec`；重運算，派給隊員時 `nice -n 19`（見 [resources](../resources.md)）|
| 把 proto8 的指令放進 PATH | 一台設一次 `export AOS_HOME=…`，每個視窗 `source $AOS_HOME/env.sh`（`AOS_HOME` 是人設的，`env.sh` 不設它、沒設就一行 `EnvBad` 什麼都不改；清掉 `AOS_HOME` 以外的 `AOS_*`、把 `$AOS_HOME/bin` 放 PATH 第一、`frontend/bin`（選配的網頁外掛，夾在才放）第二，不往 `~/.local/bin` 放東西；`aos-exec` 不在時提示 `python3 $AOS_HOME/install.py`）。樹裡的 `env.sh`（起手範本 `templates/starts/start-api`、`start-eca` 帶的薄的那份）只是轉去這份 | 不寫 Python user site 的 `aos-proto8.pth`（使用者 11-15 對自編規則盤點的裁定「6.拿掉。」）；Python 指令的入口自己把 `lib/` 放上路徑，抄出 repo 的程式要 import 共用模組就設 `AOS_HOME`（共用模組只經 `$AOS_HOME/lib` 找，沒設報 `HomeMissing`）。開一棵新樹：`cp -r $AOS_HOME/templates/starts/start-api 目的資料夾`（或 `start-eca`）；開新 agent：`cp -r $AOS_HOME/templates/名 目的資料夾`（範本都寫 `{"$env": "AOS_HOME", …}`，每台設一次 `AOS_HOME`；[templates/docs/02](../../../proto8/templates/docs/02-agent-fsm.md)） |
| 查 md 連結／錨點 | `python3 wf/tools/check_anchors.py` | 想查才跑（大量搬檔後）；不是 commit 前必跑（使用者 11-13 晚，見 [user](../common/user.md)）|
| 查 `_index.json` 跟樹對不對得上 | `python3 wf/tools/index_check.py` | 同上，想查才跑；生成器 `index_gen.py --apply` 由 `commit-request` 排隊跑，自己不用跑（鐵律 3）|

驗證與測試指令不列這裡——連同「誰跑」一起在 [testing](../testing.md)。
