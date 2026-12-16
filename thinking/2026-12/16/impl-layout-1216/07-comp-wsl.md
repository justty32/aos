這份看隔壁 repo aos-comp-wsl 與 maigpt 的頁面腳本：哪些跟 agent-1207 重疊、要不要進轉正後的擺法；只給選項，comp-wsl 的事使用者自己處理。

# 07 comp-wsl 與 maigpt

← [入口](README.md)｜上一份 [06-搬遷步驟與風險](06-搬遷步驟與風險.md)｜下一份 [08-待裁](08-待裁.md)

只讀了 `~/repo/aos-comp-wsl`，沒動它。

## 那邊有什麼

| 夾 | 是什麼 | 跟這邊的關係 |
|---|---|---|
| `fsm-sol`、`eca-agy`、`wca-maigpt`、`webchat-maigpt`、`mcp-vscode` | 五個原始碼夾（定義）：模型名、Windows 的路徑、站台設定都是那台機器的 | 形狀跟這邊的 `defs/`、裝好的 `src/` 一樣。`.exec` 與 `agent/llm` 用絕對路徑連到 `~/aos/home/lib/agent-1207/` 的六支程式 |
| `win-proc`（884 行） | Windows 上最小的 proc、請求的收發 `aosnet.py`、把程式關起來的 `nsrun.py`／`nscage.py` | `aosnet` 對這邊的 `aossock`＋`aosserve`；`nsrun`／`nscage` 對 `ns-run`／`nsbwrap` |
| `win-kernel`（約 1,100 行，另有 600 行自己的檢查） | Windows 上的 kernel | 指令本身（exec、kill、ls、rename、登記表）直接取這邊十個檔；自己寫的是 Windows 不同的那幾塊：`kernlib`、`kernold`、`kernclean`、`kernns`、`kernjob`、`aoslib` |
| `win-mail` | Windows 上的信箱 MCP 伺服器與送信的 `pump` | 對這邊的 `aos-mcp` 加三支 mail 工具 |

## 一、五個原始碼夾

它們是那台機器自己的定義，不是程式。

| 選項 | 做法 |
|---|---|
| 甲（建議） | 留在 comp-wsl。這邊搬家時舊名連結會讓它們照跑；之後那邊找時間把連結改成新路徑（[04](04-共用與安裝.md) 最後那張清單），能用 `bin/` 的改用 `bin/` |
| 乙 | 把通用的形狀收進這邊的 `example/`（「接 litellm 的一般 agent」「只有信箱的 agent」），那邊只留自己的設定。`wca` 已經有範例 |
| 丙 | 整個搬進這邊的 `src/`。不建議：模型名、`/mnt/c/…` 路徑是那台機器的，規範說機器自己的設定不進 `$AOS_HOME` |

## 二、Windows 的三個實作

實作規範 py 的 os.md 已經寫了方向：「系統不一樣的地方收在一個模組，只有那個模組看是哪個系統」，而且點名 Windows 的行為照 `win-proc`。

| 選項 | 做法 | 代價 |
|---|---|---|
| 甲（建議，現在） | 照舊分開，那邊繼續從固定的 commit 取檔。這邊搬家時給它路徑對照（[03](03-檔案對照表.md) 最後一張表） | 兩邊的 `kernlib` 會各走各的 |
| 乙（建議，之後） | 等這邊擺法定了、Windows 七處差異你也定了，把 Windows 那幾塊收進 `lib/`，每家一個「看系統」的模組：`proc/kernel/` 收行程怎麼起怎麼停，`proc/ns/` 的 `nscage.py` 放在 `nsbwrap.py` 旁邊，`base/req/` 的 `aossock.py` 已經兩邊都會。那邊只剩 Windows 的安裝腳本 | 要有人在 Windows 上重驗；這邊的 `kernlib` 要先拆出「看系統」的那一塊 |
| 丙 | 整包搬來當 `lib/win/` | 跟「照規範的夾擺」對不上，也沒有消掉重複 |

這次能先做的準備只有一件：第 8 步清理 `kernlib`、`proclib` 時，把跟系統有關的（開行程、行程群組、訊號、鎖檔）收在一起。之後選乙就只是多放一份 Windows 的。

`win-mail` 是另一種東西（Windows 上沒有 aos 樹時用的信箱），留在那邊。

## 三、maigpt 的頁面腳本

`proto9/experiments/maigpt-1209`：`maigpt.user.js`（Tampermonkey 腳本，單檔 1104 行）、載入用的小腳本、`deploy`、真頁面的 DOM 筆記。webchat proc 沒有它就沒有頁面那一半。那個站的 W 設定與 wca 定義已經在 comp-wsl。

| 選項 | 做法 |
|---|---|
| 甲（建議） | 這次先留在 experiments。理由：只對一個站、單檔 1104 行、實作規範還沒有 JavaScript 的規矩，硬搬只會帶著一堆例外 |
| 乙 | 進 `proto9/lib/webchat/page-maigpt/`，跟 W 放一起。之後有第二個站再開 `page-<站>` |
| 丙 | 搬去 comp-wsl，跟 `webchat-maigpt`、`wca-maigpt` 放一起；這邊只留協定（`wcpage.py`）。那個站是公司那台才用得到的 |

不管選哪個，`webchat/` 的 README 要寫一句：頁面那一半在哪、協定在 `wcpage.py`。
