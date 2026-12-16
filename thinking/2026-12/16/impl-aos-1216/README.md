impl-aos-1216：aos 指令跟上 spec-new 的叫法（aos call、aos exec 轉給附的程式、help）、發請求認指標檔 sock，與舊 spec 退場的安裝、--view 那一半。

# impl-aos-1216：aos 指令跟上叫法、指標檔、裝 spec-new

12-16（公司），派工的窗口給的三件事；只動 proto9/aos、proto9/install、proto9/tool/speccheck（與 tool/README 那一行）。沒有 commit、沒有裝進 ~/aos/home。

## 做了什麼

1. 叫法（spec-new base/call.md、base/cmd）
   - `aos exec X <字> …`：X 是夾、自己沒有 exec 的 metatable，而 `X/<字>` 是夾、有 exec 的 metatable，就跑它，argv 是 `<字>` 後面的字，`AOS_OBJ` 是 `X/<字>`。只看第一個字。邏輯在 `aosmt.attached()`，`aosops._plan_exec` 與 `aos call` 共用；`aos which exec X a …` 也就照實答。
   - `aos call X …`：先看附的程式 → 有就 exec；沒有就看收不收請求（`aosreq.find`）→ req；都沒有 → exec。X 是夾、三樣都沒有：印 base/cmd 細項那一行，126。選一次，失敗不換邊。
   - `aos help`、`aos -h`：一行一個子指令，「字 TAB 一句英文」，印在 stdout、返回碼 0；用法錯時同樣幾行印在 stderr、返回碼 2。
   - 特殊模式多 `call` 這個字（aos-shell.zsh）。
2. 指標檔 sock（spec-new base/req 細項「sock」「Cannot connect」）
   - 新檔 `aossock.py`：認兩種 sock（unix socket；普通檔只有一行 `tcp 127.0.0.1:<埠> <密碼>`），`connect()` 連上、指標檔先送密碼那行。unix 連線等 5 秒（照舊），TCP 最多等 1 秒。`unix_addr`、`addr_once`、`is_sock` 從 aosreq 搬過來，aosreq 照樣 export（experiments 有 import）。
   - 使用者 12-16 裁定（報告後）：送完密碼那行，對方要回一行 `ok`；1 秒內沒收到 `ok`（或回別的、或直接關）→ 125；之後不限時。`connect()` 丟 `NotOk`，aosreq 照「回覆不完整」印、回 125。
   - `aosreq.stream`、`capture` 改用 `connect()`；`is_sock` 現在兩種都算，所以 `find()`、kernel 等子行程的 `.sock`、`kernel add` 都認指標檔。
   - 回來的字不成框 → 照舊 125（Unframe 本來就會）。密碼錯被對方直接關 → 沒收尾 → 125。
   - `aos write` 對指標檔也拒絕（是 sock）。
   - 伺服端（Windows 開指標檔）沒做，照派工說的不在範圍。
3. 舊 spec 退場的程式那半
   - install：`cp -a proto9/spec-new $D/iface`（原樣，連 `spec/.exec`）；檔頭註解改指 spec-new/base/home。
   - aosiface.py：每個夾整棵找「有 readme.md 的 `<名>/`」。原本我定的「淺的先、照 readme 列的順序」被使用者 12-16 否決：同一個夾裡找到不只一個就退 2，英文列出各處，叫的人寫路徑（`--view proc/kernel`）。所以 `kernel` 退 2（llm/kernel、proc/kernel），eca → agent/eca、claude → agent/eca/claude；`main` 找不到（agent/main、mail/main 沒有 readme.md）。`<名>.md` 不算定義。帶 `/` 的照路徑找（`..`、`.` 段不收）。不跟連結往下走。
   - aos-mount：`--view` 收名字或路徑；給 p9ft 與預設掛載點用最後一段（`proc/kernel` → `kernel=kernel`、`root-kernel`）。
   - aos-mount 的 --help 改寫那段；檔頭一句縮短（原本 470 字）。
   - system.md：「specs: start at $AOS_HOME/iface/readme.md」。install/README、aos/README 改指 spec-new。
   - speccheck：本來就沒被裝、沒被任何程式叫；README 與 tool/README 標「只看凍結的舊夾、不是必要的一步」。用到它名字的只剩：spec-new 與 spec-zh 的 impl/py（main.md、readme.md 拿它當套件的例子）、wf/progress.json 的 iface-rewrite 線、proto9/iface/README（凍結）、wf/ws/cmain/p9-wca-1214 舊紀錄。
4. 順手：aoswire 印的「(request spec, rule 6)」改成「(request spec "Incomplete reply")」，註解同。

## 自己定的

- 附的程式那個字只收單純的名字：含 `/`、`.`、`..`、空字串都不轉（不然 `aos exec X ../Y` 會跑到別處）。
- `aos help` 的格式照 base/call「help」，印 stdout；aos 自己的用法錯照 base/cmd 印 stderr（使用者 12-16 裁定照這樣）。
- unix socket 連線時限留 5 秒；只有指標檔是 1 秒。

## 測過的（~/.aos/scratch/impl-aos-1216/）

- 假夾：`exec X a open -a` 到 `X/a/.exec`、`AOS_OBJ` 對；`exec X b c` 不到 `X/b/c`（126）；X 自己有 .exec 時整串給 X；`call` 三種分支、126 那行、不存在 127；`which exec X a w` 答 0；`exec X ../X/a`、`exec X .` 不轉。
- 指標檔（自寫的小伺服器 t/ptrserver.py，加了 `ok` 那行）：req、call 成功；密碼錯（對方關）125；舊埠已關 126；backlog 塞滿連不上 126（1.4 秒）；收了密碼不回 125（1.4 秒）；回 `hello` 不回 ok 125；ok 之後回 HTTP 字 125；檔裡不是那一行 127；`aos write` 指標檔 2；`aosreq.capture` 也通。
- scratch 安裝＋aos-boot 起一個 kernel（env -i）：req/call state 0；kernel 對 `help` 回 2（kernel 那邊還沒收 help，不是我的範圍）；kill -9 後留下的 sock，call 選了 req、126，不改跑。
- 改完重裝 scratch、重起 kernel：`--view kernel` 退 2 並列出兩處；`--view proc/kernel`、`agent/eca`、`eca` 掛得起來；`../x` 退 2。aosiface 對 kernel、proc/kernel、llm/kernel、eca、agent/eca、claude、main、ns、../x、nosuch 各答對。之後 aos-shutdown、卸掉。
- 特殊模式的 `call` 用 zsh -f 直接 source aos-shell.zsh 試。
- 清掉了：kernel、p9ft、測試伺服器都沒在跑，沒有掛載。

## 剩下的、看到的

- kernel、agent 收 `help`、2 的那行英文：experiments 那邊（別線）。
- 裝好的 iface/readme.md 第 5 行連到 `../README.md`，裝出去是死連結：另一位在 spec 改，程式不動（使用者 12-16）。
- 伺服端的指標檔、Windows 上 exec 不能換掉自己：沒做。
- 舊埠被別人拿去：現在 1 秒內沒 `ok` 就 125，不會一直等。`ok` 之後不限時（照裁定）。
- impl/py 規範拿 speccheck 當例子；舊夾刪時要換例子。
