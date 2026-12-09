線 p9-ns-probe-1209 的回報：這台公司 WSL2 不用 root 能怎麼做 namespace kernel（擋檔案為主，網路、行程順帶），全部實測在 `~/.aos/scratch/p9ns/`。

# p9-ns-probe-1209 回報（DONE）

← [eca-aos 工作室](../README.md)｜原話：`proto9/spec/aos-原話/第300段起.md` 第 300、301 段｜小腳本：[scripts/](scripts/)

12-09 15:24～15:40 實測。沒改 repo 裡任何程式、規範、安裝程式；`~/aos9` 沒碰；沒叫模型（只在隔離裡跑過 `claude --version`、`claude --help`）。

## 結論

- **這台做得到，不用 root。** `bwrap`（bubblewrap 0.9.0，不是 setuid，靠一般使用者能開 user namespace）、`unshare -Ur` 加 `-m -p -n -i -u` 全部能用；Landlock 也開著（核心 6.6，Landlock ABI 3）。
- **建議用 bwrap 做「全都看不到」**（第 301 段要的那種）：沒列的路徑在裡面就是 `No such file or directory`。Landlock 只能讓別處 `Permission denied`，做不到「看不到」，也擋不住連 unix socket；它比較適合以後的「唯讀、遮掉清單」那幾種。
- **原型照樣跑得動**：在 scratch 裝一份原型，起 kernel，用一個包一層 bwrap 的定義夾（`.exec` 先叫 `sbx.py` 再叫 alice 的 `.exec`）起 alice（假模型）：`state`、`agent ask`、`kernel procs`、`ls -l`、`kill`、工具呼叫都通；**kernel 底下的「看不到」kernel 再掛「看不到」的 alice（bwrap 裡再開 bwrap）也通**，從最外面隔兩層 `agent ask` 一樣回。
- **最大的三個坑：**
  1. **unix socket 是後門。** 隔離裡只要看得到上一層 kernel 的 `K/.sock`（就算是唯讀掛進去），就能 `aoscall K kernel exec …` 叫外面的 kernel 起一隻**沒被隔離**的 proc（實測成功）；tmux 的 socket 也一樣：看得到外面 tmux server 的 socket，就能 `tmux new-window` 在外面跑任何指令（實測寫到了清單外的檔）。`--unshare-net` 也擋不住，因為這種 socket 走的是檔案路徑。
  2. **停 proc 的訊號對不上。** kernel 收 proc 是對它的行程群組送 SIGTERM（kernel 第3條，給 5 秒）。bwrap 自己收到 SIGTERM 就直接死、不轉給裡面：加了 `--die-with-parent` 裡面的被立刻殺掉（沒有 5 秒可收尾）；沒加的話裡面的還在跑，kernel 卻已經以為它結束、拿掉它的 `.sock` 與 `state`。要在 bwrap 外面墊一小支轉訊號的程式，加 bwrap 的 `--as-pid-1`，才照常「收尾、回它自己的返回碼」（實測 exit 7 照傳回）。
  3. **清單漏了東西時錯誤訊息很難認。** 例如沒掛 `/lib64` 時是 `bwrap: execvp bash: No such file or directory`（bash 明明在）；原始碼夾的 `.exec` 是連到清單外的連結，也是 `execvp …/.exec: No such file or directory`；cwd 不在清單裡就**默默變成 `/`**。

## 逐題

標記：**〔實測〕** 是這次在這台跑過的；**〔查／推測〕** 是沒跑、照文件或經驗寫的。

### 1. 不用 root 能用哪些機制

| 機制 | 能不能用 | 實測的最小例子 |
|---|---|---|
| bwrap 0.9.0 | 〔實測〕能 | `bwrap --ro-bind / / --dev /dev --proc /proc --bind W W cmd` |
| unshare user ns | 〔實測〕能（裡面是 uid 0） | `unshare -Ur sh -c id` |
| unshare 掛載、行程、網路、IPC、主機名 | 〔實測〕能 | `unshare -Urmpnui --fork --mount-proc sh -c 'echo $$'` → `1`；`-n` 之後只剩 `lo`（DOWN） |
| Landlock | 〔實測〕能，ABI 3 | 自寫 `scripts/llrun.py`（ctypes 叫 syscall 444～446），見第 2 題 |
| `/etc/subuid` | 有 `guanyu:100000:65536`（`newuidmap` 在）| 沒用到 |
| firejail、slirp4netns、pasta、socat、nft、iptables、podman、docker | 〔實測〕都沒裝 | — |

