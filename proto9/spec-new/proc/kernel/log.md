這份是 kernel 規範的支線「log」：kernel 預設不替 proc 寫 log，`exec --log` 才寫；起之前怎麼開檔，kernel 自己的 log 接到哪；細項在檔尾。

# kernel：log

← [kernel](readme.md)

log 的檔名、內容、上限、誰清，照 aos規範/proc 的 log。這份只寫 kernel 當起它的那一方時做什麼。X 是 kernel 的根基，P 是底下一隻 proc 的本體。

## log 預設不寫

預設不寫 log。`exec` 沒帶 `--log` 時，target 的 stdout、stderr 接到 `/dev/null`。

帶了 `--log <名字>` 時，kernel 先開好那隻 proc 的 `P/<名字>`，把 target 的 stdout、stderr 接進去，再起 target。這個檔就是 aos規範/proc 說的那份可選的 log。

target 一起來就結束（`exec` 還沒回就沒了）時，`exec` 失敗：

- 返回碼非 0，stdout 用英文說明它起來就結束了（結束碼或訊號）。
- 有 `--log` 的，附上 log 最後幾行（最多 20 行）。
- 這隻不算起來了：不給 proc id，不列在 `ls` 裡。

## exec --log

`exec --log <名字> <target>`：這隻 proc 的 stdout、stderr 接到它本體頂層的 `P/<名字>`。不給 `--log` 時不寫 log。

- `<名字>` 只收根基頂層的一個檔名。
- `--log` 跟著這隻 proc：`start`、`wake`、kernel 再起時叫醒都沿用。起了之後不能改。

## 起之前開檔

帶了 `--log` 的 proc，`exec`、`start`、`wake` 起它之前，kernel 照 aos規範/proc 的 log「誰開檔」「上限」做：

- 開那隻的 `P/<名字>`：附加方式，權限 0600。
- 超過 1 MiB 就只留最後 64 KiB，從整行開始。
- 寫一行分隔：`<時間> kernel: starting <target>`。
- 然後把 target 的 stdout、stderr 接上去。

沒帶 `--log` 的不開檔，接到 `/dev/null`。

## kernel 自己的 log

kernel 自己的 log 預設不寫。kernel 要記就往自己的 stderr 印，接到起它的那一方給的地方（照 aos規範/proc 的 log「內容從哪來」「誰開檔」）。

- 被別人 `exec` 起的：照那一方給的 `--log`；沒給就是 `/dev/null`。
- 最上層的 kernel（沒有人起它的）：用 `kernel --log <名字> X` 起來時，才自己把 stdout、stderr 接到 `X/<名字>`；沒帶就接到 `/dev/null`。

最上層的 kernel 也是一隻 proc，答 aos規範/proc 的必答呼叫：`ctl stop`、`state`（`status`）、`log`。

## 細項

### log 預設不寫

- 沒有 `--log` 的，診斷只剩結束碼（或訊號）：stdout 照樣說它起來就結束了，再說它沒有 log。要看原因，就加 `--log` 再起一次，例如 `exec --log log.txt <target>`。
- 多久內結束算一起來就結束，由 kernel 自己定。
- 不算起來的，它的本體（P，連同裡面的 log）不留。

### exec --log

`<名字>` 的規矩：

- 相對路徑，不能有 `/`，不能是空的、`.`、`..`。
- 帶 `/` 的（含 `../x`、`a/b`）與絕對路徑都不收：返回碼非 0，stdout 用英文一行說明，什麼都不起。

開的時候不經連結：`P/<名字>` 是連結，或不是一般檔時不開。那一次起不來，返回碼非 0，stdout 用英文說明。

`--log` 跟 `--cwd`、`--name`、`--env` 一起給，順序不拘。

名單記的是叫的人給的這個名字，不是路徑。每次起來（`exec`、`start`、`wake`、kernel 再起時叫醒）都對當下的根基解析，所以 `rename`（見支線 [rename.md](rename.md)）之後，照樣寫進新本體裡的那個檔。

`P log` 找不找得到（照 aos規範/proc 的 log「找檔」，只找 `log` 與 `log.*`）：

- 取 `log.txt` 這類名字，`P log` 找得到。
- 用了別的名字（例如 `out.txt`），`P log` 找不到，要自己讀檔。
- 根基裡已經有舊的 `P/log` 時，照「找檔」的順序先找到舊檔。例：`--log log.txt` 而舊的 `P/log` 還在，`P log` 印的是舊的那份。

最上層的 kernel：`kernel --log <名字> X`，`--log` 放在 X 前面。`<名字>` 的規矩同上，從 X 算，就是 `X/<名字>`。

### 起之前開檔

- target 一起來就結束時附的「log 最後幾行（最多 20 行）」，只取這次分隔行之後的，原樣附給人看。
- kernel 只管 `--log` 給的那一個檔。`P/logs/` 不碰：不修剪、不寫分隔行。
- proc 結束時，kernel 不往它的 log 寫結束行。怎麼結束的，看 `ls -l` 與 kernel 自己的 log。
- kernel 起的 proc，env 有 `AOS_PROC_SELF`：stdout、stderr 已經接好（log 或 `/dev/null`），照 aos規範/proc 的 log「誰開檔」，它自己不再開。
- add 進來的 proc 沒有人替它開，照同一條自己定。

### kernel 自己的 log

- 最上層的 kernel 沒帶 `--log`、又起不來（例如起來就結束）時，診斷只剩結束碼。要看原因，就加 `--log` 再起一次。
- kernel 自己的 log 照 aos規範/proc 的 log；沒有另外的 log 規範。
- agent 同時是 kernel 時（見支線 [askernel.md](askernel.md)）只有一份 log。kernel 那部分的行首寫 `kernel:`，照 aos規範/proc 的 log「格式」：`<時間> kernel: <一句話>`。
