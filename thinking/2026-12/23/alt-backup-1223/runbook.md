給 alt 的操作步驟：建 alt-backup、設定、試一封無害的信，換版後放看門狗政策，再試警報這條路。

# 掛上 alt-backup

← [README](README.md)｜每步都寫了「看到什麼算對」與「退回」。第 1～3 步現在就能做（裝著的 1b5ec4bac 上在暫存樹跑過）；第 4、5 步要等換版。

每次呼叫 Bash 都把這段貼在最前面（變數不會留到下一次）：

```
cd ~/repo/aos; D=$PWD/thinking/2026-12/23/alt-backup-1223; A=wf/tools/aos-clean
R=/home/guanyu/aos/run/root; K=$R/kernel/procs/repo-aos; B=$K/kernel/procs/alt-backup; U=$R/kernel/procs/user
```

## 1. 建起來（現在）

```
$A req $K kernel exec --name alt-backup --cwd /home/guanyu/repo/aos /home/guanyu/aos/home/src/eca-claude </dev/null
```

對：印 `alt-backup`。這時不花模型。
帳號對不對（只數有沒有那個變數，不印內容；推薦的帳號是 `0`）：

```
P=$($A req $K kernel ls -j </dev/null | python3 -c 'import json,sys; [print(r["pid"]) for r in map(json.loads,sys.stdin) if r["id"]=="alt-backup"]')
tr '\0' '\n' < /proc/$P/environ | grep -c '^CLAUDE_CONFIG_DIR='
```

**帳號（要他定，題 1）**：上面是推薦的 `~/.claude`（跟 comp-wsl、ops 一樣不寫 env）。他選 `~/.claude-alt` 就在 `--name` 前加 `--env CLAUDE_CONFIG_DIR=/home/guanyu/.claude-alt`；建了之後改不了，要退回重建。
退回：`$A req $K kernel kill alt-backup </dev/null`（停掉，資料夾留著；`kernel start` 再起）。
要換帳號重建：先問他（會刪掉它的資料夾），再 `$A req $K kernel rm --kill alt-backup </dev/null`，然後重做第 1、2 步。

## 2. 模型與系統文字（現在）

```
$A req $B agent llm set '$AOS_HOME/lib/agent/eca/eca-llm' claude --fresh --model opus --effort high --dangerously-skip-permissions </dev/null
mkdir -p ~/aos/scratch/alt-backup ~/repo/aos-comp-wsl/alt-backup
touch ~/aos/scratch/alt-backup/log.md
cp $D/system.md ~/repo/aos-comp-wsl/alt-backup/system.md
$A req $B agent system set < $D/system.md
$A req $B agent llm </dev/null; $A req $B agent system </dev/null | cmp - $D/system.md && echo same
```

對：倒數印出那行 llm，最後 `same`。
**模型（題 2）**：他選 sonnet 就把 `opus` 改成 `sonnet`。
`aos-comp-wsl` 那個檔請 comp-wsl 自己 commit，不要替它交。
退回：重打 `llm set`／`system set`；檔案留著無妨。

## 3. 第一次試：一封無害的信（現在，一輪小回合）

```
date -u +%FT%TZ
echo 'This is a test. Answer with one line, do nothing else.' | $A req $K/kernel/procs/alt agent mail send --to $B 'test: answer with one line'
```

一兩分鐘內 alt 會收到一行回信。然後看四件事：

```
$A req $B agent status </dev/null                     # idle
$A req $B eca peek status </dev/null                  # screen: closed
cat ~/aos/scratch/alt-backup/log.md                   # 多一行
git status --short; $A req $U attention ls --from $B </dev/null   # 它沒動 repo；沒有給他的通知
tail -1 $B/eca/usage.jsonl | grep -o '"total_cost_usd": [0-9.]*'   # 這一輪多少錢
P=$($A req $K kernel ls -j </dev/null | python3 -c 'import json,sys; [print(r["pid"]) for r in map(json.loads,sys.stdin) if r["id"]=="alt-backup"]')
ps -o pid,rss,time,args -p $P --ppid $P               # 睡著：兩支 python，沒有 claude
```

不對（自己做了別的事、沒回信）：先第 1 步的退回，再改 `system.md`。

## 4. 放政策（換版後才做）

先確認是新版：`grep -c never ~/aos/home/lib/proc/watch/aos-watch` 要大於 0；是 0 就停，舊版會整份政策不跑。

```
bash $D/check-policy.sh          # 只看，不寄信、不改東西
```

對：五行 `<id>	ok	-`、三次 `exit 0`（印 `background`、`stalled` 之類，是那支當下真的有事，先處理）。再放：

```
W=~/aos/watch; cp $W/repo-aos.json $W/repo-aos.json.old
cp $D/repo-aos.json $W/repo-aos.json; cp $D/alt.json $W/alt.json; cp $D/../watch-agents-1223/guanyu.json $W/guanyu.json
O=~/aos/scratch/alt-backup/crontab.old; crontab -l > $O
grep -q 'alt.json' $O || { cat $O; cat <<'EOF'
* * * * * [ -e $P ] || $B $R/kernel/procs/repo-aos $W/alt.json --act >/dev/null 2>>$W/watch.log
* * * * * [ -e $P ] || $B $R/kernel/procs/guanyu $W/guanyu.json --act >/dev/null 2>>$W/watch.log
EOF
} > $O.new
[ -s $O.new ] && crontab $O.new; crontab -l | tail -3
```

（crontab 裡的 `$B` 是 aos-watch，不是上面殼裡的 `$B`。）
對：兩分鐘後 `watch.log` 沒有新行，`aos-top` 的 WATCH 欄 alt、alt-backup、comp-wsl、ops 都是 `ok`。
退回：`crontab ~/aos/scratch/alt-backup/crontab.old`，`mv $W/repo-aos.json.old $W/repo-aos.json`。換回舊版前一定先退這步。

## 5. 試警報這條路，不停 alt（換版後，一輪）

真的 `down` 信要 alt 真的停才有，不停 alt 就試不到。能老實試的是「看門狗 → 信 → alt-backup 醒來 → 看真的 alt → 判斷沒事」：給看門狗一份假的舊狀態，說 alt 剛才 `down`、信寄過了；它看到 alt 好好的，就寄一封 `aos-watch: alt recovered`。

先看 `$A req $K/kernel/procs/alt agent status </dev/null` 沒有 `waiting:`、`parked:`；有就先處理，不要試（會寄出真的警報）。

```
S=$(mktemp -d); echo "{\"format\":\"watch.state/1\",\"procs\":{\"alt\":{\"incident\":{\"what\":\"down\",\"at\":$(date +%s),\"told\":true}}}}" > $S/s.json
env -i HOME=$HOME PATH=$PATH AOS_HOME=$HOME/aos/home ~/aos/home/bin/aos-watch $K $D/alt.json --state $S/s.json --act; echo "exit $?"
```

對：`alt	ok	-`、`exit 0`；alt-backup 醒一輪，記錄多一行、判成 fine，**不通知他、不寄信給 ops**，回到 idle。正式的狀態檔沒動到。
退回：不用，`rm -r $S`。

沒試到的是「alt 真的停」那半。暫存樹上用真的小模型走過一次（見 README「試過的」）。要在活樹上試要他點頭（題 3）。
