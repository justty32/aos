這份是 base 規範的「宣告」支線：規範夾裡放的 decl 檔、每一條 require 怎麼對物件 X 跑、什麼算符合；邊角情況見 decl-detail.md。

# base: declarations

← [base](readme.md)

物件、exec、`AOS_OBJ`：見主線（[main.md](main.md)）。請求：見 aos規範/base/req。`aos decl`、`aos req`、`aos exec`：見支線 [cmd/](cmd/readme.md)。下面 X 是被檢查的物件，Y 是規範夾。

規範夾說明一個物件要做到什麼，才算是這一類，寫法是一串返回碼都要是 0 的命令。叫的人或寫的人把它們對 X 跑一遍，就知道 X 符不符合。過程中不會從 X 讀任何東西。

## 規範夾

Y 裡面有 decl 檔，Y 就是規範夾。不用別的記號，物件也不用替自己寫宣告：沒有人會寫 `X/.decl`。

- Y 的每個 decl 檔的每一條 require 在 X 上都過了，X 就符合 Y（見「require 的結果」）。
- 沒有 decl 檔的夾不是規範：沒有東西符合它。
- decl 檔屬於 Y，不屬於 X。同一個 X 可以拿去對任意多個夾檢查。

## decl 檔放哪裡

Y 的 decl 檔放在四個地方，全都要讀，順序如下：

```
Y/decl/*.json   Y/decl.json   Y/.decl/*.json   Y/.decl.json
```

- 在夾裡，只算夾本身的一般檔，而且檔名要以 `.json` 結尾，依位元組排序。`.` 開頭的名字和子夾都跳過。
- 用 `--test` 時，只用同樣的方式讀 `Y/test/*.json`，那四個地方不讀。會改東西或要等的檢查放這裡（見「檢查什麼時候跑」）。
- 一個都找不到：X 不符合。

## 一個 decl 檔

一個 decl 檔是一個 JSON 物件。

| 鍵 | 意思 |
|---|---|
| `requires` | 陣列，必填，可以是空的：要通過的命令（見「兩種寫法」） |
| `use` | 字串，或字串陣列（直接接起來，中間不加分隔）：執行每條 require 的程式（見「找 use」） |
| `use_way` | 沒寫，或字串 `"shell"`：require 怎麼交給 `use` |
| `envs` | 物件：每個值是字串，或字串陣列（直接接起來，中間不加分隔）；會加進環境（見「環境」） |

- 其他的鍵，像 `_note`，會略過。
- `{"$ref": "file#/pointer"}` 可以代替 `envs`、`use` 或 `requires` 裡的任何值。檔是相對於 decl 檔；一個 ref 陣列會合併。檢查器在跑任何東西之前先把它解開。
- 檔不是 JSON 物件，或有個鍵不合，就是壞檔：那個檔失敗，其他的照跑（見細項）。

## 兩種寫法

### Shell 寫法

`"use_way": "shell"`。每條 require 是一個字串，或字串陣列（直接接起來，中間不加分隔）。檢查器跑 `<use> -c <string>`；沒寫 `use` 時用 `/bin/sh`。stdin 是 `/dev/null`。建議用這種。

```
{"use_way": "shell", "requires": ["aos req \"$AOS_OBJ\" help", "aos req \"$AOS_OBJ\" state"]}
```

- 其他型別的 require 不會跑（報 `not run`）。

### Inst 寫法

沒寫 `use_way`。每條 require 是一個 argv 陣列，或是有 `argv`、`envs`、`cwd`、`timeout_ms` 的 inst 物件。檢查器把它當一行 JSON 從 stdin 送給 `use`；沒寫 `use` 時是 `aos-inst`。

```
{"requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}
```

- `aos-inst`（跟檢查器一起出貨）是執行 inst 的程式：見「aos-inst」。
- 只有這種寫法能讓一條 require 帶自己的 `envs`、`cwd` 和比較長的時間上限。

