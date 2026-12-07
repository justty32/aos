# 01 蒐集：proto8 的安裝（install.py、env.sh、實際裝出來的樣子）

只讀蒐集，沒跑 install.py、沒動 ~/.aos。行號都是 proto8 下的檔。

## 1. install.py 做什麼（386 行，只用標準庫、Python >= 3.11）

**一句話**：在 clone 下來的 proto8 夾「原地」建置，只寫 proto8 自己底下，不寫任何系統路徑（`install.py:4`、`:46-52`）。HOME＝install.py 自己所在夾（`:46`），不看 AOS_HOME。

步驟（`main`，`:318-368`）：
1. 解析旗標：只有 `--check`、`-j N`、`-h`；其他一律 `ArgBad`（`:322-333`）。沒有 `--prefix`、`--uninstall`、`--upgrade`、`--version`。
2. `check()` 查相依（`:86-110`）：必需 g++（>=10）、gcc、make、ar，缺了就 exit 1；選配 git、tmux、bwrap、s6-*、newuidmap、setfacl、systemd-run、node、claude／codex／eca，以及 `py/requirements-optional.txt` 列的 Python 模組，只列表不擋（`:55-70`）。`--check` 到這裡就停（`:336`）。
3. 確認三個來源檔在：`cpp/Makefile`、`py/aos/__init__.py`、`py/entries.json`（`:338-340`）。
4. 建 `bin/ lib/ include/`；若是符號連結或檔案就先刪（`:341-344`）。
5. 先跑 `make -n -B` 乾跑，從輸出讀出「make 會往 bin/、lib/ 放哪些檔」（`:126-163`）。乾跑什麼都沒說就停、什麼都不動（`:347-348`）。
6. 真的 `make -jN`，輸出進 `cpp/build/build.log`（中間檔留著，重跑只重編改過的）（`:117-123`）。編完檢查該有的檔都在（`:351-353`）。
7. 抄標頭：`cpp/aos-*/include` 合併進 `include/`（`:231-238`）。
8. 抄 Python：`py/` 抄成 `lib/`，跳過任何深度的 `tests/`、`__pycache__`、頂層 `py/docs`（`:241-247`）。
9. 把 lib/ 的 .py 全編成 .pyc 放 `lib/.../__pycache__`（`:250-271`）；執行期不寫 bytecode，只有安裝寫。編不過只警告。
10. 照 `py/entries.json` 為每個 Python 指令生一支小的 `bin/<名>`（`:274-315`）：內容是 `sys.path` 插入 `lib/` 後 `runpy.run_module(...)`，名字必須符合 `aos-xxx`、模組必須在 `aos.apps.*`，不准跟 C++ 執行檔同名（`:281-282`、`:297-304`）。
11. 清掉殘留（prune）：`py/` 沒了的檔、entries 沒列的入口、cpp 不再產的輸出（`:217-228`、`:358-360`）。
12. 產 `cpp/compile_commands.json` 給 clangd（`:132-141`），印一行統計（`:364-366`）。
13. `print_next()`（`:371-382`）：只「印」建議——`export AOS_HOME=...`、再 `cp -r templates/starts/start-api ~/aos-home`、再 `source env.sh`。AOS_HOME 指別處時只給警告。

**複製 vs 符號連結**：全是複製（`shutil.copy2`，`:212`）；來源裡的符號連結照樣複製成符號連結，符號連結夾當一個條目、不往下走（`:209-213`、`:164-175` 的 `same_file`）。bin/ 的 Python 入口是生成的小檔，不是連結。結果是「安裝＝一份和原始碼分離的快照」，改了 `py/` 要重跑才生效（`:19`）。

**冪等與升級**：重跑＝升級，結果跟全新安裝一樣（`:14-18`）。做法：不先清空（正在跑的樹還在從 lib/ import），每個檔先寫 `.NAME.install-tmp` 再 `os.replace` 原子換（`put`，`:178-186`），內容與權限一樣就不碰（inode 不變，`test_install.py:207`）；最後才 prune 殘留。make 連結 C++ 檔也用「先寫暫存再 mv」（`:145-146`）。失敗保留舊安裝（`test_install.py:201、255、264`）。

