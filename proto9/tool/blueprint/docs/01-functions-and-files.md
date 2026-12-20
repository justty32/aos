藍圖裡用的四個函式（`blueprint`、`proc`、`src`、`ref`）與這一夾各檔做什麼。

← [README](../README.md)

## 藍圖裡的四個函式（`aos_blueprint.py`）

| 函式 | 做什麼 |
|---|---|
| `blueprint({id: proc(…)})` | 整棵樹，一個檔叫一次 |
| `proc(target, cwd=, env=, env_set=, ext_add=, ext_rm=, procs=)` | 一隻：`kernel exec`，再 `ext add`／`ext rm`；`procs` 是它底下的 |
| `src(name, base, system=, llm=, tools_add=, tools_rm=, hooks_add=, hooks_rm=, ext_add=, ext_rm=)` | 自己的原始碼夾：從 `base` 複製到 `<--src>/<name>`，改給的那幾樣 |
| `ref('work/llm')` | 指樹裡另一隻的根，建的時候換成真路徑；只用在 `env_set` |

- 路徑寫絕對的，或 `$AOS_HOME/` 開頭（建的時候換成那個值）。`cwd` 尾巴的 `/` 會去掉（`/a/b/` 與 `/a/b` 當同一個夾）。
- `env` 只寫名字，值從跑 `build` 的殼拿，藍圖裡不放金鑰；`env_set` 是寫死在藍圖裡的值。
- `ext_add`／`ext_rm` 是「哪一級 → 名字」：`'.'` 是 X 那一級（`X ext add`），`'agent'` 是 `X agent ext add`；`src()` 裡改的是那一級的 `meta.json`。
- 出廠三份藍圖在 [proto9/blueprints/example/](../../blueprints/example/)：`minimal.py`（一個 kernel、一隻 eca-claude）、`team.py`（一個工作夾一隊，含一個 `src()`）、`llm-kernel.py`（llm kernel 加用它的兩隻 fsm）。最上面幾行是每台不同的，先改。

## 檔

| 檔 | 做什麼 |
|---|---|
| `aos-blueprint` | 入口：show、build、read |
| `aos_blueprint.py` | 藍圖用的字（`blueprint`、`proc`、`src`、`ref`）與載入一個藍圖檔 |
| `aos_blueprint_run.py` | 看、檢查、建 |
| `aos_blueprint_src.py` | 做自己的原始碼夾、跟已經在的比 |
| `aos_blueprint_read.py` | 讀回 |

只用 Python 標準庫。
