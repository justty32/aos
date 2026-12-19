eca-kernel 初版規劃的細節：請求與返回碼、`queue` 的行、上限表、eca-run 怎麼做、停與重起、量 cpu/mem 的做法、帳本、宣告的樣子、邊緣狀況、完整的測試清單；結論在 plan.md。

# eca-kernel 初版規劃：細節

← [plan.md](plan.md)

都是草稿，動工時以規範頁為準。K 是 eca-kernel 的根，X 是一隻 eca 的根。程式印的字一律英文。

## 讀過什麼

- 規範：`proc/kernel`（main、exec、as-kernel）、`llm/kernel`（main、queue、as-llm、tokens、impl/main）、`impl/std/limit`、`base/req`（main、later）、`base/decl`、`base/cost`、`base/cmd/cost`、`agent/park`、`agent/timeout`、`agent/tokens`、`agent/eca` 全部主檔與分支。
- 程式：`lib/agent/eca/` 的 `eca-llm`、`ecalib.py`、`ecaargv.py`、`agenteca.py`、`agentscreen.py`；`lib/llm/kernel/` 的入口、`llmklimit.py` 開頭、README、seams。
- 討論：12-09 eca 不要 llm、12-18 插話研究、12-19 插話實測、eca-override 的 STATUS。
- 家機現況（只看）：`systemctl --user` 在跑、cgroup v2、使用者層有 cpu、memory、pids；16 核、60 GB。活樹：root 底下 llm-proxy（agent、eca、llm）、peer-comp-wsl、repo-aos（底下 argon、astra、fable、fsm-claude、main、opus）、user（底下 butler）。

## 為什麼是「一條開著的請求」

- 請求本來就是一條連線、回覆一框一框送，可以先送一行再過很久才結束（`eca watch`、`agent listen` 都是）。
- llm kernel 已經這樣用：一通 `llm call` 從送出到回來佔一個 `running`，呼叫的人整個斷線就離隊或切掉。eca-kernel 照同一條。
- 好處：佔的人怎麼死的都一樣，連線會斷，K 不用記 pid、不用定時掃、沒有租約。

## 請求

```
K eca-kernel take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>]
K eca-kernel adopt <number> <key>
K eca-kernel queue
K eca-kernel limit ls | limit set <number> <max>
K eca-kernel move_to <number> [<position>] [--from <name>]
K eca-kernel drop <number> [<reason>...] [--from <name>]
K eca-kernel status
```

- `<cli>`：小寫英數與 `-` 的一個字（現在是 claude、codex、pi、agy）。K 不認得種類，只拿它對上限表的 `"cli"`。
- `take`：先照上限表判。放行就給號碼、回一行 `slot <number> <key>`（stdout 的一框），連線留著。要等就進佇列，輪到時才回那一行。連線斷＝還。stdin 上 eca-run 之後寫一行 `scope <cgroup 路徑>`，告訴 K 去哪裡量。
- `--nowait`：要等的時候不進佇列，當場結束。
- `--again`：這個 CLI 已經在跑（K 重起過）。一定放行，就算超過上限；跟「把上限調到比現在佔的還低，不收回」同一條。
- `adopt <number> <key>`：這條連線變成那個名額的持有人，原來那條斷了也不還。只給 `eca open` 交棒用；`key` 是 `take` 回的那串隨機字，防打錯號碼。
- `--from`：自己報的名字（X 的根），不驗，只給 `queue`、帳本與表的 `"who"` 用。

返回碼：

| 碼 | 什麼時候 |
|---|---|
| 0 | `take` 以外的字：做了 |
| 1 | 現在不行，晚點再試可能可以：`--nowait` 而現在要等、K 正在停（`stopping`）、表壞了；`adopt`、`drop`、`move_to` 找不到那個號碼 |
| 2 | 叫錯 |
| 5 | 被表的 `refuse` 列擋下；排隊中被 `drop` |

