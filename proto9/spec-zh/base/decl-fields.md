這份是從 decl.md 切出來的宣告的欄位：一個呼叫的欄位、參數的一項、stdin 與 stdout、最小的樣子，與怎麼照一條宣告組出一次呼叫或一份工具描述；細項在 decl-detail.md。

# base：宣告的欄位

← [base](readme.md)

`.decl`、一份宣告、「宣告的鍵」見 [decl.md](decl.md)；「叫法」「共通的返回碼」見 [call.md](call.md)；參數寫進字裡的寫法見 [call-abi.md](call-abi.md)；「一條成本」見 [cost.md](cost.md)。下面的 X 是被宣告的物件，一條是 `"calls"` 裡的一個鍵與它的值。

欄位先給程式讀：每一欄只有一個意思，不用猜句子。給人看的那幾行可以從它印出來。

## 一個呼叫的欄位

一條的值是一個 JSON 物件。欄位全部可以不寫；沒寫的就是 X 沒說，不是沒有。

| 欄位 | 值 | 意思 |
|---|---|---|
| `"help"` | 字串 | 一句英文：這個呼叫做什麼。就是 `help` 那一行的那句話。建議都寫 |
| `"usage"` | 字串 | 動作字加參數的用法，就是 `help` 那一行的第一格。例：`"open [--wait [S]]"` |
| `"args"` | 陣列 | 參數與旗標，一個一項，位置參數照順序（見「參數的一項」） |
| `"stdin"` | 物件或 `null` | 收什麼（見「宣告的 stdin 與 stdout」）。`null` 是不讀 stdin |
| `"stdout"` | 物件 | 印什麼 |
| `"exit"` | 物件 | 這個呼叫自己的返回碼：鍵是寫成字串的數，值是一句英文。共通的不寫，只寫 1 有更窄的意思的、與 4 以上的 |
| `"changes"` | `true` 或 `false` | `false`：只看，不改任何東西 |
| `"needs"` | 字串陣列 | 叫得成要有什麼：`"tty"` 是要終端機，`"env:<名字>"` 是要這個 env |
| `"cost"` | 一條成本 | 寫法同 cost.md 的「一條成本」 |
| `"example"` | 字串 | 一行照打就能跑的例子 |
| `"spec"` | 字串 | 這個呼叫寫在哪份規範的哪一條 |
| `"name"` | 字串 | 交給模型當工具時的名字，寫法同 tooldef 的 `name` |

- 哪一邊不另開欄位：在鍵裡。`req` 的那一條要 X 跑著，不用寫進 `"needs"`。
- 失敗時的說明照「叫法」走 stdout，不另外寫。

例：

```
"req a send": {
  "help": "send a letter, the text on stdin",
  "usage": "send --to <root> --status S [title...]",
  "args": [
    {"name": "to", "flag": "--to", "type": "path", "required": true},
    {"name": "status", "flag": "--status", "required": true, "enum": ["REQUEST", "DONE", "FAILED"]},
    {"name": "title", "many": true}
  ],
  "stdin": {"type": "text", "help": "the text of the letter", "required": true},
  "stdout": {"type": "text", "last": "the id of the letter"},
  "changes": true,
  "example": "echo hi | aos req X a send --to /abs/root --status DONE hello"
}
```

## 參數的一項

`"args"` 的一項是一個 JSON 物件：

| 鍵 | 值 | 意思 |
|---|---|---|
| `"name"` | 字串 | 程式用的名字；組工具描述時是 JSON 的鍵 |
| `"flag"` | 字串 | 旗標的寫法，例 `"--to"`。沒有這個鍵就是位置參數 |
| `"type"` | `string`、`integer`、`number`、`bool`、`path`、`json` | 沒寫是 `string`。`bool` 的旗標不帶值；`path` 是絕對路徑 |
| `"required"` | `true` 或 `false` | 沒寫是 `false` |
| `"many"` | `true` 或 `false` | 旗標：可以給好幾次。位置參數：吃掉剩下所有的字 |
| `"enum"` | 陣列 | 只收這幾個值 |
| `"value"` | `"optional"` | 旗標：後面的值可以不給 |
| `"dashdash"` | `true` 或 `false` | 位置參數：前面一定要先放 `--` |
| `"help"` | 字串 | 一句英文 |
| `"usage"` | 字串 | 原樣的寫法，例 `"--to <root>"` |

