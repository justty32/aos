把使用者 11-28 深聊第 1 輪那個故事（工具檔被蓋三次、路上兩個 kernel 限 cpu/mem/net 又遮檔、執行時再跑兩個檔讀三個夾各自不同基底、agent 本身也是 kernel、籃子＋定期檢查的 proc＋通知 agent）用 pack 與 aos-daemon 的真機制從頭跑到尾的示範；24 項全過，附每段多花的時間與「做不到的／用替身的」清單。

# 情境示範：極致自定義環境走一遍（scenario/，11-29，家機）

← [pack-1129](../README.md)｜用到的：[pack 工具](../README.md)（build、`--inside`、`--hide`、`--at`、`--rw`）、[aos-daemon](../../../cpp/aos-daemon/README.md)（init、`ctl`、`start -in`）、[intercept/](../README.md#攔截示範同一路徑換成小啟動程式intercept)（同一路徑換成小啟動程式的想法）、[miniswap/](../README.md#拿-mini-現有的東西換成-packminiswap)（mini 的 llm kernel 綁成 `/llm`）、`../layers/liveproc.py`（活行程顧的夾）

使用者的原話（[深聊-極致自定義環境-1128](../../../../proto8/thinking/2026-11/28/深聊-極致自定義環境-1128.md) 第 1 輪）：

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
```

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
| `layers/agent` | `/opt/agent/agent.py`（agent）、`watcher.py`、`bench.py`（量啟動程式、丟 20 張紙條量延遲） |
| `results/` | 這次的 `run.json`、`run.txt` |

## 結果（家機 Linux 6.18.63、Landlock ABI 7；`results/run.txt`；24 項全過；這樣連跑了三次（兩次預設、一次 `--poll 0.05`）都全過）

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

## 做不到的／用替身的（下一步清單）

1. **【daemon】Landlock 擋了跨夾改名**：daemon 給每隻 proc 的 Landlock 規則只管「建 block 裝置」，沒把 `LANDLOCK_ACCESS_FS_REFER` 算進去；Linux 對沒處理 `REFER` 的規則一律拒「把檔搬到別的夾」（`rename`／`link` 換了上層夾），回 `EXDEV Invalid cross-device link`。watcher 原本把看過的紙條搬進 `basket/.seen/` 就死在這裡（同一個掛載、同一個 tmpfs）。在主機上用同樣的規則（只處理 `MAKE_BLOCK`）重做一次：同一夾改名 ok、搬進子夾 `EXDEV`，確定是這個原因。daemon README 沒寫到。影響：每隻非 init 的 proc 裡 `os.replace`、`rename(2)` 跨夾都失敗（`mv` 會自己退回「抄再刪」，Python、很多程式不會：套件管理器、先寫到別的暫存夾再搬過來的存檔法）。**缺的是**：ruleset 的 `handled_access_fs` 加 `REFER`，再對根加一條 `path_beneath` 准 `REFER`（全部地方的限制都一樣，搬來搬去拿不到更多權限）；要不要改、改了會不會開到別的口，等使用者／審查。這裡沒改 daemon，改成**同一夾裡改名**（`x.drop` → `x.drop.told`）繞過。
2. **【daemon】`ctl start` 的設定檔要是主機路徑**：init 寫 `start -in agent CONFIG` 時 `CONFIG` 是起 daemon 那一層看到的路徑，agent 看不到自己天空以外的路徑，所以只好經環境變數 `SCN_HOST_WORK` 告訴它「`/work` 在主機的哪裡」，自己換算（替身）。agent 因此知道了主機的暫存夾路徑。**缺的是**：init 給的路徑照 init 自己的天空解（或 `ctl` 收整份 JSON）。沒改。
3. **工具讀不到自己的上限**：工具的 `/.aos/pack/limits/` 是 **agent 的**（`cpu 50%`、`mem 512M`、`pids 64`），實際是 25%、128M、16（pack README「在另一隻 pack 的包裡起」第 1 條，這次實際看到）。工具只能撞到才知道（fork 被拒、被 `SIGKILL`）。agent 是 init，讀得到 `/cgroup/…`；普通 proc 讀不到。
4. **agent 當 init 權力很大**【擬，要使用者選】：init 沒有 Landlock（預設）、一定是 uid 0、`ctl` 能殺、能起 daemon 裡任何一隻。另一種做法：外面（或一隻真的 init）當 init，agent 是普通 proc，要用工具時寫一個請求夾／socket，由 init 代下 `start -in agent`——agent 拿不到 `ctl`，但多一跳、要定請求格式。這次選「agent 就是 init」，因為故事說「agent 本身就是 kernel」，而且一隻 daemon 一個 agent 時最直接。
5. **紙條擋不住假造、也擋不住繞過**：籃子工具寫得進去（它要丟紙條），所以工具也能直接丟假的紙條、或不丟；真的工具在 `/usr/local/libexec/scn/real/tool` 看得到，直接跑它就不經 `drop`。要「一定通知、不能造假」得換成 agent 開的 socket 用 `SO_PEERCRED`／對方的 cgroup 認人，或由 daemon 在 exec 時代發（daemon 沒有這種事件）。`drop` 失敗時照樣跑（fail open【擬】：紙條是通知，不是許可；跟 intercept 的 gate 相反）。
6. **只做了「被執行時」丟紙條**，沒做「被寫入東西後」：要看寫入就得 watcher 也輪詢 `/work/c`，或在那個位置放一個活的 FUSE 夾（寫進去就通知）。沒做。
7. **watcher 是輪詢**（照原話「定期檢查」）：延遲約半個間隔。要更快可以用 inotify（同一個掛載樹的複本，應該收得到【估，沒試】）或讓 `drop` 直接連 agent 的 socket（那就變成「有人聽才丟得進去」，跟「籃子」不一樣）。
8. **沒用 pi**：`proto9/pi-sandbox` 的 pi（fnm 的 node＋`@earendil-works/pi-coding-agent`）在家機裝著、`--fake` 也能跑，但 pi 是「一次一個交代、問答式」的 CLI，沒有收件匣，不會被 watcher 中途叫醒；要用它得另包一層「收到通知就再叫 pi 一次」的殼，還要把 node 從家目錄綁進 pack 1。這次沒做，用假 agent。
9. **llm kernel 不受 pack 1 的上限管**：照 miniswap 第 4 條（使用者先照推薦）它在主機上自己一包。
10. **網路只做了 `none`**：沒用 aos-daemon `tests/toys.py` 的假網路 proc（`net {"proc": …}`）給 agent 網路；init 本來就不能用 `net {"proc"}`（daemon 起動時拒：網路 proc 要由 init 起、在它之後），要做得讓 agent 不是 init，或由 agent 起網路 proc 再起一隻有網路的子 agent。
11. agent 自己組 child 的設定（照 `pack run --in` 的做法抄一份：拿 `pack.json` 去掉 `description`、`inside`，加 `name`、`argv`、`cwd`、PARENT 天空裡的 `stdout`）；pack 工具沒有「給 init 用」的入口，這段是 agent 裡的十幾行。

## 【擬】（這次自己定的）

1. agent＝daemon 的 init；`on_init_exit exit`、`exit_code init`。
2. 籃子＝`/work/basket`（pack 1 的 `--rw /work`）；紙條檔名 `<CLOCK_MONOTONIC 秒>-<pid>-<名字>.drop`、內容一行 JSON（`name`、`pid`、`t_drop`、`argv`）；先寫 `.<名字>.<pid>.tmp` 再改名；處理過改名成 `….drop.told`（不搬夾，見上第 1 條）。
3. 通知＝`/work/agent/inbox.sock`（agent 開的路徑型 unix socket）一行 JSON，agent 回 `ok`；watcher 收不到 `ok` 就留著下一輪再送。
4. 啟動程式 `drop` 丟完就 `exec`、不 fork、不等；失敗照跑；真的程式在 `/usr/local/libexec/scn/real/<名字>`；`SCN_BASKET` 可換籃子（量啟動程式時換成沒人看的夾，免得 200 張紙條灌進 agent）。
5. 上限：pack 1 cpu 50%／512M／pids 64；工具的 pack 2 cpu 25%／128M／pids 16；watcher 的 cpu 10%／64M／pids 4。
6. 內層遮蔽選 `/work/agent`（agent 自己的東西）、`/data/a/private.txt`、`/llm`（工具不能自己問模型）；watcher 遮 `/llm`、`/data`。
7. agent 處理紙條＝問一次假模型＋「想」1.5 秒（`--think`），故意讓處理比工具慢，才看得出「工具沒等」。
8. 暫存全在 `/tmp/pk1129s-*`，llm kernel 的單元 `pk1129s-llm-<PID>.scope`；殘留檢查只看這些與這次 daemon 自己的 cgroup 夾。
