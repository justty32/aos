這份是基礎通用規範的支線「aos 指令」的細項：main.md、req.md、help.md 與 shell.md 幾條的邊角，多半是那幾行英文；每一節的標題就是那一條的標題。

# base：aos 指令的細項

← [cmd](readme.md)

## 自己印的字與返回碼

- 用法錯是 `aos` 自己的：沒給子指令、不認得的子指令，或認得的子指令用錯（例如沒寫 X）。都先在 stderr 印一行 `aos: ` 開頭的字說哪裡不對，返回碼 2。
- 沒給子指令或不認得時，接著在 stderr 印整份用法。認得的子指令用錯，只印那一行。
- X 後面的字，被叫的那一級不認得，不算 `aos` 的錯。那一級在 stdout 說明（在回覆裡，或在它自己的輸出裡），`aos` 連同返回碼原樣交出來（見 [call-help.md](../call-help.md) 的「help」）。
- `AOS_MTPP` 有被拒的段（見主線「檔名與找法」）也是返回碼 2，印：

  ```
  aos: AOS_MTPP: "<段>" is refused (a prefix may not start with / or contain ..); nothing done
  ```

- 沒料到的錯：印 `aos: <錯誤名>: <訊息>`，返回碼 1。

## 參數怎麼分

選項帶的值也會被當成路徑，例 `ls -w 80 X` 的 `80`。

## 找與跑

- 交不過去（換不過去，或那支程式起不來）：印 `aos: cannot run <檔>: <原因>`，返回碼 126。
- 在 Windows 上，行程不能把自己換掉：`aos` 起那支程式，等它結束，用它的返回碼結束。等的時候自己不印任何字。
- meta 寫錯的說明照「自己印的字與返回碼」印：`aos: warning: <說明>`。同一句一次只印一次，不影響返回碼。

## 沒有 metatable 時

表裡點名的指令（`stat`、`ls`、`touch`、`mkdir`、`rm`、`chmod`）與普通的 `mv` 是 unix 的。沒有這些指令的系統（Windows）：

- `aos` 自己做同一件事。這時收哪些選項是實作。
- `mode=八進位` 不收：那裡的檔沒有權限位元（見主線細項「預設的做法」）。什麼都不改，用一行說明，返回碼 2。

write 下面三種不寫，返回碼 2：

| X | 印的 |
|---|---|
| 是 sock | `aos: <X> is a socket: write does not send requests (use: aos req <X> ...)` |
| 是夾 | `aos: <X> is a folder: nothing written` |
| 不存在，而所在的夾有 create 的 metatable | `aos: <X> is not there and its folder has a create metatable: make it first (aos create <X>); nothing written` |

## 一次給好幾個路徑

拒絕時印：

```
aos: <操作> got more than one path and <P> has a <操作> metatable: give one path at a time; nothing done
```

## aos mv

- 「同一個夾」看的是 A、B 所在的夾補成絕對路徑之後，字面一不一樣，不解連結：經過連結指到同一個夾的，算跨夾。
- 給了三個以上的路徑（最後一個是目的）：一律當跨夾，照主線「aos mv」跨夾的那一點判，每個來源所在的夾都要看。

跨夾被拒時印：

```
aos: mv across folders and <夾> has a <操作> metatable: not done (rename inside one folder, or move it by hand)
```

## aos exec

跑不了時：

| 情況 | 返回碼 | 印的 |
|---|---|---|
| X 不存在 | 127 | `aos: <X>: no such file or folder` |
| X 是夾，找不到 exec 的 metatable，X 後面第一個字也沒指到有 exec 的 metatable 的 `X/<字>` | 126 | `aos: <X> is a folder with no exec metatable: nothing to run (to look inside: aos ls <X>)` |
| X 是檔，但不是可執行檔（見主線細項「可執行檔是什麼」） | 126 | `aos: <X> is not executable (to see what is in it: aos read <X>)` |
| X 是可執行檔卻跑不起來（例如不是程式的文字檔） | 126 | `aos: cannot run <X>: <原因>` |

