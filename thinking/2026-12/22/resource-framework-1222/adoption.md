resource-framework-1222 的採納表：合稿檢查（astra、argon）、fable 審計畫、Argon 審計畫與提案，每一點收不收、改在哪；以及 12-21 的 A～D 怎麼處理。

# 採納表

← [README](README.md)｜設計 [design.md](design.md)｜計畫 [plan.md](plan.md)

## 12-21 的 A～D

| 題 | 處理 | 理由 |
|---|---|---|
| A 自宣檔名 | **更新，留給他（U3）** | 推薦仍是 `cost.json`；新增：單一可執行檔（含可執行的 decl）用隱藏的旁檔 `.F.cost.json`，decl 本來就跳過點開頭的檔，decl 規則不用改。三方一致。 |
| B `.add`／`.sub` 放哪 | **拿掉** | 他 12-21 晚第 755 段說成本格式寫成 spec、運算跟著 spec 走，等於選了「放在格式那一夾」。三方一致。 |
| C 要讀數的詞 | **拿掉，定 `readings`** | 有前例（`limit/ways.md`、`attention/main.md` 已用），`stat` 是 base 的七個基本操作之一。二比一（argon 想問他）；opus 照前例定。 |
| D 宣稱能不能裝物件值 | **拿掉** | 運算時傳的值一律是普通 JSON，才能保持運算是純的、可重播；他說的「資源可以是 aos 物件、底下有 .add/.sub」由型別的 spec 夾承擔。三方一致。 |

## 合稿檢查（design-r3 → r4）

兩位都沒簽，挑的全收，fable 改完沒留新異議。詳見 [round3-fixes](work/round3-fixes.md)。

| 來源 | 挑的錯 | 收不收 | 改成（design.md 節） |
|---|---|---|---|
| argon | 「不做」清單還寫著「共同貨幣」 | 收 | 改成「強制的共同單位、內建匯率」（§12） |
| argon、astra | 標籤不同時 add／merge 怎麼辦沒說；分組合併的形狀沒說 | 收 | 標籤不同是 `invalid`；另開 `merge_by` 分組、明確丟掉別的標籤（§2、§10） |
| argon、astra | `null` 傳播跟比大小、換算衝突 | 收 | `null` 傳播只在加減合併；比大小、壓數字、換算缺欄位回 `missing` 並列路徑（§2） |
| astra | 沒宣告目標又沒程式時，`no_conversion` 與 `unsupported` 打架 | 收 | 先看目標，再看程式，再看缺什麼（§5） |
| argon | 換幣別時沒地方說要換成哪種幣 | 收 | 錢自己換錢，目標幣別與匯率放 `inputs`（§5） |
| argon | 只有換算能宣告要吃的輸入 | 收 | 六種運算都能宣告（§6） |
| argon、astra | 有 `.sub` 程式的型別用不到檢查連續性的 diff | 收 | `ops` 也給 `diff`（§10） |
| argon | `readings <format>` 只印一筆，裝不下多個呼叫者 | 收 | 每個系列一行（§3） |
| astra | `event` 多一層沒寫明 | 收 | 寫明（§7） |

## fable 審計畫（第 1 次，10 點，「not yet」）

全收，寫成 plan.md 第 2 版。

| # | 挑的 | 改成 |
|---|---|---|
| 1 | stat、快照、diff、`readings <format>` 沒有規範頁 | 第 1 步加 `<home>/type/stat.md` |
| 2 | 第 3 步 llm 那半其實要等第 2 步 | llm 的 `readings` 移到第 2 步，第 3 步只剩 eca |
| 3 | 計畫給 tokens 型別多加了 `from`、`sec` | 照設計：呼叫者是快照的 `series`；時間是另一種型別 |
| 4 | 「重起就換 epoch」對帳本來源的計數器是錯的 | 每種來源各寫規則；帳本撐過重起就不換，刪帳才換 |
| 5 | 程式壞掉（亂吐、怪退出碼、逾時）沒定義 | 另一種錯 `broken`，不退回規則；預設 5 秒（設計修正 3） |
| 6 | 「型別可說某標籤不能丟」沒有鍵 | `"keep": true`（設計修正 1） |
| 7 | 錢的小數怎麼算沒定 | `"decimal": 6`、四捨六入五成雙、比大小用未進位的值（設計修正 2） |
| 8 | 第 4 步讀速沒名字、時間換錢沒程式、注意力的多欄硬加沒有單位 | 輸入叫 `speed`；列出時間的 `.convert`；注意力只給比大小、不給壓數字 |
| 9 | `claim/` 不在 U1 裡；價格與時薪是「輸入格式」 | `claim/` 成獨立夾、列進 U1；輸入格式只是一頁、沒有 `type.json`（設計修正 5） |
| 10 | decl 沒檢查「壓數字不違背比大小」 | `check-type` 拿樣本逐對檢查 |