`/proc/sys/user/max_user_namespaces` = 62961；`CONFIG_LSM` 第一個是 landlock；沒有 AppArmor 的 userns 限制檔。bwrap 起一次約 10 ms（10 次 0.095 秒）。

### 2. 擋檔案（重點：其餘看不到）

測的程式 `scripts/fsprobe.sh`：寫 w1、w2（指定的）、`other/`、`~`、`/tmp`，讀 `other/f.txt`、`~/.bashrc`、`/etc/hostname`。

**甲、其餘看不到（bwrap，建議）**〔實測〕

```sh
bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --symlink usr/sbin /sbin --ro-bind /etc /etc --dev /dev --proc /proc --dir /tmp --dir $HOME \
  --bind W1 W1 --bind W2 W2 --ro-bind 程式 程式 --remount-ro / --die-with-parent 程式
```

- 寫 w1、w2：成功（外面看得到檔）。
- 寫 `other/bad`：`No such file or directory`；寫 `~/bad`、`/tmp/bad`：`Read-only file system`。
- 讀 `other/f.txt`、`~/.bashrc`：`No such file or directory`；`ls ~` 是空的；`/etc/hostname` 讀得到（有掛 `/etc`）。
- **坑：沒加 `--remount-ro /` 時，寫 `~/bad`、`/tmp/bad` 會「成功」**，其實寫進 bwrap 自己的暫存根（記憶體裡），外面沒有、結束就沒了——程式以為寫成了。
- **坑：`--remount-ro /` 一定要放最後。** 放在某個 `--bind` 前面，bwrap 就起不來：`bwrap: Can't mkdir …/w1: Read-only file system`。

**乙、其餘唯讀（bwrap）**〔實測〕`bwrap --ro-bind / / --dev /dev --proc /proc --bind W1 W1 --bind W2 W2 …`：w1、w2 寫成功；別處都是 `Read-only file system`；別處都讀得到（含 `~/.bashrc`）。

**丙、Landlock**〔實測〕`scripts/llrun.py W1:W2 -- 程式`（只管寫）：別處寫入是 `Permission denied`，讀得到。`llrun.py --hide …`（連讀也管，另外放行 `/usr /etc /bin /lib /lib64 /proc /dev`）：別處讀也是 `Permission denied`、`ls ~` 是 `Permission denied`——**看得出「有東西但不給看」，不是看不到**。另外 Landlock 不需要 user namespace、不換掛載，程式看到的路徑跟外面一樣。

### 3. aos 自己的東西在隔離裡還能不能動

**unix socket（`scripts/sk.py`、`socktest.sh`、`socktest2.sh`）〔實測〕**

| 情況 | 結果 |
|---|---|
| 裡面（唯讀全看）連外面的 `.sock` | 通 |
| 外面連裡面 proc 開在自己根基（綁成可寫）的 `.sock` | 通 |
| 上兩種加 `--unshare-pid --unshare-net` | 都通（網路 namespace 不管走檔案路徑的 socket；裡面那隻 pid 是 2） |
| 「看不到」模式、外面的 `.sock` 沒列 | `No such file or directory` |
| 「看不到」模式、把那個 `.sock` 檔本身 `--ro-bind` 進去 | 通（唯讀掛載不擋 connect） |
| 同上，但外面的 server 重起（重建了 `.sock`） | **裡面變成 `Connection refused`**：綁住的是舊的那個檔 |
| 改綁 `.sock` 所在的**夾** | server 重起後照樣通 |
| Landlock：裡面連外面、外面連裡面 | 都通；在清單外**開** `.sock` 是 `Permission denied` |
| `--unshare-net` 裡連 127.0.0.1:22 / 1.1.1.1:443 | `Connection refused` / `Network is unreachable` |

**原型整隻跑在 bwrap 裡（`scripts/aostest.sh`、`aoskill.sh`、`aosnest.sh`）〔實測〕**：從 `git archive HEAD` 解出、裝到 `~/.aos/scratch/p9ns/h`，kernel 根在 `…/p9ns/k`，PATH 已拿掉 claude、codex、pi 所在的夾、清了 `AOS_*`。

