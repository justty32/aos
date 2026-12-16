# impl-kernel-1216：kernel／proc 這層跟上 proc/ns、OS 中立、base/call

線 spec-new-1216。範圍：`proto9/experiments/agent-1207` 的 kernel、kern*.py、ns-run、proclib、prochook、aos*.py、llm-kernel／llmk*.py。沒裝進 `~/aos/home`、沒 commit。

## 做了什麼

**proc/ns（namespace）**，Linux 上用 bwrap 做 fs／net／ps，用 `systemd-run --user --scope`（cgroup v2）做 mem／cpu。

- `nslist.py`（新）：讀一份清單、查鍵與值（只認 fs net ps mem cpu env；fs 只認 rest ro rw hide；路徑絕對、不含 `..`、ro／rw 要存在；env 名字合格）、合併（路徑與 env 相加、rest 取最嚴、mem／cpu 取小、fs 沒寫 rest 算 hidden）、rest hidden 時不准列 /dev /proc /sys、寫紀錄。錯誤一律點名清單檔與鍵，不印 env 的值。
- `nsbwrap.py`（新）：這台做不做得到（bwrap 與 systemd scope 各探一次、記住）；把「位置」排成 bwrap 參數（淺的先、深的後；遮蓋用 tmpfs，最後才 remount 唯讀）。
- `kernns.py`（重寫）：哪幾份清單（`X/kernel/ns.json` 在前，再來 `exec --ns`，每次起都重讀；原始碼夾的 `S/kernel/ns` 不再讀）、一定給的、kernel 不給出去、`P/ns/list.json` 紀錄、`P/ns/tmp`。
- `kernmailguard.py`（新）：原本 kernns 裡的信門護欄搬出來，照舊對每個關起來的 proc 做（agentbase、maildoor、extdom 都靠它）。
- `kernexec.py`（新）：`exec` 的旗子在進門處查完（含 `--ns`），再起；`name_why` 也給 rename 用。
- `ns-run`：前面可以多一段 `systemd-run … --`；沒 pid namespace 時訊號直接給程式，程式結束後把 bwrap 那一組行程殺掉。
- kernel：`exec --ns`（可多個、同檔算一次、要絕對路徑的一般檔）、`ls -j` 的 `"ns"`（上次起用到的清單，共用的在前）、`ls -l` 拿掉舊的第四欄 ns、名冊多 `nsopt`（--ns 檔）與 `ns`（用到的清單；舊版字串照讀）。

**OS 中立兩條**：`kernclean.py`（新，從 kernlib 搬出）——`.sock` 名字上的 unix socket 或一般檔都清、`.in`／`.out` 只清 FIFO，資料夾與連結不動；`--name` 擋 Windows 保留名只在 Windows（`os.name == 'nt'`）。

**base/call 的 help 與返回碼**：`aoshelp.py`（新，aoslib 也轉出去）給各層共用。kernel 頂層（`K help`）、`K kernel help`、proclib（llm kernel 這類單獨 proc 的頂層）、`L llm help`、`L llm hook help`、`L llm hook <事件> help` 都回「字 TAB 一句話」、0；不認得的字回 2，stdout 列出這層收的字。`kernel procs` 找不到仍是 127。llm hook 的「沒這個事件」從 1 改成 2（算不認得的字）。

## 共用小工具（給其他 agent）

`import aoslib as L` 之後：

```python
ROWS = [('ls', 'list what is here'), ('add', 'take one in'), (L.HELP, 'what this level accepts')]
if argv[:1] == [L.HELP]:
    return L.answer_help(argv, ROWS, out, 'agent mail')     # 寫出各行、回 0；help 後面還有字就丟 UsageError（2）
raise L.unknown_word(argv[0] if argv else '', ROWS, 'agent mail')   # 丟出 UsageError；serve 轉成 2 與 error: 一行
```

`L.help_text(ROWS)` 只產文字。第三個參數是訊息裡怎麼稱呼這一層，頂層給 `''`。

## 自己定的

