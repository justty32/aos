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

題目就是 `specs/<名>/decl.json`：`{"envs":{}, "requires":[], "use":"…"}`，其他 key（`_note`）不管。
- 一條 require 是 argv 陣列，或 inst 物件（`argv`、`envs`、`cwd`、`timeout_ms`）。字串可寫成陣列、直接接。
- `{"$env":"AOS_OBJ"}`、`{"$env":"AOS_SPEC","$path":"x"}`、`{"$ref":"檔#/指標"}` 都能用；`$ref` 檢查器解，其餘 `aos-inst` 解。
- 子檢查：argv 開頭寫 `{"$env":"AOS_DECL_CHECKER"}`（子檢查靠它找檢查器，像 make 的 `$(MAKE)`），`timeout_ms` 給大一點。
- 檢查器記已在查的（X、Y）對在 `AOS_DECL_BEENS`，同一對再遇到就算過。
- 一條 require 的結果只看退出碼（硬條件）；要看輸出或是誰答的，題目自己包一層（如 `sh -c`）；管線吞掉退出碼是題目的事。
- 讀的四處：`decl/*.json`、`decl.json`、`.decl/*.json`、`.decl.json`，都跑；夾裡點開頭的不算，壞檔＝不符合。
- 每條預設限 2 秒。

## 題目夾

| 夾 | 示範 | byte |
|---|---|---|
| `timer/` | 5 條只讀：子檢查 `req`、usage 列、預設值、少 `--` 退 2、`ls -j` 每行 JSON | 2061 |
| `timer/test/` | 他裁決 2：加 timer、驗名字、`ls` 欄、最多晚 1 秒，`--test` 才跑 | 228＋1941 |
| `req/` | `help`、`state` 都退 0 | 194 |
| `help-state/` | astra 的例子：檔的 `envs` 與那條的 `envs` 疊 | 376 |
| `y/`、`z/` | 互相要求，繞圈算過 | 342×2 |
| `four/` | 四處各一份、`decl/.draft.json` 壞但不算、`.decl/c.json` 壞要算；`.decl.json` 用自訂 `use`（`record`） | 800 |

程式：`decl-check` 191 行 6758 B、`aos-inst` 104 行 3337 B、`declref.py` 85 行 3004 B。

timer 形狀 8 條（12-19 表）：`decl.json` 只讀蓋到 20、27、28、61，35 一半；`test/` 補 24、35、64、65。合起來 8 條全蓋，另加散文的「最多晚 1 秒」。v1 的 decl.json 2107 B。

## 跑出來的（scratch，12-20）

`decl-check X --spec specs/timer`，每次約 0.26～0.30 秒（子檢查 0.13 秒，其他每條 0.03～0.05 秒）：

| X | 結果 |
|---|---|
| 帶 timer 的 agent | fits，5 過 |
| kernel（根） | does not fit，1 過 4 不過（子檢查 `req` 過：kernel 也收請求） |
| 停掉的 agent | does not fit，5 不過；理由行是 aos 的「takes no requests now … not running」 |
| 普通夾 | does not fit，5 不過；理由行跟停掉的 agent 一字不差 |

其他：agent 對 `help-state`、`req`、`y`（繞過 `z` 回來）都 fits；`--test` 1.13 秒過、跑完 `ls` 是空的；`four` 照 `decl/a`→`decl.json`→`.decl/b`→`.decl/c`（壞）→`.decl.json` 的順序報，does not fit。

## 碰到的

- 「少了 `--` 要退 2」對 kernel 也成立：kernel 對不認得的字也退 2。只看退出碼的題，要先確認問到的是對的東西（現在那條先跑一次 `help add`）。
- 停掉的 agent 與普通夾分不出來；`aos req` 本來退 127，包在 `sh -c …|grep` 裡就成了 1。管線吞掉退出碼是題目的事（見上，結果只看退出碼）；要保留原碼就別用管線。
- 子檢查不過時 stderr 是空的，理由行改用最後一行 stdout（子檢查的 summary）。
- `aos-inst` 收到 SIGTERM 要轉給它的行程群，不然檢查器逾時殺掉它，真正的指令還在跑。
