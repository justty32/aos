用 lua 表寫一個 aos 資料夾、再真的寫出來的小 lib：`aos.lua`（加兩個放在它旁邊的零件檔，純 lua，lua 5.1、5.4、5.5、luajit 都能跑）與命令列 `aos-lua`；能寫一般的夾、工具夾、agent 原始碼夾。

# proto9/tool/lualib：lua 表 → aos 資料夾

← [proto9/tool](../README.md)｜規範：[base](../../spec/base/readme.md)（`.aosm`、`.exec`）、[base/ext](../../spec/base/ext/main.md)「What to write in the source folder」（每一級預設的 meta.json）、[tooldef](../../spec/llm/tooldef/readme.md)、[agent 的原始碼夾](../../spec/agent/source.md)

12-12 線 alt-lua-1212 做的（使用者第 483、484 段：「資料夾可以用lua表述……我可以寫很多個程式，並給出各程式的權重，然後他可以幫我弄出相應的aos資料夾結構」「llm是混沌的，我就寫出多個確定性的軌跡」）。照權重挑軌跡的那一段（`a:track`、`pick`、`tracks_llm`、範例 `4-tracks.lua`）12-17 隨 `tracks-llm` 一起拿掉（使用者 12-15 裁 tracks 刪、12-17 promote-1217 第 11 題甲；看 git 歷史）。參考了 10-24 的 proto8 原型 `proto8/archive/langs/lua/`（那份產的是 proto8 的格式）。**還沒進安裝**（`proto9/install` 不帶它）。

## 夾裡有什麼

```
proto9/tool/lualib/
├── aos.lua        the module: local aos = require "aos"
├── aos_agent.lua  part of aos.lua: aos.tool, aos.agent, aos.runtime (aos.lua loads it from its own folder)
├── aos_build.lua  part of aos.lua: aos.build (same)
├── aos-lua        command line: runs a .lua file with require "aos" found; --show = dry run
└── examples/      1-minimal.lua, 2-tool.lua, 3-agent.lua
```

`aos.lua` 要用的兩個零件檔 `aos_agent.lua`、`aos_build.lua` 一定要跟它放同一夾（搬就三個一起搬；`require "aos"` 與 `aos-lua` 都從 `aos.lua` 自己的夾找它們，不看 `package.path`）。

產出的資料夾**執行時不需要 lua**：lua 只在寫夾的那一刻用。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言與「夾裡有什麼」，其餘各段逐字在 `docs/` 的分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-quickstart](docs/01-quickstart.md) | 五分鐘上手與例一、二、三 |
| [docs/02-functions](docs/02-functions.md) | 每個函式 |
| [docs/03-exec-rules](docs/03-exec-rules.md) | `.exec` 的幾種寫法、規則、還沒做的 |