- 三種：一般 alice、`src-ro-alice`（`sbx.py ro`：全唯讀、只有根基可寫、加 `--pid`）、`src-hide-alice`（`sbx.py hide`：看不到模式、加 `--pid`）。三種的 `exec` 都回 0（kernel 等 `.sock` 的 0.8 秒來得及），`aoscall X state` → `running`、`X agent ask hello` → `echo: hello`、`kernel procs <id> state` → `running`。
- `kernel kill src-ro-alice`：0.05 秒回 0；它的 log 最後是 `timer: stopped`、`kernel: stopped`、`agent: stopped`（照常收尾），kernel log `ended (exit 0), now stopped`。
- 對 `sbx.py` 那個 pid 送 `kill -9`：裡面的 alice 跟著死（`--die-with-parent`），kernel 記 `ended (exit -9), now stopped; took away 3 call entries it left`，沒留下行程。
- **kernel 記的 pid**：外層 kernel 記的是 `sbx.py` 的 pid（它在外面的 pid ns），`kill`、`kill -9`、`kernold` 看 `/proc/<pid>/environ` 的 `AOS_PROC_SELF` 都對得上。**裡面那層 kernel（在自己的 pid ns 裡）記的是 ns 裡的 pid（log 寫 `pid 14`）**：在 ns 裡自己用沒問題；但它停了再起是**新的 pid ns**，名冊裡的舊 pid 指的是另一批行程，從外面看名冊也對不到人。〔推測：kernold 的「舊的還活著嗎」在這種情況只能靠 `.sock` 有沒有人接那一半〕
- **停 proc 的訊號（`scripts/sigslow.py`、`sigfwd.py`，裡面的程式收到 SIGTERM 後要 2 秒收尾、以 exit 7 結束）**：
  - 照 kernel 現在的做法對行程群組送 SIGTERM、bwrap 加 `--die-with-parent`：bwrap 立刻 `-15` 結束，裡面**一行收尾都沒寫**就被殺。
  - 不加 `--die-with-parent`：裡面照樣收尾 2 秒（訊號從群組送到了），但 kernel 在 0.0 秒就看到 bwrap `-15` 結束；只送給 bwrap 那個 pid：裡面收不到，**變成孤兒一直跑**。
  - 加 `--new-session`：群組送不到裡面，裡面變孤兒。
  - 用 `--info-fd` 拿到裡面那隻的 pid、只送給它：加 `--unshare-pid` 時那隻是 bwrap 自己的 pid 1、不理 SIGTERM，等了 30.9 秒；**再加 `--as-pid-1`**：2.0 秒、bwrap 回 7（裡面的返回碼）。`sbx.py` 就是這樣做的：自己開新的行程群組起 bwrap、收到 SIGTERM 轉給裡面那隻、把返回碼傳回去。
  - 坑：`--as-pid-1` 時裡面的程式就是 pid 1，沒裝 SIGTERM 處理的程式會不理 SIGTERM（kernel 5 秒後才 SIGKILL）；pid 1 也要收殭屍。

### 4. Claude Code 這類 CLI 在隔離裡要什麼

**〔實測〕** `claude` 是一個自帶一切的 ELF 執行檔（`~/.local/bin/claude` 連到 `~/.local/share/claude/versions/2.1.340`）。只掛 `/usr`（加 `/bin /lib /lib64` 連結）與那一個檔、`--unshare-all`（沒網路、沒 HOME、沒 `/dev`、`/proc`）：`claude --version` → `2.1.340 (Claude Code)`、回 0；`--help` 也正常印。給它一個空的可寫 HOME，`--version` 不在裡面寫任何東西。**坑：只掛 `~/.local/bin/claude` 那個連結不夠，要掛它指到的檔（或整個 `~/.local/share/claude`）。**

