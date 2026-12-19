這份是 llm kernel 規範的「排隊」支線：呼叫的號碼、`llm queue` 的每一行、作用在排隊上的按鈕（`hold`、`go`、`drop`、`move_to`）、停線跨重起，以及誰按的；細項在最後。

# kernel：queue

← [kernel](readme.md)

「排隊」、「llm queue」、「llm kernel 停時」、「llm call 的 --from」、返回碼：見主線。返回碼 5：見支線 [hook.md](hook.md) 的「被擋下」。帳本：見支線 [tokens.md](tokens.md)。「共通的返回碼」：見 aos規範/base。下面的 L 是 llm kernel 的根基；當物件帶有 llm（見 [as-llm.md](as-llm.md)）時，L 就是那個物件。

## 呼叫的號碼

L 替每個它放進排隊的呼叫給一個號碼，從 1 往上數。在排隊之前就被答覆的呼叫（錯的呼叫、`stopping`、被擋下的）不給號碼。

- 每次 L 再起，號碼都從 1 重新開始，包括帶著 llm 的物件上每次的 `ext add llm`。
- 下面的按鈕用號碼指定呼叫。

## llm queue 的每一行

第一行：

```
running <being sent>/<limit> waiting <waiting>[; <more>][; held by <who> since <time> until <time>|go[: <reason>]]
```

- 它一定以 `running …/… waiting …` 開頭。之後每一部分都接在 `; ` 後面。
- 停線的部分只在 L 被停著時才有，而且放在最後：它的原因一直寫到行尾。`until go` 的意思是停到 `go` 為止。
- 實作可以在停線部分之前加上其他部分。
- 時間是 UTC，格式為 `YYYY-MM-DDTHH:MM:SSZ`。

接著每行一個呼叫，先列正在送出的呼叫，再照順序列等待中的呼叫：

```
number TAB running|waiting TAB seconds so far TAB model name TAB given name TAB stdin bytes TAB history messages
```

- stdin bytes：L 收到時，該呼叫的 stdin 大小。history messages：它的 `"history"` 有幾筆。
- 這些只是信封。不要放對話內容。

## hold

`llm hold [<duration>] [<reason>...] [--from <name>]`：停止往後送。

- 正在送出的呼叫會送完並答覆。等待中的呼叫和新呼叫留在排隊裡；斷線的叫的人會離開排隊，如主線的「排隊」所述。
- 放呼叫進來不會改變這點：錯的呼叫仍然得到 2，被上限或 hook 擋下的呼叫仍然立刻得到 5。
- 有給時長時（`90s`、`10m`、`2h`、`1d`；單純數字是秒），停線會在那個時刻自己結束。沒給時長時，停到 `go` 為止。沒有上限，只是必須在 9999 年（UTC）前結束。時長為 0，或結束時間晚於 9999 年的，是錯的呼叫（2），什麼都不會改變。
- 已經停著時再 hold，會換掉 who、until 和原因；since 不變。
- 返回 0，並在 stdout 說明停到何時。

## go

`llm go [--from <name>]`：結束停線。等待中的呼叫照順序送出。

沒有停著時，在 stdout 說明，並返回 0；什麼都不變。

## 停線跨重起

L 會在重起後保留停線；但不保留排隊。停線要放在 `L/llm/` 底下；怎麼放由實作決定。

- L 停的時候，等待中的呼叫會得到 `stopping`，返回碼 1，如主線「llm kernel 停時」所述，不論有沒有停著。
- L 再起時若正停著，它會保持停著，並寫一行 log，說明是誰停的，以及從何時起。
- 在 L 沒在跑的時候，停線時間已到的，L 再起時就結束了；L 寫一行 log。

## drop

`llm drop <number> [<reason>...] [--from <name>]`：那個呼叫不再往下走。

- 等待中的呼叫離開排隊。正在送出的呼叫會從被叫的根基切斷；上游可能已經算過它了。
- 它的叫的人會得到返回碼 5，以及 stdout 的第一行 `llm kernel <L's endpoint>: dropped by <who>: <reason>`（沒給原因時不加 `: <reason>`）。帳本裡多一行，`rc` 為 5，`in` 和 `out` 為 null。
- 如果呼叫的答覆已經拿到手，這個呼叫就不會被 drop：它的叫的人會拿到那個答覆，而 `drop` 會說明這件事並返回 1。
- 如果號碼不在排隊裡（呼叫已經結束，或者從來沒有給過這個號碼），返回 1，並說明。
- 其他情況返回 0。

## move_to

`llm move_to <number> [<position>] [--from <name>]`：把一個等待中的呼叫移到等待中的呼叫裡的 `<position>`。

- 位置在移動後，從等待中的呼叫裡以 0 開始計算；預設是 0，即第一個。負數從尾端算起：`-1` 是最後一個。超出範圍時，取最近的那一端。
- `-1` 和其他負數是位置，不是旗標。
- 只有等待中的呼叫能移動。正在送出的呼叫不能：返回 1，並說明。被移動的呼叫不會取代正在送出的那個。
- 返回 0，並說明呼叫現在在哪裡。

## 誰按的

每個按鈕都接受 `--from <name>`，和 `llm call` 的 `--from` 一樣由自己報上來；沒有時是 `-`。名字等於 L 的根基，或是在它底下的路徑，就是 L 本身：它自己的 agent、它跑的程式，或它自己的動作（`<L>/llm`）。其他名字都是外面的。

- L 每按一次都寫一行 log，說明是誰按的。停線還會記下是誰停的。
- 由 L 自己按下的停線，由 L 自己放開；從外面按下的，由外面放開。這點沒有人強制：`go` 永遠都能用，它的 log 會說明是誰停的、是誰放開的。
- 原因會原封不動傳到叫的人那邊的模型。把它寫成一句固定的短句，不要引用任何內容。

## 細項

### llm queue 的每一行

例如停著，有兩個呼叫：

```
running 1/2 waiting 1; held by window since 2026-12-18T05:00:00Z until go: fixing the upstream
7	running	12	smart-good	sol	48211	36
8	waiting	3	smart-good	-	2048	4
```

### drop

例如：

```
llm kernel /home/u/aos/run/root/kernel/procs/llm-proxy: dropped by window: too big for now
```

### 誰按的

L 在 `/r/procs/p` 時，`--from /r/procs/p/agent` 就是 L 本身（它的 agent）；`--from /r/procs/p/llm` 是 L 自己的動作，例如定時的停線結束；`--from alice` 是外面的。
