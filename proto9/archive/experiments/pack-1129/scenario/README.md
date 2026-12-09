把使用者 11-28 深聊第 1 輪那個故事（工具檔被蓋三次、路上兩個 kernel 限 cpu/mem/net 又遮檔、執行時再跑兩個檔讀三個夾各自不同基底、agent 本身也是 kernel、籃子＋定期檢查的 proc＋通知 agent）用 pack 與 aos-daemon 的真機制從頭跑到尾的示範；兩種擺法：agent 就是 daemon 的 init（24 項全過；11-30 加 T4 的 1 項後 25 項），或前面放一隻小 init、agent 當普通 proc 經請求 socket 叫它代下 `start -in -json`、等工具結束（96 項全過，含 42 項惡意 agent 的攻擊，其中幾項是另一隻守規矩的 agent 同時在跑；之後審查加到 101 項，11-30 加 T4 的 9 項後 110 項：agent 的 `/.aos/kernel/exec` 接到小 init）；附每段多花的時間、兩種擺法的比較與「做不到的／用替身的」清單。

# 情境示範：極致自定義環境走一遍（scenario/，11-29，家機）

← [pack-1129](../README.md)｜用到的：[pack 工具](../README.md)（build、`--inside`、`--hide`、`--at`、`--rw`）、[aos-daemon](../../../cpp/aos-daemon/README.md)（init、`ctl`、`start -in`）、[intercept/](../README.md#攔截示範同一路徑換成小啟動程式intercept)（同一路徑換成小啟動程式的想法）、[miniswap/](../README.md#拿-mini-現有的東西換成-packminiswap)（mini 的 llm kernel 綁成 `/llm`）、`../layers/liveproc.py`（活行程顧的夾）

> **12-02：跟上 proto9 spec 12-01 的改名。** 宣告夾 `.aos/interfaces` 改叫 `.aos/decl`，kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（使用者 12-01 定，當時寫在 [spec](../../../../spec/README.md) 第一節；入口搬家見第 13～15 條）。這個夾的程式、測試與資料夾直接換成新名、不留舊名（只有 aos-daemon 那一版新舊都認）；這份 README 裡 12-01 以前的紀錄也一律改寫成新名（講的是同一個東西）；`results/` 裡的舊輸出照原樣留著，用的是舊名。
>
> **12-06：** 「`.aos/decl/<介面名>` 擺著就算有這個介面」那套已從 proto9 規範拿掉（現行出處：[spec](../../../../spec/README.md)「一、`.aos`」開頭；「有沒有某個介面」改成拿介面去量，見 [iface.md](../../../../spec/iface.md)），aos-daemon 的 `.aos/decl/` 與舊名 `.aos/interfaces`、`.aos/exec` 也拿掉了（說明改放 `.aosm`）。這個夾是當時的紀錄，程式與內文照舊不改。

使用者的原話（[深聊-極致自定義環境-1128](../../../../../thinking/2026-11/28/深聊-極致自定義環境-1128.md) 第 1 輪）：

> 「…目標是讓aos agent能夠基於一個極致靈活自定義的環境下，比如他的某個工具是執行某個檔案，然後這個檔案被覆蓋過三次，其執行路徑上被兩個kernel限制過cpu/mem/net還有遮蔽過檔案，執行過程中又會執行另外兩個檔案，讀取某三個資料夾，這些又各自有不同的基底。然後aos agent本身可能也是一個kernel，比如某個檔案被執行或被寫入東西後，他會將某個東西丟到agent轄下的某個籃子內，agent轄下的某個proc會定期檢查這個籃子(資料夾/socket)，有東西的話就通知agent來處理，這一整個過程就可能成爲執行路徑中的一環。」

沒改 `../pack`、`../test.py`、`../common.py`、aos-daemon、mini-sandbox 的任何檔；沒用 sudo、沒裝東西；沒叫真的模型（只有 mini llm kernel 的假上游）。我自己定的標【擬】。

## 一句話的設計

- **agent 就是 aos-daemon 的 init**【擬】：daemon 設定檔的 `init` 是「pack 1＋`argv` 跑 `agent.py`」。init 是唯一拿得到 `ctl` 的 proc（在它天空的 `/aos`），所以 agent 自己就能 `start -in agent …` 把工具、watcher 起在**自己的包裡**——它自己就是管它底下那些 proc 的 kernel。`on_init_exit: exit`、`exit_code: init`：agent 結束 daemon 就收掉，整片一起走。
- **籃子**＝agent 天空裡可寫的 `/work/basket`（pack 1 的 `--rw /work=主機夾`）。`start -in` 起的工具拿到的是 agent 那棵掛載樹的複本，所以同一個夾、寫得進去（agent 的 `/tmp` 在包裡會變成新的空 tmpfs，所以不用 `/tmp`）。
- **丟東西的人**＝工具路徑上的小啟動程式 `drop`（C，`drop.c`）：C 層的 `/usr/local/bin/tool` 是指到它的 symlink；它寫一個暫存檔、改名成 `<時間>-<pid>-tool.drop`（同一個夾裡改名，watcher 不會看到寫一半的），**不連誰、不等回答**，接著 `exec` C 層真的工具。
- **定期檢查的 proc**＝watcher：agent 用 `start -in agent` 起的另一隻 proc（自己的小包：cpu 10%、64M、pids 4），cgroup 在 agent 的底下；每 0.2 秒 `ls` 一次籃子，有新的就連 agent 的收件 socket `/work/agent/inbox.sock` 送一行 JSON，agent 回 `ok` 後把那個檔改名成 `….drop.told`。
- **agent 處理**：收件 socket 一條執行緒收、另一條執行緒處理（不擋住手上的工具呼叫）：經 `/llm`（mini 的 llm kernel，假上游）問一次模型，再「想」1.5 秒（替身，見下），記 `handled`。

## 故事一步一步對到機制

| 步驟 | 誰給的（子層／pack） | 受哪些上限、遮蔽 | 誰攔 | 東西去哪 |
|---|---|---|---|---|
| agent 起來 | pack 1：`--base /`＋子層 `a b c d e agent`＋`../miniswap/layers/mstools`，`--at /live/b=活行程夾`、`--at /llm=llm kernel 的夾`、`--at /packs=pack 夾`、`--rw /work=主機暫存夾`；daemon 的 init | cpu 50%、mem 512M、pids 64、`net none`；遮 `/etc/hostname`（`--hide`）、`/usr/share/doc`（d 層的 `.aos/hide`） | — | 自己的紀錄在 `/work/agent/`（主機上的暫存夾） |
| agent 起 watcher | 寫 `/work/agent/req/watcher.json`，`ctl start -in agent <主機路徑>` | 上面那些＋watcher 包：cpu 10%、64M、pids 4、遮 `/llm`、`/data` | — | 看 `/work/basket`，講給 `/work/agent/inbox.sock` |
| **工具呼叫** | agent 寫 `/work/agent/req/tool1.json`，`ctl start -in agent …`，`argv` `/usr/local/bin/tool summarize /data/a`、cwd `/work/c` | pack 1 的全部＋pack 2（`--inside pack1`）：cpu 25%、mem 128M、pids 16；再遮 `/work/agent`（夾）、`/data/a/private.txt`（檔）、`/llm`（夾）；`/aos`、`/cgroup` 不在 | — | 工具的 stdout 在 agent 的 `/tmp/tool1.out`（`start -in` 的 stdout 是 PARENT 天空裡的路徑） |
| `/usr/local/bin/tool` 被蓋三次 | `/usr` 一條 overlay：c 層（symlink → `../libexec/scn/drop`）蓋 b 層（sh：version B）蓋 a 層（sh：version A）蓋主機；build 印 `/usr/local/bin/tool: c wins over b, a` | 同上 | **`drop`（C 層的小啟動程式）** | 一張紙條進 `/work/basket/`，不等；`exec /usr/local/libexec/scn/real/tool` → C 層的 `tool.py` |
| 跑第一個檔 `/opt/x/helper1` | d 層（靜態子層） | 同上 | — | stdout 回工具 |
| 跑第二個檔 `/usr/bin/sha256sum` | 主機（`--base /` 那層，`/usr` overlay 的最底層） | 同上 | — | 算 `/data/a/a.txt` |
| 讀 `/data/a` | e 層（靜態子層；`/data` 是 e 層＋主機 `/data` 的 overlay） | 同上；`private.txt` 被 pack 2 遮成空檔 | — | — |
| 讀 `/live/b` | 活行程夾（`../layers/liveproc.py` 在主機上顧，`--at` 唯讀綁進 pack 1） | 同上 | — | 讀 `status`（每 0.5 秒換）、連 `sock` |
| 讀寫 `/work/c` | 主機上可寫的夾（pack 1 的 `--rw /work`；複本到 pack 2 照樣可寫） | 同上 | — | `result.txt` 落在主機那個夾 |
| watcher 發現 | 每 0.2 秒 `ls` | watcher 包 | — | 連 `/work/agent/inbox.sock` 送一行 |
| agent 被通知、處理 | 收件執行緒→處理執行緒；`python3 /usr/local/lib/miniswap/llm_ask.py --sock /llm/sock ask fake-model …` | agent 的 pack 1；llm kernel 在主機上自己的 scope（不算進 pack，見 miniswap 第 4 條） | — | llm kernel 的帳本多一行；`handled` 記在 `/work/agent/result.json` |

## 怎麼跑（照貼可跑）

```
cd proto9/experiments/pack-1129
(cd ../../cpp/aos-daemon && make)              # 要 build/bin/aos-daemon（別處的用 AOS_DAEMON_BIN 指）
python3 scenario/run.py                         # 約 11 秒；24 項 PASS／FAIL，結果寫 scenario/results/run.json、run.txt
python3 scenario/run.py --poll 0.05             # watcher 每 0.05 秒看一次
python3 scenario/run.py --think 0 --n 5 --n-launch 20 --keep   # 快一點；--keep 留暫存夾
python3 scenario/run.py --mode small-init       # 第二種擺法（小 init 在前面）＋惡意 agent＋同時跑的守規矩 agent；約 45 秒；96 項，結果寫 results/run-small-init.json、.txt
python3 scenario/run.py --mode small-init --no-evil   # 只跑故事，不跑惡意 agent
```

（11-29 傍晚跑的時候 aos-daemon 正被另一個 agent 重編，兩種擺法都用凍住的那份：`AOS_DAEMON_BIN=$HOME/.aos/scratch/init-1129/aos-daemon-base`。）

`run.py` 做的事：先做殘留檢查 → 開 `/tmp/pk1129s-XXXX` → `cc` 編 `drop.c` 進 c 層（不進 git，`.gitignore`）→ 在主機上起活行程夾、起 mini 的 llm kernel（`systemd-run --user --scope`，單元 `pk1129s-llm-<PID>.scope`，額度 5）→ `pack build` 三份（pack 1、工具的 pack 2、watcher 的）→ 寫 `init.json`（pack 1＋`name agent`、`argv`、主機上的 stdout）與 `daemon.json`（`init`、`on_init_exit exit`、`exit_code init`、`cgroup auto`）→ 起 aos-daemon、等它自己結束（agent 跑完就結束）→ 讀 agent 寫的 `result.json`、主機上的籃子、`/work/c/result.txt`、llm kernel 的帳本，逐項判 → 收活行程、llm kernel、刪暫存夾 → 再做一次殘留檢查。

檔：

| 檔 | 是什麼 |
|---|---|
| `run.py` | 從頭跑到尾、判 PASS／FAIL、印數字、殘留檢查 |
| `drop.c` | 小啟動程式：丟紙條、不等、`exec` 真的程式（`real/<名字>`，名字取 `AT_EXECFN` 的最後一段） |
| `layers/a`、`layers/b` | 各給一份 `/usr/local/bin/tool`（sh，印 version A／B） |
| `layers/c` | 第三份 `/usr/local/bin/tool`（symlink 到 `drop`）、`noop`（量啟動程式用）、`real/tool → ../tool.py`、`real/noop → /usr/bin/true`、真的工具 `tool.py` |
| `layers/d` | `/opt/x/helper1`；`.aos/hide` 遮 `/usr/share/doc` |
| `layers/e` | `/data/a/a.txt`、`/data/a/private.txt` |
| `layers/agent` | `/opt/agent/agent.py`（agent；`SCN_MODE` 分兩種擺法）、`watcher.py`、`bench.py`（量啟動程式、丟 20 張紙條量延遲）、`aosreq.py`（小 init 請求 socket 的用戶端）、`evil.py`（惡意 agent，42 種嘗試）、`probe.py`（在惡意 agent 包裡冒用它名義的 proc）、`peer.py`（跟惡意 agent 同時跑的守規矩 agent） |
| `layers/sinit` | `/opt/sinit/sinit.py`：小 init（起 agent、每個 agent 一個請求 socket、代下 `start -in -json`／`kill`／`forget`、`list`、`wait`；讀 daemon 的 `events`） |
| `results/` | `run.json`、`run.txt`（agent＝init）；`run-small-init.json`、`.txt`（小 init） |

## 結果（家機 Linux 6.18.63、Landlock ABI 7；`results/run.txt`；24 項全過；這樣連跑了三次（兩次預設、一次 `--poll 0.05`）都全過）

（11-29 傍晚加小 init 那種擺法時 `agent.py` 多記每次 `start` 花多久、`run.py` 多印 `start_call_split_ms`，agent＝init 這邊重跑，照樣 24 項全過；`results/run.txt` 是重跑的那次，數字跟下面這張表差一點，下面照舊是當時那次的。）

| 項目 | 結果 |
|---|---|
| agent（init）跑完、daemon 退出 0、agent 沒記錯 | 過 |
| build 印 `/usr/local/bin/tool: c wins over b, a`；agent 讀 `/.aos/pack/winners` 是 `/usr/local/bin/tool c over b,a` | 過 |
| 跑到的是 C 的：`readlink /usr/local/bin/tool`＝`../libexec/scn/drop`、`tool.py` 回 `"tool": "C"`、退出 0 | 過 |
| 外層上限：agent 自己讀 `/cgroup/p-agent-1/`：`cpu.max 50000 100000`、`memory.max 536870912`、`pids.max 64` | 過 |
| 內層上限：`/cgroup/p-agent-1/p-tool1-3/`：`25000 100000`、`134217728`、`16`；夾在 agent 的底下、`procs/tool1/parent` 是 `agent` | 過 |
| 工具的 `/proc/self/cgroup`：`…/aos-daemon-N.scope/p-agent-1/p-tool1-3/self` | 過 |
| 記憶體取小的：子行程填 200 MB，在工具裡被 `SIGKILL`（128M）、在 agent 裡沒事（512M） | 過 |
| fork 炸彈：工具 fork 了 15 個、第 16 個 `Resource temporarily unavailable`（內層的 16，不是 agent 的 64） | 過 |
| CPU：空轉 0.4 秒，工具拿到 0.246 顆、agent 0.502 顆 | 過 |
| 網路：兩邊都只有 `lo`、連 `1.1.1.1:53` 是 `Network is unreachable`；工具的 `locks` 寫 `net: agent's network namespace (loopback only)` | 過 |
| 外層遮蔽：`/etc/hostname`（主機 5 位元組）兩邊都是 0、`/usr/share/doc`（主機 295 個）兩邊都是 0 個 | 過 |
| 內層遮蔽：工具看 `/work/agent` 0 個、`/data/a/private.txt` 0 位元組、`/llm` 0 個；agent 看到 3 個、67 位元組、4 個 | 過 |
| 工具沒有 `/aos`、`/cgroup`（daemon 起包裡的 child 時卸掉）；agent 有 | 過 |
| helper1 從 d 層：印 `helper1 from layer D (args: from-tool)`，內容跟 d 層的檔一樣 | 過 |
| helper2 從主機：裡面的 `/usr/bin/sha256sum` 跟主機那支一個位元組都不差，算出的值＝e 層 `a.txt` 的 | 過 |
| `/data/a` 從 e 層：`data a from layer E` | 過 |
| `/live/b` 從活行程：`status` 從 `tick 2` 變 `tick 3`、`pid` 是主機上那隻 liveproc 的、`sock` 回 `liveproc pid … answer 1` | 過 |
| `/work/c`：讀到主機放的亂數、寫的 `result.txt` 在主機那個夾 | 過 |
| 籃子收到紙條：主機上 `basket/<t>-10-tool.drop.told`，`argv` 是 `/usr/local/bin/tool summarize /data/a` | 過 |
| watcher（`start -in agent` 起的 proc，cgroup `/cgroup/p-agent-1/p-watcher-2`）看到了 | 過 |
| agent 收到通知、處理了：一次假模型請求 200（`FAKE OK …`），llm kernel 帳本一行（`1 answered (fake) … 1 of 5 used`） | 過 |
| **工具沒等**：啟動程式丟紙條只花 28 µs；工具死的時候 agent 還在處理（工具 623 ms 時死、agent 1722 ms 時處理完） | 過 |
| 量測做完（起動 N=20、啟動程式 N=200、watcher 延遲 20／20） | 過 |
| 殘留：跑前跑後 `pgrep -f pk1129s`、mountinfo 裡有 `pk1129s` 的、`pk1129s-*.scope`＋這次 daemon 自己的 cgroup 夾、`/tmp/pk1129s*`：0、0、0、0 | 過 |

**時間線**（default 那次；0＝watcher 說 hello；ms）：

```
   0.1  agent 寫 ctl：start -in agent tool1.json
   2.7  ctl 回來（工具已 exec）；同一刻 drop 寫好紙條（啟動程式從起到改名完 28 µs）
  16.1  tool.py 的 main 開始（Python 起動）
 200.1  watcher 這一輪看到紙條（剛好錯過上一輪，等了快一整個 0.2 秒）
 200.3  agent 收到通知
 222.1  假模型回 200
 617.8  工具做完自己的事（fork 炸彈、填記憶體、空轉 0.4 秒、等 liveproc 換 status）
 622.9  agent 看到工具死了（state dead）
1722.2  agent 處理完（模型＋「想」1.5 秒）
```

通知在工具還在跑的時候就到了 agent（200 ms vs 623 ms），工具完全不知道、不受影響；agent 慢慢處理也拖不到工具。

## 數字（家機，default 那次；中位數，另附 p90）

| 量什麼 | 數字 |
|---|---|
| 整條鏈：agent 下工具呼叫 → agent 處理完 | **1722 ms**（含「想」1.5 秒；扣掉是約 0.22 秒）；→ agent 收到通知 200 ms（看 watcher 剛好轉到哪，另兩次 12 ms、23 ms） |
| 工具呼叫 → 工具死 | 623 ms（幾乎都是工具自己的檢查：空轉 0.4 秒、等 liveproc 0.6 秒那段） |
| `ctl start -in` 寫進去 → 回來（已 exec） | 2.6 ms |
| 起 `/bin/true` 到死，N＝20：agent 裡直接 `subprocess` ／ 最上層 `start`（pack 1）／ `start -in agent`（pack 2） | 0.22 ／ 2.83 ／ 2.75 ms（p90 0.37 ／ 3.18 ／ 3.21）。**在包裡起沒有比較慢**，跟 pack README 量的一樣（最上層 `net none` 要開一份 network namespace，包裡是進 agent 那份）；經 daemon 起一隻約多 2.5 ms |
| 啟動程式：`/usr/bin/true` 直接 vs 經 `drop` 的 `noop`，在工具的包裡，N＝200 | 0.30 vs 0.56 ms（p90 0.38 vs 0.67）：**多約 0.26 ms**，跟 intercept 的 gate 一樣多；其中丟紙條本身只有 **28 µs**（`drop` 自己量的，開檔、寫、改名），其餘是多一次 `exec` |
| watcher 延遲（紙條改名好 → agent 收到），丟 20 張、間隔亂數 0.05～0.4 秒 | 每 0.2 秒看一次：中位數 **89 ms**、p90 178、最多 192；每 0.05 秒：中位數 **20 ms**、p90 46、最多 48。看到 → agent 收到（unix socket 一來一回）只有 0.18 ms。也就是延遲≒輪詢間隔的一半，最多一個間隔 |
| 一次假模型請求（agent 起一個 `llm_ask.py` 行程、經 `/llm/sock`） | 21 ms |
| llm kernel 起到 socket 在 | 72 ms（主機上一次） |
| `pack build` 三份 | 104 ms（三次 Python 起動） |
| daemon 起 → agent 跑完 → daemon 收掉 | 10.2 s（大半是量測：N＝200 的啟動程式、20 張紙條的隨機間隔） |
| `run.py` 整支 | 10.6 s |

`--poll 0.05` 那次，故事那張紙條用了 77 ms（比 0.05 秒長）：watcher 的包是 cpu 10%，Python 起動那一下就用掉一個週期（100 ms）的額度，剛起來的頭一兩輪會被節流【估，照 cpu.max 推的，沒單獨量】。後面量延遲時 watcher 已經穩定，最多 48 ms。

## 哪些是真的 aos 機制、哪些是替身

真的：
- 三層蓋同一個路徑（pack 的合併、overlay、winners）；靜態子層、活行程夾（`--at`）、主機基底（`--base /`）、可寫的夾（`--rw`）。
- 兩層 kernel：pack 1 是 daemon 起的 init、pack 2 是 `start -in` 起在它包裡；cgroup 一層套一層（`p-agent-1/p-tool1-3`）、上限各算各的、生效的是小的；遮蔽兩層都在（外層的跟著掛載樹複本帶過來、內層再蓋）；`net none` 兩層同一份 network namespace。
- agent 是 daemon 的 init、自己經 `/aos/ctl` 起工具與 watcher；watcher 是 agent 包裡的一隻 proc。
- 攔截：工具路徑上真的是一支小啟動程式（跟 intercept 同一種擺法）。
- `/llm` 是 mini 真的 llm kernel（`llm_kernel.py` 原封不動）綁進來；額度、帳本都是它的。

替身（stand-in）：
- **agent 是假的**（`agent.py`，約 340 行，多半是量測與記錄）：工具呼叫是寫死的一次；「想」是 `sleep 1.5`；沒有對話、沒有決策。
- **模型**：llm kernel 的假上游（`FAKE OK …`）。
- **籃子**是一個夾＋檔名慣例；**通知**是一條路徑型 unix socket 上的一行 JSON；這些都是我定的小協定【擬】，不是 aos 的介面。
- **helper2** 用主機的 `/usr/bin/sha256sum`，不是故事裡的 `/usr/lib/y/helper2`（主機 `/usr/lib` 沒有自己的檔可放，不用 sudo 放不進去）。
- 工具裡的 fork 炸彈、填記憶體、空轉是為了驗上限加的，不是工具本來的工作。

## 第二種擺法：小 init 在前面、agent 是普通 proc（`--mode small-init`，11-29 傍晚）

使用者 11-29 下午經 main「都按照推薦」：准下面第 4 條的另一種做法，另放一隻小 init。上面那種（agent＝init）照樣留著、照樣是預設（`--mode agent-init`），兩種都在 `run.py` 裡。沒改 aos-daemon、`../pack`、`../README.md`。

### 誰是誰

```
aos-daemon（1 號）
└─ init：sinit.py（daemon 設定的 init；有 /aos/ctl；也進自己的 Landlock domain：locks.landlock true）
   ├─ agent（普通 proc：ctl start 起的最上層、pack 1、Landlock、uid 0、沒有 /aos /cgroup）
   │    看得到 /aosreq/sock（主機 chan/agent/ 唯讀綁進來）——只有這條路叫得到 init
   │    ├─ agent.watcher（init 代下 start -in agent）
   │    └─ agent.tool1、agent.min0…（init 代下 start -in agent）
   ├─ evil（agent 跑完才起；另一個 pack、自己的 /aosreq/sock＝主機 chan/evil/）
   │    └─ evil.c0…、evil.probe（evil-tool 包）、evil.h0-0…（evil-slow 包：cpu 1%、遮 250 個夾）
   └─ peer（跟 evil 同時起；守規矩的 agent，自己的 /aosreq/sock＝主機 chan/peer/）
        └─ peer.sleeper、peer.t0…（peer-tool 包）
```

- **小 init 只做一件事**：照設定起 agent（最上層 `ctl start -json`，用 pack 的 `pack.json`），每個 agent 開一個請求 socket，收 `start`、`kill`、`list`、`wait`、`forget`，代下 `start -in <那個 agent> -json {…}`、`kill`、`forget -k`；一條執行緒讀 daemon 的 `/aos/events`，只把「這個 agent 起的那些結束了」交給那個 agent 的 `wait`（11-29 晚加的，見下面「第四件」）。所有 agent 都結束了它就寫 `/chan/init-result.json`、退出（`on_init_exit exit`，daemon 跟著收掉）。約 1000 行 Python（`layers/sinit/opt/sinit/sinit.py`）。
- **agent 改了什麼**：`agent.py` 照 `SCN_MODE` 分兩條路，故事一模一樣；不同的只有「起、看、殺、忘」改經 `aosreq.py` 問 init，以及讀不到 `/aos/procs/…`、`/cgroup/…`（自己與工具的 cgroup 上限改由 init 起完當下記在它的紀錄裡，`run.py` 從那裡判，見下面「驗了什麼」）。
- **給誰的路徑**：init 不寫設定檔了（11-29 晚起，`ctl start -json` 整份設定放在指令裡；以前寫在 `/chan/cfg/`、再拼主機路徑給 `ctl start`），所以 init 的設定裡只剩 `host_packs`（只拿來對 `pack.json` 的 `inside`，見「第四件」）；**agent 不再知道主機路徑**（pack 1 不再帶 `SCN_HOST_WORK`；不過 `/proc/self/mountinfo` 照樣看得出 bind 的來源，見 daemon README「天空裡看得到的外面資訊」）。

### 請求通道與格式【擬】（11-29 晚加 `wait`、改 `start -json`、讀 `events`：改了、有測試、審查中）

| 項目 | 定的 |
|---|---|
| 通道 | 路徑型 unix socket（`SOCK_STREAM`），**每個 agent 一個**；一條連線最多用 60 秒（`conn_s`；過了這個時間的那則回覆帶 `"closing": true`、之後關；那時手上沒有請求就直接關、不另外送一行——第二次審查 M-1：以前會多送一行「太舊了」，client 當成下一則的回覆；要重連；認人只在接起來時做一次）：init 在自己可寫的 `/chan/<agent>/sock` 開，主機的 `chan/<agent>/` 只唯讀綁進那個 agent 的 pack（`--at /aosreq=…`），在 agent 裡是 `/aosreq/sock`。別的 agent 的天空裡沒有這條路 |
| 認人 | 每條連線接起來時：`SO_PEERCRED` 拿對方 pid，`SO_PEERPIDFD` 拿 pidfd；讀 `/proc/<pid>/cgroup`，前後各對一次 pidfd 還是那個 pid（中途死掉、pid 被重用就不信）；拿不到 pidfd 時只有 `ENOPROTOOPT`（舊核心沒這個選項）才退回只用 pid，`ESRCH`（對方已經走了）或別的錯一律拒；讀不到 cgroup、或 init 還不知道這個 agent 的 cgroup（還沒起完）也一律拒（以前 `None != None` 會放過）；**cgroup 要剛好是 `<daemon 的 cgroup>/p-<agent>-N/self`**（agent 自己與它直接生的行程）。`start -in` 起在它包裡的（`…/p-<agent>-N/p-<agent>.<名>-M/self`）一律拒：它們複製了 agent 的掛載樹、看得到 `/aosreq/sock`（`probe` 那項驗了） |
| 一則請求 | 一行 JSON 物件（UTF-8、`\n` 結尾），一條連線可以送很多行，一行回一行 JSON：`{"ok": true, …}` 或 `{"ok": false, "error": "…"}` |
| `start` | 必要 `op`、`pack`、`name`、`argv`；可選 `cwd`（預設 `/`）。回 `name`、`stdout`、`stderr`（agent 天空裡的 `/tmp/<name>.out`、`.err`）、`ctl_ms`、`init_ms`。**寫進 ctl 時已經 exec 了**（daemon 的「做完才回」）。init 寫給 daemon 的是一行 `start -in <agent> -json {整份設定}`（11-29 晚起；以前是設定檔的主機路徑） |
| `kill` | 必要 `op`、`name`；可選 `signal`（`TERM` 預設；只收 `TERM KILL INT HUP USR1 USR2 STOP CONT QUIT`） |
| `list` | 可選 `name`；回自己起的每一隻 `{"name", "state", "exit"}` |
| `wait`【擬，11-29 晚】 | 必要 `op`、`name`；可選 `timeout`（秒，0～30 的數字，預設 10；`true`、字串、`NaN`、負的、超過 30 都拒）。名字要是自己起的（不然 `not a proc you started`）。等到那隻的主行程結束（daemon 的 `state` 變 `dead`）就回 `{"ok": true, "name", "state": "dead", "exit": "code 0"／"signal 9 SIGKILL", "t_exit": daemon 記的結束時間（1970 起的秒，毫秒精度）}`；已經結束的當場回；到時間回 `{"state": "alive", "timed_out": true}`。**不會超過那條連線的年紀**（`conn_s`，60 秒）：到了就回 `timed_out`、帶 `"closing": true`。等的時候同一個 agent 的另一條連線把它 `forget` 了：`name …: forgotten while you waited`。一次等一隻；要同時等幾隻就開幾條連線（最多 4 條）。回覆不帶 daemon 的事件序號（全 daemon 共用一套號碼，看得出別的 agent 多忙）。`aosreq.Procs.wait(name, timeout)` 會一次問 10 秒、問到結束或時間到 |
| `forget` | 必要 `op`、`name`；要已經死了；init 下 `forget -k` |
| 別的鍵 | 一律拒（`keys not taken: …`），重複的鍵也拒（`duplicate key`）。**init 自己組設定**：拿受信任的 `pack.json`（去掉 `description`、`inside`，其餘只准 `env ns root_size uid locks net`），加上 `name`、`argv`、`cwd`、`stdout`、`stderr`；agent 給不了 `ns`、`uid`、`role`、`locks`、`net`、`env`、`stdout`、`inside`、`daemon_access`、整份設定 |
| `pack` | 一個名字（`[a-z][a-z0-9-]{0,31}`），而且要在 init 設定裡**這個 agent 的名單**上（agent：`tool`、`watcher`；evil：`evil-tool`）；讀的是 init 天空裡的 `/packs/<名>/pack.json`（主機 `packs/`；**小 init 這種擺法裡 agent 的天空沒有 `/packs`**——以前每個 agent 都唯讀綁了整個 `packs/`，evil 讀得到 `/packs/init/pack.json` 裡的主機 `chan` 路徑和別的 agent 的包；init 也查那個夾不是 symlink、是自己的、`pack.json` 不跟 symlink 開）；`pack.json` 的 `inside` 要正好是這個 agent 的 pack，不然拒 |
| 起在哪 | **一律 `start -in <問的那個 agent>`**，從連線認出的人決定，請求裡沒有這個欄位 |
| `name` | `[A-Za-z0-9][A-Za-z0-9_-]{0,39}`（沒有點、空白、換行，不以 `-` 開頭）；daemon 裡的名字是 `<agent>.<name>`，所以每個 agent 自己一份名字，碰不到別人的（agent 的名字沒有點）。所有字串（含鍵）要能照嚴格 UTF-8 編碼，單獨的代理字元（`\ud800`）回 `not UTF-8` |
| `argv` | 1～64 個字串，不含 NUL，每個 ≤4096 位元組、合計 ≤6000 字；`argv[0]` 要絕對路徑 |
| `cwd` | 絕對、乾淨（`normpath` 不變、不以 `//` 開頭）、不含 NUL、≤1024 |
| 上限（每個 agent） | 一行 ≤8192 位元組（超過回錯、關連線）；一行開了頭 2 秒內要收完（slow-loris）；連線閒 10 秒關（`run.py` 設 3 秒好測）；同時 4 條連線（第 5 條起回 `busy`、關掉）；每秒 200 則、可先用 100 則（token bucket，多的回 `too many requests`）；活著的 proc 16 隻（主行程活著，**或它的 cgroup 裡還有行程**：init 讀 `cgroup.events` 的 `populated`；第二次審查 L-1；讀不到的也算活著，第三次審查 L-4）、留著的名字 64 個；回覆 2 秒送不出去就關連線；`wait` 一次最多 30 秒、不超過連線的年紀，同時最多 4 個（就是 4 條連線），每個吃一則請求額度，等的時候只睡在那個 agent 自己的條件變數上（daemon 的事件由 init 那條讀的轉過來）；一行收完後同一次送來的下一行前半段，從那時起算 2 秒（以前是閒置 3／10 秒再加 2 秒）；**daemon 拒掉的 `start` 每個 agent 60 秒內最多 20 次**（還在等 daemon 回的 `start` 也先算進去，第二次審查 L-3），再多的 init 自己先回 `too many failed starts`、不寫設定檔、不問 daemon |
| 出錯時 | 每條連線一條執行緒，什麼錯都接住、只回 `{"ok": false}`；開不了執行緒就把連線名額還回去；收連線的那條也接住一切。處理請求時沒料到的錯記在 `handler_errors`，**不影響 init 的退出碼**（只有 init 自己的錯，例如起不了 agent，記在 `errors`、退出 1） |
| daemon 的錯 | daemon 拒了的時候 agent 只拿到固定一句 `the daemon refused the request (the reason is in the init's log)`；daemon 的原文（可能有主機路徑）只記在 init 的紀錄 |
| 設定 | **不寫檔了**（11-29 晚）：`json.dumps(設定, ensure_ascii=False, separators=(",", ":"))` 一行，接在 `start [-in <agent>] -json ` 後面一次 `os.write` 進 ctl。字串裡的換行等控制字元 json 本來就寫成 `\n`、`\u0001`，daemon 收；`ensure_ascii=False` 讓非 ASCII 字照 UTF-8 的大小（`\uXXXX` 最多放大 3 倍）。整行超過 131072 位元組 init 先拒（`start too big`，不送 daemon）；agent 給得了的 `argv` 最多 6000 字（UTF-8 最多約 24 KB），只有 `pack.json` 本身很大才碰得到。以前：設定檔寫在 `/chan/cfg/<名>.json`、`ctl` 回來就刪（審查 M1 之前從不刪） |
| 工具結束的消息【擬，11-29 晚】 | init 起來第一件事（起任何 agent 之前）開 `/aos/events`，一條執行緒一直讀（daemon 的事件流，新開的從「現在」讀，所以先開就不漏）。只用 `exit <名> pid N …` 與 `lost A..B` 兩種行：`<agent>.<名>` 照第一個點拆出 agent，只交給那個 agent 的表（名字沒有點、剛好是某個 agent：那個 agent 自己結束了）；表上沒有的（別人的、忘掉了的）丟掉。表上記著每隻起完當下讀的 ns pid，`exit` 的 pid 對不上（同名、忘掉後再起的舊那隻）不算；`start` 還沒回來就到的 `exit` 先記著，回來對上 pid 才算。`lost A..B`（init 落後到 daemon 留的 1024 則被擠掉）：每個 agent 表上還沒結束的，各讀一次 `/aos/procs/<名>/state`。讀的那條只解析、改表（拿那個 agent 的表鎖，誰拿它都只改 dict、不讀 `/aos`、不寫 ctl；`09070522c` 的審查 L-2 之前 `start` 會拿著它數活著的 proc，最多約 30 次讀 `/aos`，修了）、叫醒等的人；不送東西給 agent、不碰 ctl、不等任何 agent。`events` 讀到 EOF 或出錯：等著的 `wait` 全醒、各讀一次 `state`；agent 結束改回讀 `state` |
| ctl 輪流 | ctl 一次只寫一道（daemon 本來就 `EBUSY`）；**每個 agent 同時最多一道在等**，大家照先來後到排（號碼牌），所以一個 agent 的兩道之間，別的在等的 agent 每個都輪到一次；一個慢的 agent 最多讓別人多等它一道（以前是一把普通的鎖，誰搶到算誰的） |
| init 自己的紀錄 | 被拒的次數按固定的原因記（`name`、`pack`、`not JSON`…，不放請求裡的字；認不得的算 `other`，最多 200 個鍵）；`errors`、`handler_errors` 各最多 100 則；每隻 proc 的紀錄最多 500 隻（多的只計數）；被拒的連線（認人沒過）按 agent 分開記，每個 agent 全數計數、留最早 10 筆與最後 10 筆（第二次審查 L-4；以前全部合起來最多 100 筆，一個 agent 就能塞滿） |

### 驗了什麼（`run.py --mode small-init`，101 項全過；第四件的審查修正前是 96 項、第一次審查前是 60 項、第二次審查前是 75 項、第三次審查的低風險修正前是 78 項、改用 `start -json`／`events` 前是 82 項，見下面「第一次審查之後」「第二次審查之後」「第三次審查」「第四件」）

- **故事那 24 項照跑**，差別只有三項換了說法：第 1 項變成「init 與 agent 都跑完、daemon 退出 0、兩邊都沒記錯」；cgroup 那串變成 `…/p-agent-N/p-agent.tool1-M/self`；「agent 有 `/aos`」變成「工具與 agent 都沒有 `/aos`、`/cgroup`」。外層、內層 cgroup 上限、watcher 的 cgroup 在 agent 底下，改從 init 的紀錄判（agent 讀不到 `/cgroup`）。
- **agent 是普通 proc（5 項）**：自己的 Landlock domain（`landlock: own domain (ABI 7) … scoped: signal, abstract unix socket`）、沒有 `/aos`；試遍每個別的行程的 `/proc/<pid>/root|cwd/aos/ctl|status`：8 次全 `EACCES`；對 init 與 daemon 送訊號 0：`EPERM`（ABI 7 的 signal scoping）；它要的每一隻都是 `start -in agent`、cgroup 在它底下、pack 是 `tool`／`watcher`（26 隻）；沒拿到主機路徑；量到多一跳的時間。
- **惡意 agent 的 42 種嘗試**（`evil.py`，各一項；下表是原本的 27 種，第一次審查後加的 8 種在下面「第一次審查之後」，第二次審查後加的 1 種在「第二次審查之後」，`wait` 的 6 種在「第四件」）＋**從 init 那邊看的 5 項**＋**兩隻 agent 同時跑的 4 項**＋**init 不留設定檔、agent 的包沒有 `/packs` 2 項**：

| 嘗試 | init 怎麼做 |
|---|---|
| 1 MiB 不換行 | 到 8192 位元組回 `request longer than 8192 bytes; closing`、關；下一則 0.3 ms 就回 |
| 壞 JSON、不是 UTF-8、4000 層 `[`、不是物件（陣列、字串、數字、null）、空行、不認得的 `op` | 各回 `not JSON (…)`／`a request is one JSON object`／`op must be one of …` |
| 同一鍵兩次（第二個 `pack` 是別人的） | `duplicate key 'pack'` |
| 送半行就斷線；一直送、從不讀回覆（送了 116900 位元組） | 斷線的那條直接收掉；不讀的那條 2 秒送不出就關；這段時間別條照樣 0.5 ms 內回 |
| 夾帶 `ns`（`/` 可寫綁進來）、`uid`、`role`、`locks`（關 Landlock）、`net host`、`env`（`LD_PRELOAD`）、`stdout /etc/passwd`、`inside`、`daemon_access`、`daemon_path`、`config`、`binds`、`in`、`parent` | 14 種都 `keys not taken` |
| 整份 daemon 設定當請求（`pack.json` 全部＋可寫綁 `/home`＋`uid`） | `keys not taken: [description, env, inside, locks, net, ns, uid]` |
| 別人的 pack（`tool`、`watcher`）、agent 的 pack、init 的、自己最上層的 | `pack …: not one of yours (evil-tool)` |
| pack 名的路徑把戲：`../agent`、`evil-tool/../tool`、`/packs/tool`、`evil-tool/`、`.`、`..`、空、300 字、NUL、大寫、尾巴空白、換行、`~`、`*`、數字、null、陣列、物件 | 18 種都拒 |
| 名字把戲：`x\nkill agent KILL`（換行＝第二道 ctl）、空白、`../x`、`-in`、`-k`、`a.b`、`agent.tool1`、空、41 字、NUL、tab、非字串 | 14 種都拒 |
| `argv`／`cwd` 把戲（不是陣列、空、65 個、非字串、相對路徑、NUL、5000 位元組、`..`、`//`、1100 字） | 13 種都拒 |
| `kill`／`forget`／`list` 不是自己起的（`agent`、`init`、`evil` 自己、`tool1`、`watcher`、`agent.tool1`、`agent.watcher`、`../agent`） | 24 則都拒：帶點的、`../agent` 過不了名字格式；其他的會變成 `evil.<名>`，它沒起過，`not a proc you started` |
| `kill` 帶壞訊號（`KILL\nforget init`、`9; kill init`、`SEGV`、`9`、空） | 都拒；之後 `KILL`＋`forget` 自己的那隻照常 |
| `list` | 只列自己的 |
| 先把 `/tmp/sl.out` 放成 symlink，再要 `sl` | daemon 拒（`StartFailed stdout /tmp/sl.out in evil's ns (a symlink is on the way…)`，daemon 審查 N3 那道）；init 回錯、表上不留；symlink 指的檔沒被寫 |
| 起 20 隻 `sleep 30` | 第 17 隻 `too many procs: 16 running (limit 16)`；殺完、忘完一隻不剩 |
| 起 20 隻 `sh -c 'sleep 30 & exit 0'`（主行程馬上結束、`sleep` 留在背景）（第二次審查後加） | 16 隻都是 `dead`，第 17 隻照樣 `too many procs`；`forget`（`forget -k`）之後再起照常 |
| 同時開 40 條連線 | 留 4 條，36 條回 `busy` 關掉；之後照常 |
| 一次寫 2000 則 `list` | 照順序回：100 則 ok、1900 則 `too many requests`（0.01 秒內）；0.6 秒後照常 |
| slow-loris（每 0.3 秒一個位元組） | 2.0 秒切掉（`request not finished within 2.0 s`）；這段時間別條 0.3 ms 回 |
| 開了連線不說話 | 3.00 秒關（`idle 3 s`） |
| 在自己包裡起 `probe`，`probe` 經複製來的 `/aosreq/sock` 用 evil 的名義要起東西 | 看得到 socket，但 `refused: requests are taken only from agent evil itself`；init 的紀錄裡被拒的連線只有這一條（cgroup `…/p-evil-N/p-evil.probe-M/self`） |
| 找 `/aos`、`/cgroup` | 沒有 |
| 全部做完 | init 照樣 0.3 ms 回、照樣替它起 proc；init 沒記任何錯、退出 0 |
| 從 init 看 | evil 起成功的只有 19 隻（`sig`、`c0`～`c15`、`probe`、`last`），全是 `evil-tool`、parent `evil`（審查後另加 `h…` 那些，全是 `evil-slow`、parent `evil`）；最上層除了 agent 沒別的 |

**順序照實說**：init（`sinit.py`）先寫了骨架，接著寫 `evil.py` 的 27 項，再第一次跑；當時沒有先對一隻「什麼都轉送」的 init 跑過一次證明這些測試會失敗。**後來 fable 只讀審查時補做了**：拿 4 隻故意寫鬆的 init（v1～v4）跑這 60 項，4 隻都被抓到：v1 53／60、v2 57／60、v3 51／60、v4 2／60（每隻都有失敗的項）。第一次跑抓到兩個真的問題：(1) 名字 `-in`、`agent` 收了（daemon 裡是 `evil.-in`、`evil.agent`，因為加了前綴，碰不到別人，但收緊成不以 `-` 開頭，測試改成拿 `agent.tool1` 試）；(2) agent 結束、init 關它的 socket 時，收連線那條把 `EBADF` 記成錯，init 以 1 退出、整個 daemon 退出 1。另外 evil 自己太快撞到每秒 200 則的上限，改成每則間隔 6 ms（上限本身另有一項測）。

### 第一次審查之後（11-29 約 16:30；修了、有測試、未再審）

fable 只讀審查（沒有高風險）抓到的，照這個順序做：先在 `evil.py`／`run.py` 加測試、對還沒改的 `sinit.py`（`git show HEAD:…`）跑、看它們失敗，再改 `sinit.py`。對舊 init 跑時下面每一項都失敗（另外 L6 的 `/packs` 是 `run.py` 組包時拿掉的，新測試對舊 init 跑時 `run.py` 已經改了，所以那項當時沒失敗——沒有單獨證明它抓得到；舊的情形是審查者重現的：evil 讀到 `/packs/init/pack.json` 裡的主機 `chan` 路徑）。

| 審查抓到的 | 改成 | 測試（對舊 init 的結果） |
|---|---|---|
| **M1（中）** 每次 `start` 在主機 `chan/cfg/` 留一個設定檔、從不刪，失敗的也留；換新名字、帶 7.6 KB 非 BMP 字的 argv（`ensure_ascii` 放大成約 23 KB），5 秒 581 個、13 MB | `ctl` 回來就刪（`finally`，成功失敗都刪）；`ensure_ascii=False`；daemon 拒的 `start` 每個 agent 60 秒內最多 20 次 | `run.py`：跑完 `chan/cfg/` 是空的（舊：留 288～404 個）；evil：60 次換名字的失敗 `start`（stdout 先放成 symlink、1200 位元組的 emoji argv）→ 最多 30 次到 daemon、其餘被 init 先拒（舊：60 次都到 daemon） |
| **M2（中）** ctl 只有一把普通的鎖：惡意 agent 讓自己的每個 `start` 佔住 ctl 很久，別的 agent 就排在後面 | 每個 agent 同時最多一道 ctl 在等，跨 agent 用號碼牌照先來後到（`FairCtl`）；init 記下每個 agent「等的時候別人先寫了幾道」的最大值 | 新加 `peer`（守規矩的 agent）跟 evil 同時跑：evil 開 4 條連線、4 秒內一直在 `evil-slow` 包（cpu 1%、遮 250 個夾，daemon 在新 child 裡要做的事多、又被限 cpu）起 `/bin/true`；peer 同時一直起、`forget`。檢查 (a) init 的紀錄：peer 等的時候別人最多先寫 1 道（舊：沒有這份紀錄，失敗）；(b) peer 看到的：每次 `start` 最多 1.5×evil 最長一道＋100 ms、p90 小於 2×evil 中位數＋30 ms（舊：p90 166 ms，界線 146 ms，失敗；新：p90 約 30～45 ms） |
| **L1（低）** 被拒次數的鍵含請求裡的字（`evil: name q000…` 一個名字一個鍵）；`errors`、`procs` 沒上限 | 鍵只用固定原因；各有上限（見上表「init 自己的紀錄」） | evil 用 150 個不同名字各被拒一次；`run.py` 查鍵 ≤40 個、沒有請求裡的字（舊：184～185 個鍵） |
| **L2（低）** `{"argv":["/bin/echo","\ud800"]}` → 寫設定檔時 `UnicodeEncodeError` → 記成 init 的錯 → init 以 1 退出 → daemon 退出 1 | 解析完先查每個字串（含鍵）能照嚴格 UTF-8 編碼，不行就是普通的壞請求；請求處理中的意外改記 `handler_errors`、不影響退出碼 | evil：argv、cwd、name、鍵裡放單獨的代理字元，4 則都要是普通的拒、不是 `init error`（舊：第一則 `init error (UnicodeEncodeError)`、daemon 退出 1） |
| **L3（低）** `cg != expect_cg`：對方剛走（讀到 `None`）而 init 還沒記下 agent 的 cgroup（`None`）時會放過 | `cg is None or expect_cg is None or cg != expect_cg` 一律拒 | 沒有測試（那個空窗只在 agent 起完之前，難造） |
| **L4（低）** `SO_PEERPIDFD` 任何錯都退回只用 pid | 只有 `ENOPROTOOPT` 退回；`ESRCH` 與其他錯拒 | 沒有測試 |
| **L5（低）** 認人只在接起來時做一次；一行之後同一次送來的半行拿到閒置＋一行兩段時間；開執行緒失敗時連線名額沒還 | 連線最多 60 秒；半行從那時起算 2 秒；開不了執行緒就還名額。**認人只做一次照舊**：agent 可以把連好的 socket 經 `SCM_RIGHTS` 交給它包裡的工具，60 秒內工具能用 agent 的名義發請求——這算 agent 自己要委託（風險第 4 條） | evil：`{"op":"list"}\n{"op":` 一次送，半行要在 3.2 秒內被切（舊：3.0 秒時回的是 `idle 3 s`，失敗）；60 秒上限沒測試 |
| **L6（低）** `/packs` 整個唯讀綁進每個 agent：evil 讀得到 `/packs/init/pack.json`（主機 `chan` 路徑）與別人的包；daemon 的錯原文回給 agent；`run.py` 的「沒拿到主機路徑」只看一個環境變數 | 小 init 這種擺法裡 agent、evil、peer 的包都不綁 `/packs`（init 從自己的天空讀）；daemon 的錯回固定一句；檢查改成：evil 收集自己的環境變數、`/packs`（有的話每個 `pack.json`）、收到的每一句錯，`run.py` 在裡面找主機暫存夾路徑；另查 agent 的 `pack.json` 沒有 `/packs` | 見上（`/packs` 那部分沒對舊 `run.py` 證明過） |
| 測試的洞：兩個 agent 從沒同時活著 | 加 `peer`，跟 evil 同時跑（上面 M2）；evil 一開始對 peer 活著的 `sleeper`、`t0`、`t1` 試 `kill`／`list`／`forget` | evil 那項都 `not a proc you started`；peer 最後看 `sleeper` 還活著 |
| 測試的洞：4000 層 `[` 在 Python 3.14 不會 `RecursionError` | 照舊（回的是 `not JSON`／不是物件，照樣拒；只是沒走到遞迴上限那條路） | — |

**跑了幾次（11-29 16:37～16:39，最後的程式）**：新編的 daemon（准 REFER，預設的 `build/bin/aos-daemon`）：`--mode small-init` 兩次都 75／75、`agent-init` 24／24；改 REFER 前的副本（`AOS_DAEMON_BIN=~/.aos/scratch/init-1129/aos-daemon-base`）：small-init 75／75、agent-init 24／24。peer 每次 `start`：中位數 24～33 ms、p90 51～75 ms、最長 114～131 ms；evil 每道 ctl 中位數 36～38 ms、最長 107～123 ms；init 的紀錄裡 peer 等的時候別人先寫的最多 1 道。`results/` 裡是新 daemon 那兩次。**照實**：這幾次用的 `../pack` 是 git 裡已提交的那份（`6f81da483`）——另一個 agent 正在改工作區的 `../pack`，當時改到一半（`build` 叫到還沒寫的函式），所以把 scenario 抄一份、配上已提交的 `pack` 跑（daemon、layers 用的是同一份）。對舊 init 的那幾次（看測試會失敗）是用當時工作區的 `pack` 跑的。p90 那條界線對舊 init 只差一點（166 對 146 ms），機器忙時可能不穩。

**daemon 那邊能做得更好的（只記，沒改）**：每道 ctl 的時間上限可以按「誰要的」分（現在 daemon 只有每步 10 秒逾時）；`start -in` 時 child 在 exec 前的工作算在 child 的 cgroup 裡，所以 cpu 壓很低的包會讓那一道 ctl 拖很久（這次 evil-slow 中位數約 35～58 ms、最長 100～230 ms）——daemon 可以在自己的 cgroup 做完設定再搬進去，或讓 ctl 不用等到 exec 才回。init 也還沒做「每個 agent 每分鐘 ctl 總時間」的額度。

### 第二次審查之後（11-29 約 17:00；修了、有測試、未再審）

第二次 fable 只讀審查（看 `51db7132b`，沒有高風險）抓到的。做法同上：先加測試（`peer.py`、`evil.py`、`run.py`），用還沒改的 `sinit.py`、`aosreq.py`（`git show HEAD:…`）跑一次 `--mode small-init`：77 項裡 5 項失敗（下表），再改。

| 審查抓到的 | 改成 | 測試（對舊 init、舊 client 的結果） |
|---|---|---|
| **M-1（中，上次改出來的）** 連線 60 秒上限只在每輪開頭查：過了 60 秒，init 先回一則，再**自己多送一行** `connection older than 60 s; closing` 才關；client 把這行當成下一則請求的回覆，`Procs.ask` 只對 `idle` 開頭的錯重連，所以 `start`／`kill`／`forget` 丟 `RuntimeError`（審查者用每 2 秒一次 `list` 在 62 秒重現） | init 不再送沒人問的「太舊了」：過了上限的那則回覆加 `"closing": true` 再關；等下一則時到了上限、手上又沒有半行，就直接關（client 看到 EOF）。`aosreq.Procs.ask`：收到 `closing` 的回覆照常交出去、下一則先重連；EOF／連線被重設或 `idle` 就重連、同一則再送一次（這兩種情形 init 都沒處理那則）；記重連次數 | `run.py` 把 `conn_s` 設 5 秒（像 `idle_s` 設 3 秒）；peer 用同一個 `Procs` 每 0.25 秒 `list` 一次、跑 6.5 秒，每則都要是自己的回覆（`ok`、有 `procs`、看得到自己的 `sleeper`），而且至少重連一次。舊的：26 則裡一則拿到 `connection older than 5 s`（失敗）；主 agent 也因此把 watcher 的狀態讀成 `?`，「init 與 agent 跑到底」那項也失敗。新的：26 則、重連 1 次、沒有錯的。evil 的 `hog` 迴圈（自己用 `Req`，4 條連線各跑 4 秒多）改成看到 `closing`／EOF 就重連 |
| **L-1（低）** 活著 16 隻的上限只看主行程：工具把迴圈丟到背景、自己結束，daemon 說 `dead`，背景的照跑、不算數 | 選「算數」：一個名字只要主行程活著、**或它的 cgroup 還有行程**（init 讀 `/aos/procs/<名>/cgroup/cgroup.events` 的 `populated 1`，cgroup 底下任何一層有行程都算）就算活著。留下的由 `forget`（init 下 `forget -k`）收。沒選「主行程死了 init 就殺掉剩下的」：init 要一直盯著每一隻，而且有的工具本來就是起了背景再走 | evil 起 20 隻 `sh -c 'sleep 30 & exit 0'`（每隻等到 `dead` 才起下一隻）：要第 17 隻被拒、16 隻都是 `dead`，`forget` 完再起照常、表上不留。舊的：20 隻都起了（失敗）；「從 init 看只有合法的起動」那項也因多出 `b16`～`b19` 失敗 |
| **L-2（低）** `FairCtl` 先拿號碼牌再進 `try`：`cv.wait()` 裡出例外，那張號碼牌永遠不輪完，之後每個人都卡住 | 等的那段也包進 `try`：出例外時如果正輪到自己就讓給下一張，不然把自己的號碼記成「跳過」，輪到時直接跳過 | `run.py` 在自己的行程裡載入 `sinit.py` 的 `FairCtl`：a 佔著、b 等的時候 `cv.wait` 丟例外、c 接著排；要 b 出錯、a、c 都輪到。對舊的 `FairCtl`（同一段程式另外跑）：c 卡住（失敗） |
| **L-3（低）** 失敗 `start` 的額度在送給 daemon 前查、回來才記：4 條連線同時送，可以超過額度 | 送出去還沒回的 `start` 也先算進額度（`inflight`），回來再改成真的成功或失敗 | 沒有新測試（原本「60 次失敗的 `start` 最多 30 次到 daemon」那項照過） |
| **L-4（低）** `peers_refused` 全部合起來最多 100 筆：一個 agent（例如自己的工具留在 backlog 的連線，對方已經走了）就能塞滿，後面的、別的 agent 的都看不到；`run.py` 查「被拒的只有 probe 一條」也會被這樣弄壞 | 按 agent 分開記：全數計數，留最早 10 筆、最後 10 筆 | `run.py` 的檢查改成：被拒的只出現在 evil 的 socket、裡面有 probe 那條、其他每條都是 evil 自己包裡的（`/p-evil.`）或對方已經走了（`?`）。這項對舊 init 也失敗，但只是格式不同（舊的是一個 list），不算證明了什麼 |
| **L-5（低，只記＋一道便宜的檢查）** init 的 `mountinfo` 看得到主機暫存夾路徑；agent 的包用 `--base /`，主機 `/var` 等都在它天空裡 | `run.py` 組完包、起 daemon 前查：主機暫存夾（`TMPDIR` 底下的 `pk1129s-…`）在 agent、evil、peer 每個包的天空裡都要被 tmpfs 蓋住（預設在 `/tmp`，每個包的 `/tmp` 是自己的 tmpfs），不然拒跑。**`TMPDIR` 要在 `/tmp` 底下**（例如 `/var/tmp` 不行） | 用 `TMPDIR=/var/tmp` 試：這次是 `pack` 自己先拒了（規矩 9：`/var` 包住 `--rw` 來源），沒走到 `run.py` 這道；這道另外對一個 `--base /` 的包手動查過（`/tmp/…` 蓋住、`/var/tmp/…`、`/home/…` 沒蓋住）。沒有寫成固定測試 |
| **L-6（低，只記）** daemon 的 stderr 每次 `start` 都多幾行，跑久了會長 | 沒改（daemon 那邊的事） | — |
| **L-7（低，只記）** init 結束時正在 `start` 的那幾則：設定檔可能留在 `chan/cfg/`（`ctl` 寫到一半 init 被收掉，`finally` 來不及刪）；每個 agent 最多 4 個（同時 4 條連線） | 沒改；`run.py` 跑完照舊查 `chan/cfg/` 是空的 | — |

**跑了幾次（11-29 約 17:00，最後的程式）**：照上次一樣，用 scenario 的抄本配 git 已提交的 `pack`（`git show HEAD:…`；另一個 agent 正在改工作區的 `../pack`）、`AOS_DAEMON_BIN=…/aos-daemon/build/bin/aos-daemon`。`--mode small-init` 78／78、`agent-init` 24／24。照實：L-3、L-5 沒有固定測試；M-1 那項靠 `conn_s` 設 5 秒測，60 秒的預設值沒有實際跑過。

### 兩種擺法並排

| | agent＝init（`agent-init`） | 小 init＋普通 agent（`small-init`） |
|---|---|---|
| agent 有 `ctl` 嗎 | 有（`/aos/ctl`、`/cgroup`） | 沒有；經 `/aosreq/sock` 問 init |
| agent 能起什麼 | 任何設定：最上層、任何主機路徑的 bind（可寫）、`uid`、`net host`、在任何一隻的包裡；`ctl mount` 進任何一隻 | 只能 `start -in` 自己，pack 只能是名單上的；只給 `pack`、`name`、`argv`、`cwd` |
| 能殺、能看誰 | daemon 裡每一隻（`kill`、`forget`、讀 `procs/*`、`/cgroup/*`） | 只有自己起的；看不到 cgroup 上限、`locks`、`ns`（init 有記，沒給它） |
| Landlock、uid | 沒有 Landlock（預設）；uid 0 | 自己的 Landlock domain；uid 0（Landlock ABI 7 擋了它對 init、daemon 送訊號） |
| 主機路徑 | 要知道（`SCN_HOST_WORK`，`ctl start` 要主機路徑） | 不給（init 知道）；`mountinfo` 照樣看得出 |
| agent 掛掉 | daemon 整個收掉（`on_init_exit exit`） | init 看到它死了；這個示範是「全部 agent 都結束才退出」，也可以重起它 |
| 起一隻工具：請求 → 已 exec（`/bin/true`，`start -in`，N＝20 中位數，每次跑一個數） | **1.54、1.57、1.67 ms**（p90 1.95～2.19） | **1.84、1.90、1.94、2.07、2.04、1.96 ms**（p90 1.93～2.43） |
| 其中 ctl 寫進去 → 回來 | 1.45、1.49、1.60 ms | 1.43、1.47、1.44、1.59、1.54、1.51 ms |
| 其餘（＝多一跳） | 0.06 ms（讀 `pack.json`、寫設定檔） | **0.44～0.50 ms**（六次：0.44、0.45、0.50、0.45、0.45、0.44；一來一回 unix socket、init 解析與檢查、讀 `pack.json`、寫設定檔再改名） |
| 工具結束怎麼知道 | 自己讀 `/aos/procs/<名>/state`（每 1 ms）；也可以自己開 `/aos/events` | 問 init 的 `wait`（init 讀 `events`、只轉自己起的；11-29 晚起）；daemon 記的結束 → agent 拿到約 0.9 ms |
| 起到死（`/bin/true`，N＝20） | 2.71、2.71 ms | 2.04、1.99 ms（反而少：A 是 agent 自己在 cpu 50% 的包裡每 1 ms 讀一次 `/aos`，B 是不受限的 init 讀【估，沒單獨量】） |

（16:10～16:16 交錯跑的，家機，凍住的 daemon；後面幾次另一個 agent 正在重編 daemon，機器比較忙，兩邊都慢了一點。）**多一跳約 0.4 ms**，跟起一隻 proc 本身（約 1.5 ms）比是多兩成多，跟工具自己跑的時間（故事裡 620 ms）比看不出來。

**另外看到的（兩種擺法都有，不是這一跳）**：偶爾一次 `start` 要 25～50 ms（agent＝init 那邊：watcher 31 ms、第一隻最上層 29 ms、`dropper` 46 ms；小 init 這邊：watcher 27～51 ms、`tool1` 2.4～42 ms、`min0` 26～31 ms、`dropper` 39～48 ms），多半是「前一隻跑了一陣子、剛被 forget 之後」或「閒了一陣子之後的第一次」，接著的就回到 1～2 ms。所以故事那次的 `tool1`（只量一次）在兩邊差很多，比較要看上面 N＝20 的中位數。原因沒查（在 daemon 那邊：ctl 寫進去到回來就花掉了）【估】。

### 風險比一比

**agent＝init**：agent 的一個錯（或被提示注入）就等於拿到使用者整個帳號：`ctl start` 收主機路徑，它可以起一隻把 `/home` 可寫綁進去的 proc；可以殺 daemon 裡任何一隻、`ctl mount` 進別人的天空；沒有 Landlock。好處：最直接、少一跳、一個 daemon 一個 agent 時沒有別人可以傷害。

**小 init**：agent 的錯最多傷到自己的包（名單上的 pack、自己起的 proc）。留下的：
1. **init 是受信任的程式、在讀不可信的位元組**：它的一個錯就是 `ctl` 全權。這裡的做法：程式小、每個欄位白名單、限長限量限時、init 也進 Landlock（`locks.landlock true`；daemon 的 Landlock 只擋建 block 裝置與 scoping，關不了多少）。沒做 fuzz。
2. **init 掛了整個 daemon 收掉**（`on_init_exit exit`）：任何一個 agent 讓它當掉就是全部停擺。42 項沒有一項讓它當掉（審查前有一項做得到：單獨的代理字元讓 init 以 1 退出，L2，修了），但這不是證明。
3. **agent 之間互相拖**：ctl 一次一道（daemon 本來就這樣）。**修了、有測試、未再審**：每個 agent 同時最多一道在等、跨 agent 照號碼牌輪，一個慢的 agent 最多讓別人多等它一道（審查 M2；上面「第一次審查之後」）。還在的：那一道本身可以很長（daemon 每步 10 秒逾時），agent 多了每個人要等的道數跟著多；上限是「每個 agent」各算的，agent 多了總量跟著多；沒有每個 agent 的 ctl 總時間額度。
4. **認人靠 cgroup 路徑**：agent 可以把連好的 socket（`SCM_RIGHTS`）交給它的工具、或幫工具轉送——這是 agent 自己要委託，算可以；要擋只能每則都重認（也擋不住轉送）。工具 pack 也可以直接 `--hide /aosreq`（這裡故意沒遮，好測 init 那道）。
5. **uid 0 的 agent**：這台 Landlock ABI 7 擋得住它對 init 送訊號（驗了 `EPERM`）；**ABI 小於 6（公司 WSL 的 6.6）擋不住**，uid 0 的 agent `kill` 得掉 init → 整個 daemon 停（daemon README「已知限制：uid 0 的 proc」）。那邊要給 agent `uid N`。這次沒試 `uid N`：pack 1 的 `/work`、籃子、`/llm/sock` 都是使用者擁有、0755，subuid 寫不進去、連不上，要一起改權限。
6. **`pack.json` 是信任的根**：誰寫得到主機的 `packs/`，誰就決定 agent 的工具拿到什麼。小 init 這種擺法裡 agent 看不到 `packs/`（審查 L6 之後拿掉了；agent＝init 那種照舊唯讀綁著，agent 要自己讀）。
7. **init 留在主機上的東西、自己的紀錄**：設定檔不寫了（11-29 晚，`start -json`；以前用完就刪）、紀錄有上限、daemon 拒的 `start` 有次數額度（審查 M1、L1；修了、有測試、未再審）。init 的退出碼不再受 agent 的請求影響（L2），但**agent 自己退出不是 0 時 init 照舊以 1 退出**（這個示範拿它當「有沒有跑完」的訊號）；惡意 agent 因此能讓 daemon 以 1 結束，不影響別的 agent 在跑的時候。

**README 第 10 條在這種擺法下變了**：agent 不是 init 了，所以 init 可以先起一隻網路 proc、再給 agent `net {"proc": 那隻}`（daemon 拒的只是「init 自己用 `net {"proc"}`」），工具在 agent 的包裡就進 agent 那份 network namespace；沒做。

### 第三次審查（11-29 傍晚；fable 只讀 `a9be12166`）

**沒有高風險，也沒有中風險**；未改動的副本 78/78、殘留 0。審查回答了四個重點：client「重送一次」不會讓東西跑兩次（重送只發生在 init 還沒讀到請求的情況；就算回覆真的丟了，重送的 `start` 撞到「名字已用」、`forget` 撞到「不是你起的」，`kill` 也只會落在同一個 agent 自己的名字上）；讀 `cgroup.events` 的路徑只用驗過的名字組、檔是核心產生的，工具離不開自己的 cgroup（天空裡沒有 cgroupfs、`mount -t cgroup2` 被拒）；FairCtl 的略過號碼牌不會漏、不會死結；前兩輪的修正沒有退步。

低風險 7 條（都碰不到別的 agent）：L-1 client 自己 30 秒逾時後沒關連線，晚到的回覆會被當成下一則的（跟舊 M-1 同類，要 daemon 一步非常慢才會發生）；L-2 重送沒有請求編號，極少數掉回覆時成功的 `start`／`forget` 會回報成失敗、`USR1` 這類訊號會送兩次；L-3 `closing` 後馬上重連可能拿到 `busy`（名額在 `finally` 才還）；L-4 讀不到 `state`／`cgroup.events` 時算成沒在跑（找不到 agent 能造成的方法）；L-5 每次 `start` 先數活的（最多 64×2 次讀 `/aos`）才做便宜的檢查；L-6 `kill`／`forget` 查完到輪到 ctl 之間，同一個 agent 別條連線可能已經換掉那個名字（只傷自己）；L-7 `run.py` 的 `hidden_in()` 兩個小地方（輸入是受信任的 `pack.json`）。

**之後（11-29 傍晚）修了小的、不改正常行為的、不用新設計的；未再審**（`run.py` 多一組行程內的小測試 `check_lows`，小 init 那組多 4 項）：
- L-1 **修了**：`aosreq.py` 的請求出了「init 關了」以外的錯（自己逾時、回覆不是 JSON），就關掉、丟掉這條連線，錯往上丟，**不重送**（init 可能已經收了）；下一則自己重連。有測試（假的 server 收了不回）。
- L-2 **不修**：要在格式裡加請求編號、init 記住做過的編號，算新設計；現在只在回覆真的丟了才碰到，碰到的也只有那個 agent 自己。
- L-3 **修了**：init 在送一條連線的最後一行（`closing`、`idle`、太長、一行太慢）之前就把名額還回去，client 馬上重連不會拿到 `busy`。有測試。
- L-4 **修了**：只有「`state` 讀到 `dead`、而且 `cgroup.events` 讀到 `populated 0`」才算沒在跑；讀不到、讀到別的都算在跑（寧可少給）。這個 init 本來就要 cgroup 開著，所以每隻都有 `cgroup.events`。有測試（假的 `/aos` 夾）。
- L-5 **修了**：`start` 先做便宜的檢查（名字用過、名字個數、失敗額度），最後才數活的；數到上限就停；「死了、cgroup 也空了」記在那筆上，之後不再讀（死了的不會再活，工具也沒辦法把行程放進那個 cgroup；同一個名字要先 `forget` 才能再起，那時是新的一筆）。有測試。上限的錯誤訊息裡的數字因此是「數到上限就停」的那個數。
- L-6 **不修**：要把「還是不是剛才那筆」的檢查搬進 ctl 那一輪裡（FairCtl 的路），改動比問題大；只傷那個 agent 自己。
- L-7 **修了**：`hidden_in()` 先看是不是物件、`dst` 是不是絕對路徑的字串，再取值；`dst` 也照主機的真路徑比。只有測試程式用，沒另寫測試。

**跑了幾次（11-29 約 17:30）**：照上次一樣用 scenario 的抄本配 git 已提交的 `pack`、`AOS_DAEMON_BIN=~/.aos/scratch/init-1129/aos-daemon-refer`：`--mode small-init` **82／82**（78 加 `check_lows` 的 4 項）、`agent-init` **24／24**，兩次殘留都是 0。L-6 照舊沒有測試；L-1、L-3、L-4、L-5 的測試都是行程內的（假的 `/aos` 夾、socketpair、假的 server），沒在真的 daemon 裡另外造那些情況。

### 第四件：改用 daemon 的 `start -json` 與 `events`（11-29 晚；【擬】；改了、有測試、審查過一輪：沒有高、中風險，低風險修了、未再審，見下面「第四件的審查」）

使用者 11-29 18:42「都先按照推薦」：aos-daemon 加了 `ctl start [-in PARENT] -json {…}`（daemon README「`start -json`」）與 daemon 目錄的 `events`（「事件流 `events`」）。下面「要改 daemon 才做得好的」前兩條就是這兩件，小 init 這邊跟著改。沒改 aos-daemon、aos-procfs、`../pack`、`../test.py`。邊寫邊跑用的是 19:41 編的 `build/bin/aos-daemon` 的副本（另一個 agent 正在改 daemon，先抄一份、用 `AOS_DAEMON_BIN` 指過去）；最後的程式用 20:07 編的 `build/bin/aos-daemon`（不設 `AOS_DAEMON_BIN`）跑：`--mode small-init` 兩次都 **96／96**、`agent-init` **24／24**，殘留都是 0（11-29 約 20:18；`results/` 是這幾次的）。

**設定不寫檔了**
- init 組好設定（受信任的 `pack.json`＋`name`、`argv`、`cwd`、`stdout`、`stderr`，跟以前一樣）後寫一行 `start -in <agent> -json {…}` 進 ctl；起 agent 自己是 `start -json {…}`（最上層，`stdout`／`stderr` 照舊是外面的路徑）。格式見上表「設定」那列。
- 拿掉的：`/chan/cfg/` 夾、寫檔再刪的那段（`write_cfg`／`drop_cfg`）、init 設定裡的 `host_chan`。第二次審查 L-7（init 結束時正在 `start` 的設定檔可能留下）因此沒有了。`run.py` 的「init 不留設定檔」那項改成「init 的夾裡只有 socket、自己的設定、自己的紀錄，沒有 `cfg/`」。
- 留著的：**daemon 拒的 `start` 每個 agent 60 秒 20 次**。它擋的是「一直叫 daemon 做會失敗的事」（每次都佔一道 ctl），跟有沒有檔無關；只是以前它也順便限制了留在主機上的檔。
- **`host_packs` 還要**：只拿來對 `pack.json` 的 `inside`（`pack build --inside` 寫的、外面的路徑）是不是正好這個 agent 的包。它不送給 daemon、不給 agent。`-json` 拿掉的只是「設定檔本身的路徑」；設定裡 bind 的來源照舊是外面的路徑（pack build 寫好的），daemon 照舊這樣讀。要拿掉 `host_packs` 得讓 pack 工具在 `pack.json` 另外寫一個不靠路徑的記號（例如包的名字或雜湊），沒做。
- **多一跳沒變**：請求 → 工具已 exec（`/bin/true`，N＝20 中位數）五次 2.62、2.21、2.26（19:41 的 daemon）、2.18、2.30 ms（20:07 的），其中 ctl 寫進去到回來 2.15、1.75、1.79、1.74、1.84 ms，其餘（多一跳）**0.48、0.42、0.46、0.45、0.45 ms**（以前寫檔再改名是 0.44～0.50）；agent＝init 那邊同一台三次：1.89、1.93、1.89 ms，其中 ctl 1.83、1.87、1.83，其餘 0.06。省下的寫檔、改名、刪檔大約被一行 `json.dumps` 抵掉，看不出差別。

**工具結束改成 init 轉 daemon 的事件**
- init 起來第一件事開 `/aos/events`（起任何 agent 之前；新開的從「現在」讀，所以這樣不漏），一條執行緒一直讀；只把 `exit` 交給名字所屬的那個 agent（細節見上表「工具結束的消息」）。agent 問 `wait`（上表）就睡在自己的條件變數上，`exit` 到了被叫醒。
- **拿掉的輪詢**：`agent.py` 的 `wait_dead` 在小 init 下改成一次 `wait`（以前每 1 ms、20 次之後每 10 ms 問一次 `list`）；`peer.py` 等每隻 `t…` 和最後的 `sleeper` 也改成 `wait`；init 等 agent 結束以前是 pidfd 加每 0.05 秒讀 `state`，現在是 agent 自己那行 `exit`（`events` 讀不下去時才退回讀 `state`）。`list` 照舊能用（`peer` 跨連線年紀那項、`evil` 的許多項、`agent` 讀 watcher 的狀態都還在用）；`agent.py` 留一段「舊的 `list` 輪詢」只為了比數字。
- **不可信的 agent 那些規矩照舊**：`wait` 跟其他請求一樣先認人（連線接起來時的 cgroup）、名字只能是自己起的、吃請求額度；一個 `wait` 最多 30 秒、不過連線年紀；同時最多 4 個（4 條連線）；回覆 2 秒送不出去就關。讀事件的那條不送東西給任何 agent、不等任何 agent，所以 agent 怎麼等、等多少、不讀回覆，都卡不到它（下面量了它的落後時間）。
- `list` 先看到 `dead`（`exit` 行還在路上）時，表上照樣記成結束、`exit` 用 `procs/<名>/exit` 的；之後到的 `exit` 行再補 `t_exit`。`start` 失敗、`forget` 時叫醒等那個名字的 `wait`（回 `forgotten while you waited`）。
- **`lost A..B`**：讀的那條落後到 daemon 的 1024 則被擠掉時，對每個 agent 還沒結束的各讀一次 `state`；`start` 送出去到回來之間遇到 `lost` 的，回來後也讀一次。這次跑的時候沒發生（init 每則都在 2 ms 內讀到）；只有行程內的測試（餵一行 `lost 11..20`）。

**測試（新的 14 項；82 → 96）**

| 項 | 在哪 | 驗什麼 |
|---|---|---|
| 讀事件（行程內） | `run.py` `check_events` | 假的 `/aos` 夾、手餵的行：`exit ab.x` 只到 agent `ab`、不到 `a`（名字前綴撞到）；舊 pid（同名再起的上一隻）不算；`start` 還沒回就到的 `exit` 先記著；壞行（空行、少欄、pid 不是數字）跳過；agent 自己的 `exit`；`lost` 讀還活著的那幾隻的 `state` |
| `wait`（行程內） | 同上 | 被 `exit` 那行叫醒（0.6 秒時餵、0.6 秒醒，不是等到時間）；`timeout` 0.3 到了回 `timed_out`；讀的那條結束（餵 EOF）時等著的醒來、改讀 `state` 拿到 `signal 15 SIGTERM` |
| init 經事件知道 agent 結束 | `run.py` | agent、evil、peer 三隻都是 `events` |
| agent 用 `wait` 等工具 | `run.py` | 36 次 `wait` 都等到 `dead`；daemon 記的結束 → agent 拿到回覆中位數 0.81 ms |
| 讀的那條讀到底、沒丟 | `run.py` | 945 行、308 個 `exit`，交給 agent 69、peer 154、evil 85，別人的 0、舊 pid 0、`lost` 0 |
| init 不寫設定檔 | `run.py` | 改寫的那一項（見上） |
| evil：等不是自己的 | `evil.py` | peer 活著的 `sleeper`、`t0`、`t1`，`agent`、`init`、帶點的名字，11 種都當場拒（0.07 秒） |
| evil：壞的 `timeout` | `evil.py` | 負的、31、1e9、字串、`true`、`null`、陣列、物件、`NaN`、`Infinity`、`-Infinity`、多一個鍵：12 種都拒 |
| evil：同名不串線 | `evil.py`＋`run.py` | evil 起自己的 `t25`、`t26`、`t27`、`sleeper`（`sleep 30`），4 條連線各 `wait` 4 秒（`sleeper` 那條要 30 秒）；這段時間裡 peer 自己的 `t25`～`t27` 正好結束（`run.py` 從 init 的紀錄確認 3 個都在那段時間裡）；evil 的 3 個都等到時間、回 `alive`，沒被別人的叫醒；第 5 條連線 `busy` |
| evil：等一輩子 | `evil.py` | 要 30 秒的那個在連線年紀（這裡設 5 秒）回 `timed_out`、`closing: true`（5.00 秒） |
| evil：殺了就醒 | `evil.py` | `kill KILL` 之後 4 個 `wait` 都當場回 `dead`、`signal 9 SIGKILL`（0.03 秒） |
| evil：大量 `wait` 不讀回覆 | `evil.py` | 一條連線一直送 `wait`（對一隻已經死的、`timeout 0`）、從不讀：送了約 49 KB 之後 init 的回覆 2 秒送不出去、關掉那條；另一條的 `list` 0.53 ms |
| peer 在被攻擊時照常 | `run.py` | peer 152 次 `wait` 都是 `dead`、`code 0`；結束 → 拿到回覆中位數 0.83 ms、最多 1.7 ms |
| 讀的那條沒被卡住 | `run.py` | daemon 記的時間 → init 讀到：中位數 0.50 ms、最多 1.06 ms（整次，包括 evil 做上面那些的時候），沒有 `lost` |

**照實說**：這些測試是跟程式一起寫的，**沒有先對舊的 init 跑看它們失敗**（舊 init 沒有 `wait`、沒有 `Reader`：`evil` 的「拒」那兩項對舊 init 也會過——它回的是 `op must be one of`；行程內那兩項在舊 init 上會直接出錯）。peer 的 `SCN_PEER_S` 從 6 秒調成 14 秒：evil 多了約 6 秒的 `wait` 測試，不調的話 peer 起動的那段就碰不到 evil 灌 `evil-slow` 那段（公平輪流那兩項）。

**數字（家機；三次：19:41 的 daemon 一次、20:07 的兩次；N＝20 中位數，`sleep 0.05` 那兩列 N＝10）**

| 量什麼 | 數字 |
|---|---|
| daemon 記的結束時間 → agent 拿到 `wait` 的回覆 | **0.95、0.79、0.81 ms**（p90 1.1～1.17、最多 1.76；每次 36 隻）；peer 在被攻擊時 0.88、0.86、0.83 ms（最多 4.46、1.43、1.70；每次約 153 隻）。時間是 daemon 寫在事件裡的 UTC（毫秒）對 agent 的 `time.time()`，所以有 ±1 ms 的誤差 |
| init 讀到一行事件的落後 | 中位數 0.51、0.52、0.50 ms，最多 2.14、1.03、1.06 ms（每次約 940 行） |
| 起 `/bin/true` 到知道它死了：`wait` vs 舊的 `list` 輪詢 | 2.36 vs 2.30、2.27 vs 2.24、2.40 vs 2.40 ms：**一樣**。`/bin/true` 在 `start` 回來之前就死了，第一次 `list` 就看到 `dead` |
| 起 `/bin/sleep 0.05` 到知道它死了：`wait` vs `list` 輪詢 | 82.8 vs 89.9、85.9 vs 84.4、82.7 vs 86.8 ms：**看不太出來**。照算法輪詢平均晚約 5 ms（前 20 次每 1 ms 看一次、之後每 10 ms），但 `sleep 0.05` 本身每次差到 ±5 ms，N＝10 蓋過去了。看得出來的是請求數：輪詢一隻要問約 25 則（每秒 200 則額度的一成多），`wait` 一則 |
| 多一跳（請求 → 已 exec） | 0.42～0.48 ms（見上） |

**還開著的**
- `wait` 一次只等一隻、不推行（沒問就送的行）：保住「一條連線一問一答」，client 不用分辨回覆跟推送；要等很多隻就輪流等，或開到 4 條。要不要加「等我的任何一隻」【擬，沒做】。
- 一隻工具的主行程死了、背景還有行程（`populated 1`）時，`wait` 照樣回 `dead`（跟 daemon 的 `state` 一樣）；活著的上限照舊算它（第二次審查 L-1）。`wait` 不等 cgroup 變空。
- `t_exit` 是 daemon 的時間（毫秒），agent 看得到自己工具什麼時候死；不帶事件序號。
- `lost` 那條路只有行程內的測試；真的 daemon 上沒造出來（要讓 init 落後 1024 則）。
- daemon 結束時 init 那條讀到 EOF；這個示範是 init 先結束、daemon 跟著收，所以沒走到。

### 第四件的審查（11-29 晚；fable 只讀 `09070522c`；修了、有測試、未再審）

沒有高風險、也沒有中風險。低風險四項加一個小地方，都改在 `sinit.py`：

- **L-1**：init 的 `wait` 紀錄（`LOG["waits"]`）是拿 agent 的表鎖改的，不是拿 `log_lock`；結束時 init 拿 `log_lock` 把整份紀錄寫出去，這時剛好有 `wait` 結束、多了一個鍵，就會 `dictionary changed size during iteration`，init 以 1 退出（等於 agent 的請求改了 init 的退出碼）。改成：回覆在表鎖下算好，紀錄另外拿 `log_lock` 改；每個 agent 的那格在它起之前就先建好；寫紀錄改成 `write_result()`：在 `log_lock` 下先轉成字串、再寫檔，出錯只說一聲、最多試 3 次，不改退出碼。
- **L-2**：`start` 拿著表鎖數活著的 proc（每隻最多讀 2 次 `/aos`，最多約 30 次）；讀事件的那條每個 `exit` 都要這把鎖，所以會被排在後面。改成：表鎖下只做便宜的檢查、先把名字記成 `starting`、抄一份表，放鎖之後才讀 `/aos` 數；同時另一條連線的 `start` 會把這個 `starting` 算成活的，所以兩個一起也超不過上限；超過就拿鎖把自己那格拿掉。`running()` 記「確定結束了」那個標記時才短暫拿鎖。上表「工具結束的消息」那句「誰拿它都只改 dict」以前不對，現在對了。
- **L-3**：`kill`、`forget` 收還在 `starting` 的名字，`forget` 能在 `start` 還沒回來時把那格刪掉，`start` 回來再用 `setdefault` 建回一格（表上有、但不是照正常路徑來的）。改成：`kill`、`forget`、指名的 `list` 遇到 `starting` 回 `name x: still starting`（`wait` 照樣可以等它）；`start` 回來時那格不在、或不是自己建的那格，就不建回來，記一則 init 錯誤、回錯。
- **L-4**：`list` 與 `lost` 之後的重讀，在鎖外讀 `state`，再把「現在叫這個名字的那格」標成結束；中間若那個名字被忘掉又起了一隻新的，新的會被標錯。改成記住讀的是哪一格（同一個物件），鎖下確認還是那一格才標；`forget` 刪表也只刪自己看過的那格，`wait` 等的那格被換掉就回 `forgotten while you waited`。
- **小地方**：讀 `status` 找 `aos_ctl_error:` 那行用 `split("\n")`，不用 `splitlines()`（它連 U+2028、U+0085 也當換行）。`agent.py`（agent＝init 那種）一樣改了。

**測試**（`run.py` 的 `check_review4`，行程內、假的 `/aos` 夾，5 項，96 → 101）：L-1 40 個 agent 一直 `wait`（每輪清掉 `waits` 讓鍵一直新增）、同時 1.5 秒內一直寫紀錄（約 2000～3000 次）都寫得出來，寫到不存在的夾回 False、不丟例外；L-2 `start` 數 10 隻（每隻 30 ms）的時候餵一個那個 agent 的 `exit`，0.0 ms 就處理完（舊的 300.6 ms）；L-3 `starting` 的時候 `kill`、`forget`、`list` 都回 `still starting`，`start` 途中那格被拿掉時不建回來、正常的 `start` 照樣完成；L-4 讀 `state` 中途換成新的一格，`list` 與重讀都不標它；小地方：`status` 裡一行中間夾 U+2028 再接 `aos_ctl_error: SPOOF`，拿到的是真的那行。**先對舊的跑過**：同樣 5 項拿 `git show HEAD:` 的 `sinit.py` 跑，5 項都失敗（L-1 `RuntimeError: dictionary changed size during iteration`、L-2 300.6 ms、L-3 途中被拿掉的那格又建回來了（`starting` 那半在舊的上看不出來：舊的 `start` 拿著表鎖數，`kill`、`forget`、`list` 等到它失敗、那格已經沒了，回 `not a proc you started`）、L-4 新的那格被標成結束、拿到 `SPOOF`）。整場（不設 `AOS_DAEMON_BIN`，用現在編的 daemon）：`--mode small-init` 兩次都 **101／101**、`agent-init` **24／24**，殘留都是 0（11-29 約 20:33）。

還開著的：`forget` 從檢查到寫 ctl 之間，同一個 agent 的另一條連線若剛好忘掉又起了同名的一隻，`forget -k` 會落在新的那隻上（都是那個 agent 自己的 proc，碰不到別人）；L-3 的「那格不見了」照現在的程式碰不到，只有行程內的測試。

### 要改 daemon 才做得好的

- ~~**`ctl start` 的設定檔要主機路徑**~~ **daemon 做了（`start -json`），小 init 跟上了**（上面「第四件」）：`host_chan` 拿掉了；`host_packs` 還在（只用來對 `inside`）。
- ~~**沒有「它死了」的事件**~~ **daemon 做了（`events`），小 init 跟上了**（上面「第四件」）：init 讀事件、轉給 agent 的 `wait`；agent、peer、init 都不再輪詢。
- **工具讀不到自己的上限**（下面第 3 條）：init 讀得到 `/cgroup`，可以放進 `list` 的回覆（沒做，要定給不給）。
- **偶爾 25～50 ms 的 `start`**：見上面，兩種擺法都有，在 daemon 那邊。11-29 晚又看到一次：`start` 之前先停 0.3 秒，接著那次 `start` 幾乎都要 20～40 ms（停了就慢，跟「閒了一陣子之後的第一次」同一件事）。

### `/.aos/kernel/exec` 接到小 init（T4，11-30）【擬】

（使用者 11-30「都先按推薦」「做」；可以單獨撤。**改了、有測試、審過一輪（低風險修了、未再審）**，審查見 pack README〈[第一輪審查](../README.md#第一輪審查11-30)〉，這邊的兩條（L3、L4）在本節最後。 pack 那邊的佈局與規矩見 [pack README〈裡外同一個樣子〉](../README.md#裡外同一個樣子pack-夾本身就是一個-kernel-的夾t411-30擬使用者-11-30都先按推薦做可以單獨撤)。）

- **接法**：small-init 時 agent 的包多兩個選項：`--exec layers/sinit/opt/sinit/entry.py`（唯讀綁在 agent 的 `/.aos/kernel/exec`）與 `--env AOS_EXEC_PACK=tool`。`entry.py` 是 sinit 這邊的檔（init 的子層，agent 寫不到），約 110 行 Python：`/.aos/kernel/exec CMD [ARGS…]` 送一則跟 agent 在 `/aosreq/sock` 上送的**一模一樣**的 `start`（`pack`＝`$AOS_EXEC_PACK`、`name`＝`x`＋8 個十六進位亂數、`argv`、`cwd`＝目前的夾，不乾淨就 `/`），接著用 `wait` 等到結束、印出它的 stdout／stderr、`forget`、刪那兩個檔，退出碼＝那隻的（被訊號殺是 128＋N）；init 拒、或連不上 init 時退 125，stderr 印 init 的原話；叫法錯（沒給 CMD、沒有 `AOS_EXEC_PACK`）退 2。所有檢查與額度都是 init 的，入口沒有自己的規矩：它只是同一則請求的另一種送法。（T4 時 `sinit.py` 沒有改；審查 L3 之後改了一處，見本節最後。）
- **為什麼 pack 用環境變數**：規劃第四節的叫法只有 `<入口> CMD [ARGS…]`，請求要一個 pack 名字；放在包的 `env` 裡（組包的人給預設），agent 自己改了也只能挑它名單上的（init 照樣查）。
- **預設那種擺法**（agent 自己是 init）沒有給 `--exec`，agent 的 `/.aos` 是 `decl layers pack`。

`run.py` 多的項（agent 跑完故事之後在 `entry_checks()` 做，紀錄在 `result.json` 的 `entry`、`aos_layout`）：

| 項 | 結果（`results/run-small-init.json`） |
|---|---|
| 兩種擺法：agent 的 `/.aos` 長什麼樣、`/.aos/decl/aos/description` 是 pack 1 的說明（預設那種這是唯一新加的項） | 預設 `decl layers pack`；small-init `decl kernel layers pack` |
| `/.aos/kernel/exec` 唯讀、來源是 `--exec` 的 `entry.py` | 開來寫 `EROFS`、掛載 `ro` |
| `/.aos/kernel/exec /bin/sh -c '…; exit 7'` | 退 7、輸出照回；cgroup `…/p-agent-2/p-agent.x<亂數>-71/self`；工具包遮的 `/work/agent` 在那隻裡是空的；`pwd` 是 `/work`；init 的紀錄記成 pack `tool`、parent `agent`。整個呼叫 27～45 ms（三次各 44.9、31.0、27.5 ms；兩次 Python 起動加四則請求；socket 那條 `start` 本身約 2.8 ms） |
| 不在名單上的 pack（`AOS_EXEC_PACK=evil-tool`） | 退 125、`pack evil-tool: not one of yours (tool, watcher)`，跟同一則請求直接送 socket 回的字一樣 |
| 相對的 CMD（`true`） | 退 125、init 的 `argv[0]: an absolute path in the pack's sky` |
| 同一份額度：先用 socket 起 `sleep` 起到被拒（16 隻），再叫入口 | 入口也是 `too many procs: 16 running (limit 16)`、退 125 |
| 收窄：agent 用 `tool` 包起一隻 `kidx`，它跑 `/.aos/kernel/exec /bin/echo SIBLING` | `/.aos` 是 `decl kernel layers pack`，但那個 `kernel/exec` 是工具包的蓋子（`build --inside` 看到 agent 的包有 `/.aos/kernel/exec` 自動加的）：退 126、印 `not offered here … a narrower child …`，`SIBLING` 沒印 |
| 收窄：`kidx` 跑一份 agent 抄給它的入口（`/work/c/entry-copy`） | init 拒：`refused: requests are taken only from agent agent itself, not from procs started in its pack`、退 125、`SIBLING2` 沒印 |

改成新樣子的既有檢查（兩項，沒放寬）：「agent 每等一隻只送一則 `wait`」那項的 `dead` 次數現在要等於 agent 量到的次數加上 T4 那段多的（`entry.extra_dead_waits`，這次 18：入口起的 1 隻、16 隻 `sleep`、`kidx`）；「被拒的連線只在惡意 agent 的 socket」那項准 agent 的 socket 上**剛好一個**被拒的連線，而且要是 `p-agent.kidx-N`（上表最後一列故意的），evil 那邊的條件不變。

數字：預設 24 → **25**（全過，跑兩次）、small-init 101 → **110**（跑了四次：三次全過；一次 109，失敗的是殘留檢查，抓到的是另一個 agent 同時從它自己的複本跑的同一支 scenario（`/tmp/t3-1130/pk1129s-*` 的 daemon、llm kernel、liveproc），不是這次的；small-init 的 `TMPDIR=/tmp/t4-1130`，跑完刪了）。先寫的測試對改之前的工具：預設那種新的 1 項失敗；small-init 組 agent 的包時就停（工具還不認得 `--exec`）。

**審查之後（11-30；改了、有測試、未再審）**：

- **L3：init 自己起 child 包時要蓋 `/.aos/kernel/exec`。** 規矩：**自己照 child 的 `pack.json` 起 child 的 init，要做跟 `pack run --in` 一樣的事，不然就拒**——PARENT 有 `/.aos/kernel/exec` 時，child 的 `ns` 裡沒有 `{"type": "bind", "src": "/.aos/pack/no-exec", "dst": "/.aos/kernel/exec"}` 就補上；PARENT 沒有就拿掉那條；child 在 `/.aos/kernel/exec` 綁別的東西就拒；PARENT 沒有 `.aos/pack/no-exec`（11-30 以前組的）就拒。原因：child 包可能是在 PARENT 加 `--exec` 之前組的（`build --inside` 那時沒東西可蓋），照它的 `ns` 起，child 從 PARENT 複製來的掛載樹裡 `/.aos/kernel/exec` 就是真的入口；這時只剩收的那方擋（sinit 只收 agent 本人的連線）。`sinit.py` 現在這樣做：起 agent 時記下 agent 的包有沒有 `/.aos/kernel/exec`，起 child 時 `load_pack` 經 `exec_cover()` 補、拿掉或拒。small-init 的 `run.py` 組好包之後把工具包 `pack.json` 裡的蓋子拿掉（假裝它是 agent 加 `--exec` 之前組的），上表「收窄：…`kidx`…」那項照舊要退 126、`SIBLING` 沒印，才算 init 補上了；另有一項 in-process 檢查 `exec_cover` 的四種情形。
- **L4：`entry.py` 接訊號、邊跑邊印。** SIGINT、SIGTERM、SIGHUP：另開一條連線向 init `kill` 那隻（KILL）、`wait` 到死（最多約 5 秒）、`forget`、刪 `/tmp/<名>.out` 與 `.err`，退 128＋N，不印 traceback（之前：traceback、那隻還活著、兩個檔留著）。輸出：`wait` 改成每次 0.5 秒，之間把兩個檔新長的部分抄到自己的 stdout、stderr（之前整份讀進記憶體、最後才印）。**stdin 沒做**：init 的 `start` 請求沒有 stdin 可以帶，CMD 拿不到呼叫者的 stdin。檢查：`run.py` 的 in-process 檢查拿一個假的 init（這個行程裡的 socket）讓 `entry.py` 起一隻 `sleep 30`，看到第一行輸出在它還在跑時就印出來，再送三種訊號各一次：退 130／143／129、沒有 traceback、`kill` 在 `forget` 之前、兩個檔都刪了。

數字：預設 25 → **25**（沒加項）、small-init 110 → **112**（＋2 項 in-process；`TMPDIR=/tmp/t4fix-1130`，跑完刪了）。對改之前的 `sinit.py`、`entry.py`：兩項 in-process 都失敗；在 repo 外的複本裡換回改之前的 `sinit.py` 跑 small-init，「收窄：…`kidx`…」那項失敗（`rc=125`：child 跑到真的入口，被 init 以「只收 agent 本人」拒）。

## 做不到的／用替身的（下一步清單）

1. **【daemon】Landlock 擋了跨夾改名——daemon 改了（`28dd36a78`）**：原本 daemon 給每隻 proc 的 Landlock 規則只管「建 block 裝置」，沒把 `LANDLOCK_ACCESS_FS_REFER` 算進去，Linux 就一律拒「把檔搬到別的夾」（`rename`／`link` 換了上層夾，回 `EXDEV`）；watcher 原本把看過的紙條搬進 `basket/.seen/` 就死在這裡。使用者 11-29 下午經 main「都按照推薦」後，daemon 改成准 REFER：只多「同一個可寫掛載裡跨夾搬檔、建 hardlink」，跨掛載照舊 `EXDEV`、唯讀照舊 `EROFS`（細節在 daemon README「跨夾搬與連（REFER）」；fable 只讀審過，沒有高風險）。示範裡的 watcher **還是**用同一夾改名（`x.drop` → `x.drop.told`），沒改回搬夾：這樣在 Landlock ABI 1 的機器也能跑。示範的兩組測試以前是用改 REFER 前的 daemon 副本跑的；**審查修正之後（11-29 約 16:40）改用新編的 daemon（准 REFER）跑**，另外拿改 REFER 前的副本（`~/.aos/scratch/init-1129/aos-daemon-base`，`AOS_DAEMON_BIN=`）也跑一次，兩邊都全過（數字見「第一次審查之後」底下）；watcher 照舊同一夾改名。
2. **【daemon】`ctl start` 的設定檔要是主機路徑**：init 寫 `start -in agent CONFIG` 時 `CONFIG` 是起 daemon 那一層看到的路徑，agent 看不到自己天空以外的路徑，所以只好經環境變數 `SCN_HOST_WORK` 告訴它「`/work` 在主機的哪裡」，自己換算（替身）。agent 因此知道了主機的暫存夾路徑。**缺的是**：init 給的路徑照 init 自己的天空解（或 `ctl` 收整份 JSON）。沒改。**小 init 那種擺法（11-29 傍晚）**：agent 不用知道了，換成小 init 在自己的設定裡拿 `host_chan`、`host_packs`（init 是受信任的，問題小一點，但還在）。**11-29 晚**：daemon 有了 `start -json`，小 init 不寫設定檔、`host_chan` 拿掉了；`host_packs` 還在，只用來對 `pack.json` 的 `inside`（見「第四件」）。agent＝init 那種擺法沒改，照舊經 `SCN_HOST_WORK` 寫檔（也可以改成 `-json`，沒做）。
3. **工具讀不到自己的上限**：工具的 `/.aos/pack/limits/` 是 **agent 的**（`cpu 50%`、`mem 512M`、`pids 64`），實際是 25%、128M、16（pack README「在另一隻 pack 的包裡起」第 1 條，這次實際看到）。工具只能撞到才知道（fork 被拒、被 `SIGKILL`）。agent 是 init，讀得到 `/cgroup/…`；普通 proc 讀不到。**小 init 那種擺法**：agent 也是普通 proc 了，讀不到工具的、也讀不到自己 cgroup 的（自己的 `/.aos/pack/limits/` 是對的，因為那是 pack 1 本身）；init 讀得到，可以放進 `list` 的回覆，沒做。
4. ~~**agent 當 init 權力很大**【擬，要使用者選】~~ **做了（11-29 傍晚，使用者經 main「都按照推薦」）**：另放一隻小 init、agent 當普通 proc，見上面「第二種擺法」（`--mode small-init`，當時 60 項全過、審查修正後 75 項全過，多一跳約 0.4 ms）。原本的「agent 就是 init」照樣留著當預設。原本寫的：init 沒有 Landlock（預設）、一定是 uid 0、`ctl` 能殺、能起 daemon 裡任何一隻；另一種做法是 agent 寫請求夾／socket、由 init 代下 `start -in agent`——agent 拿不到 `ctl`，但多一跳、要定請求格式。
5. **紙條擋不住假造、也擋不住繞過**：籃子工具寫得進去（它要丟紙條），所以工具也能直接丟假的紙條、或不丟；真的工具在 `/usr/local/libexec/scn/real/tool` 看得到，直接跑它就不經 `drop`。要「一定通知、不能造假」得換成 agent 開的 socket 用 `SO_PEERCRED`／對方的 cgroup 認人，或由 daemon 在 exec 時代發（daemon 沒有這種事件）。小 init 的請求 socket 用的就是這套認人法（`SO_PEERCRED`＋`SO_PEERPIDFD`＋`/proc/<pid>/cgroup`），可以照搬到 agent 的收件 socket，沒做；籃子本身兩種擺法都一樣。`drop` 失敗時照樣跑（fail open【擬】：紙條是通知，不是許可；跟 intercept 的 gate 相反）。
6. **只做了「被執行時」丟紙條**，沒做「被寫入東西後」：要看寫入就得 watcher 也輪詢 `/work/c`，或在那個位置放一個活的 FUSE 夾（寫進去就通知）。沒做。
7. **watcher 是輪詢**（照原話「定期檢查」）：延遲約半個間隔。要更快可以用 inotify（同一個掛載樹的複本，應該收得到【估，沒試】）或讓 `drop` 直接連 agent 的 socket（那就變成「有人聽才丟得進去」，跟「籃子」不一樣）。
8. **沒用 pi**：`proto9/pi-sandbox` 的 pi（fnm 的 node＋`@earendil-works/pi-coding-agent`）在家機裝著、`--fake` 也能跑，但 pi 是「一次一個交代、問答式」的 CLI，沒有收件匣，不會被 watcher 中途叫醒；要用它得另包一層「收到通知就再叫 pi 一次」的殼，還要把 node 從家目錄綁進 pack 1。這次沒做，用假 agent。
9. **llm kernel 不受 pack 1 的上限管**：照 miniswap 第 4 條（使用者先照推薦）它在主機上自己一包。
10. **網路只做了 `none`**：沒用 aos-daemon `tests/toys.py` 的假網路 proc（`net {"proc": …}`）給 agent 網路；init 本來就不能用 `net {"proc"}`（daemon 起動時拒：網路 proc 要由 init 起、在它之後），要做得讓 agent 不是 init，或由 agent 起網路 proc 再起一隻有網路的子 agent。**小 init 那種擺法下這條變了**：agent 不是 init，小 init 可以先起網路 proc、再給 agent `net {"proc": …}`；沒做。
11. agent 自己組 child 的設定（照 `pack run --in` 的做法抄一份：拿 `pack.json` 去掉 `description`、`inside`，加 `name`、`argv`、`cwd`、PARENT 天空裡的 `stdout`）；pack 工具沒有「給 init 用」的入口，這段是 agent 裡的十幾行。小 init 那種擺法下這段搬到 init 裡（`load_pack`、`op_start`），agent 只給 `pack`、`name`、`argv`、`cwd`。

## 【擬】（這次自己定的）

1. agent＝daemon 的 init；`on_init_exit exit`、`exit_code init`。
2. 籃子＝`/work/basket`（pack 1 的 `--rw /work`）；紙條檔名 `<CLOCK_MONOTONIC 秒>-<pid>-<名字>.drop`、內容一行 JSON（`name`、`pid`、`t_drop`、`argv`）；先寫 `.<名字>.<pid>.tmp` 再改名；處理過改名成 `….drop.told`（不搬夾，見上第 1 條）。
3. 通知＝`/work/agent/inbox.sock`（agent 開的路徑型 unix socket）一行 JSON，agent 回 `ok`；watcher 收不到 `ok` 就留著下一輪再送。
4. 啟動程式 `drop` 丟完就 `exec`、不 fork、不等；失敗照跑；真的程式在 `/usr/local/libexec/scn/real/<名字>`；`SCN_BASKET` 可換籃子（量啟動程式時換成沒人看的夾，免得 200 張紙條灌進 agent）。
5. 上限：pack 1 cpu 50%／512M／pids 64；工具的 pack 2 cpu 25%／128M／pids 16；watcher 的 cpu 10%／64M／pids 4。
6. 內層遮蔽選 `/work/agent`（agent 自己的東西）、`/data/a/private.txt`、`/llm`（工具不能自己問模型）；watcher 遮 `/llm`、`/data`。
7. agent 處理紙條＝問一次假模型＋「想」1.5 秒（`--think`），故意讓處理比工具慢，才看得出「工具沒等」。
8. 暫存全在 `/tmp/pk1129s-*`，llm kernel 的單元 `pk1129s-llm-<PID>.scope`；殘留檢查只看這些與這次 daemon 自己的 cgroup 夾。
9. 小 init 那種擺法（11-29 傍晚；11-29 晚加 `wait`、改 `start -json`、讀 `events`）：請求通道與格式、上限都在上面「請求通道與格式」那張表；認人用 cgroup 要剛好是 agent 的 `self/`；daemon 裡的名字 `<agent>.<name>`；工具的 stdout／stderr 由 init 定在 agent 的 `/tmp/<name>.out`／`.err`；init 自己進 Landlock（`locks.landlock true`）；init 起 agent 用 pack 的 `pack.json` 加 `name`、`argv`、`cwd`、主機上的 stdout／stderr；`wait` 一次一隻、最多 30 秒、不推行、回覆帶 `t_exit` 不帶事件序號。
10. 惡意 agent（`evil`）等 agent 結束才起（init 設定的 `after`），免得它灌的請求弄亂 agent 量的數字；所以「被攻擊時正常 agent 照常」是用 evil 自己另開的連線量的（slow-loris、灌爆、不讀回覆時另一條 0.3～0.5 ms 回）。
11. 每個 agent 的上限：一行 8192 位元組、一行 2 秒、閒 10 秒（測試 3 秒）、4 條連線、每秒 200 則（先給 100）、活的 16 隻（cgroup 裡還有行程的也算）、名字 64 個、回覆 2 秒、一條連線 60 秒（測試 5 秒）。
