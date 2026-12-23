把活樹 root 底下的 peer-manjaro、peer-duet 收成 root/peer/{manjaro,duet} 的步驟、要改的檔、會掉的東西、怎麼退回（給 alt 照做）。

## 判斷

做得到，信、定時器、設定都留得住：起一個 kernel `peer`，把兩隻停掉、連實例夾複製到它底下再起，改兩條連結；寄信位址 `~/aos/peer/<機器>` 不變，對面不用動。

12-23 08:30 在暫存樹用 `aos-peer-setup` 架兩個真港口（本機假 hub、假模型）試過整套：搬之前收到的信、門牌裡還沒開船的信、peer-clock、env 都在；搬完寄得到、開得了船；整棵停了再起也在；退回也試過。
沒試的：真的 hub、真的對面、真的模型、掛載畫面。

## 為什麼這樣做

- `kernel rename` 只在同一個 kernel 裡改名，而且要先停；沒有指令能把 proc 搬到另一個 kernel。規範 proc/portable「Found again」也寫明搬到別的 kernel 不保證。所以下面的複製是試過可行，不是規範保證的。
- 不複製、直接在新 kernel 重新 exec 也行，但會掉 `peer/`（設定、紀錄）、`root/`（門牌，連沒開船的信）、信箱、定時器，都要自己補；`aos-peer-setup` 補不了，它把 `root/kernel/procs/peer-<機器>` 寫死。
- 現況：兩隻的信箱、對話歷史都是空的，`n` 是 0，eca 每輪 `--fresh`，沒有要保的 session。08:29 時 duet 門牌裡有 1 封等開船的信（alt 的 #487）。
- 檔裡的位址都是 `~/aos/peer/<機器>`（conf.json 的 addr、llm 的允許行、system、定時器）；`root`、`window` 也不受影響。工作夾、原始碼夾 `~/aos/peer/.work/`、`.src/` 不動，名字也不用改。
- 掛載：`~/aos/mnt/<kernel>/<proc>`。看過 `~/aos/mnt/repo-aos/alt/@real` 指到 `root/kernel/procs/repo-aos/kernel/procs/alt`，所以會是 `~/aos/mnt/peer/manjaro`、`~/aos/mnt/peer/duet`。

## 步驟（公司活樹，換版起來之後做；約一分鐘）

先看兩個港口都沒有船在開（`status` 沒說 sync 在跑）；peer-clock 每 30 分一班。

```sh
R=~/aos/run/root; P=~/aos/peer; K=$R/kernel/procs/peer; aos=~/aos/home/bin/aos
for m in manjaro duet; do $aos exec $P/$m/peer status; done
$aos req $R kernel exec --name peer '/home/guanyu/aos/home/src/kernel'
```

一次一隻，先 manjaro，好了再 duet（每行都要成功才往下）：

```sh
m=manjaro; O=$R/kernel/procs/peer-$m; N=$K/kernel/procs/$m
$aos req $R kernel kill peer-$m
$aos req $K kernel exec --stopped --name $m --cwd $P/.work/$m --env CLAUDE_CONFIG_DIR=/home/guanyu/.claude-alt $P/.src/eca-peer-$m
cp -a $O/. $N/
$aos req $K kernel start $m
ln -sfn $N $P/$m
diff -rq $O/root $N/root; diff -rq $O/peer $N/peer        # 要沒有輸出；有「Only in $O/root…」＝停下後才寄到舊夾的信，手動 cp 過去
$aos req $P/$m state; $aos req $P/$m agent timer ls; $aos exec $P/$m/peer ls
```

兩隻都好了才刪舊的，然後各開一班：

```sh
tar -C $R/kernel/procs -czf ~/aos/scratch/peer-gather-1223/old.tgz peer-manjaro peer-duet    # 留底
$aos req $R kernel rm --kill peer-manjaro; $aos req $R kernel rm --kill peer-duet              # rm 不帶 --kill 會被拒；這是刪除
for m in manjaro duet; do $aos exec $P/$m/peer sync; done                                      # 公布新清單，會真的 push
ls ~/aos/mnt/peer; $aos req $R kernel ls; $aos req $K kernel ls -l
```

舊的要在 sync 之前刪：公布的清單是掃夾子，停著的也算，不刪就會同時列新舊兩個名字。

## 會掉什麼

- 舊路徑 `…/procs/peer-manjaro`、`…/procs/peer-duet` 不再有。用它寄信的會失敗；用 `~/aos/peer/<機器>` 的都照常。
- 舊信與歷史裡的舊路徑不改寫。alt 自己的歷史提到舊路徑 4 次，只是舊話。
- 停機那幾秒寄給港口本身的信要等它起來；寄到門牌的由上面 diff 抓。
- 對面清單上的 `peer-manjaro`、`peer-duet` 門牌，下一班換成 `peer/manjaro`、`peer/duet`。寄往舊名的在途信會退信。寄給 `repo-aos/alt` 等別隻的不受影響。