**〔查／推測，沒實測〕真的開對話要的：**
- 可寫的設定夾（只看了名字，沒讀內容）：`~/.claude/`（設定、帳號憑證檔、各專案的對話紀錄 `projects`、`sessions`、`history.jsonl`、`file-history`、`shell-snapshots`、`plugins`、`skills`、`todos` 類、`cache`、`telemetry`、`daemon` 等）、`~/.claude.json`（全域狀態，會寫）、`~/.claude-alt/`（第二個帳號，`CLAUDE_CONFIG_DIR`）、`~/.cache/claude`、`~/.cache/claude-cli-nodejs`、`~/.local/state/claude/locks`、`~/.local/share/claude/versions`（自動更新會寫）、`/tmp/claude-<uid>/`（暫存）、工作的夾。**帳號憑證就在 `~/.claude` 裡**：要給它可寫，裡面的程式也就讀得到憑證。
- codex：`~/.nvm/versions/node/v24.19.0/bin/node` 與 `…/lib/node_modules/@openai/codex/`（`codex.js` 是 node 腳本），設定在 `~/.codex/`（裡面也有 `auth.json`、sqlite 等，會寫）。pi：`~/.local/bin/pi` 是 shell 腳本，連到 `~/.pi/agent/bin/pi`。
- 網路：要連模型的 API（Claude Code 是 `api.anthropic.com` 等，另有遙測、更新的網域）。
- **tmux（`scripts/tmuxtest.sh`，用 `sh -c 'echo hi; sleep 5'` 代替 CLI）〔實測〕：**
  - A. tmux server 在外面、窗格裡的指令包在 bwrap 裡：正常，窗格印得出 `hi from inside`。
  - B. server 起在隔離裡、`/tmp` 是隔離自己的：裡面 `tmux ls` 看得到，**外面 `error connecting to /tmp/tmux-1000/p9ns-b (No such file or directory)`——人接不上畫面**。
  - C. server 起在隔離裡、把 `/tmp/tmux-1000` 綁成可寫：外面 `tmux ls`、`capture-pane` 都通；從外面開 `new-window`，新窗格**也在隔離裡**（寫不到清單外的夾）；隔離結束 server 跟著沒了。
  - D. server 在外面、把 `/tmp/tmux-1000` 綁進隔離：**裡面 `tmux new-window` 在外面跑了指令，寫到了清單外的 `other/escaped`——等於逃出去。**
  - 所以 eca 的畫面要嘛整個 tmux server 起在隔離裡（C），要嘛 server 在外面但隔離裡完全看不到 tmux 的 socket（A 那樣由外面起）。

### 5. 之後做乙（網路）〔查／推測，沒做〕

`--unshare-net` 之後裡面只剩一個關著的 `lo`。常見的放行做法：
1. **代理走 unix socket**（不用 root，最常見）：外面跑一個 HTTP(S) 代理（只放行名單上的網域，看 CONNECT 的主機名），把它的 socket 掛進隔離；裡面用一個小轉接（socat 或幾行 python）在 `127.0.0.1:port` 收、轉到那個 socket，程式設 `HTTPS_PROXY`。Claude Code 自己的沙箱在 Linux 上就是 bwrap ＋這種做法。這台沒有 socat，要自己寫轉接。缺點：不聽 `HTTPS_PROXY` 的程式連不出去（等於擋掉，不會漏）。
2. **slirp4netns／pasta**（不用 root，要裝套件；這台沒裝）：給 netns 一張使用者空間的網卡，可以關掉連主機本身（`--disable-host-loopback`），但沒有網域白名單，要再配代理或防火牆。
3. **在自己的 netns 裡設防火牆**（user ns 裡是 root，可以在自己的 netns 用 nft／iptables；這台沒裝這兩支）：要先有一張通外面的網卡（2 的做法），規則只能看 IP，不好管網域。
4. **Landlock 網路規則**（ABI 4 起，核心 6.7+）只管 TCP 的 bind／connect 埠號；**這台核心 6.6、ABI 3，沒有**。
5. **seccomp** 擋 `socket`／`connect` 系統呼叫：可以「全擋」或「只准 unix socket」，做不到網域白名單。
6. 放行 aos 自己：unix socket 不受 `--unshare-net` 影響（第 3 題實測），所以 agent 跟 llm kernel、kernel 的往來照常；**要網路的是 llm kernel、真的 CLI**，可以讓 llm kernel 留在外面、agent 斷網。

### 6. 巢狀〔實測〕