例：要終端機、只能在叫的人這邊做的一條：

```
"exec a open": {
  "help": "open the screen and put this terminal on it",
  "usage": "open -a [--wait [S]]",
  "args": [{"name": "attach", "flag": "-a", "type": "bool", "required": true},
           {"name": "wait", "flag": "--wait", "type": "number", "value": "optional"}],
  "needs": ["tty"]
}
```

## 宣告的 stdin 與 stdout

`"stdin"`、`"stdout"` 是一個 JSON 物件：

| 鍵 | 意思 |
|---|---|
| `"type"` | stdin 是 `text`、`json`、`bytes` 之一；stdout 再多 `lines`（一行一項）與 `none` |
| `"schema"` | `type` 是 `json` 時，可以放一份 JSON Schema |
| `"required"` | 只給 stdin：`true` 是一定要給 |
| `"last"` | 只給 stdout：最後一行是什麼 |
| `"help"` | 一句英文 |

例：一個工具，不帶字跑，參數的 JSON 走 stdin：

```
"exec": {
  "name": "mail_send",
  "help": "Send a letter, or reply",
  "stdin": {"type": "json", "schema": {"type": "object", "properties": {"to": {"type": "string"}}}}
}
```

## 最小的樣子

`help` 印的一行（用法、一句話，與說明一個動作的那幾行）原樣搬過來，就是合法的一條：

```
"req a say": {
  "help": "give it a message, answered later; prints the message id",
  "usage": "say [flags] <words>",
  "args": [{"usage": "--from <root>", "help": "who says it: an absolute root"},
           {"usage": "--queue", "help": "take it in only after the round running ends"}]
}
```

- 參數的一項只有 `"usage"` 與 `"help"` 也合法。
- 讀的人看到沒有 `"name"` 的參數，就只能照 `"usage"` 的字自己組。

## 照宣告組出一次呼叫

讀的人拿到一份「參數名對值」，照 `"args"` 排成字。每一項都有 `"name"` 才這樣組；`"args": []` 是不帶參數的呼叫。沒有 `"args"`，或有一項沒有 `"name"`，見「最小的樣子」。

- 旗標放在位置參數前面。旗標的 `flag` 後面接值；`bool` 的，值是真的只放 `flag`、假的不放；`"value": "optional"` 的，值是 `null` 只放 `flag`；`"many"` 的，每個值重複一次整組。值是 `-` 開頭的，跟旗標接成一個字，才不會被當成旗標：`--` 開頭的 `flag` 寫成 `--flag=值`，其他的寫成 `-f值`。
- 位置參數照 `"args"` 的順序放；`"many"` 的把值一個一個接上。`"many"` 沒有值就什麼都不放，它的 `--` 也不放。
- `null` 只對 `"value": "optional"` 的旗標算一個值。其他的 `null`、`"required"` 的沒給、`"required"` 的 `"many"` 沒有值、`"required"` 的 `bool` 是假的：不組，拒絕這次呼叫。
- `"dashdash"` 的位置參數前面放 `--`。別的位置參數的值有 `-` 開頭的，在第一個位置參數前放 `--`。整串最多放一個 `--`：前面已經放過，後面 `"dashdash"` 的就不再放。
- `"stdin"` 是物件（不是 `null`）的，那個值走 stdin；`json` 的寫成一行 JSON。
- 前面接上 `aos`、鍵的第一個字、X、鍵其餘的字；鍵裡 `<名字>` 的位置換成要叫的那個名字。例：鍵 `req a send` 組出 `aos req X a send --to /abs/root --status DONE hello`。

## 照宣告組出工具描述

一條有 `"name"` 的，可以變成一份給模型的工具描述（`name`、`description`、`inputSchema`）：

- `name` 是 `"name"`，`description` 是 `"help"`。
- `inputSchema` 是一個 JSON 物件型的 schema：每個有 `"name"` 的參數是一個屬性；`"stdin"` 是物件（不是 `null`）的，多一個屬性 `stdin`。
- `"required"`、`"enum"`、型別照搬。
- 沒有 `"args"`、`"stdin"` 是 `json` 而且有 `"schema"` 的（例如一個工具）：`inputSchema` 就是那份 schema。
