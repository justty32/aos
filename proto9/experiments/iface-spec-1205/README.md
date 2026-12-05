# iface-spec-1205：介面表示規範的例子與實跑

條文在 [`spec/iface.md`](../../spec/iface.md)，使用者原話在 [介面表示規範-1205](../../../proto8/thinking/2026-12/05/介面表示規範-1205.md)，還沒回的小【擬】在 [open.md](open.md)。這夾只放能跑的東西，小原型，丟掉也不可惜。

- `meta.schema.json`：`.schema.json` 本身怎麼寫才合法（擴展版 2020-12 meta-schema）。
- `check.py`：先組裝（`$ref`、`$env` 交給 proto8 的 `aos-directive`，再疊 `$override`），再驗 meta-schema。0 合法，2 寫壞。
- `fits.py`：拿組好的介面去量一棵物件樹（fable 12-05 實驗檢查器的精簡抄本）。0 合，1 不合，2 用錯。
- `ex/iface/`：好例子（`kernel-a01` 這幾個 a01、a02 只是規範的例子，不是正式介面；正式的在 [iface-modules-1205](../iface-modules-1205/README.md)。定・12-05 第 67 段）；`ex/bad/`：壞例子（`ref-with-siblings`、`typo-key` 是故意回 0 的）。
- `run.sh`：全部跑一遍，物件樹臨時建在 `mktemp` 夾裡、跑完刪掉。結果在 `out.txt`。

怎麼跑（要 python3 的 `jsonschema`；`aos-directive` 從 repo 的 `proto8/bin` 找，先在 proto8 跑過 `install.py`）：

```
./run.sh > out.txt 2>&1
```
