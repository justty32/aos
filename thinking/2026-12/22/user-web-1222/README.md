user-web-1222：做好 meweb：在 user 底下跑的小網頁 proc，aos-me 能做的事（看待答的題、回答、晚點、不問了、離開、回來、離開時間）在 Windows 瀏覽器開 http://127.0.0.1:7311/ 就能做，寫的是同一份狀態；attention 加 answer --once，舊頁面不會悄悄蓋掉已答的題。scratch 驗過，活樹沒動，上線步驟留給窗口。

# user-web-1222

他 12-22 選了「Windows 上有好用的介面」（W1）。依調查 user-to-win-1222 的做法 A，user 線留在 WSL，只把他看的那一面做成網頁。

## 做了什麼

- **meweb**：一個 proc，掛在 user 底下（`kernel exec`），程式在 `proto9/lib/agent/attention/meweb`，網頁在 `meweb_page.py`，啟動用的夾是 `proto9/src/meweb/`。程式放在 proto9，不放 aos-private：任何帶 attention 的人節點都能用。
- **同一份狀態**：網頁不自己讀寫檔，走的是 aos-me 用的同一組請求。題目用 `attention next|answer|later|drop`（`--via web`）；離開和回來用同一支 `userstate` 寫 `user-state.json`；離開時間用執事的同一支 `leave_set`。所以 aos-me 和網頁可以混著用，看到的是同一份。
- **怎麼顯示**：每 10 秒只「看」一次（`attention ls`），不動任何狀態。排隊中的題只顯示數量，按「下一批」才真的拿（記成已顯示，和 aos-me ls 一樣算進注意力額度）。拿到的那批留在 proc 裡，重新整理頁面也不會不見。
- **只聽本機**：只綁 127.0.0.1。這台 WSL 是 mirrored 網路，Windows 的瀏覽器開 127.0.0.1 就連得到。沒有密碼，但只收 Host 是 127.0.0.1／localhost 加這個埠的請求。外站送來的請求會被擋：會改東西的請求都要帶自訂的 header，Origin 也要對，也不能被別的網頁嵌進去。題目的內容一律當純文字顯示。
- **埠**：固定 7311（書籤不會變）。被占用時 meweb 直接停，log 寫 `port 7311 is taken`，不會偷偷換別的埠。
- **連不上時說清楚**：網頁連不到 meweb 時，上方出現紅條「meweb is not running」；meweb 在、但 user 沒回應時，出現另一條。打到一半的字不會丟，也不會自己重送。
- **舊頁面不會蓋掉答案**：attention 本來允許同一題再答一次（算更正）。astra 指出，如果 aos-me 或另一個分頁已經答了，舊頁面再送出就會悄悄變成更正。所以 attention 加了 `answer --once`：題目已答就退 1，什麼都不改（在 attention 的鎖裡判斷，不會兩邊同時過）。網頁一律帶 `--once`，被擋時把先前的答案秀給他看，問他「要當更正送出嗎？」，他按是才送。「全部採用建議」也只送頁面上列出來的那幾題，不用 `--all`。
- **只讀開關**：`meweb actions off` 之後網頁只能看，按鈕全收起來；`on` 打開。不用重起。

## 設計怎麼來的

先由 opus 擬架子（brief.md），fable、astra 各寫一份（draft-fable.md、draft-astra.md），兩邊幾乎一致，所以 argon 沒叫（省額度）。採納的修正有四項：輪詢只看不拿（fable）；`--once` 由 attention 在鎖裡判斷（astra，fable 原本提的是先查再答，那樣不是原子的）；不用 `--all`（兩人都提）；只讀開關（fable）。定稿在 design.md（英文，給 agent 看）。

## 驗證（scratch，活樹沒碰）

- 新測試 `proto9/test/misc/p-meweb.sh`，14 項全過：Host 不對擋、沒帶 header 擋、頁面、排隊數、下一批、回答、再答被擋 409、確認更正、離開寫進 user-state、只讀時擋、埠被占用時拒起、`attention answer --once` 本身。
- 手動用 curl 在 `src/human` 的節點下開過：aos-me 先答、網頁再答會收到 409 和先前的答案；aos-me 設離開，網頁看得到；網頁設回來，`user-state.json` 和 aos-me 寫的一模一樣；外站 Origin 擋；沒有執事時，離開時間回清楚的錯；`kernel kill meweb` 之後埠關掉、proc 留著是 stopped。
- 頁面的 JS 用 node 檢查過語法。**沒驗的**：真的用 Windows 瀏覽器打開看畫面（這裡沒有瀏覽器），要窗口上線時開一次。
- 既有測試 check、audit-misc、listen-next 的結果見交件訊息。

## 上線步驟（窗口做，等含這次 commit 的版本重裝後）

1. 起：`aos req ~/aos/run/root/kernel/procs/user kernel exec --name meweb --log log $AOS_HOME/src/meweb`
2. （如果選先只讀）`aos req ~/aos/run/root/kernel/procs/user/kernel/procs/meweb meweb actions off`
3. 看網址：`aos req ~/aos/run/root/kernel/procs/user/kernel/procs/meweb meweb status`，請他在 Windows 開 http://127.0.0.1:7311/
4. 要開放操作時：`... meweb actions on`
- 之後樹重起，kernel 會把它一起叫起來，不用再 exec。
- **回退**：`aos req ~/aos/run/root/kernel/procs/user kernel kill meweb`。aos-me 一直照常可用，什麼都不用搬回來。

## 要他裁的（已照推薦先做）

**M1. 第一次上線要不要先只讀**
- **先只讀，跟 aos-me 對照幾天再打開（推薦，調查時就這樣寫）**：多一步 `actions off`／`on`。
- 一開始就能操作：他改用網頁的那天就是切換點。

**M2. 名字 meweb、埠 7311**（他會看到的新名字）
- **就用 meweb、7311（推薦，已照做）**
- 換別的名字或埠：改 `src/meweb` 夾名和 `meweb/conf.json`，小事。

## 沒做的

- Telegram（W2，這次不做）。登入自動起樹（W3，歸 comp-wsl）。
- handbook `attention.md` 沒加 `--once` 那一行：那檔現在有 iface→spec 那條線還沒交的改動，等它交了再補（規格 main-user.md 已寫）。

## 檔

| 檔 | 是什麼 |
|---|---|
| brief.md | 給三方的架子與問題（英文） |
| draft-fable.md | fable 的稿 |
| draft-astra.md | astra 的稿（它寫不進 repo，由我抄進來） |
| design.md | 定稿，sol 照這份寫程式（英文） |
