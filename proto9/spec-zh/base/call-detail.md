這份是基礎通用規範的支線「叫法」的細項：call.md 與 call-help.md 幾條的邊角；每一節的標題就是那一條的標題。

# base：叫法的細項

← [base](readme.md)

## 叫法

物件收不收請求，看那裡有什麼（sock，或 `.in` 與 `.out`；見 aos規範/base/req 的「發請求的兩種方式」），不是試了才知道。被硬收掉的行程留下的 sock 也算：對它發的請求連不上，算失敗。

## 要在叫的人這邊做的字

- 只看 X 後面的第一個字。`aos exec X a b …` 到得了 `X/a/.exec`，到不了 `X/a/b/.exec`。
- 更裡面的子領域有這種字的，經它上面那個領域附的程式做。
- 規範寫死在更裡面某個位置的程式，不經這樣轉：照它自己的路徑跑。例：aos規範/agent/mail 的投遞程式 `R/agent/mail/.exec`。
- X 自己有 exec 的 metatable 時，帶著全部的字跑 X，由它自己的程式處理。第一個字是 X 帶的一個面向時，它的程式要做到跟帶著後面的字跑 `X/<領域>` 一樣（見 aos規範/base/ext 的「X 答應的」）。
- 附的程式是當成 `X/<領域>` 的 exec metatable 跑的：它的 `AOS_OBJ` 是 `X/<領域>`，就是被找到 metatable 的那個夾（見主線「metatable 程式誰跑」），不是 X。
- 哪些字要在叫的人這邊做、附的程式替它們做什麼，由那個領域的規範寫。

## 不帶字叫的

檢查器的 `help`：

- 只有它是唯一的參數、裡面又沒有 `/` 時，才算 `help`。要檢查一個叫 help 的 target，寫成帶 `/` 的，例如 `./help`。
- 各行寫這支檢查器收什麼：它的 `<target>`，與它有的每個旗標。

## help

例：某一級有動作字 `ls`、`add <名字>`，底下有一個領域 `a`，印三行。

```
ls	list what is here
add <name>	take one in
a	the domain a
```

- 用法是接在那一級後面、照打就能叫的字：那個字，再來是它的參數與旗標。只有一個字也是用法。裡面沒有 TAB。
- 寫在括號裡的用法是說明，不是要打的字。例：什麼字都不收的寫 `(no words)`。
- 那一句話是一行，裡面沒有 TAB。
- 各行的順序隨那一級。底下還有自己的字的那個字只列一次；它自己的 `help` 再列那些。
- 底下別人取名字的那一級只列一次，用法寫成佔位的字，例如 `<name>`。
- 收 `help` 的是各級：物件、它的領域與子領域、領域的規範寫明當一級的名字。動作字不是一級，後面還接著字也不是（`ctl`、`status`）：它自己不列東西；它自己的規範寫了要列的除外，例如 aos規範/base/ext 的 `ext`。`help` 寫在它前面或緊接在它後面，說明的是這一個動作（見「help 後面接字」）。

## help 後面接字

例：上面例子的那一級是 `X a`。`X a help add`、`X help a add`、`X a add help` 印的都是這樣。

```
add <name>	take one in
<name>	the name it gets here
stdin	what is taken in
example	echo text | aos req X a add n1
```

- 第一行是清單裡那個動作的那一行，原樣。後面每一行都是同樣的樣子「用法 TAB 一句話」，不縮排。第一格是一個旗標、一個參數，或這一行在講什麼的名字，例如 `stdin`、`example`。
- 後面幾行建議的順序：每個旗標與參數一行、stdin 收什麼、stdout 最後一行是什麼、這個動作自己的返回碼（4 以上）、一個例子、它的規範在哪。建議二十行內。
- 在動作後面，只有 `help` 是那裡唯一的字時才是這個呼叫。`help` 後面還接著字時動作怎麼做，照它自己的規範。

## 被跑的夾只收到 help 時只印

- 只有它是唯一的參數時，才算 `help`。不收字的夾拿到別的 argv 時做什麼，照它自己的約定。
- 問的人可以給它空的 stdin，也可以不等它。
- 會被起成跑著的東西的夾（kernel exec 的 target）不會因此被起起來：收到 `help`，它印出它怎麼被起，然後結束。

## 附的程式的 help

例：領域 `a` 的 `open -a` 要在叫的人這邊做。`aos exec X a help` 印一行；`aos req X a help` 印 `a` 這一級的各行，裡面有 `open`。

```
open -a	open it and put this terminal on it
```

- 那一行要帶著讓這個字非在叫的人這邊做不可的東西：寫 `open -a`，不是 `open`。
- 規範寫死在更裡面某個位置的程式（見「要在叫的人這邊做的字」）也這樣答 `help`：印它自己做的字。
