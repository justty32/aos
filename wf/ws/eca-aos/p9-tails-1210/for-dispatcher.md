線 p9-tails-1210（12-10 上午）給 eca-aos 的回報：proto9 原型三件尾巴（aos9-down 後的 tmux 伺服器、aoscall 的兩個尾巴、eca open -a 在 d 版被拒）查與做的結果。

# p9-tails-1210 回報

← [eca-aos 工作區](../README.md)｜來源：[原型下一輪-待辦清單](../原型下一輪-待辦清單.md)、`wf/progress.json` 的 `proto9-next`

## 結論（DONE；兩筆 commit：第一筆是第 1～3 件，只加測試；第二筆是加派的第 4 件，改了 llm kernel）

0. **加派的第 4 件（第 343 段）**：llm kernel 正常停的時候會拿掉自己的 `L/llm/status` 了，測試是 17.13、17.15。其他領域也看過，沒有同樣的毛病。`L/llm/models`、`presets` 拿不準，只列出來沒改。細節見下面「第 4 件」。

1. **`aos9-down` 之後 tmux 伺服器還留著：HEAD 已經不會留**，程式不用改。這是 12-09 那時的毛病：eca 的畫面開在使用者平常那台預設 tmux 伺服器上，`aos9-down` 只能關 session、不能整台關。12-09 下午已經修掉了：`af2d0e871` 讓每個畫面自己一台伺服器（`tmux -L aos-eca-…`），`8cdfdbd4b` 讓 eca 一停就把那台整台收掉，`aos9-down` 再收沒被收掉的。他裝著的 `home-20261209d` 早於這兩筆，所以他那邊還是舊樣子：現在使用者那個畫面 `aos-eca-107aa3c2f0` 開在預設伺服器上，伺服器的行程就是那個 eca 起的（`ps` 看到的命令列是 `tmux new-session -d -s aos-eca-107aa3c2f0 …`；只看了 `ps`，沒對那台 tmux 下任何指令）。換成 e 版以後的任何一版就好。這次只補了一項測試：`install/test.sh` 6.17d 直接看伺服器的**行程**有沒有結束，不只看 session 還在不在。
2. **`aoscall` 的兩個尾巴：兩件都不用改程式。** `AOS_CALL_PREFER` 12-09 已經改名 `AOSCALL_PREFER`（`af2d0e871`，第 287 段），規範 aoscall介面第6條也是這個名字。沒在跑的 agent 補不出子指令是洞 204，規範第5條寫明現在就該這樣；使用者第 298 段說「先放著，踩到坑再說」，`p9-holes-1210` 也已經把它列成第 33 題、放在丙（建議不問）。我把實測補進下面的題目，沒有另外開題。
3. **`eca open -a`：HEAD 的程式、安裝指南、規範三處說法一致，人從殼打帶 `-a` 的那行行得通。** 會吃到那句錯誤，是因為 `~/aos9/home` 還指著 `home-20261209d`，這一版還沒有這個功能（e、f、g、h 都有）。昨天交接寫的是「**換版後**打帶 `-a` 的」，所以交接也沒寫錯。真正沒跟上的只有 `proto9/install/README.md` 第 107 行一處，還寫著 `tmux attach -t <名字>`。照任務書，這次沒改。

三套測試，都在乾淨複本跑、PATH 已拿掉真的 CLI、`AOS_*` 已清：

| 套 | 開工前（HEAD `499453fd9`） | 第一筆交件前（HEAD `63d1d0f38`＋6.17d） | 第二筆交件前（再加 llm kernel 那件） |
|---|---|---|---|
| `proto9/experiments/agent-1207/run.sh` | 1844／0 | 1844／0 | 1847／0（多 17.13 兩項、17.15 一項） |
| `proto9/install/test.sh` | 136／0 | 137／0（多 6.17d） | 137／0 |
| `proto9/tool/test.sh` | 113／0 | 113／0 | 113／0 |

## 第 1 件：tmux 伺服器

