藍圖：這一夾只放藍圖（把一棵樹寫成一支 Python 短腳本），出廠三份在 `example/`；看、建、讀回藍圖的工具在 `proto9/tool/blueprint/`；不裝。

# proto9/blueprints：藍圖

← [proto9](../README.md)｜工具：[proto9/tool/blueprint](../tool/blueprint/README.md)（`aos-blueprint`、藍圖裡 import 的 `aos_blueprint.py`；四個函式的說明在 [docs/01](../tool/blueprint/docs/01-functions-and-files.md)）

使用者 12-17：「~/repo/aos/proto9/blueprints底下的實作，應該是放在tool/blueprint，而proto9/blueprints/example才是他應該有的內容。」

## 這裡有什麼

| 檔 | 是什麼 |
|---|---|
| [example/minimal.py](example/minimal.py) | 一個 kernel、一隻 eca-claude |
| [example/team.py](example/team.py) | 一個工作夾一隊：一隻 eca 當窗口（帶 kernel）、兩隻 fsm，其中一隻用自己的原始碼夾（`src()`） |
| [example/llm-kernel.py](example/llm-kernel.py) | 一個 llm kernel，加用它的兩隻 fsm |

每份最上面幾行是每台不同的（工作夾），先改。

## 怎麼用

```sh
proto9/tool/blueprint/aos-blueprint show  proto9/blueprints/example/team.py ~/aos/run/root --src /data/src   # 只印會做什麼
proto9/tool/blueprint/aos-blueprint build proto9/blueprints/example/team.py ~/aos/run/root --src /data/src   # 先整份檢查，再只補缺的
```

藍圖裡的 `from aos_blueprint import …` 不用管路徑：`aos-blueprint` 跑藍圖時自己把它所在的夾加進去，所以藍圖檔放哪都可以，不能直接用 `python3` 跑。
