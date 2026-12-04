# proto8 討論紀錄：2026-12-04

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [aos底下與元表-1204](aos底下與元表-1204.md) | 早（公司）：使用者想法五段，只記原話：物件分兩種（純 aos 的介面直接在物件上，如 `xxx/yyy/procs_ctl`；普通資料夾在 `.aos/` 放偏移量 setting，類比 C++ vtable）；物件＝Lua table、`.aos`＝元表、`.aos/.meta`＝Lua 元表行為；循址→樹→基礎操作→介面（描述子樹佈局）→宣稱與信任；aos＝akatosh 操作系統，主要概念 aos proc（ctl／state）與 aos kernel（namespace）；agent 介面＝pseudo code 暴露給 aoslua 的介面。**裁定**：`.aos/decl` 當成 meta 宣告檔（像 LuaLS `---@meta`、C 的 .h），細節後續再設計 |
