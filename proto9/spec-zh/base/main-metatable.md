這份是基礎通用規範的主線後半：metatable（預設的做法、檔名與找法、程式誰跑、防遞迴、看的操作要輕、不是鎖）、exec、`AOS_HOME`。

# base：主線（metatable 與 exec）

← [base](readme.md)

物件、七個基礎操作、`.aosm`、領域的 meta、「.aosm 的 "meta"」見 [main.md](main.md)。下面的 X 是一個物件，多半是資料夾；`X/<名字>` 是它底下的名字。

## metatable 與 exec

### metatable

資料夾可以替某個操作放一支程式，做那個操作時改跑它。檔案沒有 metatable。

- 找誰的：stat、read、write、exec 找被操作的那個夾自己的。create、remove、wstat 動的是夾裡的一個名字，找名字所在的夾的，不找那個名字自己的。例：remove `X/a` 找 X 的，不找 `X/a` 的。
- 不往上找，不往下傳。
- exec 本身只找 X 自己的。帶著字跑 X 的那一方可以在這上面多做一步：X 沒有 exec 的 metatable 時，轉給 `X/<第一個字>` 附的程式（見支線 [call.md](call.md) 的「要在叫的人這邊做的字」）。

### 預設的做法

沒有 metatable 時，每個操作照下表做：

| 操作 | 預設 |
|---|---|
| stat | 照普通的 stat |
| read | 是檔：讀出內容。是夾：同普通的 ls，列出裡面的名字 |
| write | 是檔或不存在：寫入的那一串就是它的內容（不存在先 create）。是夾：失敗。是 unix socket：失敗 |
| create | 建一個檔或一個夾（同 touch、mkdir） |
| remove | 同 rm |
| wstat | 在同一個夾裡改名，或改權限（同 chmod） |
| exec | 是可執行檔：跑它。是夾：說它跑不了 |

### 檔名與找法

不管誰做這七個操作，都照同一套找。

- 檔名＝前綴＋操作名。操作名就是那七個；read 另認 `ls`，同一個前綴裡先 `ls` 後 `read`。
- 找前綴之前，先看 X 的 meta（見「.aosm 的 "meta"」）有沒有替這個名字指路。
  - meta 裡的 `"mapping"` 是一個 JSON 物件：鍵是 X 底下的名字，值是那個名字實際在哪。值從 X 算，不從 meta 所在的夾算；絕對路徑照用；`$AOS_HOME/` 開頭的換成 `AOS_HOME` 的值。
- 前綴由環境變數 `AOS_MTPP` 決定：一串前綴，用 `:` 隔開，照順序找。預設的 `.` 永遠排在最後再找一次。
- 全部沒有，才照「預設的做法」做。

### metatable 程式誰跑

metatable 程式是叫的人自己跑的：env、cwd、權限都是叫的人的，起來的行程算叫的人的一部分。

### 防遞迴

同一個物件、同一個操作正在跑 metatable 時，裡面再做一次，就照「預設的做法」，不再跑 metatable。

### 看的操作要輕

建議，不是硬規定：stat、read 這類「看」的操作，metatable 要快、不改東西、不花錢。做不到的不要掛在「看」上，改成明講的別的做法，例如 exec。

### metatable 不是鎖

metatable 是物件作者的建議，不是鎖。不經過這套找法的程式（例如直接打 `ls`、`rm`）就是普通的檔案操作，不看 metatable。

### exec

跑的人決定 stdin、stdout、stderr 接到哪。返回碼就是那支程式的。

跑起來的行程跟「metatable 程式誰跑」一樣算跑的人的：env、cwd、權限都是跑的人的。

## 裝好的 aos 在哪

### AOS_HOME

`AOS_HOME` 是一個環境變數，值是裝好的 aos 所在的資料夾。

- 值是絕對路徑，不能有空白。
- 它要在環境變數裡，程式不猜。
- 跑起來的行程拿到的是跑的人的 env（見「exec」），所以往下的每個行程都拿得到。