**照時間排的經過**
- 12-09 上午（洞 171，`thinking/2026-12/09/洞170起-第6步.md`）：如果這台機器還沒有任何 tmux，第一個 `eca open` 就會把**預設**伺服器起起來，伺服器的命令列帶著 agent 的路徑。之後使用者在同一台開了自己的 session，`aos9-down` 關掉 aos 的 session 後伺服器還在，因為上面還有使用者的 session。第 282 段他說要找時間做。
- 第 287 段選甲（畫面改開在 aos 自己的伺服器，`aos9-down` 整台收掉），第 288 段選一個畫面一台。程式是 `af2d0e871`：`ecalib.tmux_argv` 產生 `tmux -L <畫面名>`，`aos9-down` 對每一台下 `kill-server`。
- 第 294 段要 eca 一停畫面就跟著關，程式是 `8cdfdbd4b`：`agenteca.screen_shut` 用 `kill-server` 把整台收掉，`ctl stop`、`kernel kill`、kernel 停，這三種停法都會走到這裡。`aos9-down` 只留一段收尾的保險。

**HEAD 現在誰負責收**：主要是 eca 自己（停的時候在一條執行緒裡 `kill-server`，接著等 CLI 結束）；`aos9-down` 收剩下的（eca 被 kill -9、或者根本沒在跑時，畫面還開著）。程式裡叫 tmux 的地方都經 `-L`：我把 `agenteca.py`、`ecalib.py`、`aos9-down` 都 grep 過一遍，沒有一處會碰到預設伺服器。

**實測**（自己裝一份 HEAD 到 `~/.aos/scratch/tl1210/e/`，用一支只會 `sleep` 的假 `claude`，`TMUX_TMPDIR` 指到自己的夾）：
| 情況 | `aos9-down` 的結果 | 畫面那台伺服器的行程 |
|---|---|---|
| 正常：`aos9-up` → `eca open` → `aos9-down` | 0，印 `the screen … closed with its eca` | 結束了 |
| 先 `kill -9` eca，再 `aos9-down` | 0，印 `closed a screen left over: …` | 結束了 |
| 先 `kill -9` 整個 kernel 行程群組，再 `aos9-down` | 1（見下面「順手看到的」） | 結束了 |

三種情況下 socket **檔**都留在 `$TMUX_TMPDIR/tmux-<uid>/`，第 316 段說過不清，所以沒動。

**加的測試**（`proto9/install/test.sh`，293 行變 296 行）：替身畫面那台再多開一個 session（兩個 session 也得整台收掉）；`aos9-down` 之前記下兩台伺服器的 pid（`tmux -L … display-message -p '#{pid}'`）；新的 **6.17d** 看這兩個行程有沒有在 5 秒內結束。我做過一次反向檢查：把 `aos9-down` 的 `kill-server` 改成只關 session，6.17d 照樣綠，因為 `aos9-down` 還會把畫面裡的程式一個個 TERM／KILL 掉，畫面空了伺服器自己就會結束。所以 6.17d 守的是「最後伺服器行程真的不在」這個結果，守不住收的方法。只有 `aos9-down` 完全不收剩下的畫面時，它才會跟 6.17c 一起紅。

**換版時要記得**（HANDOFF 已經寫了，這裡再提一次）：他現在的畫面在預設伺服器上，新版的 `aos9-down` 不認得它。所以換版一定要先用 **d 版的** `aos9-down`。d 版只關 session：預設伺服器上沒有他自己的 session 時，伺服器會跟著結束；有的話伺服器會留著，那台本來就是他的。

## 第 2 件：aoscall 的尾巴

