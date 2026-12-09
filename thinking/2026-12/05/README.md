# proto8 討論紀錄：2026-12-05

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [介面表示規範-1205](介面表示規範-1205.md) | 早（家機→手機）：使用者要寫規範「介面該用什麼方式表示」，原話第 1～16 段。**裁定**：介面是檔案系統的樹，只取資料夾／檔案、drwx、擁有者、群組；末端檔案先 x 後 r（直接執行不經 sh）、第一行一行 JSON；`.aif` 退休；`.aos/table` 改 `.aos/name`，`owner`、`group` 可以；`X/.aos/kernel`、`.aos/proc` 先不管；預設必須有、JSON Schema 只作補充，`.aos` 名字照抄 JSON Schema、`format` 照舊；第四版 `<名>.json` 退休、JSON 寫介面一律 `.schema.json`（沒寫 `all_required`＝可有可無）；要有自己的擴展版 JSON Schema 規範與 meta-schema；`$ref`／`$override` 照 proto8 指示詞體系；第 16 段：輕量 JS／TS VM 也可以代替 Lua；給他看的頁已重發。第 17～69 段（手機）：規範初稿、原型第五版、kernel／proc／agent 九塊模組介面（demo→測試版→正式版→DLC）與 proto9/py 實作起步、各批小【擬】逐批照推薦收下；第 51 段檢查介面可選 `run`（執不執行葉子）與 `wait`（等幾秒）、owner／group 不寫就不管；第 61～62 段 12-04 舊題大多算被取代、add 進來的 kernel 被 kill 只殺那一支；第 63～69 段 **裁定** obey＝一組開關各自勾（`stop`、`kill`、`tree`），add 時寫在指令後面由 kernel 自己記、沒寫＝只有 `kill`，kernel 自己起的可寫、沒寫＝三樣全開，勾 `tree` 的非 kernel 要交 cgroup、勾 `stop` 先收字不做事；介面檔自己的權限只算 x、其他要求寫第一行；空的那層要求是資料夾；`.aos/` 不認得的名字照舊不出聲；規範例子 `a01` 標明只是例子；JS／TS VM 只記著、現在不選；fable 兩輪重審的 12 題全照推薦；obey 條文收進 `proto9/spec/obey.md`、已在 `proto9/py/aos-kernel` 實作；`kernel-a02/.aos/mode` 已刪；手機頁已更新。第 70～72 段（傍晚，經頂層轉）：試玩組 try-1205 的 DLC 三塊都上（**定**）；fsm agent 選甲＝一支超輕量的普通 proc 照表跑、不一直寫檔、外接的都對上介面（**定**）；fsm 改由 fable 重新規劃（KISS、從 aos 體系長出來、超級輕量）；第 72 段 fsm agent 的 `state` 起來時寫一次、在哪一格用 `ctl state` 問（甲，**定**），教學頁弄好後放桌面。**還開著**：kernel／proc 舊擬 25＋6 條等重寫；根節點訊息仍寫 `.`；`cpp/aos-procfs` 與草稿幾行還是 11-26 舊 obey 說法 |
| [第一行-1205](第一行-1205.md) | fable 擬（全【擬】）：第一行＝這個檔案的 `.aos`，同一套名字三種擺法（資料夾 `.aos/`、檔案第一行、JSON 介面的 `.aos` 物件）；格式名就是介面名；邊緣狀況與 13 個檔的小實驗；小【擬】（`.aif` 退休等）未回 |
| [JSON-Schema對到aos-1205](JSON-Schema對到aos-1205.md) | fable 擬（全【擬】）：JSON Schema 關鍵字逐一對到 `.aos/`（`optional`、`ref`、`additionalProperties`、`anyOf`…，管值的丟到葉子正文）；來回轉小實驗；小【擬】九條未回 |
| [JSON-Schema介面-1205](JSON-Schema介面-1205.md) | fable 擬（全【擬】）：一個 `.schema.json` 當介面，補充 key 收進 `".aos"`，`$ref` 寫介面名；python jsonschema 直接可用、自己補約 30 行；小【擬】六條未回 |
| [fsm-agent規劃-1205](fsm-agent規劃-1205.md) | fable 擬（多為【擬】）：proto9 fsm agent 重新規劃——一支約 170 行的普通 proc，記憶只有「在哪一格＋整段對話」，照 proto8 格式的 `fsm.json` 走；每格是 `aos-call` 叫得動的外部程式（對話 stdin 進、stdout 出、結束碼選下一格），只有 `wait` 內建；跑的時候 0 寫檔、閒著 0 喚醒；外接各樣對上現成介面模組、不用改模組；附施工單。**未決**：`state` 檔還要不要每換格重寫（推薦不重寫、改用 `ctl state` 問） |
| [介面改可執行檔-盤點-1205](介面改可執行檔-盤點-1205.md) | 盤點＋動手（線 iface-exec-1205）：照第 73～75 段（三題都甲）把介面改成可執行檔——新增 proto9/py/schema-check（check.py＋fits.py 合一、跳過第一行 #!、只看物件不開檔不執行、有 jsonschema 用它沒有用內建小驗證器）；iface-modules-1205 的 12 塊與 try-1205 的 2 塊改成「第一行 #! 指向 schema-check＋純 JSON」、755、檔名不帶副檔名【擬】；測試全過（schema-check 33、iface-modules 51、try fake 81、py 93），答案跟 aos-fits 一字不差；spec/iface.md 改寫、資料夾寫法縮成一段；第 7 節列【擬】9 條與過期說明頁（try.html、iface-writing） |
