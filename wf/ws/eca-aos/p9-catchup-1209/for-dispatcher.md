線 p9-catchup-1209（12-09 下午）給 eca-aos 的回報：待辦清單裡原型／安裝程式／工具包的小尾巴盤點與做掉，加上第 287 段加的兩項（`AOSCALL_PREFER` 改名、eca 畫面改開在自己的 tmux 伺服器）。

# p9-catchup-1209 回報

← [eca-aos 工作區](../README.md)｜清單來源：[原型下一輪-待辦清單](../原型下一輪-待辦清單.md)

**結論：DONE。** 任務書列的小項大多第十五輪（09:37～09:56）就做了（envproc 寫 running、llm kernel 相對路徑、peek 不帶 `agent: `、tooldef 的四句大部分、4.0 等條件）；這次做的是 tooldef 名字漏掉的兩處（`tools add --name`、`aos-mcp`）、`aos9-up --help`、`tests/shell.sh` 掛進 `run.sh`、使用者專區殘留的註解，加上第 287 段的兩項（`AOSCALL_PREFER` 改名、eca 畫面開在自己的 tmux 伺服器）；兩件實測照做、結果在下面。三套測試全綠，沒有偶發紅。commit 訊息開頭是「線 p9-catchup-1209」（一個 commit，連這份）。

## 逐項

| 項目 | 盤點結果 | commit |
|---|---|---|
| `tests/fixtures.sh` envproc 寫 `idle` → `running` | **早就做了**：fixtures 第 68～72 行已寫 `running`（第十五輪 A `9f5e63a42`）。測試 2.1 比的 `idle` 是 `agent/status`（agent 的忙閒，合法值），不是 `X/state` | — |
| `llm-kernel`：conf.json 的 `"llm"` 收相對路徑 | **早就做了**：`llm-kernel` 第 63、81 行 `conf_dir`，相對路徑照 conf.json 所在的夾算；`"key_file"` 也一樣（第十五輪 C `77748163c`，測試 20.10） | — |
| eca `peek status` 第一行拿掉 `agent: ` | **早就做了**：`agenteca.py` 的 `eca_peek` 第一行就是 agent 的狀態字（測試 19.10、第十五輪 C `77748163c`） | — |
| tooldef：name 只收英數 `_-`、1～64 字 | `aoslib.read_tooldef` **早就做了**（`77748163c`，測試 20.11）。**這次補了**兩處漏的：`agent tools add --name N` 的 N 沒檢查（它就是送給模型的名字）→ 不合回 2；`aos-mcp` 列工具時名字不合的那支不給出去、stderr 印一行 `aos-mcp: warning: …`（測試 23.1、23.2） | 本次 |
| tooldef：description 可以空 | **早就做了**（`read_tooldef` 只要求字串，測試 20.11） | — |
| tooldef：沒執行權的純文字檔不算工具 | **早就做了**（`read_tooldef` 走 `method()`，純文字檔回 `not executable`，測試 20.11） | — |
| tooldef：`X tooldef` 只讀 stdout | **早就做了**（`call_capture(..., stderr=DEVNULL)`，測試 20.11） | — |
| 測試 4.0 偶發紅 → 等條件 | **早就做了**：第十五輪 A（`9f5e63a42`，09:37）在 4.0 前加了 `waitfor '[ -S "$P4/.sock" ]'`；清單上記的那次紅是 09:1x，在這之前。這次兩輪全跑都綠 | — |
| `aos9-up --help` 多印兩行原始碼 | **這次做了**：`sed -n '2,16p'` 改 `'2,14p'`。`aos9-down` 檔頭這次多一行，同步改 `'2,8p'`；`install/test.sh` 加 2.28 兩項（兩支的 `--help` 最後一行是 `exit:`、沒有腳本本身的行） | 本次 |
| `tests/shell.sh` 掛進 `run.sh` | **這次做了**：新的第 23 節 `tests/23-catchup.sh` 用 bash 跑 `tests/shell.sh`，它的每一項加前綴 `23.3 shell.sh` 印出來、PASS／FAIL 算進總數，再加一項 23.4 看它有沒有跑完。它自己開 pty（`shell_pty.py`），**不需要終端機**，只需要 zsh；沒有 zsh 的機器它自己會把 zsh 那幾項記 FAIL（照它原本的寫法，沒改）。`shell.sh` 多收一個 `SHELL_SH_SCRATCH`，`run.sh` 讓它寫在自己的暫存夾裡；單獨跑照舊 | 本次 |
| 實測 ①：agent 停著時 `aoscall` 回 126 還是 127 | 見下面「兩件實測」 | — |
| 實測 ②：`aoscall` 介面裡 `agent ask` 不接 stdin 會不會卡 | 見下面「兩件實測」 | — |
| 使用者專區殘留 | 程式與整支檔第十五輪已刪（`29c704a36` 刪 `user-brain`、`aos-user`；安裝程式的 `--user-zone` 在 `1c4ebde72`）。**這次改了**只是說明的：`proclib.py` 檔頭、`run.sh` 檔頭、`tests/17-round13.sh`（檔頭與第 246 行）、`tests/18-round14.sh`（檔頭與第 26 行）、`tests/20-round15.sh` 第 52 行的註解、`README.md` 檔案表兩格、`install/README.md` 一句。要刪的清單見下面 | 本次 |
| 加項一：`AOS_CALL_PREFER` → `AOSCALL_PREFER` | **這次做了**：`aoscall-shell.zsh`（檔頭與三處）、`tests/shell.sh`（3.2）、`proto9/tool/README.md`；「不要 export」那句改成「可以 `export`，名字不帶 `AOS_`，測試照跑」；舊名不認、不留相容。`agent-1207/README.md` 原本沒提這個名字，只在新加的「12-09 補」那段寫了改名 | 本次 |
| 加項二：eca 畫面開在 aos 自己的 tmux 伺服器 | **這次做了**，細節見下面「加項二」 | 本次 |

