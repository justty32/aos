這份是基礎通用規範的細項：主線幾條的邊角；每一節的標題就是主線那一條的標題。

# base：細項

← [base](readme.md)

## .aosm 的 "meta"

路徑怎麼算，字串寫法、物件寫法都一樣：

- 絕對路徑照用。
- `$AOS_HOME/` 開頭的換成 `AOS_HOME` 的值（見主線「AOS_HOME」）。
- 其餘從這份 `.aosm` 所在的資料夾算。

寫錯：

- `"meta"` 是空字串，或不是字串也不是物件（數字、null 等）。
- 物件裡 `"."` 那一格是空字串，或不是字串。
- 寫錯時怎樣、`.aosm` 讀不成 JSON 物件時怎樣，由讀它的那份規範寫。這份自己的見「檔名與找法」。

## aoslua

在自己這邊跑的那一側，這份寫成「自己執行」，也叫「跑」（exec）。

## 七個基礎操作

9P 的其他操作：

- walk 歸用的人自己，所以沒有 cd。
- open、clunk、flush 併進 read、write。
- version、auth、attach 是掛載的事，這份不管。

## 檔名與找法

### meta 的 "mapping"

- 目前認 `".exec"`（exec）與 `".ls"`（read）。別的鍵這份不看、不算錯。
- 指到的照「算數的條件」判；不算數就當沒指，接著照前綴找。
- meta 不在、不是普通檔、讀不成 JSON 物件、沒有 `"mapping"`：當沒指，不說話。
- `"mapping"` 或某個值寫錯、`.aosm` 讀不成 JSON 物件：用一行英文說明，寫錯的那個當沒指。
- `.aosm` 的 `"meta"` 寫錯（見「.aosm 的 "meta"」）：用一行英文說明，X 這次沒有 meta，不指路。

例：`X/meta.json` 是 `{"mapping": {".ls": "bin/list"}}`、`AOS_MTPP=.aos` 時，read 依序找：

```
X/bin/list  X/.aosls  X/.aos/ls  X/.aosread  X/.aos/read  X/.ls  X/.read
```

### AOS_MTPP

- 整個變數是空的，或其中某一段是空的：當沒寫。
- 某一段以 `/` 開頭或含 `..`：目前拒絕，這次操作不做，用一行英文說明是哪一段被拒。
- 每一段 p（先把開頭的 `./` 去到沒有；去完是空的，當沒寫）依序試兩個位置：
  - `X/<p><名字>`，直接接上去。
  - p 不以 `/` 結尾時，再試 `X/<p>/<名字>`。
- p 是 `.` 時（寫出來的或墊底的），只試第一個位置（`X/.ls`），不試 `X/./ls`；那是真的子物件 `X/ls`。
- 建議把前綴寫成帶 `/` 的夾（例如 `.aos/`），免得 `.aosmv` 這類名字跟 `.aosm` 看錯。

例：`AOS_MTPP=.aos` 時，read 依序找：

```
X/.aosls  X/.aos/ls  X/.aosread  X/.aos/read  X/.ls  X/.read
```

### 算數的條件

是普通檔（連結跟到底），而且有執行權。不合的當成不在，接著試下一個。

## metatable 程式誰跑

它拿到的：

- argv：stat、read、write、exec 是叫的人給的其餘參數，原樣、原順序。create、remove、wstat 第一個是名字（不含路徑），後面是其餘參數；建夾帶 `-d`，wstat 是 `name=…` 或 `mode=…`。
- stdin、stdout、stderr：直接接叫的人的，做操作的人不經手、不混。write 的內容走 stdin；read 的結果走 stdout。
- env：叫的人的全部，加兩個：`AOS_OBJ`＝被找到 metatable 的那個夾的絕對路徑；`AOS_OP`＝七個操作名之一。
- cwd：叫的人的，不換。程式要找自己的夾用 `AOS_OBJ`；前綴是 `.aos/` 時，程式不在夾的正下方，不能靠 `$0`。
- 返回碼：程式回什麼就是什麼。

另外：

- 跑的不是 metatable（exec 一個可執行檔）時，把繼承來的 `AOS_OBJ`、`AOS_OP` 拿掉，免得程式讀到別人的。
- 約定：read 的 metatable（ls 或 read）不帶參數被跑時，stdout 一行一個名字；帶了參數怎麼印由它自己定。
- 建議：read 的 metatable 印的名字，最好接在物件後面走得到；走不到的也不算錯，列什麼由它決定。

## 防遞迴

- 做法：跑 metatable 之前，在 env 的 `AOS_MT_BUSY` 記一筆（一行一筆，`<操作> <絕對路徑>`）。要跑某個 metatable 時發現同一筆已經在裡面，就走預設。
- exec 不套這條：一支程式帶不同的 argv 再跑自己是正常用法，無條件跑自己是那支程式自己的錯。
- 起常駐行程的不把 `AOS_MT_BUSY` 傳下去：常駐行程活得比那一次操作久，帶著舊記錄會誤判。
- metatable 程式裡要拿沒被改過的結果，用普通的指令（見「metatable 不是鎖」）。