## fable 審計畫（第 2 次 6 點加 1 小點「not yet」、第 3 次「agree」附 3 註記）

全收，改進 plan.md 第 3 版與 design.md。

| 次 | 挑的 | 改成 |
|---|---|---|
| 2-1 | `claim/`、`hourly.md` 沒寫進設計的 §12 與 U1 | 補上 |
| 2-2 | 小數：JSON 讀進來已經是浮點；換算的程式產出沒人進位 | 從最短的十進位字面讀；誰產出誰進位，樣本會測（修正 2） |
| 2-3 | 錢的壓數字沒有固定單位（單位就是幣別） | 錢自帶 `.scalar` 程式，單位＝幣別（修正 7） |
| 2-4 | 第 3 步讓一筆快照有兩個 epoch | eca 只報 cgroup 的計數器；記帳那條不即時提供 |
| 2-5 | llm kernel 怎麼知道帳被刪了 | 帳本旁放一個 epoch 記號檔，刪帳的人換掉它；手改偵測不到，規範寫明 |
| 2-6 | 價格把美元寫死 | 價格讀數帶 `currency`，換算照抄（修正 8） |
| 2-小 | `attention.used/v1` 沒寫種類與比大小 | 補上 |
| 3-a～c | 價格帶幣別沒寫進設計；注意力累計的 epoch 規則；程式數 3 應為 4 | 補上 |

## Argon 審計畫（A 審查 7 點、B 提案 5 點）

| # | 內容 | 收不收 | 理由／改法 |
|---|---|---|---|
| A1 | llm kernel、eca-kernel 今天根本沒有 `readings`，「原樣不變」不成立 | 收 | opus 查過 lib 屬實。沒有的地方，不帶參數的 `readings` 退 2 並列出提供哪些格式；attention 的原樣不變另測（設計修正 6） |
| A2 | attention 的「一則花多少」和「累計用了多少」混成一個型別 | 收 | 拆成 `attention.read/v1` 與 `attention.used/v1` |
| A3 | 錢的加減用浮點會錯；`currency` 不能丟沒有鍵 | 收 | 同 fable 6、7 |
| A4 | 沒顧到 speccheck、上層 readme 目錄、安裝會不會帶上程式 | 收 | 寫進「基本規矩」 |
| A5 | `eca.scope/v1` 的 CPU 單位沒定；tokens 多了 `from` | 收 | 定 `cpu_usec`，帳本的 `cpu_sec` 乘一百萬投影；`from` 拿掉 |
| A6 | 程式壞掉與協定內的失敗沒分開；測試漏 `part`、`match` 等 | 收 | `OpError` 與 `Broken` 分開；測試補齊 |
| A7 | 新測試沒登記進 `test/run` 與 README；第 2～4 步沒寫測試檔名 | 收 | 每步寫明測試檔並登記 |
| B1 | 時間換錢用通用的「每小時多少錢」，不綁使用者時薪 | 收 | `cost.hourly/v1`；使用者的時薪只是它的一個來源（設計修正 4） |
| B2 | 第 2 步就做 aos-C 那句的端到端測試 | 收 | 三種情況：有價、沒價、換不了 |
| B3 | lib 給一個純函式算宣稱檔的位置 | 收 | `claim_path` |
| B4 | 新型別的 decl 也跑 `test/fit` | 收 | 第 1 步起 |
| B5 | 第 3 步要測刪帳換 epoch、`--again` | 收 | 刪帳放第 2 步（llm），`--again` 放第 3 步；依 fable 4，`--again` 換的是記帳那條的 epoch，不是換系列 |

沒有不收的。B5 的一半跟 fable 4 衝突（`--again` 是換系列還是換 epoch），照設計 §4 與 fable 的讀法：換 epoch。