## aos req

### 送與收

- stdin 是終端機時不特別處理，照樣直接讀。
- 對方先關了連線時，還沒送完的 stdin 安靜丟掉，不算錯。
- sock 的路徑長過系統對 sock 位址的限制，也照樣連得上。

### aos req 失敗時

- 收請求的地方都沒有：`aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests`
- 連不上：`aos: <X> is not running (cannot connect: <原因>)`
- 回覆不完整：照 aos規範/base/req 的「回覆不完整」說明，請人去看對方的 log，例 `aos: the reply from <X> ended without its closing frame "x N" …`、`aos: the reply from <X> is not in frames …`。這行排在回覆內容全部印完之後，印在 stderr。

## aos call

X 是夾，收請求的地方都沒有，`aos exec` 也沒有東西可跑：返回碼 126，那一行把兩樣都說出來。

```
aos: <X> takes no requests now and has no exec metatable: it is not running, and there is nothing to run
```

兩邊都有（見 req.md 的「aos call」）：返回碼 2，什麼都不送、不跑，那一行說兩邊各憑什麼。

```
aos: <X> answers both ways (exec: <檔>; req: <地方>); nothing done, aos call does not choose: type aos exec <X> <字…> or aos req <X> <字…>
```

`<檔>` 是 `aos exec` 會跑的那支的絕對路徑；`<地方>` 是 sock，或 `.in` 與 `.out`；`<字…>` 是 X 後面的字，照殼的引號規矩寫。

其他的失敗，印的跟 `aos req` 或 `aos exec` 一樣。

X 是面向夾時，上面幾種失敗與 `aos help` 會多印一行：見 aos規範/base/ext 的「面向夾的提示」。

## aos help 問誰

- 連不上的 sock 當成不收請求：stderr 說一句，其他幾列照樣看。
- 夾 `X/<字>` 算不算，看找不找得到它的 exec 的 metatable，找法跟「aos exec」一樣。
- 工具那一行的用法是括號裡的說明（見「help」的細項），例如 `(no words; JSON on stdin)`。描述的第一句寫在那一句話裡。

## aos help 遇到不能叫的

那一句是一行 `aos: ` 開頭的字。它寫出 X、說 X 是什麼，最後是接著打什麼：夾是 `aos ls <X>`，檔是 `aos read <X>` 或 `aos exec <X>`。

## aos help 的返回碼

- X 不存在：一行 `aos: ` 開頭的字說明。返回碼是 2，不是「aos exec」給的 127。
- 帶著 `help` 跑的程式回的不是 0，或 `aos` 等不到放棄了：那一邊算失敗。

## 進出特殊模式

- 找不到 zsh：印一行英文錯誤，返回碼 127。
- 有 zsh 卻起不來：一樣印一行英文錯誤，返回碼 126。

## 特殊模式讀的設定

- `ZDOTDIR` 原本有沒有、有沒有 export，進去之後一樣。
- 實作用的暫時檔，在讀使用者的 `.zshrc` 之前就收掉。子 zsh 的環境變數裡不留實作自己的東西。

## 目標與提示字

使用者的主題每次重畫提示字，這一段照樣在。

最後兩層同 zsh 的 `%2~`：家目錄寫成 `~`；不到兩層的整段印，例如 `~`、`~/a`、`/etc`。

## 蓋掉的字

- 只蓋在指令列打的字：使用者 zshrc、外掛裡已經定義好的函式，照舊用原本的字（函式裡的 exec 照常）。
- 打 `exec` 經過 metatable 時，是另起行程跑，跑完回到子 zsh。不經過時是 zsh 內建的 `exec`：整個子 zsh 被換掉，那支程式結束也就出了特殊模式。
- 在指令列打只帶重導向的 exec（`exec >檔`），不會改到整個殼。要改整個殼打 `builtin exec >檔`。
