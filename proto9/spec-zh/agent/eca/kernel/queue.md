這份是 eca kernel 的支線「queue」：名額的號碼、`eca-kernel queue` 每一行長什麼樣、對隊伍按的按鈕（`drop`、`move_to`）、誰按的；細項在檔尾。

# kernel：queue

← [kernel](readme.md)

「take」「orphan」「沒有空名額時」「eca kernel 再起時」、返回碼見主線。下面的 K 是 eca kernel 的根基。

## 名額的號碼

每一個 `take` 一來，K 就給它一個號碼，從 1 往上數；叫法不對的沒有號碼。在等的已經有號碼，給了名額之後號碼不變。

- 每次 K 起來，號碼都從 1 重新數。
- `adopt` 與下面的按鈕用號碼指一個名額或一個在等的。

## eca-kernel queue 的每一行

`eca-kernel queue`：第一行是總數，之後一個名額一行：先列佔著的與 orphan，再照順序列在等的。

第一行：

```
running <佔著的>[/<上限>] waiting <在等的>; <一段>; <一段>…
```

- `<佔著的>` 也算 orphan。有一條「同時跑幾個」的上限是大家合算的時候才有 `/<上限>`。
- 一定有兩段：`mem <bytes>` 是量得到的名額現在的記憶體，`cpu <核心數>` 是它們最近一次讀數間用了幾顆核心；一個都沒量到時寫 `-`。實作可以加別的段。

之後一個名額一行：

```
號碼 TAB held|orphan|waiting TAB 秒數 TAB cli TAB turn|screen TAB from TAB 記憶體 bytes TAB cpu 秒
```

- 秒數：給了名額後過了幾秒；在等的，是來了幾秒。
- 記憶體 bytes 是現在的，cpu 秒是到現在用掉的。沒量的名額與在等的寫 `-`。
- 只是外殼的數字，不放對話內容。

## drop

`eca-kernel drop <號碼> [<原因>...] [--from <名>]`：那個在等的離隊。

- 它的叫的人拿到返回碼 5，stdout 第一行 `eca kernel <K 的根基>: dropped by <誰>: <原因>`（沒給原因就沒有 `: <原因>`）。
- 佔著的名額與 orphan 不 drop：K 不停 CLI。回 1，說要到它的 agent 那邊停（`X agent ctl cancel`，畫面是 `X eca close`）。
- 號碼不在隊伍裡（結束了，或從沒給過）：回 1 並說明。
- 其餘回 0。

## move_to

`eca-kernel move_to <號碼> [<位置>] [--from <名>]`：把一個在等的移到在等的裡的 `<位置>`。

- 位置從 0 算，算的是移過之後在等的那些；預設 0，就是第一個。負的從尾巴算：`-1` 是最後。超出範圍就放最近的那一端。
- `-1` 這類負數是位置，不是旗標。
- 只有在等的能移。佔著的名額與 orphan 不能：回 1 並說明。
- 在等的照新的順序重新判一次。回 0，說它現在排在哪。

## 誰按的

每個按鈕都收 `--from <名>`，跟 `take` 的 `--from` 一樣是自己報的；沒給是 `-`。

- 每按一次，K 記一行 log，寫是誰按的。
- 原因原樣交給被 drop 的叫的人。寫成固定的短句，不引內容。

## 細項

### eca-kernel queue 的每一行

例如大家合算上限 4、claude 上限 3，佔著三個、一個在等：

```
running 3/4 waiting 1; claude 3/3; mem 1233000000; cpu 1.3
12	held	3605	claude	screen	/home/u/aos/run/root/kernel/procs/main	812000000	41.2
15	held	12	claude	turn	/home/u/aos/run/root/kernel/procs/opus	301000000	3.0
16	orphan	950	claude	turn	/home/u/aos/run/root/kernel/procs/astra	120000000	7.7
17	waiting	48	claude	turn	/home/u/aos/run/root/kernel/procs/fable	-	-
```

### drop

例如：

```
eca kernel /home/u/aos/run/root/kernel/procs/eca-kernel: dropped by window: the screens come first today
```