## 三套測試（都在 `git archive HEAD proto9` 的複本上、再蓋上工作樹改過的檔，暫存在 `~/.aos/scratch/p9-catchup-1209/`）

| 套 | 開工前（HEAD `82cb28e71`） | 改完（第一次） | 改完（交件前最後一次） |
|---|---|---|---|
| `proto9/experiments/agent-1207/run.sh` | 1536 PASS／0 FAIL（222 秒） | 1573／0（228 秒） | 1573／0（225 秒） |
| `proto9/install/test.sh` | 108／0 | 112／0 | 112／0 |
| `proto9/tool/test.sh` | 113／0 | 113／0 | 113／0 |

多出來的：run.sh 多 37 項（21.1 兩項：`eca open` 名字前一行是接法、畫面在自己的伺服器上不在預設那台；第 23 節 35 項：23.1 五項、23.2 兩項、`shell.sh` 27 項、23.4 一項）；install 多 4 項（2.28 兩項、6.1b、6.17b）。偶發紅：兩次都沒有。

為了讓暫存夾落在本線的夾，`run.sh` 加了 `RUN_SH_SCRATCH`、`install/test.sh` 加了 `INSTALL_TEST_SCRATCH`（不設照舊）。

## 兩件實測（乾淨複本、自己起的 kernel，跑完自己收）

**① agent 停著時 `aoscall` 回什麼**：看怎麼停的，而且**不是每個呼叫都失敗**——

| agent 怎麼停的 | `X agent say hi`、`X agent ask hi` | `X agent status` | `X state` |
|---|---|---|---|
| `kernel sleep`（好好停，`.sock` 收掉） | **127**（nothing to call） | 0，印留下的檔 `stopping` | 0，印 `stopping` |
| `kernel kill`（SIGTERM，exit -15） | **127** | 0，印留下的 `idle` | 0，印 **`running`**（舊檔） |
| agent 被 `kill -9`、kernel 還在（kernel 收掉了 `.sock`） | **127** | 0，印 `idle` | 0，印 `running` |
| 整台 `kill -9`（kernel 與 agent 一起，`.sock` 留著） | **126**（cannot connect） | 126 | 126 |
| kernel 收到 SIGTERM 正常停（它的 proc 被 sleep） | **127** | 0，印 `idle` | 0，印 `running` |