- 「看不到」做不到真的不存在：rest 是 ro／open 時，被 hide 的資料夾與 kernel 的 X 是一個空 tmpfs（權限 0000，底下還有要給的東西時 0111 只能穿過），檔案是一個 0000 的空檔。rest hidden 時沒綁到的路徑本來就不存在。spec 說 Linux 上「像不存在」，這裡是「打不開、列不出」，跟 main 的「Not seen means it cannot be opened or listed」相符。
- 沒寫 fs 的清單（例如只有 mem）：fs 照外面（等於 open），但 X 一樣遮起來、只留 P。一定給的那些只在寫了 fs 時給。
- 一定給的唯讀項：目標本身、原始碼夾、.exec 一路的連結、kernel 程式所在夾（agent-1207）、aos 指令夾（模組在那）、`$AOS_HOME`、sys。**不給**一般檔目標所在的整個夾。列表給了 rw 的地方不會被一定給的唯讀蓋掉。
- `rw` 的路徑在這裡寫不了（`os.access` W_OK 不過）就拒，訊息是「只能讀，不能當可寫的給」——同時涵蓋 spec 的「只能往內縮」。
- mem 用 `MemoryMax` 加 `MemorySwapMax=0`（不然吃 swap 永遠不會被殺）；cpu 用 `CPUQuota`=cpu×100%。kernel 用乾淨 env 起時沒有 XDG_RUNTIME_DIR，只給 systemd-run，再用 bwrap `--unsetenv` 拿掉，目標看不到。
- ps 沒寫時不開 pid namespace（照「沒寫的照外面」）；這時目標結束後殺 bwrap 那一組。自己 setsid 出去的抓不到（沒關的 proc 也一樣）。
- 信門護欄（kernmailguard）照舊，對沒 agent 的 proc 也會在 P 底下做出 agent/mail。

## 測（`~/.aos/scratch/impl-kernel-1216/`，乾淨 env 起 kernel，測完全部停掉、沒有殘留行程與 scope）

- help：`K help`、`K kernel help` 0；`K kernel bogus`、`K bogus`、`K kernel help x` 都 2。llm kernel 各層同上。
- 不關：照舊。`--ns`：hidden＋ro／rw＋net off＋ps own——看得到 ref、寫得了 out、寫不了 ref、看不到 X 的 registry 與 ns.json、/proc 只有 5 個、網路只剩 lo、`P/ns/list.json` 是合併後的。
- 共用 ns.json＋--ns 合併、rest ro＋hide home（hide 底下的 rw 照 spec 不開）、env 只傳列的、rest open＋hide 檔案。
- 拒：相對路徑、檔不存在、資料夾、ro 不存在、列 X/kernel、/proc（hidden）、rw /etc、不認得的鍵、壞的共用清單（exec 與 start 都拒、沒留 id）。列另一個 proc 實例裡的檔可以。
- mem 64M／cpu 0.5：scope 的 memory.max、cpu.max 對；mem 32M 吃 300M 被殺，記 stopped。
- 巢狀：關起來的 kernel 再用 --ns 起子 proc 成功；子清單在外層看不到→拒；外層唯讀的給成 rw→拒；mem 在裡面連不到 user bus→拒。sleep／wake 外層後裡面的照樣重關重起。
- kernel ctl stop 再起：關起來的全部重讀清單、重關、醒來。
- 清理：`.sock`（一般檔、socket）、`.in`／`.out` 的 FIFO 清掉，一般檔 `f.in`、連結 `g.sock`、資料夾 `e.sock` 留著。
- 關起來的 agent（defs/human，`{"fs": {}, "net": "off", "ps": "own"}`）起得來、答 help 與 agent status。
- Linux 上 `--name con` 可以。

## 還沒做／留著的

- mem／cpu 巢狀：裡面的 kernel 若看得到 user bus（rest ro／open 又沒藏 /run/user），systemd-run 做的 scope 掛在 app.slice 下，不在外層 scope 裡，**不會被外層的 mem 限住**。要嚴格得改成在自己的 cgroup 底下開子 cgroup（要 Delegate）。同理 rest ro／open 看得到 user bus 就能叫 systemd-run 跑沒關的東西——寫清單的人要藏 `/run/user/<uid>`；spec 只說 ro／open 擋不了 sock。
- ns 的探測與 plan 在 kernel 的鎖裡做（舊版也是），第一次起會卡最多十幾秒。
- 其他 kernel 層級的錯（沒這個 proc 等）仍回 1。
- `X/ns/` 底下寫紀錄時有一瞬間的 `.list.json.<pid>.tmp`。
- kernel 入口還不是 `main(argv)` 的形狀（impl/py 的 entry 樣子），沒動。

## spec 上不清楚／可能要改的

1. proc/ns main-detail「On Linux: as if it did not exist」用掛載做不到（遮蓋只能變成空的、打不開）；建議改成「打不開、列不出」或「不存在或打不開」。
2. 「hide 最強」跟「列在下面的跟下面的」：hide home 再 rw home 底下的夾，照字面不開——使用上容易踩到，值得在 main 舉例。
3. rest ro／open 沒說 /dev、/proc 怎麼辦；我給 ro：新的 /dev，open：外面的 /dev，ps own 時才換 /proc。
4. 沒寫 fs 時「kernel 不給出去」仍要遮 X——kernel.md 有寫「whatever the list says」，但 main 的「What fs always gives」只在寫了 fs 時成立，兩者合起來要讀兩檔才知道。
5. mem 巢狀「never exceed its own」在 systemd 作法下不是自動的（見上）。
6. 信門護欄（agent/mail 綁在自己上面）spec 還沒寫；目前是 kernel 對所有關起來的 proc 做。
