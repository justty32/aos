怎麼把工具包裡的工具加給一隻 agent、aos_call 為什麼不預設給、裝進 $AOS_HOME 後在哪；從 tool/README 拆出來，內容逐字。

# proto9/tool：怎麼加進一隻 agent

← [proto9/tool](../README.md)

## 怎麼加進一隻 agent

兩種都行（agent 第17條、agent・原始碼第4條）：

```sh
aos req X agent tools add "$(realpath proto9/tool/base/now)"     # 跑著的 agent，一支一支加（只收絕對路徑）
ln -s /…/tool/base/now S/agent/tools/now                         # 寫進原始碼夾，起來就有
```

`aos_decl` 已連進 eca-claude、fsm-image、fsm-text 三個原始碼夾（跟讀檔那幾支一起）。`aos_call` 沒連進任何原始碼夾，因為它不是「只叫宣告過的東西」那麼窄：`object` 不限路徑；`aos decl` 把每個工具夾的 `tooldef.json` 讀成一條 exec，所以它叫得到這隻 agent 沒被給的工具（`write_file`…）；寫一份 meta.json 的 "mapping" 指到 `/bin/sh` 再配一份 `.decl` 就能跑任何指令；替 agent 加 hook 再 emit 也一樣。**給一隻 agent `aos_call`，等於把這個帳號在整棵樹與這台機器上能跑的一切交給它**：只給信得過的 agent，或在它前面用 `before_tool` 的 `-b` hook 擺白名單（hook 非 0 退出就擋下、stdout 是理由；規範 agent 的 hook-tool.md「Block command-running tools in before_tool」，用法見 handbook `hook.md` 的 hook add）。要給一隻 agent 時照上面兩種擇一：`aos req X agent tools add "$AOS_HOME/tool/base/aos_call"`（跑著的）或 `ln -s ../../../../tool/base/aos_call S/agent/tools/aos_call`（寫進原始碼夾）。

裝進 `$AOS_HOME` 時（安裝佈局第3、5條）：`base/` → `$AOS_HOME/tool/base/`、`lib/aostool/` → `$AOS_HOME/lib/aostool/`。工具會往上找到 `$AOS_HOME/lib/aostool/`，搬到哪都不用改程式。