所以「退 126 就是 kernel 沒在跑」只在「直接斷電、`.sock` 還留著」時成立；一般停法是 127。另外兩件值得記：(a) 停著的 agent 叫 `X agent status`、`X state` **回 0、印的是停之前留下的檔**（找法照基礎通用規範・呼叫第4條：叫不動就印可讀檔），被 kill 的還印 `running`；(b) `kernel kill`、kernel 停時收的 agent 是被 SIGTERM 直接結束（exit -15），沒寫 `stopping`。條文沒說 proc 死了之後 `X/state` 該怎樣，所以不算違規，記在「對不上／拿不準」。

**② `aoscall` 介面裡打 `agent ask hi`（stdin 是終端機）會不會卡**：**不會**。在介面裡（`shell_pty.py` 開的 pty、目標是跑著的 alice）打 `agent ask hi > 檔`，0.18 秒回 `echo: hi`、返回碼 0，不用按 Ctrl-D。（原因：agent 拿到話就答，`aoscall` 答完就 `os._exit`，不等送 stdin 的那條執行緒。）沒驗的：答的那段時間裡打的字會不會被那條執行緒吃掉。

## 加項二：eca 的畫面開在自己的 tmux 伺服器（第 287 段，選甲）

**伺服器怎麼取名**：一個畫面一台，伺服器的名字＝畫面的名字＝`aos-eca-<agent 根基路徑的 sha1 前 10 碼>`（跟原本的 session 名一樣），用 `tmux -L <名字>`。socket 在 `$TMUX_TMPDIR/tmux-<uid>/<名字>`（沒設 `TMUX_TMPDIR` 就是 `/tmp/tmux-<uid>/<名字>`，很短，碰不到 107 字的上限）。

- 為什麼一個畫面一台、不是一個安裝或一個 kernel 一台：agent 只知道自己的根基，算得出名字；不同樹、不同複本的根基不同，名字就不同，某一棵的 `aos9-down` 收不到別棵的；下屬 eca（掛在 eca 底下的）也各自一台，`aos9-down` 往下找得到。
- 測試（`run.sh`、`install/test.sh`、`eca.sh`）都把 `TMUX_TMPDIR` 指到自己的暫存夾，所以連 socket 都跟使用者的分開。

**叫 tmux 的地方全部經同一處**：`ecalib.tmux_argv(root)`（`['tmux', '-L', 名字]`）與 `ecalib.attach_cmd(root)`（`tmux -L 名字 attach -t 名字`）；`agenteca.py`（開、關、有沒有開著、列 pane）、`eca-llm` 與 `ecaa2a.py`（經 `ecalib.screen_open` 問畫面還在不在）、`aos9-down`、`eca.sh` 都改成走 `-L`。

**`eca open` 的 stdout 現在**：

```
attach: tmux -L aos-eca-0123456789 attach -t aos-eca-0123456789
aos-eca-0123456789
```

**最後一行的意思沒變（仍是畫面的名字）**，前一行多了接法。`peek status` 的 screen 行是 `screen: open (tmux -L aos-eca-… attach -t aos-eca-…)`。`open -a` 經 socket 來的回 2，訊息裡的接法也是這一行。`aos9-up` 第一次起 eca 時多印一行接法（續做後改成 `aos9-up: its screen: aoscall <X> eca open -a`，見文末）。

**人怎麼接上**：把 `attach:` 後面那段整行貼上：`tmux -L aos-eca-… attach -t aos-eca-…`。（`tmux -L aos-eca-… attach` 也行，那台上只有一個 session。）

**`aos9-down`**：對每個 kernel 底下每個 proc 根基算出名字，那台還在就列出 pane 的行程、`tmux -L 名字 kill-server` 整台收掉、等 pane 裡的 CLI 結束；印 `aos9-down: closed the screen <名字> (and its tmux server, tmux -L <名字>)`。預設伺服器（使用者平常那台）完全不碰——測試 6.17b 在同一個 `TMUX_TMPDIR` 裡先起一台「使用者的」預設伺服器，`aos9-down` 後它還在、畫面那台不在了。

