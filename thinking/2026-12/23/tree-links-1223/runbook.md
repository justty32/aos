這頁是窗口在兩台的活樹上放三條固定連結、把 agent 的 llm 行改寫成連結時照做的指令，含預期輸出與退回。

# 放固定連結、改 llm 行：照做清單

← [tree-links-1223](README.md)｜平常怎麼用在 [dev-env/09](../../../../AGENTS/skills/reorganize-live-tree/SKILL.md)

**要不要換版**：公司這份清單每一條都在現在裝的 1b5ec4bac 上能用（工具在 repo 的 `wf/tools`，只借安裝裡的 `aos_req`）。只有第 7 步最後一條 `aos-top -q` 要等下次換版（現在裝的那支只看早上搬走前的舊位置，不會說缺，只是永遠看不到誰在等名額；先用 `eca-kernel queue` 看）。順序不能反：先放連結，再改 llm 行。做完第 2 步之前，`wf/tools/spec-zh` 用 sol、sol-high 會停下來說缺連結。

## 公司（根 `~/aos/run/root`）

每一段都在同一個殼裡做，先設：

```sh
cd ~/repo/aos; R=/home/guanyu/aos/run/root; S=$R/kernel/srv; L=$R/kernel/procs/llms/kernel/procs; aos=~/aos/home/bin/aos
```

**1. 放三條連結**（什麼都還沒改用它，放了不影響任何人）

```sh
for r in eca-kernel api-proxy api-local; do wf/tools/aos-srv --root $R set $r $L/$r </dev/null; done
```

每條印兩行：`set …/kernel/srv/eca-kernel -> ../procs/llms/kernel/procs/eca-kernel` 與 `undo: …`。

**2. 驗連結**

```sh
wf/tools/aos-srv --root $R check eca-kernel api-proxy api-local </dev/null     # 三行 ok，結束碼 0
$aos req $S/eca-kernel eca-kernel queue </dev/null | head -1                   # running N waiting M; …
$aos req $S/api-proxy llm presets </dev/null; $aos req $S/api-local llm models </dev/null
```

**3. 試跑，只看不改**

```sh
for r in eca-kernel api-proxy api-local; do wf/tools/aos-refs --root $R $L/$r --to $S/$r </dev/null; done
```

12-23 10:40 看到的 `do` 是 `yes` 的共 27 行（計畫寫 26，之後多了 `peer/comp-duet`）：

| 連結 | 幾隻 | 是誰 |
|---|---|---|
| eca-kernel | 16 | repo-aos 的 alt、alt/rf-talk、argon、comp-wsl；user 的 butler、translator；peer 的 duet、manjaro、comp-duet；llms/api-proxy；guanyu 的 ops、model-entry、model-entry-se、smr、smr_ht、control_sender |
| api-proxy | 10 | astra、sol、sol2～sol9 |
| api-local | 1 | qwen4 |

每行下面有 `-> "/home/guanyu/aos/run/root/kernel/srv/…"`。`yes` 的只該有 `llm` 這一類；出現別的就停下來看。

**4. 先跟 ops 說**：`guanyu/` 底下六隻歸 ops。寄信說要改哪六隻的哪一個字、不必停任何東西、退回是哪一條，等他回好再做第 5 步。工具沒有「跳過某隻」，所以是等他，不是先做別人的。

**5. 改**

```sh
for r in eca-kernel api-proxy api-local; do wf/tools/aos-refs --root $R $L/$r --to $S/$r --do </dev/null; done
```

- 每隻一行 `changed <agent>: 1 word(s) of the llm line`，合計 27 行；沒有 `left` 開頭的行。有的話照那行說的做（停著的先啟動），同一條再跑一次，已改的不會再動。
- 改完它會重掃：不再有 `llm` 行，同樣的 agent 改列在 `via`（寫著通到那裡的連結，不用管）。
- **結束碼是 1，正常**：還列著 `hand`、`restart`。`hand` 是看門狗政策（用 proc 名認，不必改）、`~/aos/peer/.src/*/agent/llm`（見第 6 步）、repo 裡的文件；`restart` 是正在跑的行程與開著的畫面。
- 正在跑的回合不受影響，下一次叫模型才用新的那行。

**退回**（一條，改回真正的位置；連結留著無妨）：

```sh
for r in eca-kernel api-proxy api-local; do wf/tools/aos-refs --root $R $S/$r --to $L/$r --do </dev/null; done
```

