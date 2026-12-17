# 公司 WSL：跑著的樹與任務書必貼的硬規則

← [入口](../aos-teams.md)｜涵蓋：現況、任務書必貼的硬規則、停樹換檔的做法｜上一份 [05-同機session與Argon](05-同機session與Argon.md)｜下一份 [07-預設流程與agent-fsm](07-預設流程與agent-fsm.md)

## 現況

- 使用者正在用的樹下面叫「活樹」；兩台的 repo 都是 `~/repo/aos`，只有 `main`。
- **活樹是 `~/aos/run`**（兩台都是；使用者 12-17：「aos/run就是aos proc們的所在，不要亂動。活樹是~/aos/run，~/aos底下那些是啥你要自己去查。」）：跑著的 kernel 與底下的 agent、它們的對話、信、log 都在這。公司那台的根是 `~/aos/run/root`（12-16 是 root 底下 repo-aos、guanyu），家機的根是 `~/aos/run`（底下 repo-aos、它底下 main）；公司那台 12-16 前在 `~/aos9`，已不在。
- **`~/aos` 底下其他的不是活樹**（12-17 在家機實地看的，對過各自的說明）：
  - `home`：安裝，就是 `$AOS_HOME`（[proto9/install](../../../../proto9/install/README.md) 裝出來的複本：程式、出廠的原始碼夾、工具、手冊、規範）。活樹的行程跑的是這裡的程式；換版是整個刪掉重裝，由窗口做。還沒刪的 `home-<日期>`、`home-backup` 照名字是舊安裝的備份（家機現在沒有）。
  - `peer`：港口，跟另一台過信（[proto9/tool/peer](../../../../proto9/tool/peer/README.md)）。`peer/<機器名>` 是一個連結，連到活樹裡那隻港口（家機 `comp-wsl` → `run/kernel/procs/peer-comp-wsl`；公司 `manjaro` → `run/root/kernel/procs/peer-manjaro`），走進去就是活樹；`peer/.src/` 是那隻的原始碼夾，`peer/.work/` 是它的工作夾。
  - `mnt`、`mnt.ctl`：`aos-mount` 把活樹掛成一棵唯讀的資料夾樹給人逛（[p9ft](../../../../proto9/tool/p9ft/README.md)），`mnt.ctl` 是它的控制 socket。家機有（殼設定的 alias 把 `~/aos/run/` 掛到 `~/aos/mnt`）；公司那台有沒有掛，不知道。裡面每隻的 `@real` 通到真的位置，寫進去就是寫進活樹。
  - `scratch`：暫存（12-17 起，見下面「暫存夾放哪」）。公司那台有；家機 12-17 還沒有這個夾。
  - `persist`：12-16 起兩台都沒有。
  - 公司那台 `~/aos` 底下還有沒有別的，不知道（查的人在家機）。
- proto8 那一代的 `.stack`（每台各有各的、不進 git，使用者 11-23「直接變成.stack，然後把它git ignore，就這樣。換機那一套就不用了。」）一樣不碰。樹裡的 agent 派出去的每個子 agent，Bash 都帶著活樹的 `AOS_*` 變數。
- proto8 那一代的 `AOS_HOME` 是 `~/repo/aos/proto8`：跑的是那裡 `install.py` 產的 `bin/`（指令）、`lib/`（工具與共用套件），**改 `py/`、`cpp/` 存檔不會動到它，在那份 proto8 跑 `install.py` 才換**。`knowledge/`、`frontend/` 不經 install.py、直接讀，存檔即生效；`templates/` 要重抄進樹才生效。`~/.local/bin` 不放 aos 的東西。
- 各條為什麼、踩過什麼 → wf/public 的 [行程與環境](../../../public/行程與環境.md)。

## 任務書必貼的硬規則

會跑程式、跑測試或改 `proto8/` 的線，任務書開頭整段照貼（`<…>` 由調度者填；隊長往下派時原樣帶進子任務書，codex 也一樣）。純改文件的線貼第 1、7 條。

