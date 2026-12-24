工作夾是 X、在 X 裡、包著 X 時，程式給 bwrap 的參數順序，和裡面的 proc 看到什麼（照程式讀出來的，還沒跑過）。

# 掛載順序表（hr11-cwd-leak-1224）

← [README](README.md)｜程式：`proto9/lib/proc/ns/` 的 `kernns._build`、`kernnscwd.judge`、`nsbwrap.command`

例子裡 `/w` 是一般資料夾，`/w/x` 是 X（起它的 kernel，也是 agent），`P=/w/x/kernel/procs/p`。X 頂層另有 `notes/`、`plan.txt` 和連結 `nl -> notes`。`DOOR=/w/x/agent/mail/door`。`rest` 都是 `hidden`。

## 順序的規矩

`command()` 把所有「放哪裡」照（深度，放進去的先後）排：淺的先，同一條路後放的蓋在上面。`_build` 放進去的先後：

1. 遮 X 的框（`cover`/`list`）與 X 裡照給的東西（`kernnscwd`）
2. `hide` 的蓋子
3. 清單的 `ro`、`rw`
4. 工作夾（工作夾就是被框的那個夾、或被 `hide` 點名時，不放）
5. 跑起來要的（唯讀）、程式路上的連結
6. P、`P/ns`、`P/agent`…、`P/ns/tmp`、`/tmp`
7. 釘住的夾（P 或 `hide` 路上、上一層可寫的）
8. 同樣的東西在寫下的別的名字底下再放一次

`rest: hidden` 的開頭（記作 HEAD）：

```
bwrap --die-with-parent [--unshare-net] --unshare-pid --unshare-ipc --dev /dev --proc /proc
```

結尾（記作 TAIL；蓋子要等裡面都放好才變唯讀）：`[--remount-ro <每個蓋子和框>] --remount-ro / --chdir <cwd> -- <程式>`。

跟 X 無關的（`/usr`、`$AOS_HOME`、`/tmp` 等）略過。P 那幾行記作 `[P]`：

```
--bind-fd P  --ro-bind-fd P/ns  --bind-fd P/agent  --ro-bind-fd P/agent/mail  --bind-fd P/ns/tmp
--bind-fd P/agent/mail/spool  --bind-fd P/agent/mail/door  --bind-fd P/agent/mail/door/spool
```

「框」= `--perms 0555 --tmpfs /w/x`；「照給」=

```
--symlink notes /w/x/nl  --bind-try /w/x/notes /w/x/notes  --bind-try /w/x/plan.txt /w/x/plan.txt
```

`.claude`、`.git`、`CLAUDE.md` 這類，和直接裝著 `.exec` 的夾，改用 `--ro-bind-try`。

「照給」都是深度 3，P 是深度 5，`DOOR` 也是深度 5（清單的先放，所以在 P 前），`DOOR/spool` 深度 6。

## 表

| 工作夾 | `hide` X | 清單寫了 `ro: [DOOR]` | X 這一塊的參數，照順序 | 裡面看到什麼 |
|---|---|---|---|---|
| `/w/x` | 沒 | 沒 | 框、照給、`[P]`、`--remount-ro /w/x` | `ls` 有 `kernel nl notes plan.txt`；`kernel` 只通到 P；`notes`、`plan.txt` 可寫；X 正下方不能開新檔；沒有 `.sock`、`agent`、`ext`、`state` |
| `/w/x` | 沒 | 有 | 框、照給、`--ro-bind-fd DOOR`、`[P]`、`--remount-ro /w/x` | 同上，多一個唯讀的 `DOOR`（連得到它的 `.sock`）；`agent/` 只通到它 |
| `/w/x` | 有 | 沒 | `--perms 0111 --tmpfs /w/x`、`[P]`、`--remount-ro /w/x` | X 是空的、列不出來、不能寫；只有 P |
| `/w/x` | 有（同一份） | 有 | `--perms 0111 --tmpfs /w/x`、`--ro-bind-fd DOOR`、`[P]`、`--remount-ro /w/x` | 只有 `DOOR` 和 P |
| `/w/x/notes` | 沒 | 沒 | `--bind-fd /w/x/notes`、`[P]` | `notes` 可寫；X 只有 `notes` 和到 P 的路（bwrap 自己建的空夾，唯讀） |
| `/w/x/notes` | 沒 | 有 | `--bind-fd /w/x/notes`、`--ro-bind-fd DOOR`、`[P]` | 同上，多 `DOOR` |
| `/w/x/notes` | 有 | 沒 | 跟沒 `hide` 一樣：X 本來就不在，不用蓋；比 `hide` 深的工作夾照給 | 同「沒、沒」 |
| `/w/x/notes` | 有 | 有 | `--bind-fd /w/x/notes`、`--ro-bind-fd DOOR`、`[P]`（X 不在任何給的東西底下，不用蓋） | 同「沒、有」 |
| `/w/x/agent`（`ext`…） | 有或沒 | 沒 | `--bind-fd /w/x/agent`、`[P]` | 照要的給：`agent/` 全部、可寫，連得到 `agent/.sock`；X 其他的不在 |
| `/w/x/agent` | 有或沒 | 有 | `--bind-fd /w/x/agent`、`--ro-bind-fd DOOR`、`[P]` | 同上，`DOOR` 唯讀 |
| `/w/x/kernel` | 有或沒 | 沒 | `--bind-fd /w/x/kernel`、`--bind-fd /w/x/kernel/procs`（釘住）、`[P]` | `kernel/` 全部、可寫，連得到 `kernel/.sock`（能叫 kernel 起不關的 proc），別的 proc 的夾也在；X 其他的不在 |
| `/w/x/agent` | 沒 | `ro` 寫了 `/w/x/agent` 或它上層 | `--ro-bind-fd /w/x/agent`（清單的）、同一條再一次（工作夾，唯讀）、`[P]` | 照清單，唯讀 |
| `DOOR` | 沒 | 有 | `--ro-bind-fd DOOR` 兩次、`[P]` | 只有 `DOOR` 和 P |
| `/w` | 沒 | 沒 | `--bind-fd /w`、框、照給、`[P]`、`--remount-ro /w/x` | `/w` 其他的都在、可寫；X 跟第一列一樣 |
| `/w` | 沒 | 有 | `--bind-fd /w`、框、照給、`--ro-bind-fd DOOR`、`[P]`、`--remount-ro /w/x` | 同上，多 `DOOR` |
| `/w` | 有 | 沒 | `--bind-fd /w`、`--perms 0111 --tmpfs /w/x`、`[P]`、`--remount-ro /w/x` | `/w` 其他的都在；X 是空的，只有 P |
| `/w` | 有（同一份） | 有 | `--bind-fd /w`、`--perms 0111 --tmpfs /w/x`、`--ro-bind-fd DOOR`、`[P]`、`--remount-ro /w/x` | 同上，多 `DOOR` |

