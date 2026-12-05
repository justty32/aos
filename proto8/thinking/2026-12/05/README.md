# proto8 討論紀錄：2026-12-05

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [介面表示規範-1205](介面表示規範-1205.md) | 早（家機→手機）：使用者要寫規範「介面該用什麼方式表示」，原話第 1～16 段。**裁定**：介面是檔案系統的樹，只取資料夾／檔案、drwx、擁有者、群組；末端檔案先 x 後 r（直接執行不經 sh）、第一行一行 JSON；`.aif` 退休；`.aos/table` 改 `.aos/name`，`owner`、`group` 可以；`X/.aos/kernel`、`.aos/proc` 先不管；預設必須有、JSON Schema 只作補充，`.aos` 名字照抄 JSON Schema、`format` 照舊；第四版 `<名>.json` 退休、JSON 寫介面一律 `.schema.json`（沒寫 `all_required`＝可有可無）；要有自己的擴展版 JSON Schema 規範與 meta-schema；`$ref`／`$override` 照 proto8 指示詞體系；第 16 段：輕量 JS／TS VM 也可以代替 Lua；給他看的頁已重發 |
| [第一行-1205](第一行-1205.md) | fable 擬（全【擬】）：第一行＝這個檔案的 `.aos`，同一套名字三種擺法（資料夾 `.aos/`、檔案第一行、JSON 介面的 `.aos` 物件）；格式名就是介面名；邊緣狀況與 13 個檔的小實驗；小【擬】（`.aif` 退休等）未回 |
| [JSON-Schema對到aos-1205](JSON-Schema對到aos-1205.md) | fable 擬（全【擬】）：JSON Schema 關鍵字逐一對到 `.aos/`（`optional`、`ref`、`additionalProperties`、`anyOf`…，管值的丟到葉子正文）；來回轉小實驗；小【擬】九條未回 |
| [JSON-Schema介面-1205](JSON-Schema介面-1205.md) | fable 擬（全【擬】）：一個 `.schema.json` 當介面，補充 key 收進 `".aos"`，`$ref` 寫介面名；python jsonschema 直接可用、自己補約 30 行；小【擬】六條未回 |