連結也要拿掉時，退回之後再 `for r in eca-kernel api-proxy api-local; do wf/tools/aos-srv --root $R rm $r </dev/null; done`；樹裡、`~/aos/peer`、`~/aos/watch`、crontab 還有人寫著它時它會拒絕。

**6. 開著的畫面與港口**

- 畫面不用為了這次改動關掉。畫面記的是打開那一刻的位置，現在的位置還在，名額照算；重開之後才會改記連結。
- 但有四個畫面記的是早上搬走前的舊位置，現在沒有算進名額：alt、guanyu 的 control_sender、model-entry-se、smr_ht（10:40 看 `eca/slot`）。方便時重開：`$aos req <agent> eca close </dev/null`，再 `$aos req <agent> eca open </dev/null`。guanyu 的三隻由 ops 決定何時。**alt 不能從自己的畫面做**：`eca close` 會把正在跑這份清單的它自己關掉，後面的 `open` 就不會跑；請別的 agent 或另一個終端機做，或留到下次換版（那時本來就會重開）。
- 還記著實際位置的（10:40 是 ops、smr）在下次搬 eca-kernel 之前重開過就好。
- `~/aos/peer/.src/eca-peer-{duet,manjaro,comp-duet}/agent/llm` 只在重新起一隻港口時用到。下次跑 `aos-peer-setup` 會從在跑的那隻把連結抄過來；不必現在改。

**7. 之後怎麼檢查**

```sh
wf/tools/aos-srv --root $R check </dev/null                                    # 三行 ok
for r in eca-kernel api-proxy api-local; do wf/tools/aos-refs --root $R --only llm $L/$r </dev/null; done   # 三次都是 0 to change
$aos req $R/kernel/procs/repo-aos/kernel/procs/qwen4 agent ask 'say ok' </dev/null      # 走 api-local，免費
$aos req $S/eca-kernel eca-kernel queue </dev/null                             # 有 eca 在回合裡時看得到它
~/aos/home/bin/aos-top -q $R </dev/null                                        # 下次換版後才能用；在那之前看不到誰在等，也不會說
```

窗口的殼有 `AOS_KERNEL`（指到它自己），所以 `aos-top` 要寫明根 `$R`。

## 家機（根 `~/aos/run`，舊的擺法）

拉到這幾筆 commit 之後，家機的 `spec-zh`（sol、sol-high）會說缺 `api-proxy` 連結，做完第 2 步就好；等不及可以先 `SPEC_ZH_PROXY=~/aos/run/kernel/procs/llm-proxy`。其他東西不受影響。`aos-top` 換版前不變；換版後沒有連結時 `-q` 只多一行提示，結束碼不變。

1. 先看工具能不能用現在的安裝，與三個 proc 現在叫什麼（公司這邊看不到家機，下面的名字是照 12-19 的紀錄寫的）：
   ```sh
   cd ~/repo/aos; R=~/aos/run; S=$R/kernel/srv; P=$R/kernel/procs; aos=~/aos/home/bin/aos
   grep -c 'answered=None' ~/aos/home/lib/base/req/aos_req.py     # 要是 1；是 0 或沒這檔，就要先換版（12-22 之後的版本）
   $aos req $R kernel ls -l </dev/null
   EK=$P/eca-kernel; PX=$P/llm-proxy                               # 照上一行看到的改；已收攏的話是 $P/llms/kernel/procs/{eca-kernel,api-proxy}
   ls -d $EK $PX                                                   # 兩個都要在，才往下
   ```
2. 放連結。名字是角色，指的地方是家機自己的擺法；沒有的角色就不要放：
   ```sh
   wf/tools/aos-srv --root $R set eca-kernel $EK </dev/null
   wf/tools/aos-srv --root $R set api-proxy  $PX </dev/null
   wf/tools/aos-srv --root $R check </dev/null
   ```
3. 試跑、改、退回，跟公司第 3、5 步同一個形狀，兩個位置各一次：
   ```sh
   wf/tools/aos-refs --root $R $EK --to $S/eca-kernel </dev/null          # 只看；加 --do 才改
   wf/tools/aos-refs --root $R $PX --to $S/api-proxy  </dev/null
   wf/tools/aos-refs --root $R $S/eca-kernel --to $EK --do </dev/null     # 退回
   wf/tools/aos-refs --root $R $S/api-proxy  --to $PX --do </dev/null
   ```
4. 之後家機要收攏成 `llms/`，用 `aos-mv` 搬：它會把連結改指過去，llm 行不用再動。
