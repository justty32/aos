這份是 req 規範的「根基的頂層怎麼擺」支線：根基的頂層該放哪些名字，其餘的東西都放各領域自己的夾裡；檢查的程式叫 aos-layout-check。

# req：根基的頂層怎麼擺

← [req](readme.md)

根基見主線的「請求是什麼」；下面 X 是根基。metatable、`.aosm` 和 `.cost` 見 aos規範/base。

## 根基的頂層建議包好

根基 X 的頂層（`X/<name>`）只該放這些：

- 請求格式自己的名字：`.sock`、`.in`、`.out`。
- 基礎操作的 metatable 檔（見 aos規範/base 的「檔名與找法」）。
- `.aosm` 和 `.cost`（aos規範/base）。
- aos規範/proc 的名字：`state`、`log`、`src`。

其他領域的東西，該放在 `X/<domain>/` 底下。

這條只是建議。某個領域的規範可以比這條更嚴（例如規定它所有的東西都放在 `X/<domain>/` 底下）；這時就照那個領域的規範。

檢查根基有沒有包好的程式叫 aos-layout-check。遇到不照這條擺的，aos-layout-check 只給提示，不算錯誤。

## 細項

### 根基的頂層建議包好

- aos規範/proc 的名字還包括 `status`（`state` 的別名），以及 proc 的子命令 `ctl` 和 `cwd`（當它們擺成檔或夾的時候）。
- `X/<domain>.sock`、`X/<domain>.in`、`X/<domain>.out` 是 `X/<domain>/.sock` 等的另一種寫法（見主線「發請求的兩種方式」下的「另一種寫法」），算在 `X/<domain>/` 裡面。