```
## 硬規則（這台有一棵使用者正在用的樹＝活樹：~/aos/run（兩台都是，公司 12-16 起）；你的 shell 繼承了它的環境）
1. 活樹不碰：不寫活樹底下任何檔、不對它的 daemon 與 agent 下任何指令、不寄信進去（任務書點名的回報對象除外）。活樹是 ~/aos/run（aos 的 proc 們所在：跑著的 kernel、底下的 agent 與它們的對話、信、log；公司的根 ~/aos/run/root、家機的根 ~/aos/run），不要亂動。~/aos 底下其他的不是活樹，也不是你的：home（安裝，$AOS_HOME，活樹跑的就是這裡的程式；還沒刪的 home-<日期>、home-backup 同）不改、不刪、不重裝；peer（港口，跟另一台過信：peer/<機器名> 是連進活樹的連結，走進去就是活樹；.src、.work 是港口那隻的原始碼夾與工作夾）不改、不刪；mnt 與 mnt.ctl（aos-mount 把活樹掛成唯讀的夾給人逛，與它的控制 socket）可以看，不寫、不卸，裡面每隻的 @real 通到活樹；scratch 是暫存，見第 3 條，只動自己那一夾；persist 12-16 起沒有；看到這裡沒列的先問。proto8 那一代的 .stack、~/repo/aos/wf/tree/ 同樣不碰。例外：量額度時，可以用 eca-usage 對任務書點名的那隻閒著的 eca 畫面下 /usage，別的不做。清掉 AOS_* 之後不帶 -d 下 aos-daemon-ctl、aos-mailbox 這類指令，會找 cwd 的 ./.stack。唯讀查看只限本任務書點名的，與第 9 條的核對。
2. 先清環境：你的 Bash 帶著活樹的 AOS_STACK、AOS_DAEMON、AOS_HOME、AOS_WS 等。起任何 aos 行程、跑任何測試或 aos 指令，一律經一支 bash 腳本：開頭「不是 bash 就拒絕」、逐一 unset 所有 AOS_*、「還有殘留就拒絕」，再 exec 你的指令。不在 zsh 裡 source 環境檔、不用 `env -u $VARS`（在 zsh 都等於沒清）。其他要靠分詞的寫法也一樣（隊長的 shell 是 zsh，`$VAR` 不分詞）：多字迴圈、`set -- $p`、`for f in $(cat list)` 一律包在 `bash -c '…'` 或寫成 bash 腳本。
3. 暫存樹：要起樹，起在 ~/aos/scratch/<線名-日期>/ 這個獨一無二的暫存夾；不放 ~/code（那是使用者自己的空間）。tmux 只用 `tmux -S <暫存夾內的 socket>`。
4. 收行程只准兩種：(a) `aos-daemon-ctl -d <自己暫存樹 stack 的絕對路徑> shutdown`，下之前 echo 那個路徑、確認在自己的暫存夾下；(b) kill 起的時候自己記下的 pid，kill 前 `readlink /proc/<pid>/cwd` 確認在自己的暫存夾裡。proto9：只 kill 自己記下的 pid，或用 `aos-shutdown <自己的根>`。禁止 pkill、killall、`kill $(pgrep …)` 與任何按名字或命令列字串收行程的寫法。
5. proto8：改 py/、cpp/ 要 install.py 之後才生效：活樹只跑 proto8/bin、proto8/lib（install.py 從 py/、cpp/ 產的），在 repo 改程式存檔不會動到它。在 repo 裡跑 `python3 proto8/install.py` 會先清再重填 bin/ lib/ include/＝當場換掉活樹的 daemon、指令、工具與共用模組，要跑先回報調度者、等放行。只想試編、試裝，就把整份 repo 抄到自己暫存夾（第 3 條）、在那份裡跑 `install.py`（使用者 11-15 經全景頁答「可以」放寬本條）。proto8/knowledge、proto8/frontend 不經 install.py，存檔當下活樹就在用：改既有檔先寫暫存檔再改名；新東西先放新檔、測到綠，接到既有路徑的那一步放在最後一個 commit。proto9：~/aos/home 是裝出來的複本，改 proto9/ 不動它、也不動活樹；裝、重起由窗口做（原本照發佈帽子 ~/aos9/persist/company/handbook/hats/release.md，12-16 隨 persist 不在了），被派出去的 agent 不做。
6. 測試：全套測試在 `git archive <commit>` 抄到自己暫存夾（第 3 條）裡的乾淨複本上跑（乾淨複本不帶 bin/ lib/ include/：先在複本的 proto8 跑一次 install.py，再 `export AOS_HOME=<複本的 proto8>` 後 source 它的 env.sh）；定向測試也先照第 2 條清環境。
7. git：用 `~/repo/aos/wf/tools/commit-request`（開工 `claim`，交件 `submit --line <線名> --files 檔… --msg-file 訊息檔`；共用索引檔走 `--op`，不手改；用法見 [07](07-預設流程與agent-fsm.md)）；沒有 commit-request 的機器才用 `git commit -F <訊息檔> -- <逐一點名的檔>`。一律不 `git add -A`、不 `git add .`；不在共用工作樹跑 `git stash`、`git reset --hard`、`git checkout -- .`、`git clean -fdx`（會蓋掉別線還沒交的字；`git clean -fdx` 連被忽略的檔也刪：每一層的 temp/，與 install.py 裝的 proto8/bin/、proto8/lib/，活樹跑的就是它們）；commit 前 `git diff -- <那些檔>` 確認裡面只有自己寫的字。只動領地清單上的檔：<領地>。
8. 叫真模型測試時只給它真的小工作；不編理由、不繞它講明的限制。
9. 開工前與收尾各跑一次、把指令與輸出貼進回報：`pgrep -u "$USER" -af aos-daemon`，proto9 看 `pgrep -u "$USER" -af "$HOME/aos/"`（寫 ~/aos/ 不寫 ~/aos/run：活樹的行程跑的是 ~/aos/home 裡的程式、港口那隻跑的是 ~/aos/peer/.src 裡的，命令列上不一定有 run 這個字。列出來的有三種：活樹的行程（kernel、各隻 agent 的 eca、timerproc、aos-mcp、港口那隻都算）；aos-mount 的掛載（p9ft，不是活樹的 proc，也不是你的）；你自己在 ~/aos/scratch 起的。前兩種一台不少、你起的一台不剩：開工前把當時的清單原樣記下，收尾拿同一份來對；台數不要用記的，使用者隨時會加掛或拿掉。不是你起的一律不要動）。對不上立刻停手回報，不自己重起、不自己清。
```