## 之後要改

1. **`aos-peer-setup` 先不要重跑**。它只認 root 底下的 `peer-<機器>`：試過，它會在 root 多起一隻 `peer-duet`，再因連結不符而退 1（留下那隻，要 `kernel rm --kill`）。要開一條線加選項（例如 `--under <kernel>`、`--name`）：`proto9/tool/peer/peer-setup` 第 206、341 行與用法；`proto9/tool/peer/docs/01-setup.md` 第 20 行；`proto9/spec/other/peer/impl.md` 第 17 行。
2. 看門狗還沒上線（沒有 `~/aos/watch`，crontab 空）。`aos-watch` 只看所給 kernel 的直接子項，所以 `thinking/2026-12/22/watch-live-prep-1222/plan.md`：root.json（第 48 行）拿掉 `peer-manjaro`；多一份 `peer.json`（`procs: {"manjaro": {}}`，要顧 duet 就再加）和一行 cron，kernel 給 `~/aos/run/root/kernel/procs/peer`；表（第 115 行）、風險（第 133 行）改名。要不要顧 kernel `peer` 本身另定。
   同一份政策的草稿與說明：`~/aos/scratch/agent-ops-1222/watch-policy-company.json` 第 5 行、`thinking/2026-12/22/agent-ops-1222/work/live-steps.md` 第 11 行、`wf/progress/doing-code.json` 第 170 行（走 commit-request）。
   `thinking/2026/12/22/watch-live-prep-1222/plan.md` 是沒進 git 的另一份，內容略有不同，不是我放的。
3. 現況文件：`wf/workflows/dispatch/aos-teams/06-公司WSL活樹與任務書硬規則/01-現況.md` 第 9 行、`wf/HANDOFF.md` 第 41 行、`wf/progress/doing-code.json` 第 33 行（「重跑 aos-peer-setup」那條要拿掉或改）。
4. 不用改：aos-private、chores（沒提到）；`~/repo/aos-comp-wsl`（只有 `fsm-win-winhand/agent/system.md` 第 8 行寫 `~/aos/peer/duet`，位址不變）；Windows 那邊沒查到用舊路徑的；proto9/test 沒寫死這兩個名字；舊的 thinking 紀錄不改。

## 第三個港口 comp-duet（ops 在查，這裡只留位子）

- 佈局容得下：kernel `peer` 底下就是 manjaro、duet，之後加 comp-duet；位址 `~/aos/peer/comp-duet`，掛載上是 `~/aos/mnt/peer/comp-duet`。加它不用動前兩隻。
- **`aos-peer-setup` 不能指定放在哪個 kernel、也不能給短名**：沒有這種選項，名字與位置寫死在第 206、341 行（root 底下的 `peer-<機器>`）。測試 `peer-setup-kernel` 測的是 `--eca-kernel`（模型名額走哪個 eca kernel），不是這件事。把 `--root` 給成 `…/procs/peer` 也不行：名字仍是 `peer-<機器>`，conf.json 的 `root` 也跟著錯，這台的位址就算不對。
- 所以要嘛先替它加選項（見「之後要改」第 1 條），要嘛先照舊架在 root 底下，再用上面同一套步驟搬進去。
- 它只會用 git 當 hub（`--repo` 是 git 的 URL 或路徑）。走 Google Drive 要另外的做法，由 ops 的計畫定。

## 退回

舊的還沒刪：`$aos req $K kernel kill <機器>`、`ln -sfn $O $P/<機器>`、`$aos req $R kernel start peer-<機器>`（搬完後新收的信留在新夾，要的話先 `cp -a $N/root/. $O/root/`）。
已經刪了：同一套反過來做（試過）：kill 新的 → `$R kernel exec --stopped --name peer-<機器>`（同樣的 --cwd、--env、原始碼夾）→ `cp -a $N/. $O/` → start → `ln -sfn $O $P/<機器>`。
兩隻都回去後 `$aos req $R kernel rm --kill peer`，各 sync 一班。

## 家機

同樣能做：`~/aos/run` 底下的 `peer-comp-wsl` → `peer/comp-wsl`，由家機的窗口 main 做，步驟相同，差在 `R=~/aos/run`，`--env`、`--cwd` 先看家機 `registry.json` 那一條。兩台互不相依，可以只做一台。這裡看不到家機，沒核過它的現況。

## 要他決定

- 名字不用選，照他寫的 `peer/manjaro`、`peer/duet`。
- 刪掉兩個舊實例夾（已複製、有 tar 留底）要他點頭。
- 家機要不要一起改。
