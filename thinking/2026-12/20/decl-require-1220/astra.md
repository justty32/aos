這份是 astra 對第 727、728 段的提案：讓 spec 出題，拿任一物件來跑，另留一張不用跑就能讀的呼叫表。

**`aos decl --check X --spec Y` 只問「X 這次過不過 Y？」** 不先問 X 認不認 Y，不執行 X 自報的檢查。Y 的每份檔、每條指令都過才符合。這像 C++ concept 的滿足條件，但指令真的會跑。單看 X 的檔案，不可能列完世上它會通過的所有 Y。

## 一份能跑的題目

例如 Y 是「能回答根層 help 和 state」的規範夾。X 可以是完全沒寫 `.decl` 的行程。

```json
{
  "_note": "Only checks exit status.",
  "use": "aos-exec",
  "envs": {"WORD": "help"},
  "requires": [
    ["aos", "req", {"$env":"AOS_OBJ"}, {"$env":"WORD"}],
    {"envs":{"WORD":["sta","te"]}, "timeout_ms":2000,
     "argv":["aos", "req", {"$env":"AOS_OBJ"}, {"$env":"WORD"}]}
  ]
}
```

- 頂層是物件。必填 `requires` 陣列。明寫 `[]` 是不設條件（邏輯 AND 的單位元）；漏寫、拼錯、只剩 v1 `calls` 都不是。選填 `envs` 是名字到字串的表，`use` 是一個非空程式名或路徑。其他鍵不管。
- 每條是非空 argv 或 proto8 inst 物件，後者必有非空 argv。其餘欄照 `proto8/cpp/aos-exec/docs/03-環境變數.md` 的 inst 表；流的值是檔名，不是預期內容。要判輸出就叫一支小程式檢查並決定退出碼，不加比對欄。
- 看位置，不猜內容。該填字串值處都可填字串陣列，照 C 相鄰字串直接接，空格換行自己寫。`["a","b"]` 當一條是兩個字；在 argv 一格是 `ab`。不經 shell，要用管線才明寫 `sh -c`。

## 一次怎麼跑

1. X 是物件，Y 才是原話四處查找的根；要自己考自己就明給同一路徑。Y 可給路徑或沿用 `aos-spec/…` 查找（`AOS_IFACE_DEFS` 在安裝的 `iface/` 之前）。不把舊 `--check X [words…]` 的尾巴偷偷解成可執行的 spec。
2. 先分有無點，再分夾檔：`Y/decl/` → `Y/decl.json` → `Y/.decl/` → `Y/.decl.json`。沒有的略過，有的全算，不覆蓋、不去重。夾只取直下一層，凡以 `.json` 結尾都算，含點檔，按檔名字節序。找不到任何一份不能算過。讀不到、壞 JSON、格式錯都記不符合，不把壞檔當空檔。
3. 每檔獨立，每條重來。給 `AOS_OBJ`＝X、`AOS_SPEC`＝Y，都是絕對路徑、不解連結；分檔 `Y/decl/a.json` 仍用 Y，移檔不會改查找規範附件的位置。疊該檔 `envs`，再疊本條 inst 的 `envs`。逐層取值，同層只看上一層，最後才解 argv。所以例中第二條問 `state`，第一條不受影響。
4. 每條另起一次 `use`。照 Unix `execvp`，不拆字；把解好的一條 JSON（保留陣列或物件形狀）加換行送 stdin，關寫端，等退出。`use` 拿到本條有效環境；預設程式把陣列當 `{"argv":…}`，執行並傳回結果。子命令預設沿用呼叫者 cwd，stdin 接 `/dev/null`，不拿送單的管子；沒另指定的輸出導向診斷端，不混進報表。
5. 預設選 **`aos-exec`**，但這是要補的單子入口。proto8 `aos-inst` 是庫；舊 `aos-exec` 要入口參數，stdin 留給入口（`docs/01-用法.md`），不能直接拿來接。proto9 `install/install-bin` 兩個都沒裝。建議預設用同版隨附程式，不從 PATH 碰運氣。
6. 全部依序做完，逐條列結果。壞檔不跑，照查下一檔。`use` 非零、找不到、被殺、送單失敗、逾時皆不過。連自訂 `use` 都要能收：外面照 Unix `timeout` 限整次送單到退出，預設每條 2 秒，明給 `timeout_ms` 就照給的（0 不限）；`timeout_cycles` 交 inst 計，另由呼叫者給整次檢查設牆鐘上限。逾時終止整群，過寬限再強殺。

例如第二條退 7，stdout 各欄用 TAB，位置從 0 算；stderr 留給原因，不印整份環境。