**另一條線要照這個改 eca 第1條**：現在寫「stdout最後一行爲畫面的名字xxx，用 tmux attach -t xxx 接上」。照實作，「用 `tmux attach -t xxx` 接上」這半句已經不成立（預設伺服器上沒有那個 session），要改成像「用 `tmux -L xxx attach -t xxx` 接上（畫面開在名爲xxx的一台自己的tmux伺服器上）」；第29行「畫面開著＝…（tmux裡有xxx）」也要說是 `tmux -L xxx` 那台。最後一行仍是名字，不用改。

## 實作跟條文對不上、或拿不準的（規範檔一字沒動）

1. **eca 第1條**：見上一節；實作改了接法，條文要跟（另一條線做）。第29行同。
2. **aos-mcp 第2條**「每支照 tooldef 的 name、description、inputSchema 給出去」：現在名字不合 tooldef 第1條的那支不給出去（只印 warning）。agent 這邊已經擋住不合的名字，正常走不到；條文沒寫「不合的怎麼辦」，要不要補一句由規範那邊看。
3. **agent 第18條的 `tools add --name N`**（`agent/02-llm-tools.md` 第28行）：條文沒說 N 要守 tooldef 第1條。實作照待辦清單（第 250 段推薦）擋了，回 2；條文要不要補一句由規範那邊看。
4. **停掉的 proc 的 `X/state`**：被 `kernel kill`／kernel 停時收掉的 agent 留下 `running`，`X state` 回 0 印 `running`（實測 ①）。proc 第2條只說「內容即爲目前的狀態」，沒說死了之後誰清；kernel 規範也沒說 kernel 要不要改寫它。這是條文沒蓋到的洞，不是這次改的範圍。
5. 其他幾項（proc state、llm kernel 第1條、eca 第4條、tooldef 第1、2條）對過，實作跟條文一致。

## 使用者專區：要刪的（只列不刪，刪要使用者當場說）

- 整支檔：**沒有**（`user-brain`、`aos-user` 第十五輪已刪）。
- 整段測試，都是「確認它已經不在」的反向測試，留著無害，要不要刪請使用者說：
  - `proto9/install/test.sh` 的 **1.6**（`install --user-zone` 回 2、不建夾，第 44～45 行）。
  - `proto9/install/test.sh` 的 **2.3b**（裝出來沒有 `bin/user-brain`、`bin/aos-user`，第 53 行）。
  - `proto9/install/README.md` 第 81 行說明測試時提到「`--user-zone` 回 2」，跟著 1.6 一起去留。
- 只剩歷史紀錄裡提到的（`agent-1207/README.md` 開頭幾段各輪結論、`docs/各輪紀錄.md`、`install/README.md` 第 7 行的各輪經過）：是「那一輪做了什麼」的紀錄，沒動。

## 替使用者做的決定

- tmux 伺服器：**一個畫面一台、`-L` 取名＝畫面名**（理由見加項二）。
- `eca open` 在名字**前一行**加 `attach: …`，最後一行不動。
- `tools add --name` 不合時回 **2**（用法錯，同 `not_absolute`），不是 1。
- `tests/shell.sh` 在沒有 zsh 的機器照它原本的寫法記 FAIL（沒改成 SKIP）。
- 測試腳本加 `RUN_SH_SCRATCH`／`INSTALL_TEST_SCRATCH`／`SHELL_SH_SCRATCH` 三個可選的暫存夾設定。

## 要使用者點頭或知道的

- ~~已經在 tmux 裡的人接畫面要自己加 `TMUX=`~~：第 288、289 段已處理（`eca open -a` 自動畫中畫、前綴鍵 Ctrl-a），見文末續做。
- **換版時**：`~/aos9` 現在跑的 eca 畫面開在他平常那台預設伺服器上；新版只看 `tmux -L` 那台，**換版前要先用舊版 `eca close` 或 `aos9-down`**，不然新版看不到舊畫面（當成沒開，eca-llm 會直接起 CLI，跟舊畫面的對話撞）。
- `aos9-down` 只收它找得到根基的畫面（`$AOS9_RUN/<kernel>` 底下的）；agent 的夾被刪掉之後還開著的畫面伺服器它找不到。
- tmux 收掉伺服器後 socket 檔有時留在 `$TMUX_TMPDIR/tmux-<uid>/`（已經沒有伺服器），無害。

