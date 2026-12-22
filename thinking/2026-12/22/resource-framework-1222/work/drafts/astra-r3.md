合併稿有五處需要修正，尚不能 sign。

- **必改 §2 `design-r3.md:40`**：`null` 一律傳播與 compare、scalar、convert 的成功回傳格式衝突。限定傳播規則於 kind 算術；判斷或換算缺必要欄位時回 `missing`，列出路徑。
- **必改 §2 `design-r3.md:44`**：未定義 label 不同時的結果。明定 compare 回 `incomparable`；add/sub/merge 不得合併異 model 或異幣別，明定失敗理由。
- **必改 §§4、10 `design-r3.md:72`**：`diff(type, earlier, later)` 只接受 descriptor，無法使用覆寫 `.sub` 的程式。保留純函式，另讓已綁定的 ops 提供 diff helper，先驗連續性再呼叫其 sub。
- **必改 §§5、10 `design-r3.md:89`**：無 `to` 項且無 `.convert` 時，`no_conversion` 與 `unsupported` 衝突。明定先查目標，未宣告即 `no_conversion`，exception 保留 `from/to`。
- **必改 §7 `design-r3.md:121`**：文字說五個 timing key 均直接映射 type → value，但範例的 `event` 多一層。明定 `event` 為 event name → type → value，其餘四項才直接映射。