佔著的 `take` 沒有返回碼：佔的人用斷線還，K 不替它結束。`drop` 只收排隊中的；對佔著的名額退 1，說去那隻 agent 停（`X agent ctl cancel`、`X eca close`）。K 不殺 CLI。

stdout 第一行以 `eca kernel <K>: …` 開頭說原因。

## queue 的行

```
running 4 waiting 1; claude 4/5; agy 0/2; mem 2140000000; cpu 1.3
12	held	3605	claude	screen	/…/procs/main	812000000	41.2
15	held	12	claude	turn	/…/procs/opus	301000000	3.0
16	orphan	950	claude	turn	/…/procs/astra	120000000	7.7
17	waiting	48	claude	turn	/…/procs/fable	-	-
```

每列：號碼、`held`／`orphan`／`waiting`、秒數、種類、`turn`／`screen`、誰、現在的記憶體（bytes）、用掉的 cpu 秒；量不到寫 `-`。先列佔著的，再列等的（照順序）。`K/eca-kernel/status` 第一行 `idle`／`busy`／`stopping`。

## 上限表

`K/eca-kernel/limits.json`，格式與判法照 `impl/std/limit`。沒有這個檔＝不限，只記帳。

| 讀數 | 種類 | 從哪來 |
|---|---|---|
| `running` | held | 現在佔著的名額數（含 `orphan`） |
| `mem` | held | 所有名額的 cgroup `memory.current` 加起來，最近一次讀的 |
| `cpu` | held | 最近一次間隔裡用掉的 cpu 秒除以間隔（幾顆核心） |

列上多兩個鍵：`"cli"`（只算那一種）、`"how"`（`turn` 或 `screen`）。`mem`、`cpu` 的列 `"who"` 只收 `"all"`。`running` 的 `max` 至少 1。

家機第一份草稿：

```json
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
```

## eca-run

`aos-eca-run [--nowait] [--how turn|screen] [--adopt <number> <key>] <cli> -- <argv…>`

1. 沒有 `AOS_ECA_KERNEL`：直接換成那個指令（不多一層行程），跟現在一樣。
2. 連 K、送 `take`（或 `adopt`）。等的時候在 `X/eca/slot` 寫 `{"state": "waiting", …}`，等超過幾秒在 `X/log` 記一行。
3. 拿到後起 CLI 當子行程：有 systemd 使用者層就 `systemd-run --user --scope --slice=aos-eca.slice --unit=aos-eca-<號碼>-<pid> -- <argv>`，沒有就直接起。stdin、stdout、stderr、終端機原樣給它，自己不讀不寫。
4. 等它結束，返回碼照傳。自己的：75 是 K 說現在不行（K 退 1），125 是 K 連不上、被表擋或被 drop（K 退 5）、或自己出錯，126、127 是指令跑不起來。自己的字印在 stderr，開頭 `eca-run: `。
5. 途中 K 的連線斷了：CLI 不動，每幾秒重連、送 `take --again`。
6. 連不上 K（一開始）：重試 30 秒，還不行退 125。

eca-llm 那邊：指令前面多 `aos-eca-run <cli> --`；它退 75、125 時 eca-llm 退 1，一句 `no eca slot: …`（一次失敗的 llm call：這一輪停、話留著、不自動重試）。agy 那條路起的是 `agy acp`，一樣套。

畫面那邊（`eca open`）：

1. agent 自己先送 `take --nowait --how screen`（有 `--wait` 就等，最多那麼久；跟等「畫面外那一輪」共用同一個期限）。被拒就回一句、什麼都不開。
2. 拿到後開 tmux，窗格的指令是 `env … aos-eca-run --adopt <號碼> <key> --how screen <cli> -- <CLI>`。
3. 畫面裡的 eca-run 接手成功，agent 才放掉自己那條連線。接手前 agent 死了：名額還回去，eca-run 接不到、退 125，畫面跟著關。
4. 之後名額跟著畫面裡那個 CLI：它結束（不管怎麼結束）就還。agent 不用為了名額去輪詢畫面。