```text
ok	decl.json#/requires/0	exit 0
fail	decl.json#/requires/1	exit 7
summary	X	Y	1 passed, 1 failed
```

壞檔那行如 `fail    .decl/b.json    missing requires`。總退出碼全過 0、不符合 1、命令用錯 2。自訂 `use` 若只讀單就退 0，判定也照收；**選哪個判官是 Y 的責任**。

## 邊界怎麼定（brief §7）

**1、2：會動到誰。** 像 `make check`，明叫才跑，以呼叫者權限跑，不假裝唯讀或自動隔離。信任 Y、它引用的檔和它叫的程式才跑；寫入、花錢、清理都由出題者說清楚，動手試用暫存樹。查表、help、選側、啟動絕不順便跑。X 沒開，不替它開；要 `req` 的條目退 126／127 就是這次不符合，保留原碼，不另設「未知」。只查檔的題仍可過。

**6、7：覆蓋的是值。** `envs` 省略時只加兩個保留字，底下仍是 inst 繼承的環境；`envs_clear` 則拿掉繼承層，保留兩字及兩層明設值。蓋 `AOS_OBJ` 可改問子物件；蓋 `AOS_SPEC` 可借別夾附件。不改已選的 X、Y、檔名或 `$ref` 基準；有改兩字時結果行另列實際值，免得拿 B 的成功當 A 的。直接啟動 `use`，不經 `aos exec`。要再經它，先把物件路徑放進 argv；元表重設、普通執行檔清掉 `AOS_OBJ` 的舊規則都不動。

沿用 proto8 N-45：先用 `$ref` 組檔（相對寫它的檔，含 `#/…` 和陣列合併），保留 `$env` 到上述環境層次再解，支援 `$path`、`$prefix`。`$ref` 的陣列是多個引用，不是字串格。缺值、壞引用、循環判失敗。proto9 登記程式的 `$AOS_xxx` 不移來，免得字面參數被換兩次。

**4、5：不再靠宣稱。** `.decl/` 留作四處之一，不另要 X 寫名冊，舊 `.decl` 單檔、`--claims` 和新格式裡的 `include`、`at` 都不需要。Y 要求 Z 就寫一條：

```json
["aos","decl","--check",{"$env":"AOS_OBJ"},"--spec","aos-spec/base/req"]
```

子檢查重設兩字。仿 `AOS_MT_BUSY` 傳本次祖先鏈，按實際 X、Y 身分判重，重入報鏈並失敗，兄弟不算。這防誤遞迴，防不了任意程式清環境，仍要限時。只借幾條才用 `$ref`，那不會帶來 Z 的 `use`、`envs` 或其餘分檔。`at` 是呼叫前綴，不是路徑；驗 agent 的 timer 就明寫 `aos req X agent timer ls -j`，共用檢查程式可接前綴各字，不把 `agent timer` 黏成一字。

## 3：v1 怎麼收

**只留一道方向題：還要不要不叫醒 X 就能查到結構化的呼叫表？**

- **建議留，與題目分開。** 另址存已展開的 `calls`，沿用 `aos decl X [words…]` 和讀表工具。`aos call` 仍能選側，離線 `help` 有資料，`cost` 先查 `.cost`，沒有才讀表。四份共用表移出四處，寫表時把 `include/at` 展開，不當資格證明。舊比對 help 的檢查退回寫表者的測試。代價是仍要維護表的讀寫。
- **不要表。** `call` 只看入口，兩側都有就請明選；`help` 少了離線備援，價格須搬到 `.cost`，讀表工具要改。不能從任意 shell 指令反推這些資料。

兩案都讓 timer 的 8 條形狀只留一份，留表就用共用表，不留就用 timer 自己的 usage 資料，仍供 `timerdecl.py` 和 help 讀。49 條規範、8 條實作、5 條拆寫不動。`ls` 成功不保證不重用名字或最多晚一秒；在暫存樹做新增、刪除、再新增及控時測試，別在真的 X 排工作。第 6～8 步不要照舊往 requires 塞。

**先試**：暫存樹另放上例 Y，兩個沒宣告的 X 同樣回答 help，只有一個 state 退 7。再換記錄送單的 `use`，四處各放一題，末夾多放一份壞檔，核對次序、覆蓋和總碼。先別換正式檔：`proto9/lib/base/aosdeclfile.py` 的 `clear()` 啟動會刪 `.decl/` 裡非點名的 JSON。必須先搬寫表者、停舊清理，舊行程不再寫這裡後，才可共用那個名字。
