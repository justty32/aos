這份是請求規範的支線「根基的頂層怎麼擺」：根基頂層建議只放哪些名字，其他的放進各領域的夾；檢查的程式叫 aos-layout-check。

# req：根基的頂層怎麼擺

← [req](readme.md)

根基見主線「請求是什麼」，下面的 X 是根基；metatable、`.aosm` 見 aos規範/base，`.iface` 見 aos規範/base/iface。

## 根基的頂層建議包好

根基 X 底下的頂層（`X/<名字>`）建議只放這幾樣：

- 請求格式自己的：`.sock`、`.in`、`.out`。
- 基礎操作的 metatable 檔（見 aos規範/base 的「檔名與找法」）。
- `.aosm`（aos規範/base）與 `.iface`（aos規範/base/iface）。
- aos規範/proc 的：`state`、`log`、`src`。

其他領域的東西建議放在 `X/<領域>/` 底下。

這條是建議。各領域的規範可以規定得比這條嚴（例如寫明自己的東西都放在 `X/<領域>/` 底下），那就照那個領域的規範。

檢查一個根基有沒有包好的程式叫 aos-layout-check。不照這條擺的，aos-layout-check 只提醒，不算錯。

## 細項

### 根基的頂層建議包好

- aos規範/proc 的還包括 `status`（`state` 的別名），與它的子指令 `ctl`、`cwd` 擺成檔或夾時。
- `X/<領域>.sock`、`X/<領域>.in`、`X/<領域>.out` 是 `X/<領域>/.sock` 等的另一種寫法（見主線「發請求的兩種方式」的「另一種寫法」），算在 `X/<領域>/` 裡。