| 尾巴 | 當初寫下的期望 | 現在的行為 | 規範 | 做了什麼 |
|---|---|---|---|---|
| `AOS_CALL_PREFER` 帶 `AOS_` 前綴（12-09 13:30 待辦清單） | 改一個不撞 `AOS_` 的名字（第 287 段甲） | 已經叫 `AOSCALL_PREFER`，舊名不認；export 了測試照樣跑（`af2d0e871`；run.sh 23.3 的 `shell.sh 3.2` 綠） | aoscall介面第6條就寫 `AOSCALL_PREFER` | 沒動。安裝指南最上面「還沒重裝時」那個摺疊段還提到舊名 `AOS_CALL_PREFER`，那段講的是他裝著的 d 版，內容是對的；換版之後那段可以整段拿掉 |
| 沒在跑的 agent 補不出子指令（洞 204） | 「要補得改 agent 規範」 | 跟規範第5條一致：補全只看照呼叫第4條找得到的名字，加上 `.sock` 回的用法。實測一隻停著的 eca：第一個字只補得出 `log meta.json`（連 `agent` 都沒有），`agent` 後面只補得出 `mail meta.json save.json`；在介面裡打 `agent say hi` 吃到 zsh 的「command not found」（127），不是「沒在跑」 | 第5條寫明不對 `.exec` 送東西、不寫死子指令表，所以現在這樣就合規範 | 沒做。第 298 段他說先放著；`p9-holes-1210` 已收成第 33 題、放丙。題目的白話版寫在下面，要不要另外問由你決定，我建議不另外問 |

## 第 3 件：`eca open -a`（只查，沒改）

- **他吃到的那句錯誤**是 d 版 `lib/agent-1207/agenteca.py` 第 92 行吐的，d 版的 `aoscall` 裡沒有 `attach_cut`。`~/aos9/home` 還是指著 `home-20261209d`。e、f、g、h 四版的 `aoscall` 都有 `attach_cut`，也就是都能接。
- **HEAD 的程式**：`aoscall` 認得「最後一個字是 `-a`／`--attach` 的 `eca open`」。stdin 和 stdout 都是終端機時，它拿掉 `-a` 叫 `eca open`，取最後一行的畫面名，用 `tmux -L 名 attach` 接上；人已經在 tmux 裡就畫中畫。不在終端機上時把 `-a` 照送，agent 回 2、畫面不開。run.sh 第 24 節（24.1～24.7，含介面裡打 `eca open -a`）在開工前那一輪全綠。
- **安裝指南**（`proto9/install/guide/aos9-使用指南.html`）：最上面明寫「你裝著的 `home-20261209d` 還是舊的：接畫面……要重裝新版之後才是這份寫的樣子」，摺疊段裡把舊版的接法和這句錯誤都列了；第 3 節、小抄都寫 `aoscall $X eca open -a`。跟 HEAD 一致。
- **規範**（eca 0.14.x 第1條）：`-a` 由呼叫端接；在終端機上拿掉 `-a` 叫 open、取最後一行接上；不在終端機上 `-a` 照送、非 0、畫面不開。跟 HEAD 一致。
- **對不上的只有一處**：`proto9/install/README.md` 第 107 行「兩種都是 `tmux attach -t <名字>` 進去自己按一次」。HEAD 的畫面不在預設伺服器上，照這句打會接不到。**建議改文件**，改成 `aoscall $X eca open -a`（或 `tmux -L <名字> attach -t <名字>`），行為不用動。
- **建議**：不用改程式、指南、規範。要他做的只有換版：先用 d 版 `aos9-down`，再 `ln -sfn home-20261209h ~/aos9/home`（或之後新裝的版），再 `aos9-up`，然後打帶 `-a` 的那行。

## 替使用者定的事

1. 第 1 件判定 HEAD 已經做到，不改程式，只補測試 6.17d。測試的寫法是我定的：替身畫面多開一個 session、用 pid 看伺服器行程。
2. 測試只看「我們自己的畫面那台」的行程；使用者的預設伺服器照舊只驗「沒被碰到」（6.17b 的 `usermark`）。
3. 洞 204 不另外開題，交給 `p9-holes-1210` 的第 33 題（丙）；實測結果寫在這份裡，給那條線或頂層補進題目用。
4. 安裝指南裡講舊版 `AOS_CALL_PREFER` 的那段先留著，因為他還在用 d 版；換版後再拿掉（這次沒動指南）。
5. `install/README.md` 第 107 行的舊接法只報不改（照任務書第 3 件「先不修」）。

