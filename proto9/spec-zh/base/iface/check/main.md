這份是介面檢查程式規範的主線：定位（介面檢查程式是什麼、是程式或 proc、怎麼叫）與 check 與答法（`check`、答法、等太久、`timeout`、檢查與測試、env、介面那邊）。

# check：主線

← [check](readme.md)

A、target、五條判法、「可執行檔」「可寫的檔」「比佈局」見 aos規範/base/iface；exec、`.aosm`、meta 見 aos規範/base；請求、根基、`.sock`、`.in`／`.out` 見 aos規範/base/req；proc、`state`、log、`ctl stop` 見 aos規範/proc。下面的 C 是一支介面檢查程式的根基。規則與 `readonly` 在 [main-rules.md](main-rules.md)；`kind` 與承諾在 [main-kind.md](main-kind.md)。

## 定位

### 介面檢查程式是什麼

介面檢查程式是做判斷的那個東西：有人問「target 合不合這個介面」，它去判，它來答。

- 這份只定 C 對外長什麼樣：怎麼叫它、它怎麼答、它判的時候守什麼。用什麼寫、裡面怎麼做不管；換一支實作，叫法照舊。
- 這份不取代 aos規範/base/iface：用物件 A 判 target 怎麼判，照舊是那裡的五條。這份定的是跑那五條的東西。

### C 是程式或 proc

C 可以是一支拿來跑的程式（可執行檔，或有 exec 的 metatable 的資料夾，見 aos規範/base 的「exec」），也可以是收請求的 proc（`.sock`、`.in`／`.out`，見 aos規範/base/req 的「發請求的兩種方式」）。叫的人要講明是跑 C 還是對 C 發請求。

- 收請求的是一隻 proc：`state`、log、`ctl stop` 照 aos規範/proc，停時照 aos規範/base/req 的「收拾」收拾。
- 拿來跑的程式沒有這些。

### C 怎麼叫

`C iface <子指令>`：跑 C 時這一串是它的 argv；對 C 發請求時這一串是請求的 argv。

C 自己的檔都放 `C/iface/` 底下（見 aos規範/base/req 的「根基的頂層建議包好」）。

`C/iface/` 是 C 這支程式自己的東西。介面夾的 `.aosm` 指到的 iface 領域的 meta（見 aos規範/base/iface 的「比佈局」）是介面那邊的設定。兩個不是同一份。

## check 與答法

### check

`check [-t|--timeout S] <介面> <target>`：判 target 合不合 `<介面>`。

- 給路徑的 `<介面>` 是一個物件 A：C 照 aos規範/base/iface 的五條判。A 的入口照那份規範（可執行檔：A 本身、`A/.iface`、`A/.exec`）；`.sock`、`.in`／`.out` 不當入口認。
- 可執行檔的入口只拿到 `help` 這一個字、沒有 target 時，印出它怎麼叫，不做判斷（見 aos規範/base 的「不帶字叫的」）。C 給 target 一律給絕對路徑，所以 target 不會被當成這個字。
- `<介面>` 是絕對路徑，或是 `kind ls` 列出的一個名字（見 [main-kind.md](main-kind.md)）。`<target>` 只收絕對路徑。絕對路徑照 aos規範/proc 的「絕對路徑怎麼認」認。C 可能是收請求的，相對路徑會照 C 的 cwd 算（見 aos規範/base/req 的「請求過去的只有 argv 與 stdin」）。
- 實作可以自己加參數與修正，例如 `--run=no`：只比佈局，介面那邊什麼都不執行。加的要說明。

### 答法

答法照 aos規範/base/iface 的「可執行檔」，看 stdout 第一行：

| 第一行 | 意思 | 返回碼 |
|---|---|---|
| `ok` | target 合 | 0 |
| `error: <英文說明>` | 判不了，或介面寫錯 | 2 |
| 其他 | target 不合；一行一個原因，建議寫成 `路徑: 原因` | 1 |

- C 的第一行一定是答案，不留空。第一行之後的行不影響答案。
- 叫法不對（少了參數、給了相對路徑、不認得的旗標）也答 `error: …`、返回碼 2。
- iface 領域的指令一律不往 stderr 印東西。

### 等太久算判不了

等太久算判不了，不算不合。

- 一次 `check` 從開始到答出來，合計最多等 T 秒。T 有預設，可以改（見「timeout」）。
- 執行介面那邊的檢查程式、等 aos規範/base/iface「可寫的檔」的答案、C 自己對 target 的呼叫（見「kind」），都算在這 T 秒裡。
- `check -t S`：只有這一次用 S 秒，不改預設值。
- 到了就收手（還在跑的收掉），答 `error: …`，寫出等的是誰、等了幾秒。

### timeout

`timeout`：看與改 T 的預設值。

- `C iface timeout`：stdout 一行，現在的預設值（秒）。
- `C iface timeout S`：改成 S；之後沒給 `-t` 的 `check` 都用它。成功時返回碼 0，stdout 不輸出東西。
- C 停了再起、下一次再執行，照舊是改過的值；怎麼存是實作。能叫 C 的都能改。
- S 是大於 0 的秒數，可以有小數。不是的：返回碼非 0，stdout 用英文說明，不改。

### 檢查與測試

要用會改東西的呼叫才判得出來的事（例如 `ctl stop` 是不是真的會停），不叫檢查，叫測試。

- 測試只對自己起的那一隻做，不對別人交來的 target 做。
- `check` 不做測試，也沒有做測試的子指令。
- 所以 `check` 的 `ok` 只代表：不改東西就看得到的部分是對的。

### 執行介面那邊時的 env

C 執行介面那邊的檢查程式時，env 不帶 `AOS_PROC_SELF`、`AOS_AGENT_SELF`（aos規範/proc/kernel 與 aos規範/agent 加的變數）。這兩個說的是 C 自己，不是被檢查的東西。

### 介面那邊不受限

aos規範/base/iface 照舊不規定判斷時准做哪些呼叫：寫介面的人不受這份限制。這份限制的是 C 自己（見「承諾」）。