別份清單 `hide` X 時，`DOOR` 那條在合併時就輸了，等於「有、沒」。

## 其他形狀

| 形狀 | 放什麼 |
|---|---|
| 清單 `rw: [/w/x]` 或 `rw: [/w]`，工作夾 `/w/x` | 清單給了，不框：`--bind-fd` 那個夾、工作夾再一次 |
| 清單 `ro: [/w]`，工作夾 `/w/x` | `--ro-bind-fd /w`、`--ro-bind /w/x /w/x`、`--bind-try` `notes`、`plan.txt`：X 照清單是唯讀，只有不是 X 本身的東西可寫 |
| 清單 `ro: [/w/x]`，工作夾 `/w` | `--bind-fd /w`、`--ro-bind-fd /w/x`：照清單 |
| X 上面還有 kernel R，工作夾是 R 或 R 的上層 | 框放在 R（最外面那個），X 在 `R/kernel` 裡，跟著不見 |
| 工作夾在 `R/kernel/…`，裡面沒有 X（別的 proc 的夾） | 照要的給：`--bind-fd` 那個夾、`[P]` |
| 工作夾是 `R/kernel` 或 `R/kernel/procs`，X 在裡面 | `--bind-fd` 那個夾，X 那裡照樣放框和照給的：X 本身的不在，R 的 `kernel/` 其他的都在；清單從上層給 `ro` 時整個唯讀 |
| 工作夾是 P 或在 P 裡 | 不變 |
| 工作夾到 X 中間隔著夾（`/w/m/x`） | 多一個 `--bind-fd /w/m`（釘住，改不了名），在框之前 |
| 經連結寫的工作夾 `/l -> /w/x` | 上面整組在 `/l` 底下再放一次（框也是），`--chdir /l` |
| `rest` 是 `ro`、`open`，沒有 `hide` 到 X | 不變：X 跟其他地方一樣看得到 |
| `rest` 是 `ro`、`open`，`hide` 點名 X，工作夾 `/w/x` | `--perms 0111 --tmpfs /w/x`、`[P]`；`open` 時前面多一個 `--bind-fd /w`（釘住） |
| X 在另一個掛載點也看得到（WSL 的 `/mnt/wslg/distro/w/x`），工作夾是 `/` 或 `/mnt` | 那個名字上放一個 `--perms 0000 --tmpfs`（工作夾是 `/` 時，真的 X 照樣框） |
| 工作夾就是那個名字的 X | 跟第一列一樣，整組放在那個名字底下（框、照給），P 還是在真的那條路 |
| 工作夾是那個名字的 X 的一部分 | 照要的給 |
| `X/kernel` 是連到 X 外面的連結，工作夾包著它連到的夾 | 那個夾上放一個 `--perms 0111 --tmpfs`，P 照樣在裡面 |
| X 裡一般的東西超過 500 個 | 起；放前 500 個，資料夾先 |
| 清單的 `hide` 點名的路徑不在 | 起；那一條什麼都不放 |
| `rest` 是 `ro`、`open`，`hide` 點名 `/w`，工作夾 `/w/x` | `/w` 的蓋子、框、照給、`[P]` |