## 題目（洞 204；建議不另外問，因為他第 298 段說先放著，`p9-holes-1210` 第 33 題已經收了）

**停著的 agent，在 `aoscall` 介面裡按 Tab 補不出 `say`、`ask` 這些子指令，要不要處理？**
- 白話：`say`、`ask` 這些字是 agent 跑起來以後，從它的「插座」（`.sock`）問來的。agent 停著就沒有插座，介面也就不知道它會哪些字，跟打電話給關機的人問他會什麼一樣。
- 例子：`cd ~/aos9/run/main/kernel/procs/eca-claude; aoscall`，agent 停著時打 `agent ` 再按 Tab，跳出來的只有 `mail meta.json save.json`。直接打 `agent say hi` 會得到 zsh 的 `command not found: agent`（返回碼 127），不會告訴你它沒在跑。
- 甲（推薦）：維持現狀。停著時那些指令本來就叫不動，補出來也是白補；規範不動。
- 乙：agent 起來時把自己的用法寫成一個普通檔留在本體裡（例如 `X/agent/usage`），停了以後補全改讀這個檔。agent 規範要加一條，aoscall介面第5條也要跟著改。
- 丙：補全照舊，但在介面裡打停著的 agent 的指令時，改成印一句「這隻 agent 沒在跑」（返回碼照舊 127）。只改 aoscall介面第4條。

## 第 4 件（加派）：領域自己的狀態檔，誰寫的誰收（第 343 段，洞 213、214）

**結論：已補，另一筆 commit。** 之前 llm kernel 正常停了以後，`$L/llm/status` 還寫著 `stopping`，`aoscall $L llm status` 照樣印出來、回 0。現在照 agent 拿掉 `X/agent/status` 的做法：L 停好、sock 收掉之後，把 `L/llm/status` 跟 `L/state` 一起拿掉，`L llm status` 回 127（沒有東西可叫）。`ctl stop`、SIGTERM（`kernel kill`、kernel 停）都會走這條路。被 `kill -9` 留下的檔照第 343 段不管，kernel 也不去認別的領域的檔。

- 程式：`llm-kernel` 加一個 `down()`（proclib 在 sock 收掉之後、拿掉 `L/state` 之前會叫它）。為了不讓還在收尾的執行緒又把檔寫回來，`llm_status` 記成 `ended` 之後，`update_state` 就不再寫。245 行，原本 235。
- 測試（`tests/17-round13.sh`，250 行）：17.13 在 `ctl stop` 之後看 `L/llm/status` 和 `L/state` 都不在了、`L llm status` 回 127；17.15 在 `kernel kill` 之後看 `L/llm/status` 不在了。
- 文件：`agent-1207/README.md` 第 297 段那則補一句。規範沒動，「`X/state` 不在就別信領域的狀態檔」那句由規範線寫。

**順手看的其他領域**（看的範圍：原型裡所有會寫檔的地方，`write_file`／`open(..., 'w')` 都 grep 過）：

| 領域 | 跑著時寫的狀態檔 | 正常停了以後 | 算法 |
|---|---|---|---|
| agent | `X/agent/status` | 已經會拿掉（第 297 段，29.1） | 已合 |
| proc | `X/state` | agent、llm kernel、最上層 kernel 都會拿掉 | 已合 |
| llm kernel | `L/llm/status` | **這次補上** | 已合 |
| kernel（agent 當 kernel 時的 `X/kernel/`） | 只有名冊 `registry.json` | 留著。它是 kernel 的紀錄（再起時要讀），不是狀態 | 不算 |
| timer | `X/agent/timer/list.json` | 留著。agent 第52條要它停了再起還在 | 不算 |
| mail | 信箱與 spool | 留著。信本來就要留 | 不算 |
| eca | `X/eca/session.json`（對話）、`mcp.json`、a2a 的 `settings`、`events.jsonl` | 留著。對話要接續，其餘是設定與紀錄；`eca peek status` 每次現問，沒有寫成檔 | 不算 |
| ext | `meta.json`（登記） | 留著。第 340 段說它是登記 | 不算 |
| goal、compact | 存在 `save.json` 裡 | 留著，停了再起還在 | 不算 |

