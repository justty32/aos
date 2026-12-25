藍圖裡用的五個函式（`blueprint`、`proc`、`src`、`ref`、`var`）與這一夾各檔做什麼。

← [README](../README.md)

## 藍圖裡的五個函式（`aos_blueprint.py`）

| 函式 | 做什麼 |
|---|---|
| `blueprint({id: proc(…)})` | 整棵樹，一個檔叫一次 |
| `proc(target, cwd=, env=, env_set=, ext_add=, ext_rm=, procs=, mail=, goal=, ns=, log=, args=)` | 一隻：`kernel exec`（`ns`、`log`、`args` 見下），再 `ext add`／`ext rm`，再 `goal`、`mail`；`procs` 是它底下的 |
| `src(name, base, system=, llm=, tools_add=, tools_rm=, hooks_add=, hooks_rm=, ext_add=, ext_rm=, timers=)` | 自己的原始碼夾：從 `base` 複製到 `<--src>/<name>`，改給的那幾樣；拿掉或換掉一個 hook 時，旁邊給它的 `<name>.json`（時限與參數）一起拿掉 |
| `ref('work/llm')` | 指樹裡另一隻的根，建的時候換成真路徑；用在 `env_set` 的值與信的 `from` |
| `var('work')` | `--var work=<值>` 的值（一個 str，照字面）；只在載入藍圖檔時能叫；沒給就是藍圖的錯 |

- 路徑寫絕對的，或 `$AOS_HOME/` 開頭（建的時候換成那個值）。`cwd` 尾巴的 `/` 會去掉（`/a/b/` 與 `/a/b` 當同一個夾）。
- `env` 只寫名字，值從跑 `build` 的殼拿，藍圖裡不放金鑰；`env_set` 是寫死在藍圖裡的值。
- `ext_add`／`ext_rm` 是「哪一級 → 名字」：`'.'` 是 X 那一級（`X ext add`），`'agent'` 是 `X agent ext add`；`src()` 裡改的是那一級的 `meta.json`。
- `var` 的值要給：`--var 名字=值`（見 README）。藍圖讀了沒給、給了沒讀，載入就退 2。同一個名字讀幾次都行。
- 出廠三份藍圖在 [proto9/blueprints/example/](../../blueprints/example/)：`minimal.py`（一個 kernel、一隻 eca-claude）、`team.py`（一個工作夾一隊，含一個 `src()`、一個 `goal=`、一封信）、`llm-kernel.py`（llm kernel 加用它的兩隻 fsm）。三份的工作夾都是 `var('work')`。

## `proc(mail=, goal=)`：起來就有事做

- `goal='文字'`：那隻起來後送一次 `X agent goal set`（文字走 stdin）。那隻的 agent 要帶 `goal` 這個擴充：原始碼夾的 `meta.json` 有，或這隻的 `ext_add={'agent': ['goal']}`（`src()` 的也算）；沒有就檢查不過。`goal` 又在 `ext_rm` 的 `'agent'` 裡，叫 `proc` 當場就錯。
- `mail=[{'from': 路徑或 ref(), 'title': 一行, 'text': 內文, 'topic': 一行}]`：寄給這隻的信，由 `from` 那個 agent 送（`aos req <from> agent mail send --to <這隻>`）。`from`、`title` 必填；`from` 是絕對路徑（例如呼叫的人自己的根）或 `ref()`；`title` 與 `topic` 一行、不含 TAB 與控制字元，`topic` 至多 80 字；`title` 開頭可以是 `-`（走 `--` 之後）。信一到，收信的 agent 被通知而起來；它的回報（`mail send --re N`）回到 `from`。
- `from` 是路徑時，建之前先問它 `agent status`，答不出就不建；是 `ref()` 時，它得是前面已起的、target 有 `agent/` 的那一隻。

## `proc(ns=, log=, args=)`：關起來、留 log、給參數

- `ns=[清單檔, …]`：照寫的順序變成 `kernel exec` 的 `--ns`（清單的格式與合併照 spec 的 `proc/ns`）。每個是絕對路徑或 `$AOS_HOME/` 開頭，絕對的會正規化（`/a//b` 當 `/a/b`）；要給 list（單一字串是錯），同一個檔寫兩次是錯。建之前檢查每個都是一般檔案。預設 `()`：不帶。
- `log='log.txt'`：`--log`，那隻的 stdout、stderr 寫到它實例最上層的這個檔。只收一個檔名：不含 `/`、換行、NUL，不是空字串、`.`、`..`，不以 `-` 開頭。預設 `None`：不寫。
- 寫錯在叫 `proc` 那一行就錯（退 2）。送出的順序：`--cwd`、`--log`、各個 `--ns`、各個 `--env`、target。
- `args=['a', '-b']`：target 的參數，有給時最後是 `-- target 參數…`。要 list 或 tuple，每個是不含 NUL 的字串。預設 `()`：不帶。

```python
# /data/box.json：{"fs":{"rest":"hidden","ro":["sys","<AOS_HOME 的路徑>"]}}
blueprint({'w': proc('$AOS_HOME/src/human', ns=['/data/box.json'], log='log.txt')})
```

限度：

- `args` 寫在藍圖裡、`ls -j` 也列得出，不放金鑰。
- kernel 的共用清單 `K/kernel/ns.json` 藍圖不描述：比對時不算不一樣，`read` 只用一行註解提到。
- 清單檔要放在那隻寫不到的地方（它的 `rw` 路徑、cwd 都不行），否則 kernel 拒絕起它；藍圖的檢查不看這個。

## `src(timers=)`：原始碼夾帶鬧鐘

`timers={名字: {'run': 字串或字串清單, 'every'|'after'|'at': 字串, 'missed': 'once'|'skip', 'timeout': 秒, 'stdin': 字串}}`，整份寫成 `<--src>/<name>/agent/timer/timers.json`（取代 base 的；不給就照 base；`{}` 寫一份空的）。每隻 agent 起來時照它排鬧鐘。`run` 與 `every`、`after`、`at` 其中一個必填（`at` 可跟 `every` 一起）；`every`、`after` 是整數秒或加 `s m h d`（`90`、`10m`），`at` 是 `09:00` 或 ISO 8601、不含空白；名字只有英數與 `_ -`。鍵與值的寫法照 spec 的 `agent/timer/main-detail.md`「Timers from the source」。base 要有 `agent/`。

## 檔

| 檔 | 做什麼 |
|---|---|
| `aos-blueprint` | 入口：show、build、destroy、read；`--src`、`--var`、`--start`、`--skip-stopped`、`--force` 左到右讀 |
| `aos_blueprint.py` | 藍圖用的字（`blueprint`、`proc`、`src`、`ref`、`var`）、信與鬧鐘的檢查、載入一個藍圖檔 |
| `aos_blueprint_run.py` | 看、檢查、建、送目標與信 |
| `aos_blueprint_changed.py` | 問跑著的樹：叫 `aos`、`kernel ls -j`、各級 `ext`，以及一隻 agent 起來後被改了什麼（只問、只取名字） |
| `aos_blueprint_diff.py` | 已經在的 proc 跟藍圖哪裡不一樣（`build`、`destroy`、`read` 共用） |
| `aos_blueprint_destroy.py` | 拿掉 |
| `aos_blueprint_src.py` | 做自己的原始碼夾、跟已經在的比、寫 `timers.json` |
| `aos_blueprint_read.py` | 讀回 |

只用 Python 標準庫。
