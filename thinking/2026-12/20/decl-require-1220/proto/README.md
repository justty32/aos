這夾是 decl-require-1220 第一步的原型：`decl-check`、`aos-inst` 兩支小程式與幾個題目夾，照 review.md 定的跑法，不進 proto9、不改規範。

# decl-proto-1220：原型

← [decl-require-1220](../README.md)｜[review](../review.md)

## 貼一行就玩

拿任何一個在跑、帶 timer 的 agent（題目只讀：help、ls、少了 `--` 被拒的 add）：

```sh
p=~/repo/aos/thinking/2026-12/20/decl-require-1220/proto; $p/decl-check <agent 的路徑> --spec $p/specs/timer -v
```

`-v` 多印送給 `use` 的那行 JSON。`--test` 改跑 `specs/timer/test/`（真的加一個 timer、等它響，約 1 秒）。退出碼 0 符合、1 不符合、2 用法錯。

## 改題目

題目就是 `specs/<名>/decl.json`：`{"envs":{}, "requires":[], "use":"…", "use_way":"shell"}`，其他 key（`_note`）不管。`use_way` 不寫＝inst 法；寫就只能是 `"shell"`，別的值（含非字串）＝壞檔。
- **shell 法（盡量用這個）**：每條 require 是字串或字串陣列（直接接、不加分隔），照 `<use> -c "…"` 跑，stdin 是 /dev/null。殼裡直接寫 `$AOS_OBJ`、`$AOS_SPEC`、`$AOS_DECL_CHECKER`。`$ref` 檢查器先解，解出來要是字串或字串陣列，否則那條「not run」。每條限 2 秒，沒有 `timeout_ms`；要久的用 inst 法。`-v` 的 `sent` 行是接好的字串（JSON 跳脫）。
- **inst 法**：一條 require 是 argv 陣列，或 inst 物件（`argv`、`envs`、`cwd`、`timeout_ms`），整條以一行 JSON 從 stdin 送給 `use`，預設 `aos-inst`（與 `decl-check` 同夾）。`{"$env":"AOS_OBJ"}`、`{"$env":"AOS_SPEC","$path":"x"}` 由 `aos-inst` 解。要每條自己的 `envs` 疊上檔的 `envs`，只有這法有（見 `help-state/`）。
- `use` 怎麼找（兩法同，像 execvp）：絕對路徑照用；有 `/` 但不是絕對（`./sh`）從寫它的那個 decl 檔所在夾起算；沒有 `/` 的名字（`sh`）在該條跑的環境的 PATH 找。shell 法預設 `/bin/sh`。找不到或不能執行＝該檔每條都「no use: …」。
- `{"$ref":"檔#/指標"}` 兩法都能用，由檢查器解。
- 子檢查：shell 寫 `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"`（像 make 的 `$(MAKE)`）。
- 檢查器記已在查的（X、Y）對在 `AOS_DECL_BUSY`，同一對再遇到就算過。
- 一條 require 的結果只看退出碼（硬條件）；理由行是最後一行 stderr（沒有就最後一行 stdout），只給人看。要看輸出或是誰答的，題目自己包一層；管線吞掉退出碼是題目的事。
- 讀的四處：`decl/*.json`、`decl.json`、`.decl/*.json`、`.decl.json`，都跑；夾裡點開頭的不算，壞檔＝不符合。

## 題目夾

| 夾 | 示範 | byte |
|---|---|---|
| `timer/` | shell 法，5 條只讀：子檢查 `req`、usage 列、預設值、少 `--` 退 2、`ls -j` 每行 JSON | 1548 |
| `timer/test/` | inst 法（要 `timeout_ms` 8000）。他裁決 2：加 timer、驗名字、`ls` 欄、最多晚 1 秒，`--test` 才跑 | 228＋1941 |
| `req/` | shell 法：`help`、`state` 都退 0 | 184 |
| `help-state/` | inst 法：astra 的例子，檔的 `envs` 與那條的 `envs` 疊 | 376 |
| `y/`、`z/` | shell 法：互相要求，繞圈算過 | 241×2 |
| `own-shell/` | 自帶殼：`"use":"./sh"`（兩行的 sh，exec `/bin/sh "$@"`；repo 的 .gitignore 擋 `bin/`，所以不放 `bin/`） | 245＋97 |
| `four/` | 四處各一份（前三處 shell 法）、`decl/.draft.json` 壞但不算、`.decl/c.json` 壞要算、`decl/a.json` 的 `$ref` 指到字串；`.decl.json` 是 inst 法加自訂 `use`（`./record`） | 895 |

程式：`decl-check` 169 行 6051 B、`declrun.py`（找 `use`、跑一條）44 行 1866 B、`declref.py` 85 行 3004 B、`aos-inst` 104 行 3337 B。

timer 形狀 8 條（12-19 表）：`decl.json` 只讀蓋到 20、27、28、61，35 一半；`test/` 補 24、35、64、65。合起來 8 條全蓋，另加散文的「最多晚 1 秒」。v1 的 decl.json 2107 B。

## 跑出來的（scratch，12-20，加 `use_way` 之後）

scratch 起 kernel，再在底下起 `fsm-text`（假模型的 agent，自帶 timer）當 X。`decl-check X --spec specs/timer`，總共約 0.12～0.16 秒（子檢查 0.05 秒，其他每條 0.02～0.04 秒；shell 法比 inst 法省一支 python）：

| X | 結果 |
|---|---|
| 帶 timer 的 agent | fits，5 過，164 ms |
| kernel（根） | does not fit，1 過 4 不過（子檢查 `req` 過） |
| 停掉的 agent | does not fit，5 不過；理由行是 aos 的「takes no requests now … not running」 |
| 普通夾（`/tmp`） | does not fit，5 不過；理由行跟停掉的 agent 一樣 |

其他：agent 對 `help-state`、`req`、`y`（繞過 `z` 回來）、`own-shell`（1 ms 一條）都 fits；`--test` 1129 ms 過、跑完 `ls` 是空的；`four` 照 `decl/a`→`decl.json`→`.decl/b`→`.decl/c`（壞）→`.decl.json` 的順序報，does not fit（4 過 1 壞）。

不用 aos 的邊界：`use_way` 為 `"bash"` 或 `false`＝壞檔；shell 法的 require 是物件或含數字的陣列＝not run；`"use":"sh"` 在 PATH 找到（`exit 3`→3，`kill -9 $$`→137）；`"use":"./nope/sh"`＝`no use: ./nope/sh`；`sleep 5` 在 2001 ms 被殺，理由行是它先寫的 stderr。

## 碰到的

- 「少了 `--` 要退 2」對 kernel 也成立：kernel 對不認得的字也退 2。只看退出碼的題，要先確認問到的是對的東西（現在那條先跑一次 `help add`）。
- 停掉的 agent 與普通夾分不出來；`aos req` 本來退 127，包在 `sh -c …|grep` 裡就成了 1。管線吞掉退出碼是題目的事（見上，結果只看退出碼）；要保留原碼就別用管線。
- 子檢查不過時 stderr 是空的，理由行改用最後一行 stdout（子檢查的 summary）。
- `aos-inst` 收到 SIGTERM 要轉給它的行程群，不然檢查器逾時殺掉它，真正的指令還在跑。
