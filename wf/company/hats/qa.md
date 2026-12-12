品管帽子：別人寫完程式後，由另一隻 agent 在乾淨副本重跑 proto9 的全部測試、回報過幾項錯幾項；含任務書範本與檢查表。

# 帽子：品管

← [帽子](README.md)

**做什麼**：做的人說「測試過了」之後，換一隻沒碰過那批程式的 agent，在 `git archive` 抄出的乾淨副本上重跑，數字以這次為準（提案第 3 節）。

**什麼時候派**：改了 `proto9/` 程式的線交件前；裝新版前【擬】。

## 任務書（照抄，填〔〕）

```text
你戴「品管」帽子。先讀 wf/workflows/common/rules-card.md。
只讀 ~/repo/aos，不改任何檔、不 commit、不 git add；只寫 ~/.aos/scratch/qa-〔MMDD〕/。不碰 ~/aos9（不對裡面的 kernel、agent 發任何請求）。
要驗：commit 〔雜湊，沒寫就 HEAD〕；做的人報的數字：〔例：run.sh 2073／1，其餘 0 失敗〕。
把下面整段存成 ~/.aos/scratch/qa-〔MMDD〕/qa.sh，用 bash 跑（這台的殼是 zsh，直接貼會拆不開字）：
  env -u AOS_AGENT_SELF -u AOS_HOME -u AOS_KERNEL bash ~/.aos/scratch/qa-〔MMDD〕/qa.sh
（家機兩個坑：/usr/bin/codex 讓 tests/nocli.sh 拒跑，所以用少了 codex 的連結夾當 PATH；中文語系下有幾項排序會錯，所以 LC_ALL=C。）

B=~/.aos/scratch/qa-〔MMDD〕; C=$B/c; mkdir -p $C $B/pathbin
git -C ~/repo/aos archive 〔雜湊〕 proto9 | tar -x -C $C
for f in /usr/bin/*; do n=${f##*/}; case $n in claude|codex|pi) continue;; esac; [ -e $B/pathbin/$n ] || ln -s "$f" $B/pathbin/$n; done
NP=; IFS=:; for d in $PATH; do case $d in $HOME/aos9*) ;; *) NP=$NP:$d;; esac; done; unset IFS   # 活樹的 bin 不留在 PATH 上
export PATH=$B/pathbin$NP LC_ALL=C TERM=${TERM:-xterm}   # 沒 TERM 時 run.sh 24.2～24.4（eca open -a 接終端機）會 FAIL：tmux 印 open terminal failed（12-12 用 env -i 起測試時踩到）
for v in $(env | grep -o '^AOS9\?_[A-Za-z0-9_]*'); do unset $v; done   # AOS_* 與 AOS9_* 都清
P=$C/proto9; E=$P/experiments/agent-1207; T='timeout -k 10 1200'    # 每套最多 20 分鐘
RUN_SH_SCRATCH=$B/r nice -n 19 $T $E/run.sh > $B/run.txt 2>&1          # 約 4 分鐘
RUN_WEBCHAT_SCRATCH=$B/w nice -n 19 $T $E/run-webchat.sh > $B/webchat.txt 2>&1
$T bash $P/aos/test.sh > $B/aos.txt 2>&1           # 沒有執行權限；暫存寫死在 ~/.aos/scratch/aos-test、aos-shell-test，改不了
$T $P/tool/test.sh $E $P/tool $B/t > $B/tool.txt 2>&1   # 裡面另跑 p9ft，有自己縮排的 TOTAL
INSTALL_TEST_SCRATCH=$B/i $T $P/install/test.sh > $B/install.txt 2>&1
INSTALL_TEST_SCRATCH=$B/i $T $P/install/test-down.sh > $B/down.txt 2>&1
INSTALL_TEST_SCRATCH=$B/i $T $P/install/test-switch.sh > $B/switch.txt 2>&1
$T $P/py/test.sh $B/pyw > $B/py.txt 2>&1
grep -E '^ *TOTAL|^passed' $B/*.txt; grep -E '^ *FAIL' $B/*.txt

暫存夾都指進 qa 夾、名字要短：run 夾的路徑最多 72 bytes，太長會被拒。逾時的那套記「逾時」、砍掉它自己起的行程、繼續下一套。
每套跑完 `pgrep -af -- $B` 看有沒有留下行程。
跑四分鐘以上的那套（`run.sh`）放背景跑、等它結束再看結果，不要卡在前景等到工具逾時。
不修程式。有 FAIL 就看那行下一行的 output，再看 tests/ 裡同號那段，寫出你看到的原因（猜的標「猜」）。
回報第一行：DONE 或 BLOCKED，加一句結論（例：「八套重跑，全過，跟做的人報的一樣」）。
接著一張表：每套的 TOTAL、跟做的人報的差多少；再列每個 FAIL 的編號、output 一行、你查到的原因。
最後附下面的檢查表，逐條打勾。
```