**沒有的東西**：沒有 uninstall（只能手刪 bin/ lib/ include/ 或 git clean）；沒有版本戳（沒寫 VERSION、沒寫 git hash、沒寫安裝時間；唯一的「版本」是 `MIN_PY`、`GXX_MIN`）；**不寫任何 shell rc**（`:21`、`env.sh:1`：「AOS_HOME is yours to set」）。使用者的 ~/.bashrc 是自己手加的（見 3）。錯誤格式一行 `install.py: error: <Code> <reason>`、exit 1（`:23`、`:32-34`）。

**README 與實作的差**：`README.md:30` 寫「清空再填 bin/…重跑＝全新安裝」，但程式（`:14`）明說「不先清空」。README 是舊說法。

## 2. env.sh 做什麼（29 行，bash／zsh 皆可 source）

- AOS_HOME 沒設：一行 `EnvBad`、什麼都不改、`return 1`（`env.sh:3-6`）。**不猜**位置（11-17 決定）。
- AOS_HOME 底下沒 `install.py`：判定不是 aos home，報錯（`:7-10`）。（proto9 要換掉這個「家的記號」。）
- `export AOS_HOME`；若 env.sh 所在夾跟 AOS_HOME 不同，警告但 AOS_HOME 勝出（`:11-17`）。
- `unset CLAUDECODE CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_SSE_PORT`（`:18`）。
- 清掉 AOS_HOME 以外所有 `AOS_*`（`:19-20`；原因：agent 的 shell 帶 AOS_STACK 等，11-13 事故）。所以使用者想要的 `AOS_DAEMON` 等必須寫在 source 之後（見 ~/.bashrc 註解）。
- PATH 最前面加 `$AOS_HOME/frontend/bin`、`$AOS_HOME/bin`（夾在才加、不重複）（`:23-27`）。「nothing goes into ~/.local/bin」（`:21`）。
- `aos-exec` 不在 bin/ 時提示去跑 install.py（`:29`）。

## 3. 實際裝出來的樹（只讀看到的）

**程式（在 repo 裡、原地）**：`proto8/bin/`（31 支：C++ 執行檔加 Python 小入口）、`proto8/lib/`（`aos/`、`entries.json`、`libaos-*.a`、`libaos-inst.so`、README.md…）、`proto8/include/`；`.gitignore` 擋掉（`.gitignore:4` bin/、`:45-46` /proto8/include、/proto8/lib）。`proto8/frontend/bin/`（`aos-frontend`、`aos-user`）是手寫、進 git，install.py 不碰（`env.sh:22`、`.gitignore:40-41`）。

**使用者環境**（~/.bashrc 127-134、~/.zshrc 120-127，使用者自己寫的，不是 install 寫的）：
```
if [[ -z $AOS_STACK ]]; then          # agent 的 shell 跳過
  export AOS_HOME="$HOME/repo/aos/proto8"
  source "$AOS_HOME/env.sh"
  export AOS_DAEMON="$HOME/aos-home/.stack"
  export AOS_LLM_KERNEL="$HOME/aos-home/.stack/procs/llm"
fi
```
所以 AOS_HOME 現在指向 repo 內的 proto8 本身，不是裝到別處。

**~/.aos/（全是執行期資料，不是安裝物）**：
- `~/.aos/user/`：使用者專區（`config.json door.json log.jsonl mailbox/ done/ rejected/ drafts/ schema/letter.json web/token`；token 內容沒看）。
- `~/.aos/stack/mailbox`：預設的人類側信箱（`py/aos/apps/mailbox/__init__.py:131`，預設 `~/.aos/stack`）。
- `~/.aos/scratch/`：59 個實驗草稿夾，家機專用、不進 git。
- install.py 完全不碰 ~/.aos；那裡的東西都是各指令第一次跑時自己建的。

**agent 樹**：`~/aos-home/`（`.stack forum guanyu llm root wf mine_*`…）是 `cp -r templates/starts/start-api` 複製出去再長大的，也是執行期資料，在 HOME 之外。

