藍圖：這一夾只放藍圖（把一棵樹寫成一支 Python 短腳本），出廠三份在 `example/`；看、建、讀回藍圖的工具在 `proto9/tool/blueprint/`；不裝。

# proto9/blueprints：藍圖

← [proto9](../README.md)｜工具：[proto9/tool/blueprint](../tool/blueprint/README.md)（`aos-blueprint`、藍圖裡 import 的 `aos_blueprint.py`；五個函式的說明在 [docs/01](../tool/blueprint/docs/01-functions-and-files.md)）

使用者 12-17：「~/repo/aos/proto9/blueprints底下的實作，應該是放在tool/blueprint，而proto9/blueprints/example才是他應該有的內容。」

## 這裡有什麼

| 檔 | 是什麼 |
|---|---|
| [example/minimal.py](example/minimal.py) | 一個 kernel、一隻 eca-claude |
| [example/team.py](example/team.py) | 一個工作夾一隊：一隻 eca 當窗口（帶 kernel）、兩隻 fsm，其中一隻用自己的原始碼夾（`src()`）、帶一個目標（`goal=`）；另一隻起來後收到窗口 `main` 寄的一封信（`mail=`） |
| [example/llm-kernel.py](example/llm-kernel.py) | 一個 llm kernel，加用它的兩隻 fsm。照出廠的樣子起得來但答不出話（`src/llm` 只有 `fake`），先換上自己的 llm 夾 |

三份都從 `var('work')` 拿工作夾（要在的夾）：跑的時候給 `--var work=<夾>`，不用改檔。

## 怎麼用

```sh
proto9/tool/blueprint/aos-blueprint show    proto9/blueprints/example/team.py ~/aos/run/root --src /data/src --var work=$HOME/repo/x   # 只印會做什麼
proto9/tool/blueprint/aos-blueprint build   proto9/blueprints/example/team.py ~/aos/run/root --src /data/src --var work=$HOME/repo/x   # 先整份檢查，再只補缺的
proto9/tool/blueprint/aos-blueprint destroy proto9/blueprints/example/team.py ~/aos/run/root --src /data/src --var work=$HOME/repo/x   # 拿掉它建的（只拿空的、是藍圖的那幾隻）
```

- `--var work=` 的值照字面用，要寫絕對路徑（`~` 不會被換）；`minimal.py` 與 `llm-kernel.py` 沒有 `--src`（沒有 `src()`）可省。
- `team.py`：`chore` 起來後收一次 `agent goal set`；`notes` 起來後收一封 `main` 寄的信（`main` 是同一份藍圖在前面起的 eca，信從它的 `agent mail send` 出去；它答不出就停在那一步、退 1）。目標與信各只在這一次 `build` 起那隻的時候送；那隻本來就在，就不送。
- `team.py` 的 `chore`、`notes` 要殼裡有 `AOS_LLM_KERNEL`、`main` 要 `CLAUDE_CONFIG_DIR`（檢查會說）。

藍圖裡的 `from aos_blueprint import …` 不用管路徑：`aos-blueprint` 跑藍圖時自己把它所在的夾加進去，所以藍圖檔放哪都可以，不能直接用 `python3` 跑。
