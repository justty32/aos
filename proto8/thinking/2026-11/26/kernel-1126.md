daemon 收窄之後談 kernel：init 做最小的（照設定起第一批、把別人「請起一隻」轉給 daemon、記誰起了誰，加上收窄檢查：新 proc 不能比請求者看得多、管得鬆），kernel 登記表、准不准、重起規則都做成 init 起的其他 kernel、可以不裝；其餘幾題一題一題談。

# kernel（11-26 午後，公司）

← [2026-11-26](README.md)｜前情：[daemon當容器-1125](../25/daemon當容器-1125.md)（kernel 四種、提供與選用分開、按需起）、[daemon職責-1126](daemon職責-1126.md)（只有 init 碰 daemon）、[報告 14：kernel 過去的規劃對照新模型](../25/aos-proc介面架構規劃-1125/報告/14-kernel過去的規劃對照新模型.md)（寫在 daemon 收窄之前）

使用者原話逐字在 [9p-proc-1125](../25/9p-proc-1125.md) 第 125 段起。

## 前提（之前定的）

- kernel 就是普通的 aos proc，接手天空裡的某個名字。四種：`dir`、`exec`、`fuse`、`socket`；前兩種不用自己的行程。
- 提供和選用分開；只能往下傳自己有的；天空起來時定好、改要明確下指令。
- 只有 init 碰 daemon；kernel 登記表、重起、判卡住、准不准都不在 daemon。

## 定了的

1. **init 做最小的。**（第 126 段，選甲）只做三件：照自己的設定檔起第一批 proc；收別人「請起一隻」的要求、轉給 daemon 的 `ctl`；記下誰起了誰。kernel 登記表、准不准、重起規則都做成 init 起的其他 kernel，可以不裝（呼應 11-20「兩件+最小核心。然後弄一串可選的」）。
   - 代價：「請起一隻」要先問准不准的 kernel，多一次來回。~~准不准的 kernel 沒裝就全准。~~（這句是 eca-aos 寫的、原話裡沒有；決策審查第 1 題改掉，見下）
   - **改（第 143 段，決策審查第 1 題選甲）：init 多做第四件——收窄檢查。** 「只能往下傳自己有的」由 init 守，不靠可以不裝的 kernel：
     - 新 proc 天空裡的每一筆來源，都要落在請求者自己的天空之內；
     - 網路、鎖（Landlock、seccomp）、cgroup 上限都不能比請求者鬆；
     - 不合就拒。准不准的 kernel 只管這之上更細的規則；
     - 准不准的 kernel 裝了但死了或卡住，一律算不准。
   - 起因：審查指出照原寫法，任何 proc 都能請 init 起一隻看得比自己多、`net: host`、`seccomp: off` 的 proc，第 46 條「網路預設不給」一步就繞過。換算請求者天空的路徑要配 daemon 的 `beneath` 與 `ns.json` 的 `real`（[daemon職責](daemon職責-1126.md) 第 42 條）。

2. **別的 proc 跟 init 說話，走同一套介面，不另開一條路。**（第 127 段）init 那邊擺出一個目錄，有 `__meta/__interfaces/xxx` 宣告它符合哪個介面；背後用 socket、FUSE 還是一般檔案都行，只要符合介面（界面＝檔案布局＋格式＋存取得到，見 [aospl循址與元介面-1126](aospl循址與元介面-1126.md)）。
   - 補（第 128 段）：意思是 init 宣告相關的 **ctl 介面**，別的 proc 照那個介面寫 ctl。
   - 宣告長這樣（第 129 段他提、第 130 段三小題照推薦）：介面名 **`aos/ctl`**；`__meta/__interfaces/aos/ctl/` 是一個夾，底下寫怎麼講：
     - `kind`：`file`（寫一行進那個檔、做完才回、失敗在寫入那一下回錯誤）或 `socket`（連上、送一行、讀回一行）。背後是不是 FUSE 是提供者的事，寫入的一方只分這兩種。
     - `path`：以宣告所在的目錄起算（`ctl` 就是 `/aos/ctl`），整個目錄掛到別處也照通。
     - `commands`：有哪些指令，例 `start kill mount umount forget`。
     - 同時給兩種講法就開兩個夾（`aos/ctl/file/`、`aos/ctl/socket/`）。
   - 起點固定：每隻 proc 先到自己天空裡的 `/aos`，讀宣告才知道去哪寫。`/aos` 在天空裡唯讀，只有 ctl 本身能寫（誰能改宣告，誰就能把別人的指令導走）。
   - daemon 也宣告 `aos/ctl`（下一批原本的空檔 `aos/daemon` 改成這個夾）。init 對別人擺出同一份介面，所以每隻 proc 在 `/aos` 看到的都是「管我的那一方」，程式不用知道背後是 daemon 還是 init，疊 daemon 也不用改。init 可以拒絕某些指令、只讓每隻看到它自己起的。
   - 「登記 kernel」不放進這份 ctl，交給登記表那個 kernel 自己宣告的介面（第 3 題）。
   - **改【擬】（決策審查第 3 題，12-01 先照推薦）**：審查指出 `kind: file` 的「做完才回、失敗當場回錯」只有 FUSE 做得到、init 沒 FUSE；宣告沒寫參數、回話格式、忙的時候怎麼辦，一種講法與兩種講法的形狀也不同。11-26 晚把四小項連推薦一起問（通勤頁 05），使用者沒回；12-01 早上（逐字）「同步好狀況、準備好html後，就都先按照推薦做，我先忙公司的事情」，四小項都先照推薦：
     1. 宣告一律用子夾：`aos/ctl/file/path`、`aos/ctl/socket/path`，拿掉 `kind` 檔（只會寫檔的程式直接找 `aos/ctl/file`）。
     2. socket 回一行 `ok` 或 `err <原因>`；file 寫明「忙＝`EBUSY`、自己重試」與原因去哪個檔讀。
     3. init 第一版給別人的 ctl 用 socket（init 沒 FUSE）；配一支小工具讀宣告、自動選講法，腳本照樣一行。
     4. 「怎麼送一行」與「有哪些指令」分開命名：`aos/ctl` 只講怎麼送，起、殺、掛、卸、忘這一套另取名（例 `aos/procctl`）。
   - 跟 11-30 的關係：[完全體規劃](../30/完全體規劃-1130.md) 題 2 甲【擬】把起東西的共同起點改成 `/.aos/exec`，`/aos` 與 `aos/ctl` 退成 daemon、init 自己的做法。所以上面四條現在只管 daemon（與以後的 init）自己擺的宣告，不再是大家共用的契約；daemon 的宣告照第 1、2、4 條改（單獨 commit、可撤），第 3 條等真的寫 init 時照做。
   - 12-01 做了（proto9 aos-daemon，單獨 commit）：`.aos/interfaces/aos/ctl/file/{path,busy,error}`（`ctl`、`EBUSY`、`status aos_ctl_error`）、拿掉 `kind`、指令集搬到 `aos/procctl/commands`；入口改認 `ctl/file/path`。`busy`、`error` 兩個檔的名字與寫法是子 agent 提的【擬】。

## 還沒談的（照該先談的排）

3. 登記表的格式與放哪。
4. 按需起 kernel（現在歸 init 這一層）。
5. proto8 的 llm kernel 怎麼搬過來。
6. 就緒與事件。
