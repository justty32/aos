這頁是窗口在兩台的活樹上讓三個服務自己管門牌時照做的指令：換版之後做，不用重起任何東西，含預期輸出與退回。

# 讓三個服務自己掛門牌：照做清單

← [srv-self-1223](README.md)｜[設計](design.md)｜平常怎麼用：[dev-env/09](../../../../AGENTS/skills/reorganize-live-tree/SKILL.md)

**換版前後都不會壞**：沒給角色之前，新的 kernel 不碰任何門牌。三條手放的門牌與寫著它們的 llm 行照舊能用，這份清單哪天做都行。

## 公司（根 `~/aos/run/root`）

同一個殼裡先設：

```sh
cd ~/repo/aos; R=/home/guanyu/aos/run/root; K=$R/kernel/procs/llms; aos=~/aos/home/bin/aos
```

**1. 確認已經換版**（最頂的與 `llms` 都要，兩行都印出 `srv <id> <role>`；少一行就停在這裡）

```sh
for k in $R $K; do $aos req $k kernel help </dev/null | grep 'srv <id>'; done
wf/tools/aos-srv --root $R check </dev/null      # 三行 ok，最後一欄 by hand
```

**2. 給角色**（三條都不印東西；門牌本來就指對，不會有一刻不見）

```sh
for r in eca-kernel api-proxy api-local; do $aos req $K kernel srv $r $r </dev/null; done
```

印出 `… nothing changed` 就是沒給成，句子裡有原因與該打的指令。

**3. 驗**

```sh
wf/tools/aos-srv --root $R check </dev/null      # 三行 ok，最後一欄變成 service，結束碼 0
$aos req $K kernel ls -j </dev/null | grep -o '"srv": "[^"]*"'      # 三行
$aos req $R/kernel/srv/eca-kernel eca-kernel queue </dev/null | head -1
```

想看它真的收走再掛回，用 `api-local` 試（會斷 qwen4 幾秒，先確定沒人在用）：

```sh
$aos req $K kernel kill api-local </dev/null; ls $R/kernel/srv      # 只剩兩條
$aos req $K kernel start api-local </dev/null; ls $R/kernel/srv     # 又是三條
```

**退回**（變回手放的門牌，服務不停；中間不到一秒沒有門牌）

```sh
for r in eca-kernel api-proxy api-local; do $aos req $K kernel srv --rm $r </dev/null && wf/tools/aos-srv --root $R set --allow-stopped $r $K/kernel/procs/$r </dev/null; done
```

**要換回舊版時，先退回再停樹。** 停樹會把門牌收走，舊版的 kernel 不會掛回來，27 隻 agent 就叫不到模型。已經停了才想到：舊版起來之後用上面的 `aos-srv … set` 補三條。

## 之後會看到的

- 服務停著時沒有門牌。`check` 會印 `bad` 那行，說誰有這個角色、為什麼沒有門牌；看門狗把它起回來，門牌就回來。
- 叫的人看到的跟以前「服務沒起來」一樣：`aos req` 結束碼 127；等 eca 名額的會再試 30 秒。
- 寄信請寫服務自己的位置，不寫門牌：服務停著時，寄到門牌的信會被拒絕，不會先收著。
- 搬服務照舊用 `aos-mv`，角色跟著走。

## 家機（根 `~/aos/run`，還沒有門牌）

換到有 `kernel srv` 的版本之後，直接給角色，不必先用 `aos-srv set`：

```sh
cd ~/repo/aos; R=~/aos/run; aos=~/aos/home/bin/aos
$aos req $R kernel help </dev/null | grep 'srv <id>'
$aos req $R kernel ls -l </dev/null                       # 看 eca-kernel、llm-proxy 現在叫什麼、在哪個 kernel 底下
$aos req $R kernel srv eca-kernel eca-kernel </dev/null   # 前面是 proc 的名字，後面是角色
$aos req $R kernel srv llm-proxy api-proxy </dev/null
wf/tools/aos-srv --root $R check </dev/null               # 兩行 ok，最後一欄 service
```

家機這邊看不到，proc 的名字是照 12-19 的紀錄寫的；已經收進 `llms/` 的話，`$R kernel` 換成 `$R/kernel/procs/llms kernel`。改 llm 行照 [tree-links-1223 的清單](../tree-links-1223/runbook.md) 家機那段第 3 步。
