這份是從 call.md（呼叫慣例）分出來的檔：一次呼叫傳什麼、回什麼，還有 exec 和 req 兩邊各是什麼，全收在一張表裡；每一格在別處都已經有條，這份不加新的條。

# base：呼叫慣例

← [base](readme.md)

「叫法」、「字的順序」、「共用的動作字」、「共通的返回碼」、「要在叫的人這邊做的字」、「不帶字叫的」見 [call.md](call.md)。「預設的做法」、「檔名與找法」、「metatable 程式誰跑」、「exec」見主線 [main-metatable.md](main-metatable.md)。請求、根基、框見 aos規範/base/req。`aos exec`、`aos req`、`aos call` 見支線 [cmd/](cmd/readme.md)。下面 X 是被叫的物件。

這份把幾條散在各處的話收在一起。括號裡的條是定義它的那一條；兩邊不一樣時，以那一條為準。

## 一次呼叫

一次呼叫 = 一邊（exec 或 req）+ 一個物件 + 字 + stdin，得到 stdout、stderr 和一個返回碼（「叫法」；aos規範/base/req 的「請求是什麼」）。

```
aos exec X <words>…
aos req X <words>…
```

- 兩邊的字一樣，意思也一樣（「叫法」）。字的順序、共用的動作字，還有共通的返回碼 0 到 3，兩邊都一樣（「字的順序」、「共用的動作字」、「共通的返回碼」）。
- 兩邊不能互相替代（「叫法」；aos規範/base/req 的「不替人挑邊」）。`aos call X <words>…` 先看 X，再一次選定一邊（支線 cmd 的「aos call 替人選邊」）。
- 用自己的慣例叫的（工具、llm、kernel exec 目標），形狀一樣：字就是替它記下的參數，或是沒有字；輸入放在 stdin 或 env（「不帶字叫的」）。

## exec 與 req 對照

| | exec | req |
|---|---|---|
| 誰跑 | 叫的人（「叫法」、「metatable 程式誰跑」） | X（「叫法」） |
| 什麼在跑或收 | X 是可執行檔，就是 X 本身（「預設的做法」）；X 是夾，就是它的 exec metatable（「檔名與找法」）；X 沒有而 `X/<first word>` 有，就是那支程式（「要在叫的人這邊做的字」） | X 收請求的地方：X 本身當 sock、它的 meta 指到的 `.sock`、`X/.sock`，或 `.in` 加 `.out`（aos規範/base/req 的「發請求的兩種方式」；支線 cmd 的「找出收請求的地方」） |
| 字怎麼過去 | argv（「metatable 程式誰跑」；支線 cmd 的「aos exec」） | 連線的第一行，用空格隔開（「發請求的兩種方式」） |
| stdin | 跑的人接到哪就是哪（「exec」） | 在第一行之後送（「發請求的兩種方式」） |
| stdout、stderr | 跑的人接到哪就是哪（「exec」） | 回覆的兩種框，`o` 和 `e`（aos規範/base/req 的「返回碼與框」） |
| 返回碼 | 程式自己的（「exec」） | 收尾框的 N（「返回碼與框」） |
| env、cwd | 叫的人的，權限也是（「叫法」、「exec」）；跑 metatable 會加上 `AOS_OBJ` 和 `AOS_OP`，跑可執行檔會拿掉這兩個（「metatable 程式誰跑」；支線 cmd 的「aos exec」） | X 的（「叫法」；aos規範/base/req 的「請求過去的只有 argv 與 stdin」） |
| 終端機 | 跑的人接什麼就是什麼（「exec」；支線 cmd 的「找與跑」） | 不會過去（「請求過去的只有 argv 與 stdin」） |
| X 要不要跑著 | 不用：叫的人來跑（「exec」） | 要：連不上就當作沒在跑（aos規範/base/req 的「連不上」） |
| 叫的這邊給的返回碼 | `aos exec` 的 127、126（支線 cmd 的「aos exec」） | `aos req` 的 127、126、125（支線 cmd 的「aos req 失敗時」） |

## 參數寫進字裡

- 參數和旗標跟在動作後面（「字的順序」）。它們的寫法和順序照 python 的 argparse，發請求和跑都一樣（aos規範/base/req 的「請求是什麼」）。例：位置參數照順序放，旗標寫成 `--name value`，開關旗標單寫 `--name`，`--` 後面全是位置參數。
- 輸入放 stdin；結果放 stdout，失敗的說明也放 stdout（「叫法」）。
