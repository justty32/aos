家機小實驗 T7（11-30 晚）：pi 住進一包 pack，前面放 scenario 的小 init（sinit，一行沒改），pi 的 bash 工具用的 shell 換成一支小 sh，每個命令都經 `/.aos/kernel/exec` 由 kernel 起成一隻同級的 proc（不是 pi 的孩子）；`run.py` 50 項全過（不叫模型的 42 項另跑一次也全過），真的模型（chatgpt-gpt-6-luna-nothink，非 Claude）叫了 4 次；附命令變成同級之後哪裡不一樣、proto8 的東西哪些這次用不到、要改現有程式的清單。

# pi-pack-1130（T7：真的 agent 住進來）

← [proto9](../../../README.md)｜計畫：[完全體規劃-1130](../../../../thinking/2026-11/30/完全體規劃-1130.md)（T7 那列與表下那段）｜接：[pi-sandbox-1127](../pi-sandbox-1127/README.md)（pi 怎麼在 daemon 裡跑、`/llm` proxy、轉接）｜用到的（都沒改）：[pack-1129](../pack-1129/README.md) 的 `pack`、[scenario 的小 init 與入口](../pack-1129/scenario/README.md#aosexec-接到小-initt411-30擬)（`layers/sinit`）、pi-sandbox-1127 的 `llm_proxy.py`、`launch.mjs`、[aos-daemon](../../cpp/aos-daemon/README.md)

> **12-02：跟上 proto9 spec 12-01 的改名。** 宣告夾 `.aos/interfaces` 改叫 `.aos/decl`，kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（使用者 12-01 定，當時寫在 [spec](../../../spec/README.md) 第一節；入口搬家見第 13～15 條）。這個夾的程式、測試與資料夾直接換成新名、不留舊名（只有 aos-daemon 那一版新舊都認）；這份 README 裡 12-01 以前的紀錄也一律改寫成新名（講的是同一個東西）；`results/` 裡的舊輸出照原樣留著，用的是舊名。
>
> **12-06：** 「`.aos/decl/<介面名>` 擺著就算有這個介面」那套已從 proto9 規範拿掉（現行出處：[spec](../../../spec/README.md)「一、`.aos`」開頭；「有沒有某個介面」改成拿介面去量，見 [iface.md](../../../spec/iface.md)），aos-daemon 的 `.aos/decl/` 與舊名 `.aos/interfaces`、`.aos/exec` 也拿掉了（說明改放 `.aosm`）。這個夾是當時的紀錄，程式與內文照舊不改。

沒改這個夾以外的任何檔（aos-daemon、pack、sinit／entry、pi-sandbox-1127 都是照路徑拿來用）。沒用 sudo、沒裝東西。`~/.pi` 一個檔都沒碰、沒綁進去。我自己定的標【擬】。

## 先講結論

- **成**：pi 1.5.2 整隻在一包 pack 裡跑（`net none`、根唯讀），它的 bash 工具的命令經 `/.aos/kernel/exec` 起：小 init 收到請求、代下 `start -in pi`，命令是一隻新的 proc。證據（同一次跑、pi 真的叫的那個命令印的）：cgroup `…/aos-daemon-N.scope/p-pi-2/p-pi.xef5b803d-69/self`（pi 自己是 `…/p-pi-2/self`）；父行程鏈 `show.py ← bash ← 1 aos-daemon`，pi 那邊的行程一個都不在鏈上；小 init 的紀錄裡這 68 隻都是 pack `tool`、parent `pi`。
- **最省的接法是 pi 自己的設定 `shellPath`**：pi 跑 bash 工具就是 `spawn(shellPath, ["-c", 命令])`，所以 `shellPath` 指到一支 sh、裡面 `exec /.aos/kernel/exec /bin/bash -c "$2"` 就接上了。不用改 pi、不用寫 pi 的 extension。只有 bash 工具會經 `/.aos/kernel/exec`；read、write、edit 是 pi 自己行程裡的檔案動作。
- **真的模型**：chatgpt-gpt-6-luna-nothink，經外面的 LiteLLM（`127.0.0.1:4000`，用訂閱，金鑰在 LiteLLM 那邊）；pi 經 `/llm`（pi-sandbox-1127 的 proxy，只准這一個模型、次數上限 12）。兩個提示、各 2 次請求、共 4 次：`uname -r; cat /proc/self/cgroup` 回 `6.18.63-3-MANJARO` 與同級 proc 的 cgroup，pi 答 `The Linux kernel version is 6.18.63-3-MANJARO.`；建 `hello.txt`（`printf 'hi' > hello.txt && cat hello.txt`）回 `hi`，主機上的檔是 `hi`。
- **變成同級之後不一樣的**（細節見 b）：stdin 不給（pi 本來就給 `/dev/null`，所以 pi 碰不到；直接用入口的人會碰到）；`/tmp` 是一份新的空的（pi 寫在 `/tmp` 的東西命令看不到）；pi 給 shell 的環境變數（`PI_SESSION_ID`、`PI_MODEL`…）全沒了；**pi 取消命令（逾時、中止）是對整個行程群組送 SIGKILL，`/.aos/kernel/exec` 接不到，同級的那隻照跑**——這個要在 wrapper 裡補（`aos-sh`：新的 session＋父死送 SIGTERM），補了就收得乾淨；每個命令多 17～47 ms（pi 自己的孩子 0.7 ms）。
- **proto8 那十樣，這次一樣都沒用到**（`AOS_STACK`、aos-loop、aos-fsm 與 inst 單子、hook、時鐘、llm 信件、信箱）；用到的是 proto9 的：daemon、pack、小 init 的請求 socket（認人靠 cgroup）、`/.aos/kernel/exec`、`/llm`。看不出來的見 c。

## 怎麼跑

```
cd proto9/experiments/pi-pack-1130
python3 run.py                 # 約 30 秒；不叫模型的部分一定跑；模型在 LiteLLM 列得出來才跑真的那段（4 次左右）
python3 run.py --real no       # 不叫模型（假的腦照劇本叫工具，pi 整條路照樣走）
python3 run.py --keep --json /tmp/x.json   # 留下暫存夾；收到的東西寫成 JSON
```

- 要有：`proto9/cpp/aos-daemon/build/bin/aos-daemon`；`~/.local/share/fnm/node-versions/v24.14.1/installation` 的 node 與 `@earendil-works/pi-coding-agent` 1.5.2（在別處的用 `--node 檔 --pi-pkg 夾` 或環境變數 `PIPACK_NODE`、`PIPACK_PI_PKG` 指定，參數蓋過環境變數，都沒給照這個路徑；12-01【擬】，例：公司 WSL 是 `--node ~/.nvm/versions/node/v24.19.0/bin/node --pi-pkg ~/.pi/agent/install/releases/1.5.2/node_modules/@earendil-works/pi-coding-agent`）；真的那段要外面 `127.0.0.1:4000` 有 LiteLLM、列得出 `--model`（預設 `chatgpt-gpt-6-luna-nothink`）。
- **模型規矩**：`run.py` 看到名字裡有 claude、anthropic、opus、sonnet、haiku、fable 就拒（`--model` 也一樣）。真的請求記在 repo 外的 `~/.aos/scratch/pi-pack-1130/budget.json`（`{"used": 4, "limit": 12}`），好幾次跑加起來到 12 就被 proxy 拒（429）【擬】。
- 暫存夾在 `$TMPDIR`（沒設就是 `/tmp`）底下的 `pipack1130-XXXX`，跑完刪掉。**`$TMPDIR` 路徑不能太長**：proxy 的 unix socket 路徑超過 108 位元組會起不來（`AF_UNIX path too long`），`run.py` 會停下來說。
- 跑的步驟：起兩支 proxy（假的腦一支、真的一支，都在主機上）→ `pack build` 三包（init、pi、pi 裡面的 tool）→ 起一個自己的 aos-daemon（init＝sinit，它起 agent＝`driver.py`，在 pi 那包裡）→ driver 一步一步做、寫 `/out/driver.json` → 全部結束 daemon 自己退 → `run.py` 逐項判 → 停 proxy、刪暫存夾、查殘留。最後一行 `SUMMARY ok: N passed, 0 failed (real model part: ran|skipped)`。
- `results/run.txt`、`results/run.json` 是有真的模型那次（50 項），`results/run-noreal.txt` 是 `--real no` 那次（42 項）。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `run.py` | 組包、起 proxy 與 daemon、判 PASS／FAIL、查殘留 |
| `layers/base` | 子層：`/bin`、`/lib`、`/lib64` 三個 symlink 指進 `/usr`（node 的 ELF 載入器是 `/lib64/ld-linux-x86-64.so.2`） |
| `layers/pipack/opt/pipack/aos-sh` | pi 的 `shellPath`（預設）：`aos-sh -c CMD` → `detach /.aos/kernel/exec /usr/bin/env PI_…=… /bin/bash -c CMD`；sh 自己留著當父行程 |
| `layers/pipack/opt/pipack/aos-sh-plain` | 最小的 `shellPath`：`exec /.aos/kernel/exec /bin/bash -c "$2"`，拿來比 |
| `layers/pipack/opt/pipack/detach` | `setsid`＋`prctl(PR_SET_PDEATHSIG, SIGTERM)`＋`exec`（Python；util-linux 的 `setpriv --pdeathsig` 在 proc 裡跑不起來，見 e） |
| `layers/pipack/opt/pipack/driver.py` | agent 那隻的主程式：比孩子與同級、試 wrapper、跑 pi（版本、假的腦兩次、真的模型），每步之後向小 init 問 `list` 還有誰活著，殘下的殺掉忘掉 |
| `layers/pipack/opt/pipack/show.py` | 印出自己看到的：pid、父行程鏈、cgroup、cwd、環境、stdin、看不看得到 pi 寫的檔、namespace |
| `results/` | 兩次的輸出與一次的 JSON |

## 誰是誰

```
外面：llm_proxy.py --fake（/llmfake）、llm_proxy.py（/llm，只准 chatgpt-gpt-6-luna-nothink，次數上限）→ LiteLLM 127.0.0.1:4000
aos-daemon（1 號）
└─ init：sinit.py（pack-1129/scenario，一行沒改；有 /aos/ctl；/chan 可寫）
   └─ pi（agent，普通 proc，pack「pi」，net none）：driver.py
      ├─ node /pisb/launch.mjs（在 pi 自己的 lo 聽 8787／8788，接到 /llm/sock、/llmfake/sock）
      │   └─ node /pi/dist/bundle/cli.js --mode json …（shellPath = /opt/pipack/aos-sh）
      │       └─ aos-sh -c CMD（pi 的孩子）
      │           └─ detach → /.aos/kernel/exec（= sinit 的 entry.py，新 session）──請求──▶ /aosreq/sock（init）
      └─ pi.x<8 個十六進位>（init 代下 start -in pi；pack「tool」；父行程是 daemon 的 1 號）：/bin/bash -c CMD
```

「同級」在這裡的意思：在行程樹上它跟 pi 一樣是 daemon 的孩子，不在 pi 底下；在 cgroup 上它在 pi 的底下（`start -in pi`：`p-pi-2/p-pi.x…-M`），所以同時受 tool 包（1G、128 隻）與 pi 包（2G、512 隻）的上限。

## a. 包裡要有什麼

pi 那包（`pack build`，照 pi-sandbox-1127 學到的最少的那份改成 pack 的寫法）：

| 一筆 | 為什麼 |
|---|---|
| 子層 `base`：`/bin`、`/lib`、`/lib64` → `usr/…` | node 的載入器在 `/lib64`；`#!/bin/sh`、`/bin/bash` |
| 子層 `pipack`：`/opt/pipack/` | 兩支 wrapper、`detach`、driver、`show.py` |
| `--at /usr=/usr`（唯讀） | node 要的 libc 等、bash、python3（`entry.py` 是 Python）、coreutils |
| `--at /node/bin/node=<fnm>/bin/node`（只綁一個檔） | pi 的執行環境 |
| `--at /pi=<pi 的套件夾>` | pi 本身（`dist/bundle/cli.js`） |
| `--at /pisb/launch.mjs=<pi-sandbox-1127/launch.mjs>`（只綁一個檔） | 在 pi 自己的 lo 上聽、接到 `/llm` 的 socket |
| `--at /llm=…`、`--at /llmfake=…`（唯讀） | 腦的出口（unix socket＋aos/llm 宣告） |
| `--at /aosreq=<chan/pi>`（唯讀） | 小 init 給這個 agent 的請求 socket（`entry.py` 用它） |
| `--rw /work`、`--rw /home`、`--rw /out` | 工作夾；假 HOME（`/home/guard`、`/home/plain` 兩份，各有 `.pi/agent/models.json`、`settings.json`，只有假金鑰）；driver 的結果 |
| `--exec <scenario>/layers/sinit/opt/sinit/entry.py` | `/.aos/kernel/exec`（唯讀） |
| `--env AOS_EXEC_PACK=tool HOME=/home/guard PATH=/node/bin:/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 PI_OFFLINE=1 PI_SKIP_VERSION_CHECK=1 PI_TELEMETRY=0` | `AOS_EXEC_PACK` 是 entry 要的；其餘照 pi-sandbox |
| `--mem 2G --pids 512 --tmp-size 256m`；`net none`（預設） | 照 pi-sandbox |
| pack 自己加的 | `/proc`、`/dev`、`/tmp`（tmpfs）、`/.aos/pack`、`/.aos/decl`、`/.aos/layers/*` |

tool 那包：`--inside pi --mem 1G --pids 128`，什麼都沒遮；`pack build --inside` 自己把 `/.aos/kernel/exec` 蓋成 `no-exec`（命令裡再叫 `/.aos/kernel/exec` 退 126，不能再起同級的）。init 那包：`base`＋`layers/sinit`＋`--at /usr=/usr`、`--rw /chan`、`--at /packs`、`locks.landlock true`（照 scenario）。

**網路**：pi 那包 `net none`，自己一份 network namespace、只有 lo。模型走 pi-sandbox-1127 那條：`launch.mjs` 在 pi 的 `127.0.0.1:8787` 聽、每個連線接到 `/llm/sock`；`llm_proxy.py` 在主機上（不在 daemon 裡）接 LiteLLM。pi 的 `models.json` 的 `apiKey` 是假的，proxy 轉送時不帶 pi 的標頭。**沒有綁 `~/.pi` 的任何東西**；pi 自己設定裡的 LM Studio（`localhost:1234`）這時沒開，`deepseek-chat` 在 LiteLLM 那邊金鑰無效（401），所以用 chatgpt-gpt-6-luna-nothink。同級的命令在同一份 network namespace（`start -in` 照 daemon 的規矩），所以命令也連得到 `127.0.0.1:8787`、也連不到外面。

## b. 命令怎麼走、同級跟孩子差在哪

**怎麼走**：pi 的 `settings.json` 寫 `"shellPath": "/opt/pipack/aos-sh"`。pi 跑 bash 工具是 `spawn(shellPath, ["-c", 命令], {cwd, detached: true, stdio: ["ignore", "pipe", "pipe"], env})`（`dist/core/tools/bash.js`），所以 wrapper 收到的永遠是 `-c CMD`。`aos-sh-plain` 只做 `exec /.aos/kernel/exec /bin/bash -c "$2"`；`/.aos/kernel/exec` 是 sinit 的 `entry.py`：經 `/aosreq/sock` 送 `start`（pack＝`$AOS_EXEC_PACK`＝tool、名字 `x`＋8 個十六進位、argv、cwd＝目前的夾）、每 0.5 秒 `wait` 一次並把輸出檔新長的部分抄出來、`forget`、退出碼＝那隻的。用 `/bin/bash` 不用 `/bin/sh`：pi 的 `shellCommandPrefix` 這類設定預設 bash（這台的 `/bin/sh` 本來就是 bash）。

同一支 `show.py` 當 pi 的孩子跑一次、經 wrapper 跑一次（`driver.py` 的 facts、basics、cancel、latency；數字是 `results/run.txt` 那次，另一次在括號）：

| 項 | 孩子（`bash -c`） | 同級（經 `/.aos/kernel/exec`） |
|---|---|---|
| cgroup | `…/p-pi-2/self`（跟 pi 同一個） | `…/p-pi-2/p-pi.x…-N/self` |
| 父行程鏈 | `12 show.py ← 9 driver ← 1 aos-daemon`（bash 把單一命令直接 exec 掉了） | `15 show.py ← 1 aos-daemon`（pi 的 bash 工具那次：`show.py ← bash ← 1 aos-daemon`） |
| cwd | `/work/sub` | `/work/sub`（entry 送 `getcwd()`；不乾淨的路徑送 `/`） |
| 環境 | pi 的全部 | **只有 pack 的 `env`**（加 `AOS_NAME`＝`pi.x…`）。少了 pi 給 shell 的 `PI_SESSION_ID`、`PI_PROVIDER`、`PI_MODEL`、`AI_AGENT`、`PI_CODING_AGENT`，與 pi 行程裡任何後來設的變數。`aos-sh` 把那五個經 argv 帶過去（`/usr/bin/env K=V … /bin/bash -c CMD`），pi 的 bash 那次印 `PI_PROVIDER=fake`；`aos-sh-plain` 印空的 |
| 檔 | — | `/work`、`/home`、`/out` 是同一份（pi 剛寫的檔看得到；pi 的 write 工具寫 `fake-hello.txt`，下一個 bash 命令 `cat` 得到 `hi`）；**`/tmp` 是新的空 tmpfs**，pi 寫在 `/tmp` 的檔看不到；根目錄的項目一模一樣 |
| namespace | — | pid、net、uts、cgroup 同一份；mnt、ipc 各一份（`start -in` 重放 pi 的掛載樹；IPC 每隻各一份） |
| stdin | pi 給的（pi 自己給 `/dev/null`） | **一律 `/dev/null`**：`printf data \| aos-sh -c cat` 什麼都沒讀到（孩子讀到 `data-from-stdin`）。init 的 `start` 沒有 stdin 可以帶（entry.py 的說明也這麼寫）。pi 的 bash 工具本來就不給 stdin，所以 pi 碰不到 |
| tty | 沒有 | 沒有 |
| stdout／stderr | 管子 | 分開、照順序到（entry 每 0.5 秒從 pi 的 `/tmp/x….out`、`.err` 抄）；20000 行照到 |
| 退出碼 | — | `exit 7` → 7；命令被 SIGTERM 殺 → 143；init 拒或連不上 → 125 |
| pi 取消（逾時、中止） | pi 對整個群組 SIGKILL，孩子跟著死 | **`aos-sh-plain`：同級的照跑**（2 秒後 init 的 `list` 還有它；pi 的逾時那次也一樣，`sleep 30` 還活著、輸出檔留在 pi 的 `/tmp`）——SIGKILL 接不到，entry 來不及叫 init 殺。對群組送 SIGTERM 就沒事（entry 接得到、殺、忘、刪檔）。**`aos-sh`**：`/.aos/kernel/exec` 放在自己的 session（不在 pi 的群組）、父死送 SIGTERM，sh 被殺 → entry 收到 SIGTERM → 殺掉、忘掉同級的；pi 的工具結果多一行 `/.aos/kernel/exec: stopped by signal 15 (the proc x82aeff18 was killed)`，之後 init 那邊一隻不剩 |
| 每個命令多花的（N＝15，中位數；p90） | `bash -c true` 0.7 ms | `/.aos/kernel/exec /bin/true` 18.3 ms（另一次 41.5）；`aos-sh-plain -c true` 17.8（34.1）；`aos-sh -c true` 28.8（46.7）；p90 40～55 ms |

時間的大頭：`entry.py` 是 Python（起動約 15 ms）、`aos-sh` 再多一支 Python（`detach`）約 10 ms；init 寫 `ctl start` 那段這次中位數 2.3 ms，另一次 20.3 ms（同一台、前後幾分鐘，scenario README 記過的「偶爾 25～50 ms 的 start」那種，這次沒追）。pi 的一次工具呼叫裡這 20～50 ms 看不太出來（一次模型請求 1.5～2.5 秒）。

## c. proto8 那些東西，這次要不要

只講這次實際看到的：

| proto8 的 | 這次 | 說明 |
|---|---|---|
| `AOS_STACK` | 不用 | pi 的「我的檔在哪」是 HOME（`/home/guard/.pi/agent`）與 cwd；「我是誰」對 init 而言是它的 cgroup（`SO_PEERCRED`＋`/proc/<pid>/cgroup` 要剛好是 `p-pi-N/self`），不是路徑 |
| aos-loop | 不用 | pi 自己有迴圈（`--mode json` 一個提示跑到底） |
| aos-fsm 與 inst 單子 | 不用 | 工具呼叫就是 pi 的 bash 工具；到 kernel 那一步的「單子」是 `/.aos/kernel/exec` 的 argv |
| hook | 不用 | 改走向只靠 pi 自己的 `shellPath` 設定。要不要 proto8 那種 hook（例：工具前先問准不准）這次看不出來；pi 自己有 extension 的 `spawnHook`，沒用 |
| 時鐘 | 不用 | 一次性的跑；長住、定時醒的 agent 沒試，看不出來 |
| llm 信件 | 不用 | pi 講 OpenAI HTTP，經 `/llm`（unix socket 上的 HTTP）＋pi 那隻裡的轉接；要用 proto8 llm kernel 的信，中間得再一層翻譯 |
| 信箱 | 不用 | 這次只有一個 agent；跟 kernel 講話用的是小 init 的請求 socket。agent 之間要不要信箱看不出來 |
| （其他：daemon 的表、看門） | 用的是 proto9 的 | 「誰在跑、誰起的、殺、忘」是小 init 的 `list`／`kill`／`forget`＋daemon 的 `procs/` |

看不出來的：對話存檔（這次 `--no-session`）、長住與被叫醒、好幾個 agent 互相講話、使用者中途插話、權限詢問。這幾樣要等 agent 不是「跑一個提示就走」才看得到。

## d. 要改現有程式才順的（只列，沒改）

1. **【sinit／entry.py】叫的人被 SIGKILL 時，同級的那隻要跟著死。** 現在 entry 死了 init 不知道。daemon 自己的入口已經這樣做（「交 fd 的連線在 `start` 之後斷了就殺那隻」）；sinit 可以照做：起那隻的那條連線沒 `forget` 就斷了，就殺掉它。做了之後 `aos-sh` 不用 `detach`，`aos-sh-plain` 就夠。
2. **【sinit／entry.py】stdin 與輸出用管子。** 現在 `start` 不帶 stdin，輸出經 pi 的 `/tmp` 的兩個檔、每 0.5 秒抄一次。daemon 的 `.aos/entry/stdio`（`stdio pipe …`）已經有交 fd、開管子的做法，sinit 的 `start` 可以收一個 `stdio` token、entry 照 daemon 入口的寫法交。順便：輸出檔不再佔 agent 的 `/tmp`、取消時不會留檔。
3. **【sinit】`start` 收 `env`。** 現在 `aos-sh` 用 `/usr/bin/env K=V …` 塞在 argv 裡帶過去——argv 本來就收，所以 init 這邊收 `env`（可以限名字）不會多給什麼權限，只是寫法正一點、看得到是環境。
4. **【daemon 或 pack】`start -in` 的 `/tmp` 要不要跟 PARENT 同一份。** 現在是新的空 tmpfs：pi 的 write 工具寫 `/tmp/x`、bash 再讀，會讀不到。可以是 pack `--inside` 的一個選項（例：`--share /tmp`），或 daemon `start -in` 的一個鍵。
5. **【entry.py】快一點。** Python 起動約 15 ms，每個命令都付；kernel-exec 的 aos-run 改 C 之後從 15 ms 到 3.2 ms（aos-run-1130），entry 也可以。
6. **【pack】`--at` 的掛載點落在靜態子層的夾裡時，build 不說、起的時候才死。** 第一次寫 `--at /opt/pi=…`（`/opt` 來自 `pipack` 子層），`pack build` 照建，daemon `start` 時 `StartFailed mount point /opt/pi: Read-only file system`。build 時就該說（或替它準備掛載點）。這次改放 `/pi`、`/node`、`/pisb` 繞過。
7. **【pack】「只用主機 `/usr`」的天空要自己做一個 symlink 子層**（`/bin`、`/lib`、`/lib64`）。pack 可以給一個現成的（例 `--usr-only`），不然人人都要寫一份。
8. **【daemon，看要不要】`setpriv --pdeathsig` 在 proc 裡跑不起來**：`setpriv: keep process capabilities failed: Operation not permitted`（setpriv 先 `PR_SET_KEEPCAPS`，被擋）。`prctl(PR_SET_PDEATHSIG)` 本身准（`detach` 用的就是它）。不一定要改，記下來：aos-boot 那支 sh 在外面用 setpriv 沒事，搬進 proc 裡就不行。
9. **【aos-exec、aos-run】這次不用改**：pi 那包裡沒有 aos-run、aos-exec，直接叫 `/.aos/kernel/exec`；`aos-run CMD --kernel /` 照理等於它（kernel-exec-1129 的 5d、N2），沒試。

## e. 沒成的、要知道的

- 上面 d 的 6、8：`/opt/pi` 掛不上（改放根目錄下）；`setpriv --pdeathsig` 不能用（改用 Python 的 `detach`）。
- `$TMPDIR` 放在很深的夾時，proxy 的 socket 綁不起來（`AF_UNIX path too long`，108 位元組），pi 那邊看到的是 `Connection error.: other side closed`，**pi 照樣退 0**（pi-sandbox-1127 記過：判 pi 有沒有做完要看 json 事件的 `stopReason: error`）。`run.py` 現在先查 socket 在不在。
- LiteLLM 的 `deepseek-chat`（pi 自己設定的預設 provider）金鑰無效、回 401；pi 設定裡的 LM Studio 沒開。所以真的模型用 chatgpt-gpt-6-luna-nothink。
- stdin 不給、`/tmp` 不同一份、`aos-sh-plain` 在 pi 取消時漏一隻：都量到了，沒修（要改 sinit／entry 或 daemon，見 d）。
- 同級的那隻看得到 `/aosreq/sock`（掛載樹是 pi 的複本），但 init 只收 pi 本人的連線；命令裡再叫 `/.aos/kernel/exec` 是 tool 包的 `no-exec`、退 126。這次沒另外驗（scenario 那邊驗過）。
- 沒試的：互動模式（TUI）、pi 同時跑好幾個 bash、長輸出（pi 會把全文存到它自己的 `/tmp`，跟命令的 `/tmp` 不是同一份——pi 讀的是它自己那份，照理沒事，沒試）、`--no-session` 以外。

## 模型呼叫的帳

- 正式那次（`results/run.txt`）：chatgpt-gpt-6-luna-nothink，4 次請求（兩個提示各 2 次），每次 2.6～2.7k token，proxy 的帳本 4 行 `sent`、pi 的 assistant 訊息 4 則，對得上。
- 寫這個實驗時另外在主機上直接打了 LiteLLM 兩次看哪個模型能用：`deepseek-chat` 一次（上游 401，沒到模型）、chatgpt-gpt-6-luna-nothink 一次（回 `pong`）。**沒有用任何 Claude／Anthropic 模型。**
- `--real no` 那次與開發中的試跑全是假的腦（proxy `--fake`，不叫模型）。

## 我擬的（【擬】）

- wrapper 的名字與做法（`aos-sh`、`aos-sh-plain`、`detach`），帶過去的五個環境變數。
- pi、node、轉接放在 `/pi`、`/node`、`/pisb`；tool 包的上限（1G、128 隻）；真的請求跨次的上限 12、記在 `~/.aos/scratch/pi-pack-1130/budget.json`。
