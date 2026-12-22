怎麼把工具包裡的工具加給一隻 agent、裝進 $AOS_HOME 後在哪；從 tool/README 拆出來，內容逐字。

# proto9/tool：怎麼加進一隻 agent

← [proto9/tool](../README.md)

## 怎麼加進一隻 agent

兩種都行（agent 第17條、agent・原始碼第4條）：

```sh
aos req X agent tools add "$(realpath proto9/tool/base/now)"     # 跑著的 agent，一支一支加（只收絕對路徑）
cp $AOS_HOME/src/eca-claude/agent/tools/now S/agent/tools/       # 寫進原始碼夾，起來就有：抄出廠夾裡的小程式
```

寫進原始碼夾不用連結（連到安裝的絕對連結，安裝一搬就斷）。那支 `now` 是一支小 sh 程式，讀執行當下的 `AOS_HOME`；自己寫就是這四行（別的工具把 `now` 換成夾名）：

```sh
#!/bin/sh
: "${AOS_HOME:?is not set: export AOS_HOME=<the aos install> and run again}"
[ "$1" = tooldef ] && exec cat "$AOS_HOME/tool/base/now/tooldef.json"
exec "$AOS_HOME/tool/base/now/.exec" "$@"
```

裝進 `$AOS_HOME` 時（安裝佈局第3、5條）：`base/` → `$AOS_HOME/tool/base/`、`lib/aos_tool/` → `$AOS_HOME/lib/aos_tool/`。工具會往上找到 `$AOS_HOME/lib/aos_tool/`，搬到哪都不用改程式。
