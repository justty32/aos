這份是 fable 對「.decl 改成 `{envs, requires, use}`」的想法：照他的設計補到能跑，答 brief-2 §7 七題與第 728 段各點，說 v1 的去向與第一步。

# decl-require-1220 / fable

← [README](README.md)｜[words](words.md)｜[brief](brief.md)、[brief-2](brief-2.md)

讀了原話兩段、兩份簡報、v1 的 decl 規範頁、`req/later.md`、`ext/aspect.md`、proto8 的 inst 單子、`proc` 與 `timer` 的 decl.json。沒跑任何東西，沒看 astra 的。

## 結論

1. 他的設計補三樣就能跑：檢查器 `aos decl --check O [S]`、預設 runner `aos-inst`、環境變數 `AOS_SPEC`。
2. 檢查器只認 `envs`、`requires`、`use`。一條 require 裡面長什麼樣是 `use` 那支程式的事，所以 inst 的欄位與 directive 都不進 decl 的規範。
3. §7 七題定了六題，留一題給他：v1 的 `calls` 整個退，還是另放一檔（§5）。
4. include、`at`、`--claims`、五種發現都退場。include 變成「一條去跑另一份 spec 的 require」。
5. 第一步拿 timer 在 scratch 試，不動 v1（§6）。

## 1. 格式

```json
{"_note": "agent/timer",
 "requires": [
  ["$AOS_HOME/bin/aos", "decl", "--check", "$AOS_OBJ", "aos-spec/base/req"],
  ["$AOS_HOME/bin/aos", "req", "$AOS_OBJ", "agent", "timer", "help", "add"],
  {"argv": ["$AOS_HOME/bin/aos", "req", "$AOS_OBJ", "agent", "timer", "ls", "-j"],
   "timeout_ms": 2000, "_note": ["ls 不改東西，", "可以真的叫"]}
 ]}
```

| key | 是什麼 | 沒寫 |
|---|---|---|
| `requires` | 陣列，必填，可以空；一個元素是一條敘述 | 這份檔格式不對 |
| `envs` | `{名: 字串}` | 只有 `AOS_OBJ`、`AOS_SPEC` |
| `use` | 一個字串：跑每條 require 的程式 | `$AOS_HOME/bin/aos-inst` |

- `AOS_OBJ`：被檢查的物件，絕對路徑，不解連結，跟元表那個同義。`AOS_SPEC`：放這份宣告的夾（檔在 `S/decl/` 裡也是 S）。
- 字串都可以寫成字串陣列，直接接。接完照 proto9 現成的「`$AOS_x` 整字替換」換值（`spec/base/req/later.md`）。`envs` 的值與 `use` 由檢查器做；require 裡面的由 runner 做。
- `requires` 必填：不認得的 key 一律忽略，打成 `require` 才不會默默通過。
- 空的 `requires` 誰都符合，所以 portable 這類標記要帶一條真的檢查才有意義。

`aos-inst` 是新的小程式，讀 stdin 的一個 JSON。陣列就是 argv（later.md「寫在檔裡、JSON」那種寫法）；物件就是 inst 單子，第一步認 `argv`、`envs`、`cwd`、`timeout_ms`，其餘忽略。被跑的程式 stdin 接空，退出碼原樣傳回。

## 2. 一次檢查怎麼跑

`aos decl --check O [S]`。S 是路徑或 `aos-spec/…`；沒給就是 O 自己。

1. 收檔，順序：`S/decl/*.json`、`S/decl.json`、`S/.decl/*.json`、`S/.decl.json`。夾裡照檔名排，不進子夾。一份都沒有：退 1。
2. 每份檔先看格式：不是 JSON 物件、沒有 `requires` 陣列、`envs` 或 `use` 型別不對，這份就不符合。
3. 環境是呼叫者的，加 `AOS_OBJ`、`AOS_SPEC`，再疊 `envs`。cwd 是呼叫者的。
4. 每條 require 照順序：起 `use`，把那個元素當一行 JSON 寫進它的 stdin 後關掉，等它結束。0 是過，其他都不過。
5. 遇到第一條不過就停（`&&`、make）；`-k` 全跑完。
6. 退 0（符合）、1（不符合）、2（用法錯）。

```
$ aos decl --check X aos-spec/agent/timer
ok	decl.json#/requires/0	0
fail	decl.json#/requires/1	2
summary	2 of 3 run, 1 ok, 1 fail	X does not fit aos-spec/agent/timer
```

一行一條：結果、哪份檔的哪一條、退出碼。不過的那條，runner 與它跑的程式的輸出轉到檢查器的 stderr。`aos decl S` 不帶 `--check` 只列出各條，什麼都不跑。

## 3. 各題的答案

