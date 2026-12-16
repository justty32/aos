這份是 12-16 把「通用的 help」寫進規範兩棵樹的工作筆記：寫在哪幾個檔、新標題、規劃沒寫到而我定的地方、跟程式對不上的兩點與使用者的裁定。

# help-spec-1216：通用的 help 寫進規範

← [12-16](../README.md)

依據：使用者 12-16 15:05 的裁定，在 [help-plan-1216](../help-plan-1216/README.md) 最後一節。只改 `proto9/spec-new`、`proto9/spec-zh`（兩棵同改）與 `proto9/install/agent.md` 一行；沒動程式、沒 commit。兩個檢查都回 ok，沒有大小的 note。

## 寫在哪

| 檔 | 動了什麼 |
|---|---|
| `base/call.md` | 「help」整條搬到新檔 call-help.md（原檔已到 8 KB）；「要在叫的人這邊做的字」加一句 `help` 除外；「不帶字叫的」最後一句改成兩種還是收 `help` |
| `base/call-help.md`（新） | 「help」（第一格改成用法）與三條新的 |
| `base/call-detail.md` | 「help」拿掉「不帶參數」、例子改成用法、括號的用法是說明；加三條新的細項 |
| `base/cmd/help.md`（新） | `aos help X [字…]` 整條支線 |
| `base/cmd/main.md` | 「子指令」多一列（現在 8190 位元組，再加就要切） |
| `base/cmd/main-detail.md` | 三節 `aos help` 的邊角；連到「help」的連結改指 call-help.md |
| `base/impl.md`（新） | 等 2 秒 |
| `base/readme.md`、`base/cmd/readme.md` | 夾裡有什麼跟上 |
| `base/req/main.md`、`proc/main.md`、`proc/kernel/main-detail.md`、`agent/eca/main-screen.md`、`agent/eca/as-eca.md`、`agent/source.md` | 各一句，指到新的條 |
| `proto9/install/agent.md` | 一行：`aos help <path> [words...]` |

沒動：`base/cmd/shell.md`（特殊模式的 `help` 字，規劃列在「留到後面」）、agent/mail（投遞程式的 `help` 由 call-detail「附的程式的 help」最後一點涵蓋）、webchat 的 `send help`。

## 新標題

舊標題都沒改。「help」從 call.md 搬到 call-help.md，還是 aos規範/base 的「help」。

| 英文 | 中文 | 在哪 |
|---|---|---|
| help followed by words | help 後面接字 | base/call-help.md，細項在 call-detail.md |
| A folder run with help only prints | 被跑的夾只收到 help 時只印 | 同上 |
| help of an attached program | 附的程式的 help | 同上 |
| aos help | aos help | base/cmd/help.md |
| What aos help asks | aos help 問誰 | 同上，細項在 cmd/main-detail.md |
| What aos help prints | aos help 印什麼 | 同上 |
| aos help starts nothing | aos help 不起任何東西 | 同上，base/impl.md 有同名一節 |
| aos help of what cannot be called | aos help 遇到不能叫的 | 同上，細項在 cmd/main-detail.md |
| Exit codes of aos help | aos help 的返回碼 | 同上，細項在 cmd/main-detail.md |

## 規劃沒寫到、我定的

- 「被跑的夾只收到 help 時只印」寫成管所有有 exec metatable 的夾，只有工具除外。hook、llm 做成夾的也算在內（出廠的沒有這種夾）；被跑的檔不管。
- 自己不能叫的夾沒帶字：底下附的照樣列在 stdout（有標頭行），返回碼 1。這是照裁定那一句寫的；02 的表原本寫「至少印出一組就回 0」。帶的第一個字指到附的程式時不算這一條，答得出來回 0。
- 每一邊都不認得那些字：那一級的說明原樣印、不加標頭行、回 2。一邊答了、另一邊不認得：只印答了的，不在 stderr 說話。
- 括號裡的用法是說明、不是要打的字（`(no words)`），工具那一行用這個寫法。
- X 不存在回 2（`aos exec` 是 127）。

## 跟程式對不上的兩點，使用者裁了（12-16，經協調者轉述）

原本規範寫的跟 opus 那條線的程式（`aoshelp.py`）有兩點不一樣，都改成規範跟程式：

- 每個動作都收：動作後面只接 `help` 這一個字，就是說明那個動作（跟 webchat 的 `send help` 一致）；要送 `help` 這個字本身，從 stdin 或寫在 `--` 後面。原本規範照規劃寫「那會說出 help 這句話」。
- 不縮排：動作說明第一行之後的每一行都是平的「用法 TAB 一句話」。原本規範照規劃的例子寫「以空白開頭」。

使用者另一句：「其實都隨意。規範自己寫好就好。help規範只是建議這樣做」。所以新的幾條寫成建議：

- `base/call-help.md` 開頭寫明：「help」與「被跑的夾只收到 help 時只印」是一定要的；「help 後面接字」（含動作後面的 `help`）與「附的程式的 help」是建議的做法。「help」裡第一格寫成用法也是建議。
- `base/cmd/help.md` 開頭寫明：整份是出廠的 `aos help` 做什麼，建議的做法，別的 `aos` 可以問得、印得不一樣。
- `base/call.md`、`base/req/main.md`、`proc/main.md`、`agent/source.md` 指過來的那幾句跟著改成「建議」。eca 自己的規範（附的程式印 `open -a` 那一行）是它自己定的，照舊寫死。

「被跑的夾只收到 help 時只印」留成一定要的：`aos help` 會帶著 `help` 去跑夾，這條是它不會亂動東西的依據，裁定原話也說「規範加」這一句。

`help` 後面還接著字（`X a say help me`）時動作怎麼做，規範沒寫死（照動作自己的規範）；程式現在是回 2。

`base/impl.md` 寫 2 秒，跟 `aoshelpobj.py` 的 `WAIT = 2.0` 一樣；程式改了這裡要跟。

未決：無。