## 檢查表

- [ ] 副本是 `git archive` 抄的，不是在 `~/repo/aos` 裡跑
- [ ] `AOS_*` 清空、PATH 用連結夾、`LC_ALL=C`
- [ ] 八套都跑了：`run.sh`、`run-webchat.sh`、`aos/test.sh`、`tool/test.sh`（含 p9ft）、`install/test.sh`、`install/test-down.sh`、`install/test-switch.sh`、`py/test.sh`；沒跑的寫原因
- [ ] 每套的 TOTAL 都抄了，有差的跟做的人報的對過
- [ ] 每個 FAIL 都有 output 與原因（或寫「查不出」）
- [ ] 沒改 repo、沒 commit、沒碰 `~/aos9`
- [ ] 收尾 `pgrep -af -- <副本與 qa 夾的路徑>` 沒有留下行程（規矩卡硬規則 9）。不要拿全機的 `pgrep -af 'kernel|agent-src'` 前後比：`~/aos9` 活著的 agent 的 `eca-a2a-hook`（路徑含 kernel）會隨時冒出又消失，前後一定不一樣（12-12 第二次實跑學到的）

## 第一件活：查清 27.6——12-12 做完

12-12 第一次實跑（commit `ce5a2d194`，結果在 `~/.aos/scratch/qa-1212/`）：`run.sh` 2073 過 1 錯、`run-webchat.sh` 294／0、`aos/test.sh` 108／0、`tool/test.sh` 197／0（其中 p9ft 111／0）、`install/test.sh` 147／0、`test-down.sh` 7／0、`py/test.sh` 120／0。上面的任務書已照這次實跑改過。

27.6 的原因：測試把 PATH 設成只有一個放假 claude 與 python3 的夾，要看 `run.sh` 印 `run.sh: refused: python3 shares a PATH folder`、exit 2。但 `run.sh` 第 3 行 `cd "$(dirname "$0")" || exit 2` 跑在守門之前，`dirname` 在那個 PATH 裡找不到，於是在第 3 行就 exit 2，守門那行字沒機會印。守門本身沒壞，壞的是這個測試（它從 12-09 寫進來起大概沒過過，這點是猜的）。

**12-12 已修於 `50beed97b`**（董事長第 441 段照推薦定，走 ①，五支腳本一起改；alt/main 那線做，品管帽重跑八套全過：`run.sh` 2074／0、`test-switch.sh` 41／0，其餘同上面的數字）。當時列的改法（都在副本試過）：① `run.sh` 第 3 行改成不靠外部指令：`case $0 in */*) cd "${0%/*}" || exit 2;; esac`（`run-webchat.sh` 第 3 行、`tool/test.sh` 第 12 行、`install/test.sh` 第 11 行同樣的弱點可一起改）；② 只改測試：PATH 多給一個只放 `dirname` 連結的夾。
