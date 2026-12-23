eca 關進 namespace 跑得起來，不用改程式：navbot 用的清單、六項逐一試過的結果、還開著的洞、套用與退回步驟、三處建議的小改。

# ns-eca-1223

← [12-23](../README.md)｜規範：[proc/ns](../../../../proto9/spec/proc/ns/readme.md)

在暫存樹用真的 haiku 試（目前的 main），兩份共用清單另用已安裝的程式跑過一遍。活樹沒碰。

## 清單

**一、只限量（先上的）**。`N` 是 navbot 的根，檔放 `N/kernel/ns.json`：

```json
{"fs": {"rest": "open", "hide": ["/run/user/1000/bus", "/run/user/1000/systemd"]}, "mem": "2G", "cpu": 2}
```

兩條 `hide` 不能省：llm 行有 `--eca-kernel` 時，`eca-run` 會請 systemd 替 CLI 另開一個 scope，在上限外面（量到 `MemoryMax=infinity`）。藏掉 bus 就開不成，CLI 留在 2G、2 顆的 scope 裡，名額照算，只是 eca-kernel 讀不到它的記憶體與 cpu（顯示 `-`）。

**二、連檔案一起關**：

```json
{"fs": {"rest": "hidden",
        "ro": ["/home/guanyu/.local/bin/claude", "/mnt/wsl/resolv.conf", "/home/guanyu/.gitconfig",
               "/home/guanyu/aos/run/root/kernel/srv/eca-kernel",
               "/home/guanyu/.claude-alt/settings.json", "/home/guanyu/.claude-alt/plugins", "/home/guanyu/.claude-alt/skills"],
        "rw": ["/home/guanyu/.claude-alt"]},
 "ps": "own", "mem": "2G", "cpu": 2}
```

cwd（`/home/guanyu/repo/navbot`）、自己的實例、暫存夾本來就給，不用列。`/mnt/wsl/resolv.conf` 是 `/etc/resolv.conf` 指到的檔，沿規範列進去；沒試過拿掉會怎樣。

## 六項

| # | 項目 | 結果 |
|---|---|---|
| 1 | 畫面 | 開得起來，`eca peek`、`agent ask`、信的通知都正常。清單二下 socket 在 `P/ns/tmp/tmux-1000/`，印出來的 `tmux -L …` 在外面連不到，改用 `tmux -S <完整路徑>`。路徑約 107 字為限，活樹這條 99 字；暫存樹那條 112 字被拒，改走短連結才連上 |
| 2 | 名額 | 清單二把 eca-kernel 的夾列唯讀就拿得到名額（`slot: held`），CLI 在上限內。箱子裡沒有 bus，`systemd-run` 失敗，`eca-run` 自己退回不開 scope |
| 3 | CLI 要的東西 | `claude` 程式、設定夾（可寫）、網路。git 可以 commit；`~/.ssh` 看不到，用 ssh 推不了 |
| 4 | `/mnt/c` 當 cwd | 他把工作夾搬到 ext4，這題取消。取消前跑過一次：讀寫、開畫面都正常 |
| 5 | 信、MCP、hook | aos 的 MCP 工具在；外面寄進來收得到；寄出去、回信都失敗（`no such folder`），因為看不到對方。要能寄給某隻，`ro` 加對方的 `agent/mail/.exec`、`agent/mail/meta.json`、`agent/mail/door` 三條，試過寄得到 |
| 6 | 上限 | `MemoryMax=2147483648`、`CPUQuotaPerSecUSec=2s`，CLI 在裡面 |

看不到的（在箱子裡逐條 `ls`）：`~/repo` 與 cwd 旁邊的夾、`~/aos/run`、`~/.ssh`、`~/.claude`、`/mnt/c`、別隻的實例、管它的 kernel、`/run/user/1000`。

**超過 2G**：系統殺最大的那個行程。一個 3 GiB 的程式：只有它死，CLI 與畫面都在。40 個 50 MB 的：`claude` 被殺，畫面關掉，agent 還在，自己在畫面外把同一輪重跑一次，又被殺（`claude exited 137`），之後 `idle`，那句話留著等下一句或 `agent ctl retry`。

## 還開著的

- **設定夾是共用的**：`~/.claude-alt` 可寫，裡面看得到這個帳號其他工作階段的對話（`projects` 34 夾、`history.jsonl`）與登入檔；`.claude.json` 可寫，裡面能登記 MCP 程式，外面用同一夾的 CLI 可能會去跑。要真的隔開，得給它自己的設定夾、他登入一次。空夾試過：CLI 起得來，只說 `Not logged in`。
- **網路開著**：看得到的都送得出去；本機的埠也連得到（試到 4000、445）。
- **eca-kernel 的 sock**：箱子裡 `ctl stop` 停得掉它（在暫存樹停過）。沒關之前本來就能；要堵就把那條拿掉，llm 行也拿掉 `--eca-kernel`，代價是不算名額。
- **從外面接畫面**：箱子裡的 tmux 能叫接上來的那端在外面跑指令（`detach-client -E`，試過成立）。`nsenter` 進箱子接，被系統拒絕。
- **`P/eca/.exec`、`P/meta.json` 它改得了**：對它用 `aos req`，不要 `aos exec`。

## 套用與退回

`N=/home/guanyu/aos/run/root/kernel/procs/navbot`

1. 清單寫到 `N/kernel/ns.json`。
2. `aos req $N kernel kill main`，再 `aos req $N kernel start main`（對話留著，試過）。
3. `aos req $N/kernel/procs/main eca open`。新夾第一次會問信不信任，預設停在 No：接上畫面按下、Enter。
4. 查：`aos req $N kernel ls -j` 有 `"ns"`；`cat /proc/<claude 的 pid>/cgroup` 是 `app.slice/run-….scope`。

退回：拿掉 `N/kernel/ns.json`（或換回清單一），再做第 2、3 步。

**kernel 自己關（`--ns`）**也可以，裡面怎麼改都放不寬。但 `--ns` 不能加到已有的 proc：`exec --name` 說名字已有，`rm` 只有 `--kill`（連歷史刪掉）。要先 `kernel rename` 舊的，再 `exec --name navbot --cwd /home/guanyu/repo/navbot --ns <清單檔>` 起新的、裡面重起 `main`，舊對話留在舊的那隻。清單檔要放在它寫不到的地方。

## 建議的小改（沒做，等換版後）

1. `proto9/lib/proc/ns/nsbwrap.py:140`：清單有 `mem` 或 `cpu` 時，`rest` 是 `open` 也蓋掉 bus。這樣只寫 `{"mem","cpu"}` 就管得到 CLI。
2. `proto9/lib/agent/eca/ecascreen.py:23`、`:40`：關著時印 `tmux -S <P/ns/tmp/…>`。
3. `proto9/lib/proc/ns/kernmailguard.py:15`：`eca/.exec` 比照 `agent/mail/.exec`，由 kernel 裝、裡面唯讀。
