怎麼把工具包裡的工具加給一隻 agent、裝進 $AOS_HOME 後在哪；從 tool/README 拆出來，內容逐字。

# proto9/tool：怎麼加進一隻 agent

← [proto9/tool](../README.md)

## 怎麼加進一隻 agent

兩種都行（agent 第17條、agent・原始碼第4條）：

```sh
aos req X agent tools add "$(realpath proto9/tool/base/now)"     # 跑著的 agent，一支一支加（只收絕對路徑）
ln -s /…/tool/base/now S/agent/tools/now                         # 寫進原始碼夾，起來就有
```

裝進 `$AOS_HOME` 時（安裝佈局第3、5條）：`base/` → `$AOS_HOME/tool/base/`、`lib/aostool/` → `$AOS_HOME/lib/aostool/`。工具會往上找到 `$AOS_HOME/lib/aostool/`，搬到哪都不用改程式。
