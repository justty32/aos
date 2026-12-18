這份是基礎通用規範的支線「aos 指令」切出來的「特殊模式」：只打 `aos` 時進一個互動的子 zsh，ls、rm 這幾個字會先看有沒有 metatable；細項在檔尾。

# base：aos 指令的特殊模式

← [cmd](readme.md)

子指令、「參數怎麼分」「找與跑」見 [main.md](main.md)；`aos which` 見 [which.md](which.md)；metatable 見 base 的主線。子 zsh 是只打 `aos` 時起的那個互動 zsh。

## 進出特殊模式

- `aos` 不帶參數、stdin 與 stdout 都是終端機時，起一個互動的子 zsh。`exit` 或 Ctrl-D 出來，返回碼是那個 zsh 的。
- 不帶參數，但 stdin 或 stdout 不是終端機：用法錯，印用法，返回碼 2。
- 在裡面再打不帶參數的 `aos`（stdin 與 stdout 是終端機），不再進一層：印一行英文說明，返回碼 0。帶參數的 `aos` 照常用。

## 特殊模式讀的設定

- 子 zsh 照樣讀使用者自己的 zsh 設定（`.zshenv`、`.zshrc`；原本有 `ZDOTDIR` 就照它），讀完再加上這份的東西。
- 不改使用者的任何設定檔，不另存歷史（歷史照使用者自己的設定）。

## 目標與提示字

- 沒給路徑的 ls、stat，目標就是現在的資料夾（`$PWD`），cd 到哪目標就跟到哪。給了路徑就照那個路徑找（見「參數怎麼分」「找與跑」）。
- 提示字前面加一段，看得出在裡面：`[aos <最後兩層>]`。現在的資料夾有任何 metatable（`aos which --any .`）時多一個 `*`：`[aos* <最後兩層>]`。

## 蓋掉的字

- 蓋掉 `ls`、`rm`、`mv`、`mkdir`、`touch`、`stat`、`exec` 七個字，另外多兩個字：`req`（就是 `aos req`）、`call`（就是 `aos call`）。
- 打這七個字時，先照 `aos which` 看這一次會不會經過 metatable：會，就是 `aos <字> …`；不會，跑使用者原本的那個字（他自己的 alias、同名函式，或外部指令；`exec` 是 zsh 內建的 `exec`）。
- 同名誰贏沒有開關：會經過 metatable 時，固定是 `aos` 的贏。
- 要用原本的：`command ls`、`builtin exec`。
- 不蓋的：`cat`（檔案沒有 metatable，蓋了沒有用）；`read`、`write`（`read` 是 zsh 內建，腳本與提示字都在用）；`cd`（基礎操作沒有 cd）；`which`。

## 不轉送、不補 sock 的字

- 打不認得的字，不轉給資料夾，照 zsh 原本的 command not found。
- 要對這一夾發請求打 `req . …`，要跑它打 `exec . …`。要讓 `aos` 先看再選，打 `call . …`。
- Tab：zsh 原本的補全。不對 sock 送東西，不跑任何人的程式。

## 細項

### 進出特殊模式

- 找不到 zsh：印一行英文錯誤，返回碼 127。
- 有 zsh 卻起不來：一樣印一行英文錯誤，返回碼 126。

### 特殊模式讀的設定

- `ZDOTDIR` 原本有沒有、有沒有 export，進去之後一樣。
- 實作用的暫時檔，在讀使用者的 `.zshrc` 之前就收掉。子 zsh 的環境變數裡不留實作自己的東西。

### 目標與提示字

使用者的主題每次重畫提示字，這一段照樣在。

最後兩層同 zsh 的 `%2~`：家目錄寫成 `~`；不到兩層的整段印，例如 `~`、`~/a`、`/etc`。

### 蓋掉的字

- 只蓋在指令列打的字：使用者 zshrc、外掛裡已經定義好的函式，照舊用原本的字（函式裡的 exec 照常）。
- 打 `exec` 經過 metatable 時，是另起行程跑，跑完回到子 zsh。不經過時是 zsh 內建的 `exec`：整個子 zsh 被換掉，那支程式結束也就出了特殊模式。
- 在指令列打只帶重導向的 exec（`exec >檔`），不會改到整個殼。要改整個殼打 `builtin exec >檔`。
