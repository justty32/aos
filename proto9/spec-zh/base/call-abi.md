這份是從 call.md 切出來的呼叫慣例：一次呼叫傳什麼、回什麼，exec 與 req 兩邊各是什麼，收成一張表；每一格都是別的條已經定的，這份不另定規則。

# base：呼叫慣例

← [base](readme.md)

「叫法」「字的順序」「共用的動作字」「共通的返回碼」「要在叫的人這邊做的字」「不帶字叫的」見 [call.md](call.md)；「預設的做法」「檔名與找法」「metatable 程式誰跑」「exec」見主線 [main-metatable.md](main-metatable.md)；請求、根基、框見 aos規範/base/req；`aos exec`、`aos req`、`aos call` 見支線 [cmd/](cmd/readme.md)。下面的 X 是被叫的物件。

這份把散在幾條裡的話收在一處。括號裡是定它的那一條；兩邊對不上時，以那一條為準。宣告（[decl.md](decl.md)）的欄位講的就是這裡的格子。

## 一次呼叫

一次呼叫＝哪一邊（exec 或 req）＋物件＋字＋stdin，得到 stdout、stderr 與返回碼（「叫法」，aos規範/base/req 的「請求是什麼」）。

```
aos exec X <字>…
aos req X <字>…
```

- 兩邊的字一樣，意思也一樣（「叫法」）。字的順序、共用的動作字、共通的返回碼 0 到 3，兩邊都一樣（「字的順序」「共用的動作字」「共通的返回碼」）。
- 兩樣不互相頂替（「叫法」，aos規範/base/req 的「不替人挑邊」）。`aos call X <字>…` 先看 X 再選一邊，只選一次（支線 cmd 的「aos call」）。
- 照自己的約定叫的（工具、llm、kernel exec 的 target、檢查器）也是這個樣子：字是替它記下的參數、一個 `<target>`，或沒有字；輸入在 stdin 或 env（「不帶字叫的」）。

## exec 與 req 對照

| | exec | req |
|---|---|---|
| 誰在跑 | 叫的人（「叫法」「metatable 程式誰跑」） | X（「叫法」） |
| 跑的或送到的 | X 是可執行檔就是它（「預設的做法」）；X 是夾就是它的 exec 的 metatable（「檔名與找法」）；X 沒有、`X/<第一個字>` 有時是那一支（「要在叫的人這邊做的字」） | X 收請求的地方：X 本身是 sock、meta 指的 `.sock`、`X/.sock`，或 `.in` 加 `.out`（aos規範/base/req 的「發請求的兩種方式」，支線 cmd 的「找收請求的地方」） |
| 字怎麼過去 | argv（「metatable 程式誰跑」，支線 cmd 的「aos exec」） | 連線的第一行，用空白隔開（「發請求的兩種方式」） |
| stdin | 跑的人決定接到哪（「exec」） | 接在第一行後面送過去（「發請求的兩種方式」） |
| stdout、stderr | 跑的人決定接到哪（「exec」） | 回覆的 `o`、`e` 兩種框（aos規範/base/req 的「返回碼與框」） |
| 返回碼 | 那支程式的（「exec」） | 收尾那一框的 N（「返回碼與框」） |
| env、cwd | 叫的人的，權限也是（「叫法」「exec」）；跑的是 metatable 時多 `AOS_OBJ`、`AOS_OP`，跑的是可執行檔時拿掉這兩個（「metatable 程式誰跑」，支線 cmd 的「aos exec」） | X 的（「叫法」，aos規範/base/req 的「請求過去的只有 argv 與 stdin」） |
| 終端機 | 跑的人接上的就是（「exec」，支線 cmd 的「找與跑」） | 過不去（「請求過去的只有 argv 與 stdin」） |
| X 要不要跑著 | 不用：跑的是叫的人（「exec」） | 要：連不上就當它沒在跑（aos規範/base/req 的「連不上」） |
| 叫的那一邊給的返回碼 | `aos exec` 的 127、126（支線 cmd 的「aos exec」） | `aos req` 的 127、126、125（支線 cmd 的「aos req 失敗時」） |

## 參數寫進字裡

- 參數與旗標接在動作後面（「字的順序」）。寫法、順序照 python 的 argparse，請求與跑都一樣（aos規範/base/req 的「請求是什麼」）。例：位置參數照順序放，旗標寫 `--名字 值`，開關的旗標只寫 `--名字`，`--` 後面的都是位置參數。
- 輸入走 stdin；結果走 stdout，失敗時的說明也走 stdout（「叫法」）。
