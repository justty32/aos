12-14 第一次在公司那台（WSL）把 `cmain`、`calt` 兩間公司搭起來的步驟：十節，每節一塊可以直接貼的指令和預期看到什麼。給董事長照做一次；做完就只是紀錄。

# 01 在公司那台搭起 cmain、calt

← [回入口](README.md)｜下一份：[02-handoff](02-handoff.md)｜出事的時候、沒有驗過的：[入口](README.md#出事的時候)

> **12-14 實況**：這十節這台沒照做，實際只起了 `root`（`conf/root.env`）、換版到 f5740b1；見 [03-1214實況](03-1214實況.md)。這頁留作 12-13 的交棒單。

你 12-13 說的（第 588 段）：「我明天要上班，會去公司，我想在公司WSL復刻這套aos公司體制。讓alt幫我準備好。」

每一塊指令 12-13 晚上都在家裡原樣跑過：一個假的家目錄，先做成公司那台 12-11 收工時的樣子，再照這頁從頭貼到尾，zsh、bash 各一遍。**沒有任何一步在真的 WSL 上跑過。** 哪一步看到的跟「預期」不一樣，就停在那一步，不要往下貼。

**先知道兩件事：**

1. 做完後 `~/aos9/run` 底下是 `cmain`、`calt`（兩間公司；各有保險 `eca-claude`、kernel `repo-aos`、它底下的窗口 `main`；帳號 `~/.claude`、`~/.claude-alt`）、`user`（你的信箱 `main`），**還有一個 `main`**：12-11 以前留下的 kernel，不是公司。起 kernel 的工具寫死每次都會起它，這次沒有改工具。
2. **公司制度你 12-14 從零另建**（第 613 段：「對了，公司制度這塊，明天我會從零開始另建一個」）。所以第 7 節（把家裡 12-12 的手冊取過來）**不做，除非你說要**；其他節是裝工具、起 kernel，不受影響。

## 0. 開一個 WSL 終端機，先貼這行

中途換了終端機，也先貼它再接著做（重開機過：第 2 節那一塊也重貼）。沒有輸出。

```sh
export AOS_HOME=~/aos9/home; export PATH=$AOS_HOME/bin:$PATH; X=24dc9fcc0c04; T=/tmp/aos9-016; S=$T/proto9/install/aos9-switch; C=~/aos9/conf; R=~/aos9/run; P=~/aos9/persist
```

`X` 是試做過的那一筆 commit（12-13 晚上修好的換版工具；夾名是你定的 `conf`）。工具與裝的版本都取自它，之後 push 進去什麼都不影響這一頁。

## 1. 拿 12-13 晚上 push 的東西

```sh
cd ~/repo/aos && git pull --ff-only && git log --oneline -1 && git cat-file -t $X
```

預期：一長串改過的檔，最後一行是 `commit`。出現 `Not possible to fast-forward`＝那台有沒推出去的改動，停。

## 2. 看現況（只看，不改）

```sh
ls -l ~/aos9 ~/aos9/run; mkdir -p $T && git -C ~/repo/aos archive $X proto9/install | tar -x -C $T && $S --repo ~/repo/aos --dry-run all --commit $X
```

預期（12-11 收工時的樣子）：`home -> home-20261211b`，另有 `home-20261211`；`run` 底下只有 `main`；最後一行是 `flip new would be done: … home -> home-20261214`。不一樣就停：`home` 指到別的名字、`run` 底下還有別的東西、已經有 `home-new` 或 `home-backup`（舊的 `home-backup` 換版時會被刪）、出現 `error:`。

## 3. 換到新版

`home-20261211b` 會改名成 `home-backup`；`home-20261211` 留在原地（工具只說一聲，不刪）。

```sh
env -u CLAUDE_CONFIG_DIR $S --repo ~/repo/aos all --commit $X --go
```

預期：`installed … home-new from commit …`，最後 `started … detached`。再貼下面這一塊（它會先等二十秒）：

```sh
sleep 20; tail -n 14 /tmp/aos9-switch/switch-*.log; ls -l ~/aos9
```

（12-14 下午起換版紀錄放 `/tmp/aos9-switch/`，第 659、660 段；用那之前的 commit 換版的話，紀錄在 `~/aos9/persist/company/switch/`。）

預期：有 `aos9-up: kernel main is up` 和 `== done`（在檔案清單上面）；`home -> home-20261214`，多了 `home-backup`。沒看到 `== done`：再貼一次這一塊；看到之前不要往下做。

## 4. 起三個 kernel

```sh
mkdir -p $C && : > $C/cmain.env && echo "CLAUDE_CONFIG_DIR=$HOME/.claude-alt" > $C/calt.env && : > $C/user.env && env -u CLAUDE_CONFIG_DIR AOS9_CWD=$HOME/repo/aos aos9-up
```

預期：`kernel main is up already`，然後 `kernel calt is up`、`kernel cmain is up`、`kernel user is up`，每個後面跟三行（`started the eca`、`its screen`、信任那個夾的提醒）。

## 5. 做五份成員範本，開兩個窗口的筆記檔

```sh
$S mark $C/cmain/repo-aos kernel && $S mark $C/cmain/main eca-claude $P/cmain/repo-aos/main/notes.md && $S mark $C/calt/repo-aos kernel && $S mark $C/calt/main eca-claude $P/calt/repo-aos/main/notes.md && $S mark $C/user/main human && $S templates
```

預期：五行 `wrote … .from`，五行 `made … (there was none)`。再貼：

```sh
mkdir -p $P/cmain/repo-aos/main $P/calt/repo-aos/main && echo "第一次開：先讀 ~/repo/aos/wf/ws/cmain/02-handoff.md，照它做，再把這份筆記改寫成你自己的現況。" > $P/cmain/repo-aos/main/notes.md && echo "第一次開：先讀 ~/repo/aos/wf/ws/calt/README.md 的交接，照它做，再把這份筆記改寫成你自己的現況。" > $P/calt/repo-aos/main/notes.md && ls -l $P/cmain/repo-aos/main $P/calt/repo-aos/main
```

預期：兩夾各有一個 `notes.md`。（窗口的筆記放 `~/aos9/persist`，不放 repo：你第 468 段。）

## 6. 掛上去

```sh
aos req $R/cmain kernel exec --cwd ~/repo/aos $C/cmain/repo-aos && aos req $R/cmain/kernel/procs/repo-aos kernel exec --cwd ~/repo/aos $C/cmain/main && aos req $R/calt kernel exec --cwd ~/repo/aos $C/calt/repo-aos && aos req $R/calt/kernel/procs/repo-aos kernel exec --cwd ~/repo/aos $C/calt/main && aos req $R/user kernel exec --cwd ~ $C/user/main && aos req $R/user kernel rm --kill eca-claude; aos9-status | sed -n '/^== tree/,/^== desks/p'
```

預期：五行（`repo-aos`、`main`、`repo-aos`、`main`、`main`），然後這棵樹：

```text
  calt          kernel  running
    eca-claude  eca     running  default  mail 0  screen closed
    repo-aos    kernel  running
      main      eca     running  default  mail 0  screen closed
  cmain         kernel  running
    eca-claude  eca     running  default  mail 0  screen closed
    repo-aos    kernel  running
      main      eca     running  default  mail 0  screen closed
  main          kernel  running
    eca-claude  eca     running  default  mail 0  screen closed
  user          kernel  running
    main        human   running           mail 0
```

（最後的 `kernel rm --kill eca-claude` 拿掉工具自動放進信箱那個 kernel 的 eca；家裡的 `user` 底下也沒有它。這一塊中途出錯就停，不要整塊重貼：已經掛上的會再掛一次。）

## 7. 公司手冊（不做，除非你說要）

這一塊是把家裡 12-12 14:51 那版手冊從 git 歷史取到這台；寫在第 613 段之前。跳過它，第 8 節起照做。

```sh
mkdir -p $P/company/handbook && git -C ~/repo/aos archive '27dfa4eef^:wf/company' README.md hats | tar -x -C $P/company/handbook && ls $P/company/handbook $P/company/handbook/hats
```

預期：`README.md`、`hats`，再來是 `hats` 裡的五個檔。

## 8. 開兩個窗口的畫面

「把終端機接上畫面」這一下沒法在家裡試（試做只開了畫面、看畫面上的字）。兩個終端機分頁各貼一行（第二個分頁先貼第 0 節那行）：

```text
aos exec ~/aos9/run/cmain/kernel/procs/repo-aos/kernel/procs/main/eca open -a
aos exec ~/aos9/run/calt/kernel/procs/repo-aos/kernel/procs/main/eca open -a
```

- 離開畫面但不關它：`Ctrl-]` 再按 `d`。
- 畫面停在 `Is this a project you created or one you trust?`：游標預設在 `No, exit`。**先按 ↓ 選到 `Yes, I trust this folder`，再按 Enter。** 別的第一次使用的問句（選顏色之類）照畫面答。
- 畫面要你登入：在畫面裡打 `/login`。
- 各打一句「嗨」。它會先讀自己的筆記，筆記帶它去讀交接。

## 9. 寄一封信試試

```sh
echo "連線測試：請用寄信工具回這封信，內文只寫 ok。" | aos req $R/user/kernel/procs/main agent mail send --to $R/cmain/kernel/procs/repo-aos/kernel/procs/main --status REQUEST 連線測試
```

預期：印出一個數字（信的編號）；cmain 的畫面會跳出這封信的通知。再貼下面這一塊（它會先等一分鐘）：

```sh
sleep 60; aos req $R/user/kernel/procs/main agent mail ls
```

預期：有一行 `in new DONE …/cmain/… Re: 連線測試`。還沒有：再貼一次。

**三樣都看到才算好**：第 6 節那棵樹；兩個窗口都回了你的「嗨」；第 9 節的回信。之後每天怎麼起、怎麼收：[入口「每天」](README.md#每天)。
