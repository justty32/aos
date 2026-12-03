# schema-1203：aos schema 檢查的第一版

**結論：照 `proto8/thinking/2026-12/03/五層介面規劃-1203.md` 第 8 節做出來了，能用。** `aos-tree2json` 把一個夾轉成 JSON，`aos-check` 拿 `schema/aos/{meta,proc,agent,kernel}/schema.json` 去對；14 個測試全過。慢的地方是 Python 載入 `jsonschema` 這個套件：檢查一次約 0.15～0.2 秒（量的），比規劃裡估的「29 ms 再加載入驗證器」貴很多，主要貴在載入。平常分辨一個東西仍然是 1 次 `stat`，不用跑這個。

## 用法

```sh
cd proto9/experiments/schema-1203
./aos-tree2json ~/proj-a                    # 把夾印成一份 JSON（--indent 2 好讀一點）
./aos-tree2json --depth 3 --max-size 1024 ~/proj-a
./aos-check aos/agent ~/proj-a              # 0＝通過，1＝不通過（印出哪裡不對），2＝用法或環境有問題
./aos-check agent ~/proj-a                  # 只寫 agent 等於 aos/agent
./aos-check -q aos/kernel K                 # 不印，只看退出碼
AOS_SCHEMA=/別處/schema ./aos-check aos/agent ~/proj-a   # 用別處的 schema（沒設就用這裡的 schema/）
python3 tests/run.py                        # 跑測試
```

不通過時長這樣：

```
fail: /tmp/x does not have aos/agent
  at .aos/agent/use: 'ctl' is a required property
```

也可以不用 `aos-check`，直接拿任何 JSON Schema 驗證器：

```sh
./aos-tree2json ~/proj-a > /tmp/a.json
python3 -m jsonschema -i /tmp/a.json schema/aos/agent/schema.json
```

`aos-check` 要 Python 的 `jsonschema` 套件（這台有 4.10.3）；載入不了就說一聲、退出碼 2。

## 佈局

```
schema-1203/
├── aos-tree2json        夾 → JSON（Python 3，只用標準庫）
├── aos-check            aos-check <schema 名> <路徑>
├── schema/aos/          就是規劃裡的 $AOS_SCHEMA/aos/
│   ├── meta/            description、schema.json
│   ├── proc/            description、schema.json
│   ├── agent/           description、schema.json
│   └── kernel/          description、schema.json
└── tests/run.py         在暫存夾擺假的 agent、kernel、proc，對通過與不通過
```

四份 schema 查的「必須」：

| schema | 必須（`required`） |
|---|---|
| aos/meta | 沒有。`.aos`、`.aos/.meta` 若在，必須是夾（12-03 第 7 段：`.meta` 放回 `.aos` 底下） |
| aos/proc | `.aos/proc` 走得進 `/proc/…`（轉出來是 `{"type":"dir"}`；斷掉的連結、普通夾都不算） |
| aos/agent | A1 `use/say`、A3/A4 `use/ctl` 能執行；A2 `.aos/agent/proc` 走得進 `/proc`；A5 `use/.aos/decl/aos/name`、`description` 不是空的 |
| aos/kernel | `.aos/kernel/exec` 能執行（不要求 `proc`：kernel 可以是靜態的配方） |

可選的項目有寫在 `properties` 裡（有的話要長對樣子，例如 `say.in` 要是寫得進的管道或 socket、`running` 要有 `aos_pid: 數字` 那一行），沒有的後果寫在那一項的 `description`。

## 夾怎麼轉成 JSON（照 8.2，空白處自己選的標【擬】）

- 夾 → object，檔名當鍵；連結照它指到的東西算。
- 不能執行的小文字檔（4 KB 以下，`--max-size` 可改）→ 字串，就是內容。
- 其餘 → `{"type": "exec"|"fifo"|"sock"|"file"|"dir", "mode": "r-x"}`；`mode` 是跑的人自己能不能讀、寫、執行。
- `dir` 是不往裡走的夾：在 `/proc` 底下、超過 8 層（`--depth` 可改）、或者是自己的上層（`use -> ../..` 這種）。
- 【擬】8.2 說「走過的地方不再走」；這版只擋「自己的上層」，同一個夾從兩條路走到，兩邊都會完整展開。這樣結果不看走的順序（例：`X/.aos/agent/use -> X/.run/P` 時，兩邊都看得到 `say`）。代價是有很多連結指到同一處時會轉得比較大，靠層數上限擋。
- 【擬】斷掉的連結 → `{"type": "broken", "mode": "---"}`。
- 【擬】讀不了的檔、不是 UTF-8 的檔 → `{"type": "file", …}`；讀不了的夾 → `{"type": "dir", …}`；裝置檔 → `{"type": "dev", …}`。

## 哪些是【擬】

- 8.2 整段（夾怎麼轉成 JSON）在規劃裡就是【擬】；上面幾條是這版補的選擇。
- `schema/` 底下的檔名（`description`、`schema.json`）、四份 schema 的內容。
- 可選項目查的樣子：`running` 要有 `aos_pid: 數字`；`say.in`、`ctl.in`、`sock` 要寫得進；`procs_ctl` 要寫得進。
- `.aos/.meta` 底下八個名字不限型別（每一項是工具、連結還是一行路徑，還沒定）。
- `aos-check` 的退出碼 0／1／2、短名字（`agent` 等於 `aos/agent`）、`-q`。
- 沒有做 `check`（可選的行為檢查，例 `ctl state` 1 秒內回）。

## 查不到的（JSON Schema 本來就查不到）

- 行為：`say` 有沒有真的送到、`ctl state` 印什麼、多久回。要另外寫 `check`。
- 「活著」只看轉的那一刻；被 Linux 暫停的行程也算活著。
- 檢查不是裁判：跑的人是誰，結果就是誰的看法（規劃 8.4）。

## 效能（量的，12-03 公司這台，WSL2，8 核）

測的樹：一隻假 agent（`tests/run.py` 的 `make_agent`），19 個項目，轉出來 755 bytes。每樣跑 7 次、丟掉第 1 次，取中位數：

| 動作 | 中位數 | 最小～最大 |
|---|---|---|
| `python3 -c pass`（起 Python） | 29 ms | 26～37 ms |
| `python3 -c 'import jsonschema'` | 182 ms | 133～220 ms |
| `aos-tree2json`（只轉） | 48 ms | 43～53 ms |
| `aos-check -q aos/agent`（通過） | 182 ms | 148～198 ms |
| `aos-check -q aos/kernel`（不通過） | 258 ms | 166～378 ms |

`time ./aos-check aos/agent` 一次：real 0.285 s、user 0.206 s。

讀法：轉夾本身很便宜（48 ms 裡 29 ms 是起 Python）；錢幾乎都花在載入 `jsonschema` 套件（約 100～150 ms）。這台很吵，數字上下差很多，只看數量級。要便宜，規劃 8.5 的退路（從 `required` 生一串 `test` 用 sh 跑）還是在；或者一個常駐的行程載入一次 `jsonschema`、反覆驗。等真的嫌慢再說。