## 停、重起

- K 收到 `ctl stop`：等的與新來的 `take` 回 `stopping`、退 1；佔著的連線由 K 關掉，CLI 不受影響。K 不等它們結束（一個畫面可以開好幾天）。
- K 起來：不留佇列、不留名額。eca-run 重連登記（`--again`），帳本接著寫。號碼從 1 重新數。
- 整台重開機：什麼都不在，沒有要收的。
- agent 被 kernel kill、eca 停：照現在的做法關畫面、殺那一輪的整組行程，連線跟著斷。

## 量 cpu/mem

- 每個名額一個 scope，全部在 `aos-eca.slice` 底下。K 每 10 秒讀各 scope 的 `memory.current`、`memory.peak`、`cpu.stat` 的 `usage_usec`、`cgroup.procs`；總數讀 slice 的。
- scope 裡沒行程了而連線還在：不管，等連線斷（CLI 剛結束、eca-run 還沒退的那一瞬間）。
- 連線斷了而 scope 還有行程：標 `orphan` 繼續算，空了才還、才記帳。
- tmux 自己也會把每個窗格放進一個 scope；eca-run 再開一個，行程搬進新的那個，不衝突。
- Windows 的程式（檔頭是 `MZ`）：不開 scope，那個名額記 `measured: false`。
- 之後要硬上限（第 1 題的 b、c）：對 `aos-eca.slice` 或單一 scope 設 systemd 的 `CPUQuota`、`MemoryHigh`、`MemoryMax`，程式不用改。
- 沒有 systemd 使用者層的機器要量：另寫「從 eca-run 的 pid 往下走行程樹加總」那條，脫離的背景行程會漏。先不做，等查過公司 WSL 再說。

## 帳本

`K/eca-kernel/ledger/<UTC 日期>`，每個名額還回來時一行；沒拿到名額就走的（等到一半取消、被拒）也記一行，`sec` 為 null：

```
{"t": "2026-12-19T09:30:00Z", "from": "/…/procs/opus", "cli": "claude", "how": "turn", "wait": 48.2, "sec": 612.0, "mem_peak": 913000000, "cpu_sec": 88.1, "rc": null}
```

只加不改，不記對話內容。`wait` 是排隊的秒數。量不到的寫 null。

## 宣告的樣子

`K/.decl/eca-kernel.json`（起來時由 proclib 的 `declare` 照 help 的列寫）其中一條：

```json
"req eca-kernel take": {
  "help": "hold one slot for a CLI of this kind until the connection closes",
  "usage": "take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>]",
  "stdout": {"type": "text", "last": "slot <number> <key>, written when the slot is given"},
  "exit": {"1": "no slot now (--nowait), stopping, or a broken table", "5": "blocked by a limit, or dropped"},
  "changes": true,
  "cost": {"sec": null},
  "spec": "\"take\" in aos-spec/agent/eca/kernel"
}
```

`X/.decl/eca.json` 的 `req eca open` 多 `"cost": {"slot": 1, "mem": null}`，`"exit"` 的 1 補一句「or no slot free」。

## 邊緣狀況

- **佔著的在等排隊的**：A 那一輪佔著名額、在 `ask` B，B 那一輪在排隊。全部名額都這樣就卡死。K 看不出來；`queue` 會看到有人等很久，最後由 llm 時限切掉。初版不解，派工時別讓佔著名額的同步等一隻還沒起的 eca。
- **排隊被時限切掉**：那一輪記成 `timed out`，重送時會帶那句「上次被切掉、先看做到哪」，其實它根本還沒起。先不管。
- **畫面開著但 llm 換了**：名額照畫面裡實際在跑的 CLI 種類算（拿的時候定的），之後 `agent llm set` 不改它。
- **兩個帳號**（`~/.claude`、`~/.claude-alt`）：名額是算這台電腦的行程，不分帳號。
- **`--fresh`、壓縮那一通**：都是起一次 CLI，各拿一次名額。
- **`eca-usage`**：往已經開著的畫面打字，不起 CLI，不拿名額。
- **同一隻 eca 不會自己卡自己**：畫面開著時畫面外不起 CLI（投進畫面或被擋），所以一隻 eca 同時最多佔一個。
- **上限調低**：不收回已經佔著的；之後來的照新的數字。
- **插話之後的常駐行程**（以後）：如果讓 stream-json 那個行程跨輪不關，它閒著也佔名額；要收回就是請它關 stdin、之後 `--resume`，跟第 2 題的 b 是同一個機制。初版沒有常駐。