**混在一起的地方**：
1. 安裝物（bin/ lib/ include/）、原始碼（py/ cpp/）、出廠內容（knowledge/ templates/ kernels/）、文件、thinking、archive 全擠在同一個 `$AOS_HOME` 夾，`.gitignore` 才分得出誰是產物。
2. 程式「執行期只認 bin/ lib/」，但範本、knowledge、kernels 仍從 `$AOS_HOME/` 原樣讀（`README.md:21`、`:36`），所以 AOS_HOME 必須是整個 clone，不能只拷 bin/ lib/。
3. 定義裡的路徑用 `{"$env":"AOS_HOME","$path":"/lib/..."}`（見 `thinking/.../01-蒐集-agent-tools.md:94`）把 AOS_HOME 寫進了大量資料。
4. 執行期資料分三處：`~/.aos/*`（固定家目錄下）、`~/aos-home/`（使用者選的樹）、環境變數指的 stack。沒有統一的「資料根」變數（只有 AOS_USER_ZONE、AOS_LINUX_USER_STACK 兩個逃生口，`py/aos/comm/root.py:32-34`、mailbox `:131`）。

## 4. aos-user 與 proto9 共存

**aos-user 是什麼**：使用者專區指令（本體 `frontend/aos-user/zone.py` 1376 行，`frontend/bin/aos-user` 是連過去的連結；`frontend/bin/aos-user:1-10`）。agent 用 `aos-user send --kind decide|verify|trial|chore|fyi` 寄信給人；人用 `ls/show/answer/reply/ok/door/announce/tick/verify/where/init/serve`（子命令表見 `thinking/.../01-蒐集-前端與部署.md` 2.2 節）。信格式 `~/.aos/user/schema/letter.json`；小網頁 127.0.0.1:8766。專區位置 `$AOS_USER_ZONE`＞`~/.aos/user`（`py/aos/comm/root.py:34`）。回信送到寄件人 `$AOS_STACK/mailbox`（沒設就 `~/.aos/stack`）。三個 aos 工具 `user_send／user_verify／user_zone_guard` 在 `py/tools/agent/`。AGENTS.md 把「專區回信且 verify 過」當使用者授權來源，所以這是現役、不可弄壞的通道。

**搬到 proto9 要小心的撞名（按重要度）**：
1. **`AOS_HOME` 同名、意義不同**：proto8 指「整個 clone 的 proto8 夾」，並以 `install.py` 在不在當家的記號（`env.sh:7`）。proto9 的 `$AOS_HOME` 是 apt 式安裝樹。同一個 shell 只能有一個值。proto8 的 env.sh 還會「清掉其他 AOS_*」（`:20`），若 proto9 也用 AOS_* 變數，source proto8 的 env.sh 就會被清掉。
2. **PATH 順序**：env.sh 把 proto8 `bin/` 放最前（`:23-27`）。proto8 有 31 支 `aos-*`（`aos-agent aos-daemon-ctl aos-exec aos-loop aos-user`…）；proto9 如果也有 `aos-directive`、`iface-check` 之類，名稱重疊的那幾支會被誰蓋掉取決於 PATH 順序。proto9 目前原型用 `aos-` 前綴（`proto9/py/tests/aos-home.sh:1`），沒前綴的像 `iface-check`、`mini.py` 較不會撞。
3. **`~/.aos/` 同一個**：proto8 已佔 `~/.aos/{user,stack,scratch}`。proto9 的執行期資料若也放 `~/.aos/`，子夾名要避開 `user stack scratch`；`~/.aos/user` 專區要保持不動、共用（agent 寫信、人看信都走它）。
4. **`aos-user` 指令名**：proto9 若要自己的版本，名字要不同或明確取代；`aos-user` 在 `frontend/bin/`、不在 `bin/`，只有 source proto8 env.sh 才在 PATH，proto9 裝樹沒有它。共存期要保證 proto9 的 PATH 仍能找到它（或直接把 `frontend/bin` 留在 PATH）。
5. **AOS_STACK／AOS_DAEMON／AOS_LLM_KERNEL**：使用者 rc 裡已有（見 3），而且「在 agent 的 shell 裡跳過」靠的是 `AOS_STACK` 有沒有設（`.bashrc:127`）。proto9 不能改這個變數的意思，否則 rc 的判斷失效。
6. **`kernels/` 已被 proto9 用到 `$AOS_HOME/kernels/`**（`README.md:37`）：proto8 夾裡已經有 `kernels/` 給 proto9 mini-sandbox 讀，說明兩代已經在共用同一個 `$AOS_HOME` 夾；搬到安裝樹時要決定它留不留。
7. proto9 `tool/` vs 調查提過的 `packs/`：proto8 的 pack 是 `py/packs/*.json`，裝成 `$AOS_HOME/lib/packs/`（18 份），是「工具名單」不是工具夾；`thinking/.../04-細化.md:50、238-246` 已建議 proto9 叫 `packs/`。要注意名字相同但資料型態不同（json 名單 vs 夾）。