**拿不準、只列不改**：llm kernel 的 `L/llm/models`、`L/llm/presets`（llm kernel 第1、2條：跟 `llm models`／`presets` 印的一樣，起來時照 `conf.json` 寫）。停了以後兩個檔還在，`aoscall $L llm models` 照印上一次起來時的清單、回 0。它們不是「現在忙不忙」這種狀態，比較像說明書，所以我沒動；要是使用者把「狀態檔」讀得更寬，這兩個也該停時拿掉。

## 順手看到的（不是這次的範圍，沒動）

- 實測第三種情況（只把 kernel 的行程群組 `kill -9`）：eca 本身**不在那個群組裡，所以還活著**，成了沒有 kernel 的孤兒。它的 `timerproc` 也因為 agent 還在而活著，這是對的。`aos9-down` 收了畫面，然後只列出 `timerproc`、退 1，**卻沒列出 eca 本身**：`aos9-down` 是用 `pgrep -f <K>` 找剩下的，而 eca 的命令列是 `<AOS_HOME>/src/eca-claude/.exec`，裡面沒有 K（K 在它的環境變數 `AOS_PROC_SELF` 裡）。兩隻都是我核對過 cwd 之後自己收掉的。真的斷電不會這樣，只有「kernel 自己被 kill -9、底下的 agent 還活著」才會碰到；之後 `aos9-up` 起的 kernel 會照洞 208 的做法「舊的還活著時不起不殺」。要不要讓 `aos9-down` 也認得這種孤兒，沒做，留給頂層判斷。
- `/tmp/tmux-1000/` 現在只剩 `default` 一個 socket 檔，今天開機時清掉了。

## 交件前數字

- 第一筆：run.sh 1844／0（284 秒）、install/test.sh 137／0、tool/test.sh 113／0（`~/.aos/scratch/tl1210/c3`）。
- 第一筆 commit：`9034fa7c1`。
- 第二筆（在 `9034fa7c1` 的樹上再加 llm kernel 那件，`~/.aos/scratch/tl1210/c4`）：run.sh 1847／0（258 秒）、install/test.sh 137／0、tool/test.sh 113／0。

## 第 5 件：安裝說明裡舊的接畫面打法（只改文件）

- `proto9/install/README.md` 第 106 行（你說的第 107 行，現在是第 106 行）：原本寫「兩種都是 `tmux attach -t <名字>` 進去自己按一次」。改成用 `aoscall <根基> eca open -a`（第 3 步的 `aoscall $X eca open -a`）接上去按，按完 `Ctrl-]` 再按 `d` 離開、畫面不關。按鍵照 `ecalib.SCREEN_KEYS` 與接上前印的那行 `detach: Ctrl-] d`。
- 同一份 README 其他講接畫面的地方都已經是新寫法，沒動：第 61 行（`eca open -a`、`Ctrl-]`）、第 75 行與第 129 行（`tmux -L <名字> attach -t <名字>`，`eca open` 印的接法）。
- `proto9/install/guide/aos9-使用指南.html` 沒改。用 grep 掃過 `tmux attach`、`attach -t`、`Ctrl-b`，舊寫法只出現在第 186～193 行「還沒重裝時（home-20261209d 以前）怎麼接畫面」這段摺疊說明裡（第 189、191 行）。這段本來就是在講舊版 d，照你說的連 `AOS_CALL_PREFER` 那句一起留著。第 443 行「是 Ctrl-]，不是 Ctrl-b」是對的。其他接畫面的地方（第 409、449、453、469、595～597、853、1121、1533 行等）都已經是 `eca open -a`／`Ctrl-] d`／`tmux -L`。
- `proto9/install/` 其他檔（`agent.md`、`eca-claude-system.md`、`aos9-up`、`aos9-down`、`test-human.sh`）裡沒有接畫面的舊打法。
- 指南因為沒改，桌面那份不用跟著改。
