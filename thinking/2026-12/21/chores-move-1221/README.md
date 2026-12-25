chores-move-1221：chores 從 aos-private 的 chores-home、chores-wsl 起，帶三個鐘與 timer_failed hook，換版不用再貼；活樹由窗口換。

# chores-move-1221

## 依據

12-21 晚他選「照提案」：夾名 `chores-home`、`chores-wsl`，變數名 `AOS_CHORES_WINDOW`、`AOS_CHORES_TREE`、`AOS_CHORES_OUT`，寫頁旗標 `-o`／`--out`。見 [timer-src-1220/chores.md](../../20/timer-src-1220/chores.md)。

## 做了什麼

家機用 `~/repo/aos-private/chores-home/`，公司用 `~/repo/aos-private/chores-wsl/`。兩夾都從 `proto9/src/human` 複製 `.exec` 入口與 `meta.json` 的對應、`agent/llm`、`agent/meta.json` 和 `agent/system.md`，再放三個鐘與失敗通知。

- `agent/timer/timers.json` 放三個鐘。目標從 `S/agent/timer/` 往上四層到 `~/repo`，走 `../../../../aos/wf/tools/<tool>`。各鐘用 `-o $AOS_CHORES_OUT/<鐘名>.txt` 寫頁，並用 `--mail-to $AOS_CHORES_WINDOW` 指定收信窗口。
- `morning`：每天 08:00，漏了補一次，限 180 秒。跑 `repo-check --with-tree $AOS_CHORES_TREE`；只有公司加 `--url http://localhost:4000`。
- `wrapup`：家機每天 22:30，公司 16:30；漏了不補，限 120 秒，跑 `repo-check`。
- `scratch`：每 7 天 08:05，漏了補一次，限 120 秒，跑 `scratch-sweep`。
- `agent/hooks/timer_failed/notify/mail-window` 是支小 sh，讀事件 JSON，以其中 `agent` 為寄件者，寄一封主題為 `chores` 的信給窗口。信寫 `FAILED: chores timer <name> exited <n>`，叫不動時用 `could not be called` 代替 `exited <n>`。

`kernel exec --env` 帶入 `AOS_CHORES_WINDOW`（窗口的根）、`AOS_CHORES_TREE`（樹根）、`AOS_CHORES_OUT`（`<chores>/logs/timer`）。kernel 不收以 `~` 開頭的值，用 `$HOME/...`。每次啟動會套用 `timers.json`；改鐘後 `kernel kill chores` 再 `kernel start chores`。`timer ls -j` 會列出 `"source": true`。

## 怎麼驗

- 在暫存樹（aos `cbe932887`）起 `chores-home`：狀態是 `idle`，三個鐘的命令都對，`timer_failed` 有 `mail-window`。
- 把三個鐘改到兩分鐘後，另加一個跑 `/bin/false` 的 `boom`：三頁都寫進 `AOS_CHORES_OUT`，窗口收到 `FAILED: chores timer boom exited 1` 和 `repo-check` 的發現信。
- 改 `timers.json` 再停起：拿掉的鐘消失，沒改的照原排程走。用舊的 `human` 版 `chores`（手貼一個鐘、有一張舊頁）換到新版也成功，舊頁有留住。

## 給窗口

家機活樹的 `chores` 還是 12-20 從 `$AOS_HOME/src/human` 起、手貼三個鐘的那隻。換法（`rm --kill` 會連 instance 刪，所以先把三頁存到旁邊、起好再放回；這串在暫存樹照樣跑過）：

```sh
T=~/repo/aos/wf/tools
K=~/aos/run/kernel/procs/repo-aos
W=$K/kernel/procs/main
C=$K/kernel/procs/chores
B=/tmp/chores-logs-1221
cp -a $C/logs $B
$T/aos-clean req $K kernel rm --kill chores </dev/null
$T/aos-clean req $K kernel exec --name chores --cwd ~/repo/aos --env AOS_CHORES_WINDOW=$W --env AOS_CHORES_TREE=$HOME/aos/run --env AOS_CHORES_OUT=$C/logs/timer ~/repo/aos-private/chores-home </dev/null
mkdir -p $C/logs && cp -a $B/timer $C/logs/ && rm -rf $B
$T/aos-clean req $C agent status </dev/null                 # idle
$T/aos-clean req $C agent timer ls </dev/null               # morning 08:00、wrapup 22:30、scratch 08:05
$T/aos-clean req $C agent hook timer_failed ls </dev/null   # mail-window
```

- 22:30 前換，今晚的 wrapup 就由新的跑。
- 丟掉的只有舊 instance 的對話與信箱（human 範本只有自動回的那行，信箱是空的）；scratch 鐘的網格重起算，下次從 12-28 變成明天 08:05（scratch-sweep 只列不刪，無妨）。

## 公司

公司活樹拉到含本線的 aos 與 aos-private（兩邊都還沒 push）後，照 [03-換機「這台該有的鐘」](../../../../AGENTS/skills/setup-machine/SKILL.md#這台該有的鐘) 那一行 exec（`K=~/aos/run/root/kernel/procs/repo-aos`、`W=$K/kernel/procs/alt`、`AOS_CHORES_TREE=$HOME/aos/run/root`、夾 `chores-wsl`）。已有 `chores` 就照上面先存頁、`rm --kill` 再起。安裝要含 timer-src-1220（`agent timer ls -j` 有 `"source"` 才算）；沒有就先換版。暫存樹只驗了 `chores-wsl` 起得來、三個鐘（含 `--url`、wrapup 16:30）與 hook 都在，沒在公司那台跑過。