### aos-inst

`aos-inst` 從 stdin 讀一個 inst：陣列就是 `argv`，物件就有上面那些欄位。

- `argv`、`envs` 或 `cwd` 裡的字串，可以是字串陣列（接起來），或 `{"$env": NAME}`，它會變成那個變數的值。接在後面的 `"$path": P` 把 P 當路徑接上去（中間一個 `/`）；`$path` 以 `#` 開頭就原樣接上去；`"$prefix": S` 把 S 放在前面。
- 它用 `/dev/null` 當 stdin，在自己的 process group 裡跑 `argv`，並把 SIGTERM、SIGINT 和 SIGHUP 轉給那個 group。
- 它以命令的返回碼結束。找不到命令：127；命令起不來：126；壞的 inst：1，並在 stderr 印一行。命令被訊號 n 殺掉就是 128+n。

## 找 use

兩種寫法都一樣，`use` 照 `execvp` 找程式的方式找。

- 絕對路徑原樣用。
- 有 `/` 但不是絕對路徑的名字（`./sh`），從它寫在的那個 decl 檔所在的夾算起。
- 單純的名字，到 require 執行時環境的 `PATH` 裡找（見「環境」）。
- 找不到，或不能執行：那個檔的每條 require 都失敗，訊息是 `no use: <use>`。

## 環境

require 跑的時候有這幾層，後面的蓋過前面的：

- 叫的人的環境。
- `AOS_OBJ`，X 的絕對路徑，和 `AOS_SPEC`，Y 的絕對路徑。
- 檔裡的 `envs`。
- inst 寫法裡，inst 自己的 `envs`。

之後檢查器會設兩個保留的名字。`envs` 都改不了它們。

| 名字 | 值 |
|---|---|
| `AOS_DECL_CHECKER` | 跑這次檢查的程式。子檢查可以叫它：`"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"` |
| `AOS_DECL_BUSY` | 這條鏈上正在檢查的配對，一行一個 `X<TAB>Y`（見「循環」） |

## 時間上限

每條 require 有 2000 ms。inst 寫法裡有 `timeout_ms` N，就是 N + 1000 ms。到了上限，檢查器對 require 的 process group 送 SIGTERM，等 0.5 秒，再送 SIGKILL；這條 require 失敗。

## require 的結果

只看它的返回碼，別的都不看：0 是過，其他都是失敗。被訊號 n 殺掉的 require，返回碼是 128+n。

- 不會讀輸出來判斷。require 印出來的東西是給人看的：報告會顯示它 stderr 的最後一行，沒有的話顯示 stdout 的最後一行。
- 要靠輸出，或靠是誰回答來判斷，要由 require 自己包起來（`sh -c`、`grep -q`）。管線把第一個命令的返回碼藏起來，是寫的人自己的事。
- 每個檔的每條 require 都會跑，就算前面有一條失敗。

## 循環

一條 require 可以用檢查器，拿另一個 X 去對另一個 Y 檢查，就像 `make` 叫 `$(MAKE)`。

- 每次檢查在跑 require 之前，先把自己的配對加進 `AOS_DECL_BUSY`。
- 配對已經在裡面，就算過（報 `pass`，附 `cycle: already being checked`）。兩份互相要求的規範就會結束。

## 檢查什麼時候跑

只有人叫的時候才檢查：`aos decl --check`，或直接跑檢查器（見 [cmd/decl.md](cmd/decl.md)）。啟動時和被叫時都不會檢查，叫的人也不用先檢查。

- 一條 require 想做什麼都可以，看寫的人。它改了什麼是規範作者自己的事，跟 `make check` 一樣。
- 會改東西或要等時間的 require 放在 `Y/test/`，只在 `--test` 時跑；那四個地方維持唯讀。
- 停了的 X、只是普通夾的 X、不存在的 X，檢查方式都一樣：require 如果要 X 跑著，就會失敗。