## 留著的坑

- `eca.sh`（真的 CLI，花額度）沒跑；畫面這次改動在 `run.sh` 第 20、21 節用假的 `claude` 測過、`install/test.sh` 6.17b 測了 `aos9-down`。真的 Claude Code 在 `-L` 伺服器裡的樣子沒驗。
- 改到的程式檔都在 300 行內（`agenteca.py` 249、`ecalib.py` 231、`aos-mcp` 200、`agenttools.py` 239、`install/test.sh` 279、新的 `tests/23-catchup.sh` 37）。`aoslib.py`（974）、`llm-kernel`（710）這次沒碰。
- `install/guide/aos9-使用指南.html`（別線的）還寫 `tmux attach -t`，要那條線跟著改；`wf/ws/eca-aos/notes.md` 與 `p9-aoscall-shell/` 的回報還寫舊名 `AOS_CALL_PREFER`（不在領地，沒動）。
- 待辦清單裡這次確認「已做」的幾項（envproc、llm 相對路徑、peek 前綴、tooldef、4.0、iface-check 預設 3 秒），頂層可以從清單劃掉。

## 續做（第 288～290 段，14:06～14:13 的三則）

第 288 段三題照推薦；第 289 段要 `eca open -a` 真的能接上；第 290 段 `aos9-attach` 不要了。最後做成的樣子：

**一、tmux 伺服器**：維持一個畫面一台（`tmux -L <畫面名>`），沒改。

**二、`aos9-attach`：沒交、沒留在 repo。** 寫好過（含 `install/test-attach.sh` 測試），第 290 段後兩支都**搬到 `~/.aos/scratch/p9-catchup-1209/dropped/`**（沒進過 git，repo 裡沒有了）；`aos9-up`、`install`、`install/test.sh`、`install/README.md` 裡提到它的字都拿掉了。它的接畫面邏輯留下來，只給 `eca open -a` 用（`ecalib.attach`）。

**三、`eca open -a`（與 `--attach`）真的接上：機制**

1. **呼叫端怎麼知道要接**：`aoscall` 自己認這一種呼叫——`aoscall X eca open -a`（也認 `X/eca open -a`、`X/eca/open -a`，`-a` 或 `--attach`，後面不能再有別的字），而且 **stdin 與 stdout 都是終端機**。在 `aoscall` 介面裡打 `eca open -a` 會被轉成 `aoscall $PWD eca open -a`，走同一條。
2. **接哪一台哪個 session**：`aoscall` 把 `-a` 拿掉，照常叫 `X eca open`（沒開就開、開著不重開），把它的 stdout 原樣印出；返回 0 時取**最後一行（畫面名 `aos-eca-…`，eca 第1條）**，接 `tmux -L <畫面名>` 那台上的 session `<畫面名>`：`exec tmux -L <名> attach -t =<名>`。人在 tmux 裡（`$TMUX` 有值）就清掉 `TMUX` 再接（畫中畫）。接之前對那台再設一次前綴鍵，印一行 `attaching to <名>; detach: Ctrl-a d`（tmux 裡是 `attaching to <名>, nested in your tmux; detach: Ctrl-a d`）。這段是 `ecalib.attach(name)`，只此一份。
3. **返回碼是誰的**：`eca open` 失敗時是它的（例如 CLI 不在 PATH 回 1），不接；接上之後是 `tmux attach` 的（detach 後 0）；最後一行不是畫面名回 1（不接）。
4. **不是終端機時**（腳本、管線、`< /dev/null`、別的 agent 經 `aoscall` 或 `.sock`、`.in/.out` 叫）：`-a` 照原樣送到 agent，agent 回 **2**，一行英文：`open -a attaches only from a terminal: "aoscall <root> eca open -a" run on one does it (the caller attaches, not the agent); nothing opened. Open it with "eca open", then run "tmux -L <名> attach -t <名>"`。**這時畫面不開**（我定的：照舊的行為，叫的人沒說要開；要開就打 `eca open`）。
5. 沒有發明通用的「叫呼叫端跑指令」：`aoscall` 只認這一種呼叫，接的只有 eca 畫面。

