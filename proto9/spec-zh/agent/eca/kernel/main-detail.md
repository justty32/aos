這份是 eca kernel 主線規則的細項；每一節用對應那條的標題。

# kernel：細項

← [kernel](readme.md)

K 是 eca kernel 的根基。

## K 是一隻 proc

K 跟任何物件一樣，本體裡有清單（見 aos規範/base/ext 的「本體裡的清單」），llm kernel 也是這樣。

- K 這一級帶的是 `eca-kernel`：`K/eca-kernel/.sock` 開了之後，登記在 `K/meta.json`。第一次起的時候，`"ext"` 和 `"ext-original"` 都是 `["eca-kernel"]`。
- `K ext ls` 會印出 `eca-kernel`，`ext add eca-kernel` 會說已經帶著了：返回碼 0。`ext add` 不能加別的，`ext rm eca-kernel` 也不能拿掉它：返回碼 1，什麼都不做。

## 問哪一隻 eca kernel

- 有指名，但連不到那裡的 K（那個路徑沒有 K、K 停了、路徑不是 K）：見主線的「eca kernel 連不上時」。
- 要改就用 `X agent llm set …`，跟任何 llm 那行一樣。

## eca-kernel status

用 SIGKILL 這類強制殺掉之後，留下來的舊 `K/eca-kernel/status` 不處理。如果沒有 `K/state`，就不要信 `K/eca-kernel/status`。

## take

- `<cli>`：1 到 64 個字元，小寫字母、數字和 `-`，不能以 `-` 開頭。
- `--from <name>`：1 到 256 個字元，不能有空格或 TAB。
- 旗標可以放在字中間任何位置，像 `--how screen` 或 `--how=screen`；`--` 之後每個參數都是字。
- 鍵是一個沒有空白的字，每給一個位子就新產生一個；只有位子那一行會顯示它。
- 叫法不對（2）：不是剛好一個 `<cli>`、`<cli>` 不是那個格式、`--how` 不是 `turn` 或 `screen`、不認得的旗標、旗標沒有值、`--from` 不是那個格式。什麼都不排進去。

例如，叫的人要等的話，輪到之前 stdout 什麼都沒有，輪到時才有：

```
slot 12 3f9a0c1d2e4b5a69
```

## adopt

- 返回 1 的原因：這個號碼不在那一行裡（已經結束，或從沒給過）；它在等、是孤兒、或正在被還回去；鍵不是那個位子的；K 正在停。
- 叫法不對（2）：不是剛好兩個字，或 `<number>` 不是從 1 起的整數。

## 非 0 時的 stdout

K 自己給原因的例子，是 `take --nowait` 時本來得等：

```
eca kernel /home/u/aos/run/root/kernel/procs/eca-kernel: no slot now (--nowait): limit 1 (running all now cli claude): used 6, max 5
```
