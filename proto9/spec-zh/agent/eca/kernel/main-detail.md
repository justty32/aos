這份是 eca kernel 的細項：主線幾條的邊角；每一節的標題就是主線那一條的標題。

# kernel：細項

← [kernel](readme.md)

K 是 eca kernel 的根基。

## K 是一隻 proc

K 跟任何物件一樣有本體裡的清單（見 aos規範/base/ext 的「本體裡的清單」），跟 llm kernel 一樣。

- K 這一級帶的是 `eca-kernel`：`K/eca-kernel/.sock` 開好後登記進 `K/meta.json`。第一次起來時 `"ext"` 與 `"ext-original"` 都是 `["eca-kernel"]`。
- `K ext ls` 印 `eca-kernel`；`ext add eca-kernel` 說已經帶著，返回碼 0。`ext add` 帶不上別的，`ext rm eca-kernel` 也拿不掉：返回碼 1，什麼都不動。

## AOS_ECA_KERNEL

- 有設，但那裡連不上 K（那個路徑沒有 K、K 停了、那個路徑不是 K）：見主線的「eca kernel 連不上時」。
- 要整棵樹都帶：放進起 root kernel 的那個殼的環境。之後起的 proc 一層一層都帶著（見 aos規範/proc/kernel 的「exec --env」）。

## eca-kernel status

被強制收掉（例如 SIGKILL）後留下的舊 `K/eca-kernel/status` 不處理。`K/state` 不在時，不要信 `K/eca-kernel/status`。

## take

- `<cli>`：1 到 64 個字元，小寫字母、數字與 `-`，不以 `-` 開頭。
- `--from <名>`：1 到 256 個字元，不含空白與 TAB。
- 旗標可以放在字之間任何地方，寫成 `--how screen` 或 `--how=screen`；`--` 之後全部當字。
- key 是一個不含空白的字，每給一個名額就換新的；只有名額那一行看得到。
- 叫法不對（2）：`<cli>` 不是剛好一個、`<cli>` 不合上面的樣子、`--how` 不是 `turn` 或 `screen`、不認得的旗標、旗標少了值、`--from` 不合上面的樣子。不進隊伍。

例如要等的人在輪到之前 stdout 什麼都沒有，輪到時：

```
slot 12 3f9a0c1d2e4b5a69
```

## adopt

- 回 1 的原因：那個號碼不在隊伍裡（結束了，或從沒給過）；它在等、是 orphan、或正在還；key 不是那個名額的；K 正在停。
- 叫法不對（2）：不是剛好兩個字，或 `<號碼>` 不是從 1 起的整數。

## 非 0 時的 stdout

K 自己的原因的例子：`take --nowait` 而要等時：

```
eca kernel /home/u/aos/run/root/kernel/procs/eca-kernel: no slot now (--nowait): limit 1 (running all now cli claude): used 6, max 5
```
