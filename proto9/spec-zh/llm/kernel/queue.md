這份是 llm kernel 的支線「queue」：呼叫的號碼、`llm queue` 每一行長什麼樣、對隊伍按的按鈕（`hold`、`go`、`drop`、`move_to`）、停線跨重起、誰按的；細項在檔尾。

# kernel：queue

← [kernel](readme.md)

「排隊」「llm queue」「llm kernel 停時」「llm call --from」、返回碼見主線；返回碼 5 見支線 [hook.md](hook.md) 的「被擋下」；流水帳見支線 [tokens.md](tokens.md)；「共通返回碼」見 aos規範/base。下面的 L 是 llm kernel 的根基；物件帶著 llm 時（見 [as-llm.md](as-llm.md)），L 就是那個物件。

## 呼叫的號碼

L 給每一個放進隊伍的呼叫一個號碼，從 1 往上數。進隊伍之前就答掉的（叫法不對、`stopping`、被擋下）沒有號碼。

- L 每起來一次，號碼從 1 重來；帶著 llm 的物件每 `ext add llm` 一次也是。
- 下面的按鈕用號碼指某一個呼叫。

## llm queue 的每一行

第一行：

```
running <在送的個數>/<上限> waiting <排著的個數>[; <更多>][; held by <誰> since <時間> until <時間>|go[: <理由>]]
```

- 一定以 `running …/… waiting …` 開頭。之後每一段前面是 `; `。
- 停線那一段只在 L 停著時有，而且在最後：理由一直到行尾。`until go` 是停到有人 `go`。
- 實作可以在停線那一段前面多加幾段。
- 時間是 UTC，`YYYY-MM-DDTHH:MM:SSZ`。

之後一行一個，先列在送的、再照順序列排著的：

```
號碼 TAB running|waiting TAB 已經幾秒 TAB 模型名字 TAB 報的名字 TAB stdin 幾個位元組 TAB 歷史幾則
```

- stdin 幾個位元組：L 收到的這次呼叫的 stdin 多大。歷史幾則：它的 `"history"` 有幾項。
- 這些只是信封。不印對話內容。

## hold

`llm hold [<多久>] [<理由>...] [--from <名字>]`：不再往後面送。

- 在送的照跑完、照回。排著的與新來的留在隊伍裡；呼叫的人斷線就離開，照主線的「排隊」。
- 收不收不變：叫法不對的照樣回 2，被上限或 hook 擋下的照樣當場回 5。
- 給了多久（`90s`、`10m`、`2h`、`1d`；只有數字是秒），到那個鐘點自己放開；沒給就停到 `go`。不設上限，只是要在 9999 年（UTC）之內到點。多久寫 0、或到點超過那一年，是叫法不對（2），什麼都不變。
- 停著時再 `hold`：誰、到幾點、理由換成新的，從幾點起停不變。
- 回 0，stdout 說停到幾點。

## go

`llm go [--from <名字>]`：放開停線。排著的照順序送。

沒停著時，stdout 說沒停著，回 0，什麼都不變。

## 停線跨重起

L 重起，停線狀態留著；隊伍不留。停線狀態放在 `L/llm/` 底下，怎麼放是實作。

- L 停時，排著的照主線的「llm kernel 停時」回 `stopping`、返回碼 1，停著沒停著都一樣。
- L 起來時還停著，就照樣停著，log 記一行：誰停的、從幾點。
- 有時間的停，時間在 L 沒跑時到了：L 起來時就是放開的，log 記一行。

## drop

`llm drop <號碼> [<理由>...] [--from <名字>]`：那個呼叫不送了。

- 排著的離開隊伍。在送的，跟後面那邊的連線切斷；上游那邊可能已經算了。
- 呼叫的人拿到返回碼 5，stdout 第一行是 `llm kernel <L 的根基>: dropped by <誰>: <理由>`（沒給理由就沒有 `: <理由>`）。流水帳記一行，`rc` 是 5，`in`、`out` 是 null。
- 那個呼叫的答案已經在手上：不丟，呼叫的人拿到原本的答案；`drop` 說沒丟到，回 1。
- 號碼不在隊伍裡（那個呼叫結束了，或沒給過這個號）：回 1，說它不在。
- 其他情形回 0。

## move_to

`llm move_to <號碼> [<順序>] [--from <名字>]`：把一個排著的呼叫挪到排著的第 `<順序>` 個。

- 順序是挪完之後在排著的裡面排第幾，從 0 起算；沒寫是 0，最前面。負數從後面數：`-1` 是最後。超出範圍就靠到最近的那一頭。
- `-1` 這種負數是順序，不是旗標。
- 只挪排著的。在送的挪不了：回 1，說明。挪過的也不搶在送的位子。
- 回 0，說它現在排第幾。

## 誰按的

每個按鈕都收 `--from <名字>`，跟 `llm call` 的 `--from` 一樣是自己報的；沒給就是 `-`。名字等於 L 的根基、或是它底下的路徑，就是 L 自己：它的 agent、它跑的程式、或它自己做的事（`<L>/llm`）。其他名字都是外面。

- 每按一下，L 的 log 記一行，寫誰按的。停線也記著是誰停的。
- L 自己按的停，L 自己放；外面按的，外面放。沒有東西擋：`go` 一定有效，它那一行 log 寫誰停的、誰放的。
- 理由會原樣到呼叫那一邊的模型。寫固定的短句，不引用內容。

## 細項

### llm queue 的每一行

例如停著、兩個呼叫：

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

L 在 `/r/procs/p` 時，`--from /r/procs/p/agent` 是 L 自己（它的 agent）；`--from /r/procs/p/llm` 是 L 自己做的事，例如有時間的停到點放開；`--from alice` 是外面。