- 純 bwrap 疊四層（每層 `--unshare-all --dev /dev --proc /proc --tmpfs /tmp`）：`4 levels ok`。每層都要自己的 `--proc /proc`，不然 `bwrap: open /proc/3/ns/ns failed`。
- **「看不到」模式裡再開 bwrap，裡面一定要有 `/tmp` 這個夾**（空的唯讀夾就行）：沒有時 `bwrap: Failed to mount tmpfs: No such file or directory`；`sbx.py` 加了 `--dir /tmp` 後通。
- 原型：外層 kernel 起「看不到」的 kernel（`src-hide-kernel`），它底下再起「看不到」的 alice：通，從最外面 `aoscall …/procs/src-hide-kernel-2/kernel/procs/src-hide-alice agent ask hi` → `echo: hi`；`kernel kill` 外層那隻：裡面的 alice `ended (exit 0), now sleeping`、`stopped (1 put to sleep)`，照 kernel 第34條。
- 「看不到」的 alice 當 kernel 起子 agent（一般的 `src/alice`）：子 agent **自動也在同一個隔離裡**（它是隔離裡的行程生的），ask 通。
- 裡面那層能看到的只會比外面少：外層沒列的，裡層列了也掛不進去。

### 7. 從全空開始，最少要列哪些

用 `hide` 模式一項項拿掉試（`scripts/aosmin.sh`、`aosmin2.sh`）。

**(a) 一個 shell 加 python3〔實測〕**
- 唯讀：`/usr`，加三個連結 `/bin → usr/bin`、`/lib → usr/lib`、`/lib64 → usr/lib64`。這樣 bash、`python3 -c 'import json,socket,subprocess,ssl'` 都行。
- 看情況加：`/dev`（沒有時 `/dev/null` 是 `FileNotFoundError`）、`/proc`（沒有時讀 `/proc` 失敗；`ps` 類要它）、`/etc`（沒有時 `id` 只印數字、沒有 DNS 設定、沒有 CA 憑證）。
- 要跑的腳本本身要列（沒列：`python3: can't open file '…': [Errno 2] No such file or directory`）。
- 可寫：只有指定的夾。

**(b) 原型：kernel 起一隻假模型的 alice〔實測〕**
- 唯讀：`/usr`（加上面三個連結）、`/dev`、`/proc`、`$AOS_HOME/lib`、`$AOS_HOME/src/alice`；要用工具再加 `$AOS_HOME/tool`。**`/etc` 不用，`K`（上一層 kernel 的根）不用，`/tmp` 不用**（但要在裡面再開 bwrap 就要有空的 `/tmp`）。
- 可寫：只有它的根基 `$AOS_PROC_SELF`（`K/kernel/procs/<id>`）。它當 kernel 起的子 agent 也住在這底下，不用另列。
- 漏了 `$AOS_HOME/lib`：`exec` 回 1，`ended at once (exit 1)`，log 只有 `bwrap: execvp …/src/alice/.exec: No such file or directory`（檔明明在，是它連過去的 `agent-src` 不在）。
- 漏了 `$AOS_HOME/tool`：起得來，ask 回 `tool results: error: no tool named "add"`；`agent status` 與 log 有 `warning: source tool skipped: …/tools/add: a link to nothing (../../../../tool/demo/add)`——**這個好認**（12-09 D2 加的警告剛好派上用場）。
- 注意：**清單不能從叫的人的 env 帶進去**——`aoscall K kernel exec` 時 proc 拿到的是 kernel 的 env，不是 aoscall 這邊的（實測 env 沒傳到）；清單要放在原始碼夾或 kernel 自己的設定裡。

**(c) claude、codex**：見第 4 題。`claude --version`/`--help` 只要 `/usr`（三個連結）＋那一個執行檔〔實測〕；開對話還要上面列的可寫設定夾、網路、`/tmp/claude-<uid>`、tmux 的安排〔沒實測〕。

**漏了東西時好不好認**：