## 測試清單（假 CLI）

準備：一支 bash 腳本先 unset 所有 `AOS_*`；`git archive` 抄一份到 `~/aos/scratch/eca-kernel-<日期>/`，在那裡裝、起自己的根；假的 `claude`、`agy` 放 PATH 最前面（睡 N 秒、印 Claude Code 那種 JSON 回覆；環境變數可叫它生一個配 200 MB 的子行程、一個 `setsid` 脫離的子行程）。開工與收尾各跑一次 `pgrep -u "$USER" -af "$HOME/aos/"`，只 kill 自己記下的 pid。

1. 上限 2，三隻 eca 同時各起一輪：`queue` 第一行 `running 2 waiting 1`；一輪完了第三輪才起；順序是先到的先。
2. `take --nowait` 在滿的時候當場退 1；`eca open` 在滿的時候退非 0、tmux 沒有被開。
3. `eca open --wait 3` 等不到：退非 0、沒開。`--wait` 途中有人還了：開起來，`queue` 那列是 `screen`。
4. 畫面裡假 CLI 自己退出：名額幾秒內回來。`eca close`、agent `ctl stop` 各一次：一樣。
5. agent 被 `kill -9` 而畫面還在：名額還佔著；關掉 tmux 才回來。
6. 排隊中 `ctl cancel`：離隊，帳本一行 `sec` null。佔用中 `ctl cancel`、llm 時限到：名額回來，假 CLI 與它的子行程都不在。
7. eca-run 被 `kill -9`、假 CLI 還在：那列變 `orphan`，假 CLI 結束才消失。
8. K `ctl stop`：排隊的那一輪失敗、原因含 `stopping`、話還在；佔著的假 CLI 還在跑。K 再起：那個名額重新出現（`--again`），就算上限是 1 而已經有 2 個。
9. `AOS_ECA_KERNEL` 指到不存在的根：那一輪 30 秒後失敗，沒起假 CLI。
10. 沒有 `AOS_ECA_KERNEL`：畫面外一輪、畫面開關各跑一次，結果與行程樹跟沒改之前一樣（eca-override 那幾套假 CLI 測試在它的暫存夾、沒進 repo；拿得到就原樣全跑）。
11. 種類：claude 滿了，agy 那一輪照起。`"how": "screen"` 的列只擋畫面。
12. 表：壞的 JSON，所有 `take` 退 1、`limit ls` 還答；`limit set 1 3` 之後排隊的動起來；`refuse` 的列退 5。
13. 量：吃 200 MB 的子行程在 `queue` 與帳本的 `mem_peak` 看得到；`setsid` 脫離的也算在同一列；`mem` 的 `wait` 列在總數超過時讓新的等。
14. `move_to`、`drop`：順序變了；排隊中被 drop 的那一輪失敗、帶原因；對佔著的 `drop` 退 1、什麼都沒動。
15. 宣告：`aos decl K`、`aos cost X req eca open` 印得出上面寫的。
16. 插話做了之後補：假 CLI 出兩個 result，K 的帳一行、`usage.jsonl` 兩行，名額中間沒有還過。
17. 最後一次真的：haiku、上限 1、兩隻 eca 各一輪，看第二輪排隊再起。