暫存夾放哪（使用者 11-15 裁「4.a」）：暫存樹、乾淨複本、C++ build 夾一律放 `~/aos/scratch/<線名-日期>/`，不放 `~/code/<線名-日期>/`（`~/code` 是使用者自己的空間）。原本是 `~/.aos/scratch`，12-17 改到這裡，`~/.aos` 不再有（使用者 12-17（公司）：「~/.aos刪掉。相關的東西放入~/aos/scratch。以後不要再有~/.aos」）；`~/aos/scratch` 跟活樹 `~/aos/run` 同在 `~/aos` 底下，它不是活樹（`~/aos` 底下各是什麼見上面「現況」）。`~/aos/scratch` 用完怎麼收，使用者之後自己定，目前沒有規則。

## 停樹換檔的做法

proto8 那一代不抄樹（路徑-6 A，使用者裁定）：樹裡的程式直接指 repo，`AOS_HOME` 就是 repo 的 `proto8`，不抄 lib／templates／knowledge 進樹、不用 git worktree。換版本的做法＝[重建步驟單](../../../../thinking/2026-11/17/重建步驟單.md)的「更新五步」（停樹與起樹由使用者下指令）：

1. 停樹：`aos-daemon-ctl -d <樹的 stack> shutdown`（有 llm kernel 的再關那台）。
2. 換 repo：`git -C ~/repo/aos pull`（或 checkout 要的 commit）。
3. 重裝：`python3 ~/repo/aos/proto8/install.py`（不管改的是 C++ 還是 Python 都要；先清再裝）。
4. 範本改了的，把樹裡過時的抄本重抄（`diff -r` 範本與樹自己比；commit 訊息會寫要重抄哪些）。
5. 重新起樹。

- 釘 pin 時查這次要換的 commit 有沒有改到存在 stack 裡的帳或名冊的格式（例：`subagents.json`）；有就在停樹前收子或重建，並列成步驟表的一步。
- 有停樹時刻的日子，每條線要有一個「趕不上就還原乾淨」的時刻（[派線與任務書](../../../public/派線與任務書.md#有截止點的日子每條線要有趕不上就還原乾淨的時刻)）。