| 題 | 定 | 前例 |
|---|---|---|
| §7-1 副作用 | 不擋、不關籠，寫的人自負。守兩條：沒有東西會自動跑檢查，只有人下 `--check`；規範勸 require 只讀（`help`、`ls`、`state`）。要改東西或等時間才驗得了的放 `S/test/`，同格式，下 `--check O S/test` 才跑 | autoconf 的 configure；12-19「沒做到自己承擔」 |
| §7-2 沒在跑 | 算「現在不是」。不起它、不叫醒。退出碼 127／126 看得出是連不上 | `test -e`、`systemctl is-active` |
| §7-3 `calls` | 留給他，見 §5 | |
| §7-4 `X/.decl` | 可有可無：有就是 X 對自己的檢查，沒人要求。「X 是哪些」沒有清單，一份份問 | `static_assert`；Go 沒有 implements 清單 |
| §7-5 是 Z | 一條 require 跑 `aos decl --check $AOS_OBJ Z`。繞圈：檢查器把（S、O）記進環境 `AOS_DECL_BUSY`，同一對再遇到就算過、不再跑 | include guard；`AOS_MT_BUSY` |
| §7-6 蓋保留字 | 層次：呼叫者環境 < `AOS_OBJ`／`AOS_SPEC` < `envs` < 那一條自己的 `envs`。蓋 `AOS_OBJ` 是「這條看別的物件」（`$AOS_OBJ/..`、面向夾）；報告仍寫命令列給的那一對。舊規則不衝突：檢查器不是在做 exec 操作 | make：環境 < makefile < 目標專屬 |
| §7-7 directive | 第一步只用 proto9 的 `$AOS_x` 整字替換。proto8 的 `{"$env"}`、`{"$ref"}` 之後加進 `aos-inst`，格式不動。**他指的若就是 proto8 那套，要他說一聲** | 活著的規範只有這一套 |
| 728 `use` 預設 | `aos-inst`。proto8 的 aos-exec 是認入口、不讀 stdin；proto9 的 `aos exec` 又是基礎操作，再用這名字是第三個意思 | |
| 728 `use` 自訂 | 相對路徑從那份檔所在的夾算。`"use": "$AOS_SPEC/check"` 讓 spec 帶自己的 runner，元素的樣子由它定 | later.md |
| 728 四處順序 | 先無點的，同類裡先夾。他那句也能讀成先兩個夾；全部都要過，順序只決定先報哪條 | `/etc/*.d` |

## 4. v1 的去向

| v1 | 去哪 |
|---|---|
| `calls` 的 usage、help、args | X 自己的 `help`（規範本來就要求）。要單一份，就在 spec 夾放 `help.txt`（`help` 的行格式），程式印它，require 比它 |
| stdin／stdout 型別、`changes`、`needs` | 規範頁的散文 |
| `cost` | `.cost`，本來就有 |
| `aos call` 先看宣告選側 | 看檔（現成的後備）；兩側都答照舊退 2 |
| `aos help` 在 X 沒跑時從宣告印 | 退場 |
| include | 一條跑 `--check` 的 require |
| `at` | 換物件：`--check $AOS_OBJ/llm aos-spec/proc/hook`。面向夾有開 `.sock` 才行，沒開就把字寫死在 argv |
| `--claims`、`clash`、`unresolved`、鍵首字規則、照 `AOS_MTPP` 找 | 退場 |
| `from`、`version`、`spec`、`"decl": 1` | 變成不認得的 key，寫了不礙事；版號在夾名 |
| timer 的 70 條 | 形狀 8 條變成幾條 require；散文 49 條照留；「最多晚 1 秒」這類進 `S/test/` 或測試 |
| 讀取庫與命令（1313 行） | 換成檢查器與 `aos-inst` 兩支小程式 |

過渡時一份 decl.json 可以同時帶 `calls` 與 `requires`：兩邊都忽略不認得的 key。活樹的 `X/.decl/` 現在是 v1 檔（沒有 `requires`），照他的規則是「不符合」，要先停掉寫入端。

## 5. 留給他的一題

**v1 的 `calls` 整個退，還是另放一檔？**

- A 整個退（我傾向）。`aos call` 只看檔，`aos help` 對沒在跑的不再印，timer 的 usage 改讀 `help.txt`。12-19 剛做的「從宣告選側、印說明」要拆；decl 規範 6 頁我估剩 1 頁。
- B 另放 `calls.json`（v1 去掉 include）。那些功能都留，但兩種檔並存，「不需要這麼麻煩」只做到一半。

## 6. 第一步

拿 timer 在 `~/aos/scratch/` 試，跟 12-19 同一個對象：

1. 寫新格式的 timer decl.json，5 條左右。
2. 檢查器與 `aos-inst` 各寫成一支小腳本，先不進 `aos`。
3. 對三個東西跑：帶 timer 的 agent（該過）、一個 kernel（該不過）、停掉的 agent（該看到 127 或 126）。
4. 記下：decl.json 幾 byte（現在 2107）、8 條形狀規則蓋到幾條、跑一次多久。