**規範線要照改的（eca 第1條）**：現在寫「-a／--attach：開完直接接上（只有自己執行時能用）」。照實作可改成像：「-a／--attach：開完把叫的人的終端機接上畫面。接上是呼叫端做的事（agent 那邊沒有終端機）：呼叫端在終端機上時，照常叫 open（不帶 -a），拿 stdout 最後一行的名字接上；不在終端機上時把 -a 照送，agent 回非0、stdout 說只有終端機上能接，畫面不開。」另外接法那半句要改成 `tmux -L xxx attach -t xxx`（上一節已報）。

**前綴鍵怎麼設的**：`eca open` 開好畫面後對那台下 `set-option -g prefix C-a ; set-option -g prefix2 None ; unbind-key C-b ; bind-key C-a send-prefix ; set-option -g status-right " detach: Ctrl-a d "`（`ecalib.SCREEN_KEYS`；失敗只記 warning，不擋開畫面）。所以手貼 `tmux -L … attach` 也是 Ctrl-a，狀態列右邊看得到 `detach: Ctrl-a d`。那台是畫面自己的，`-g` 不會動到別台。`ecalib.attach` 接之前再設一次（給 12-09 下午以前開的畫面）。要送一個 Ctrl-a 給裡面的 CLI 按 Ctrl-a 兩次。

**`aos9-up` 印的接法**：改印能直接貼的一行 `aos9-up: its screen: aoscall <X> eca open -a`（挑它：一行就開好、接上，不用先 open 再貼 tmux）。`eca open`、`peek status` 照舊印 `tmux -L …`。

**三套數字（續做後，交件前最後一次，乾淨複本）**：`run.sh` 1583 PASS／0 FAIL（231 秒；比上一次交件的 1573 多 21.1 前綴 1 項、第 24 節 9 項）；`install/test.sh` 110／0（少了 1.6、2.3b）；`tool/test.sh` 113／0。沒有偶發紅。

**四、使用者專區的測試**：刪了 `install/test.sh` 的 1.6、2.3b 兩段，與 `install/README.md` 講 `--user-zone` 回 2 的那半句。安裝程式裡沒有專門給 `--user-zone` 的分支（本來就走一般的用法錯，回 2），沒得拿。

**測試**：`run.sh` 新的第 24 節 `tests/24-attach.sh`（一隻 eca、llm 是 `eca-llm claude`、畫面是 `tmux -L <名>` 上的假 session，不起 CLI）：不是終端機回 2、畫面沒開（24.1，`-a` 與 `--attach`）；**tmux 外**在自己開的 pty 裡 `aoscall X eca open -a`，接上、前綴 C-a、印了 eca open 的行（名字最後）與 `attaching to …; detach: Ctrl-a d`、送 Ctrl-a d 後回 0 且畫面還在（24.2～24.4）；**tmux 裡**在 run.sh 自己那台預設伺服器的 pane 裡跑，畫中畫接上、印 `nested in your tmux`、Ctrl-a d 後回 0（24.5、24.6）；**`aoscall` 介面裡**（`tests/shell_pty.py`，cwd＝X）打 `eca open -a`、Ctrl-a d 回到殼、`$?`＝0（24.7）。真的 `eca open` 設前綴這件在 21.1（假的 `claude`）。19.11 改看新的那行字。

**留著的坑（續做）**
- 「畫面沒開時 `eca open -a` 開了再接」只在 21 節的假 `claude` 驗過開、24 節驗過接，兩段沒在同一個測試裡連著跑（24 節不起 CLI）；真的 Claude Code 沒驗（`eca.sh` 沒跑）。
- Ctrl-a 在 Claude Code／殼裡是「回行首」，現在要按 Ctrl-a Ctrl-a。
- 伺服器讀使用者的 `~/.tmux.conf`；我們的設定蓋在它後面，所以他 conf 若把 `d` 改綁別的，detach 就不是 `Ctrl-a d`。
- `aoscall` 只認 `-a` 是最後一個字的寫法（`eca open -a`）；`eca open -a 別的` 照舊送去、由 agent 回用法錯。