## 5. 好用的、該丟的、教訓

**好用、值得帶走**
- 原子換檔（暫存檔＋rename）、內容一樣不碰、最後才 prune 殘留：升級時正在跑的程式不會看到半個檔（`:178-186`、`:217-228`）。
- 乾跑 make 去「讀出」哪些是產物，才知道該 prune 什麼（`:126-163`），不硬寫名單。
- 失敗不留半套：缺來源、乾跑沒結果、編失敗都保留舊安裝。
- 單一入口表（`entries.json`）生 bin/ 的小入口，而且驗名字、驗不跟 C++ 撞名（`:281-304`）。
- `--check` 只看相依；必需／選配分開；錯誤一行 `Code reason`。
- 安裝時才編 .pyc、執行期不寫 bytecode（定義夾不會被污染，`:250-253`）。
- `AOS_HOME` 不猜、沒設就報錯一行；install 只印「下一步」不改 rc（`env.sh:1-6`、`install.py:371-382`）——尊重使用者的 rc。
- 測試用假 make 在拋棄式家裡跑（`py/tests/test_install.py:13`），不需真編。

**該丟、該改**
- 「原地安裝」（bin/ lib/ 擠在原始碼夾，家＝整個 clone）：這正是 proto9 要換成 apt 式的原因；AOS_HOME 同時是 repo、安裝樹、出廠內容根，三件事綁在一起。
- 用 `install.py` 存不存在當「這是 aos home」的記號（`env.sh:7`）。
- 沒有 uninstall、沒有版本戳、沒有「裝了什麼」清單；想知道裝的是哪個 commit 只能猜。proto9 應寫一個版本／manifest 檔，順便讓 uninstall／升級能精準刪。
- env.sh 清掉「所有」AOS_*（`:19-20`）手段太粗：使用者自己的設定得排在 source 之後，容易忘；有二層（人與 agent）的需要才用得上。
- 把 `AOS_HOME` 字串寫進大量資料（`$env` 指示詞），搬家成本高。
- README 與實作說法不一致（`README.md:30`「清空再填」對 `install.py:14`「不先清空」），文件要跟著程式改。
- 預設路徑散落：`~/.aos/user`、`~/.aos/stack`、`~/aos-home`、`AOS_*` 各自一套，沒有「資料根」概念。

**教訓**
1. 把「安裝物」和「執行期資料」分夾（proto8 勉強做到安裝物不進 git，但資料根仍沒統一）。
2. 升級要能在系統運轉中做（原子換檔），這點 proto8 做對了，proto9 的 apt 式安裝若用整夾替換要用「新夾建好再切連結」。
3. 兩代並行期靠 PATH 順序和環境變數撞名最危險；`AOS_HOME` 的意義一旦改變，使用者 ~/.bashrc 127-134 那段與 agent shell 的 `AOS_STACK` 判斷都要同步。
4. 不替使用者改 shell rc 是對的；但要把「該加哪幾行」列清楚，proto9 的 install 同樣只印不寫。
