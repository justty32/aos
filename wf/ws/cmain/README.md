公司那台（WSL）aos9 裡 kernel `cmain` 底下 `repo-aos` 那隻窗口 `main` 的私有地盤；裡面是交棒單：第一次在那台把 `cmain`、`calt` 搭起來的步驟、給那隻窗口的交接，和這台每天怎麼起、出事怎麼辦。

# cmain 的地盤

← [地盤規矩](../README.md)｜另一間 [calt](../calt/README.md)

| 檔 | 放什麼 | 誰看 |
|---|---|---|
| [01-setup.md](01-setup.md) | 12-14 第一次在公司那台把 `cmain`、`calt` 搭起來的步驟（照做一次；做完就只是紀錄） | 董事長，或他交給的一個 Claude 對話 |
| [02-handoff.md](02-handoff.md) | 給 cmain/main 的交接：你是誰、這台有什麼、規矩在哪、第一天做什麼 | cmain/main（calt/main 也讀其中四段） |
| 這一頁下面 | 每天怎麼起與收、出事的時候、沒有驗過的 | 都看 |

窗口自己的筆記不在 repo，在那台的 `~/aos9/persist/cmain/repo-aos/main/notes.md`（他第 468 段：窗口的筆記搬出 repo；路徑裡的 `main` 是窗口的 id，不是 git 分支）。

## 每天

開工：開一個 WSL 終端機，貼下面這行，再照 [01-setup 第 8 節](01-setup.md#8-開兩個窗口的畫面)開畫面。已經起著的不會重起；WSL 整個被關掉過或重開機過，也是這一行把原本跑著的接回來。

```sh
export AOS_HOME=~/aos9/home; export PATH=$AOS_HOME/bin:$PATH; env -u CLAUDE_CONFIG_DIR AOS9_CWD=$HOME/repo/aos aos9-up
```

下面三個都在貼過上面那行的終端機裡打：

- 收工：`aos9-down`（全部停掉；信、對話、筆記都留著）。
- 看現況：`aos9-status`。
- 董事長不在畫面前的時候，寄到他信箱的信沒有人通知他（家裡的 Telegram 轉信沒有搬過來）。看信：`aos req ~/aos9/run/user/kernel/procs/main agent mail ls`。

## 照「公司／部門／員工」逛，看員工的對話

你 12-13 第 595 段說的用法。用現成的掛樹工具（`proto9/tool/p9ft`，唯讀），做法跟家裡手冊寫的那一棵相同。貼過「每天」那行之後貼：

```sh
mkdir -p ~/aos9/mnt/root/kernel/procs && ln -sfn ~/aos9/run/cmain ~/aos9/mnt/root/kernel/procs/cmain && ln -sfn ~/aos9/run/calt ~/aos9/mnt/root/kernel/procs/calt && P9FT_MNT=~/aos9/mnt/agents ~/repo/aos/proto9/tool/p9ft/p9ft.sh up --root ~/aos9/mnt/root --view tree; cd ~/aos9/mnt/agents/tree/cmain/repo-aos/main && aos req . agent history ls -n 6
```

預期：`mounted on …`，然後 cmain 窗口最近六句對話（每句最多兩百字；`-l` 看全文）。之後就用 `cd`、`ls` 逛 `~/aos9/mnt/agents/tree/<公司>/<部門>/<員工>`；站在哪個員工的夾裡，`aos req . agent history ls` 看的就是它。

- 已經掛著時再貼，會印 `error: already up`，不用理。kernel 停了再起，掛載還在；WSL 重開過要再貼一次。卸掉：`P9FT_MNT=~/aos9/mnt/agents ~/repo/aos/proto9/tool/p9ft/p9ft.sh down`。
- **還沒有的**：部門（kernel）自己沒有對話可看，對它打 `agent history` 會回 `unknown call`；要看部門只能一個個看裡面的員工。以後新開的公司要自己在 `~/aos9/mnt/root/kernel/procs/` 加一個連結。
- 家裡試過（假家目錄）；在真的 WSL 上今晚沒掛過，12-09 那台掛過同一個工具。

## 出事的時候

- 搭的時候哪一步的輸出跟預期不同：停。把那一步的輸出存成一個檔，回家給家裡的窗口看；或在那台開一個體系外的 `claude`，請它照 01-setup 查。
- 畫面或狀態裡出現 `Not logged in · Please run /login`：那個帳號的登入過期了。開那間的畫面，打 `/login`。
- 全部停掉：`aos9-down`。那台原本就是停著的（12-11 他停的），停掉不會少任何東西。
- 回到 12-11 那一版：換版工具的 `back` 不認那一版（它沒有記自己裝自哪個 commit），用手動的三行。回去之後只會起舊的 `main`；`cmain`、`calt`、`user` 的東西都還在硬碟上。

```text
aos9-down
ln -sfn home-backup ~/aos9/home
env -u CLAUDE_CONFIG_DIR AOS9_CWD=$HOME/repo/aos aos9-up
```

- 再回到新版，也是三行（`home-20261214` 是 12-14 換版時 `ls -l ~/aos9` 看到的那個名字）：

```text
aos9-down
ln -sfn home-20261214 ~/aos9/home
env -u CLAUDE_CONFIG_DIR AOS9_CWD=$HOME/repo/aos aos9-up
```

這兩組各三行 12-13 在家裡的假家目錄照字跑過（回去、再回新版，六個 kernel 與成員都回來）。

## 沒有驗過的

- 沒有任何一步在真的 WSL 上跑過。那台上一次有人看是 12-11，用的是當時那一版。
- 所有終端機都關掉之後，WSL 會不會把背景的 kernel 一起收掉：不知道。收掉了就貼「每天」那一行（家裡模擬過全部行程被 `kill -9` 再起，都接得回來）。
- 那台舊的 `~/aos9/run/main` 是比 12-11 更早的版本建的；試做用 12-11 那版建的代替。
- 「把終端機接上畫面」（`eca open -a`）那一下沒法在試做裡做；試做只開了畫面、看畫面上的字。
- 那台的 Python、tmux、Claude Code 版本不知道。程式的語法 Python 3.8 以上都吃得下，另用到一個 3.9 才有的函式；家裡用 3.11、3.12 各跑過安裝測試（全過）與大套測試（「把 agent 關進盒子」那一節沒測成——我用的 3.11、3.12 裝在家目錄，盒子裡看不到；其餘全過。這兩間公司沒有用到那個功能）。
