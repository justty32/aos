A proposal of line timer-src-1220: how the chores agent would carry its three clocks in its own source folder (nothing in the live tree was touched).

# chores 會怎麼帶它的三個鐘（提案）

← [timer-src-1220](README.md)

今天 chores 是 `kernel exec … $AOS_HOME/src/human` 起的，三個鐘與一個 hook 手貼（`wf/workflows/dev-env/03-換機.md`「這台該有的鐘」）。改成自己的 source folder：

- 位置提案：`~/repo/aos-private/chores-wsl/`（公司）、`~/repo/aos-private/chores-home/`（家機）。前例：他手做的 source folder（butler、opus、spec-translator）都在 aos-private，`.exec` 連到安裝的 `agent-src`。分兩夾是因為兩台排程本身不同（wrapup 16:30 對 22:30、只有公司帶 `--url`），環境變數換不掉這種差別。**夾名與放哪要他點頭。**
- 夾裡：`.exec -> ~/aos/home/lib/agent/agent-src`、`meta.json` `{"ext": ["agent"]}`、`agent/meta.json` 照 human、`agent/llm` 寫 `$AOS_HOME/lib/llm/human-llm --mode ack`（human 的那行是相對路徑，搬出去會斷）、`agent/system.md` 照 human、`agent/hooks/timer_failed/notify/mail-window`（一支小 sh，寄 FAILED 信給窗口；hook 條目只能是一個目標、不帶 argv），加上：

`agent/timer/timers.json`（公司版）：

```json
{
  "morning": {"at": "08:00", "every": "1d", "missed": "once", "timeout": 180,
              "run": "../../../../aos/wf/tools/repo-check --with-tree $AOS_CHORES_TREE --url http://localhost:4000 -o $AOS_CHORES_OUT/morning.txt --mail-to $AOS_CHORES_WINDOW"},
  "wrapup":  {"at": "16:30", "every": "1d", "missed": "skip", "timeout": 120,
              "run": "../../../../aos/wf/tools/repo-check -o $AOS_CHORES_OUT/wrapup.txt --mail-to $AOS_CHORES_WINDOW"},
  "scratch": {"at": "08:05", "every": "7d", "missed": "once", "timeout": 120,
              "run": "../../../../aos/wf/tools/scratch-sweep -o $AOS_CHORES_OUT/scratch.txt --mail-to $AOS_CHORES_WINDOW"}
}
```

家機版：`--with-tree` 一樣走變數、拿掉 `--url …`、wrapup `"at": "22:30"`。

- 相對目標 `../../../../aos/wf/tools/…`：從 `S/agent/timer/` 往上四層是 `~/repo`，兩台都是 `~/repo/aos`、`~/repo/aos-private` 並排。
- 每台不同的路徑用 `AOS_` 變數（req「Words with $」只換 `AOS_` 開頭的；`$AOS_AGENT_SELF` 是每次跑才加的，不算，所以頁的位置也得給）：`AOS_CHORES_WINDOW`（窗口的根）、`AOS_CHORES_TREE`（樹根）、`AOS_CHORES_OUT`（`<chores>/logs/timer`）。**三個變數名是新名字，要他點頭。**
- 起法（窗口做，取代 03-換機那段的五行）：先 `kernel rm --kill chores`，再
  `aos req $K kernel exec --name chores --cwd ~/repo/aos --env AOS_CHORES_WINDOW=$W --env AOS_CHORES_TREE=<樹根> --env AOS_CHORES_OUT=$C/logs/timer ~/repo/aos-private/chores-wsl`。
  之後換版（停 → 刪 home → 重裝 → 起）不用再貼任何一行；樹整棵換掉也只剩這一行 exec。改鐘＝改 `timers.json` 再 `kernel start`／重起 chores。
- 這要等本線的程式換版進安裝後才用得上（舊安裝的 timer proc 不讀這個檔）。
