品管帽子：別人寫完程式後，由另一隻 agent 在乾淨副本重跑 proto9 的全部測試、回報過幾項錯幾項；含任務書範本與檢查表。

# 帽子：品管

← [帽子](README.md)

**做什麼**：做的人說「測試過了」之後，換一隻沒碰過那批程式的 agent，在 `git archive` 抄出的乾淨副本上重跑，數字以這次為準（提案第 3 節）。

**什麼時候派**：改了 `proto9/` 程式的線交件前；裝新版前【擬】。

## 任務書（照抄，填〔〕）

```text
你戴「品管」帽子。先讀 wf/workflows/common/rules-card.md。
只讀 ~/repo/aos，不改任何檔、不 commit、不 git add；只寫 ~/.aos/scratch/qa-〔MMDD〕/。不碰 ~/aos9。
要驗：commit 〔雜湊，沒寫就 HEAD〕；做的人報的數字：〔例：run.sh 2073／1，其餘 0 失敗〕。
照下面跑（bash；家機兩個坑：/usr/bin/codex 讓 tests/nocli.sh 拒跑，所以用少了 codex 的連結夾當 PATH；中文語系下有幾項排序會錯，所以 LC_ALL=C）：

B=~/.aos/scratch/qa-〔MMDD〕; C=$B/c; mkdir -p $C $B/pathbin
git -C ~/repo/aos archive 〔雜湊〕 proto9 | tar -x -C $C
for f in /usr/bin/*; do n=${f##*/}; case $n in claude|codex|pi) continue;; esac; ln -s "$f" $B/pathbin/$n; done
export PATH=$B/pathbin:$PATH LC_ALL=C
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset $v; done
P=$C/proto9; E=$P/experiments/agent-1207
nice -n 19 $E/run.sh > $B/run.txt 2>&1           # 約 4 分鐘
nice -n 19 $E/run-webchat.sh > $B/webchat.txt 2>&1
bash $P/aos/test.sh > $B/aos.txt 2>&1           # 這支沒有執行權限
$P/tool/test.sh $E > $B/tool.txt 2>&1            # 裡面另跑 p9ft，有自己縮排的 TOTAL
$P/install/test.sh > $B/install.txt 2>&1
$P/install/test-down.sh > $B/down.txt 2>&1
$P/py/test.sh > $B/py.txt 2>&1
grep -E '^ *TOTAL|^passed' $B/*.txt; grep -E '^ *FAIL' $B/*.txt

不要另設 RUN_SH_SCRATCH、INSTALL_TEST_SCRATCH：預設夾夠短；太長會被拒（run 夾最多 72 bytes）。
不修程式。有 FAIL 就看那行下一行的 output，再看 tests/ 裡同號那段，寫出你看到的原因（猜的標「猜」）。
回報第一行：DONE 或 BLOCKED，加一句結論（例：「七套重跑，2073 過 1 錯，錯的是 27.6，跟做的人報的一樣」）。
接著一張表：每套的 TOTAL、跟做的人報的差多少；再列每個 FAIL 的編號、output 一行、你查到的原因。
最後附下面的檢查表，逐條打勾。
```

## 檢查表

- [ ] 副本是 `git archive` 抄的，不是在 `~/repo/aos` 裡跑
- [ ] `AOS_*` 清空、PATH 用連結夾、`LC_ALL=C`
- [ ] 七套都跑了：`run.sh`、`run-webchat.sh`、`aos/test.sh`、`tool/test.sh`（含 p9ft）、`install/test.sh`、`install/test-down.sh`、`py/test.sh`；沒跑的寫原因
- [ ] 每套的 TOTAL 都抄了，有差的跟做的人報的對過
- [ ] 每個 FAIL 都有 output 與原因（或寫「查不出」）
- [ ] 沒改 repo、沒 commit、沒碰 `~/aos9`
- [ ] 開工前、收尾各跑一次 `pgrep -af 'kernel|agent-src'`，收尾沒有多出來的行程（規矩卡硬規則 9；`~/aos9` 那幾個本來就在）

## 第一件活：查清 27.6（提案第 3 節）

27.6 是 `run.sh` 長期唯一的紅燈，大家都說「原本就錯」，沒人查過（`wf/ws/eca-aos/notes.md` 12-12 08:45、10:45 條）。照上面跑一次，再查：

- 測試在 `proto9/experiments/agent-1207/tests/27-nocli.sh` 第 27 行：PATH 只給一個同時放 python3 與假 claude 的夾，跑 `run.sh`，要的是 exit 2 且印出 `run.sh: refused: python3 shares a PATH folder`。
- 線索（12-12 08:10 那次的輸出，`~/.aos/scratch/p9-extrm-impl-1212/out-f1/run.txt` 第 1732 行）：exit 2 有對，但印的是 `./run.sh: line 3: dirname: command not found`——在檢查 PATH 之前，`run.sh` 第 3 行的 `dirname` 就找不到了。
- 只回報原因與兩三種改法，不改程式；改不改、怎麼改由祕書另派。