| 漏的 | 看到的 | 好認嗎 |
|---|---|---|
| 執行檔本身 | `bwrap: execvp nosuch: No such file or directory` | 好認 |
| `/lib64` 連結（動態載入器） | `bwrap: execvp bash: No such file or directory` | **難**：bash 明明在 |
| 連結指到清單外 | `execvp …/.exec: No such file or directory` | **難**：檔明明在 |
| 程式要讀的檔 | 程式自己的 `No such file or directory` | 中等：跟「真的沒有」分不開 |
| cwd 不在清單 | **沒有錯誤，cwd 變成 `/`** | **最難** |
| 寫到沒列的地方（沒 `--remount-ro /`） | **沒有錯誤，寫進暫存、結束就沒了** | **最難** |
| 原始碼夾的工具連結 | `warning: source tool skipped: … a link to nothing` | 好認 |

## 設計 namespace kernel 時要使用者決定的事

1. **隔離裡看不看得到別的 aos socket。** 看得到上一層 kernel、兄弟 agent、llm kernel、tmux 的 socket，就能叫它們替自己做事，隔離就破了。例：底下的 agent 叫 `aoscall K kernel exec …` 起一隻不受限的 proc（實測成功）。要選：全看不到（只能用自己根基的），或只放幾個（例如 llm kernel），或 kernel 在中間轉、檢查過才放。
2. **清單放哪、誰能改。** 例：放在原始碼夾裡（`src/alice` 自己說要看什麼），還是 namespace kernel 自己的設定（kernel 說底下的都只准看什麼），還是 `exec` 時帶參數。從叫的人 env 帶不進去（實測）。也要決定被隔離的 agent 改得了自己的清單嗎（清單在它可寫的根基裡就改得了）。
3. **eca 的 tmux 畫面怎麼放。** 例：tmux server 起在隔離裡、把 `/tmp/tmux-<uid>` 綁進去（人接得上，從畫面開新窗格也在隔離裡），還是 server 在外面、隔離裡看不到它（實測 D：看得到就能逃）。
4. **要不要分開行程（pid namespace）。** 開了：底下看不到也打不到外面的行程，但 kernel 要墊一支轉訊號的程式、名冊裡的 pid 只在那一層有意義、停了再起就對不上。例：namespace kernel 自己被 `kill -9` 後再起，名冊寫 `pid 14`，那已經是別的行程。
5. **沒列的地方寫入時怎樣。** 例：Claude Code 想寫 `~/.claude.json`：讓它失敗（`Read-only file system`），還是給它一份只在隔離裡、結束就丟的暫存（程式以為寫成了），還是給它一個專屬的、留著的夾。
6. **給 CLI 可寫的設定夾＝讓它讀得到憑證。** 例：eca 在隔離裡跑 Claude Code，`~/.claude` 要可寫，裡面的帳號憑證檔它（與它跑的任何指令）都讀得到。要選：照給、給一份另外的設定夾（像 `~/.claude-alt` 那樣每隻一份）、或等網路那步用代理把憑證留在外面。
7. **網路（乙）先做到哪。** 例：先只讓 agent 斷網、llm kernel 留在外面替它連模型（unix socket 不受影響，實測）；還是連真的 CLI 也要白名單（要寫 unix socket 代理與轉接，這台沒 socat）。

## 留在 scratch 的東西（沒刪）

`~/.aos/scratch/p9ns/`：`repo/`（`git archive HEAD proto9` 解出）、`h/`（裝好的原型）、`k/`（scratch kernel 的根，已 `ctl stop`，名冊裡留著幾隻 stopped／sleeping）、`w1/ w2/ other/ outside/ root1/ fakehome/`、`src-ro-alice/ src-hide-alice/ src-hide-kernel/ src-min-alice/`（包一層 bwrap 的定義夾）、`min.list`、`kernel.pid`、`sig.out`、各小腳本（含沒抄過來的 `sigtest.py`，它的第一版用 `pgrep -f` 誤殺了自己的 shell，改過）。另有 `/tmp/tmux-1000/` 底下三個停掉的 tmux server 留下的 socket 檔 `p9ns-a`、`p9ns-c`、`p9ns-d`（沒刪）。自己起的行程都收乾淨了（`pgrep -af p9ns` 沒有）。

小腳本抄在 [scripts/](scripts/)，路徑寫死 `~/.aos/scratch/p9ns`；`sbx.py` 是這次用的 bwrap 包裝（模式 `ro`／`hide`、`--rw`、`--ro`、`--pid`、`--nonet`，轉 SIGTERM、傳回返回碼）。
