.decl 第一版施工紀錄（線 decl-v1-1219）：fable-3 的搬法前五步都做完、交了，還沒裝進活樹；這頁寫做了什麼、怎麼驗、timer 精簡的數字、照慣例自己定了什麼、留給他的事。

# decl-v1-1219

← [12-19](../README.md)｜提案 [fable-3](../think-1219/fable-3.md)｜裁決 [think-1219](../think-1219/README.md)｜施工用的定案單 [design](design.md)（英文，給動手的 opus 讀）

依據：他 12-19 傍晚點頭開工 .decl 前兩步與試 timer；同晚再說兩件：「版號要用的話，一律用aaa-x.y.z這種」、timer 的規則「可以自行看看說哪些是實作面的選擇，哪些是真正必要的通用共識」。fable 指揮、opus 動手（五隻），每步一筆、可以單獨退。

## 結論

- 五步都交了，程式在 repo、**還沒裝**（活樹沒碰）。換版之後才生效。
- 現在一份介面＝規範樹裡一個夾：`decl.json`（宣告）＋規範頁＋程式；名字就是位址（`aos-spec/agent/timer`）。物件在自己的 `.decl` 裡 `include` 它就算宣稱；沒人擋，沒做到是宣稱的人自己的風險。
- 已經有四份介面：`base/req`、`base/ext`、`proc`、`agent/timer`。跑著的 kernel、agent、llm kernel、webchat 的 `.decl` 都改寫成「include 幾份介面＋自己多的那幾條」。
- `aos decl X` 照舊印攤平後的全部；`aos decl --claims X` 印它宣稱了哪些介面；`aos decl --check X` 當連結器。直接 `cat X/.decl/x.json` 只看得到 include 與多的那幾條，要看全部用 `aos decl`。

## 五步與 commit

| 步 | commit | 做了什麼 |
|---|---|---|
| 1 | `70b97f3f0` | `.iface` 退場：規範兩棵樹刪 `base/iface/`、`req/callable.md`，`base/main.md`「Interface」改成新意思；`layout-check` 那個字串；規範檢查器拆成四檔，`--same-as` 只比夾與 `.md`（程式與 `decl.json` 只在英文正本） |
| 2 | `66833f98e` | 讀的人學會 `include`（含 `at`）、另外六個基礎操作當鍵、一樣的條只算一次；`aos decl --claims`；新頁 `base/decl-include.md`、`cmd/decl-check.md`；版號寫法寫進位址那段 |
| 3 | `40fc886b6` | 頭三份 `decl.json`（req、ext、proc）；寫的人改成 include 加額外的條 |
| 4 | `fb72217cd` | `aos decl --check` 當連結器：include 進來的條一樣查，多兩種發現 `unresolved`、`clash`，操作鍵查元表檔在不在 |
| 5 | `a3e862a2d`（純拆檔）、`d77c0da0d` | timer 變成第一份完整介面：help 從 `decl.json` 印，頁逐條分過 |

最後一筆（這頁、手冊 `decl.md` 補 include、`base/impl.md` 記寫的人怎麼選）跟這頁同一個 commit。

## 怎麼驗的（都在 `~/aos/scratch/decl-v1-1219/`，活樹沒寫、沒下令）

- **舊的 `.decl` 一字不差**：把今天所有的 `.decl`（活樹 12 份、安裝 8 份、基準安裝 8 份）抄到暫存，每份用 14 組字跑 `aos decl`，新舊逐位元組比：392 次 0 不同；`aos help`、`which`、`cost` 同樣 392 次 0 不同。每一步交件前都跑、最後在最終 HEAD 再跑一次。
- **新功能**：52 項（include 各種寫法、`at`、迴圈、找不到、同鍵兩次、操作鍵、`--claims`）與 24 項（`--check` 的新發現）小測，全過。
- **五種本體 0 漏**（最終 HEAD `d77c0da0d`，暫存樹）：root kernel 21 條、fsm agent 72 條、eca agent 86 條、llm kernel 27 條、webchat 14 條，`aos decl --check` 全部 0 mismatch、0 not declared、0 unresolved、0 clash；跳過的只有 `agent hook <event>` 那四條（鍵裡有 `<name>`，沒有字可以問）。eca 那隻起了 agent 本體、沒開 CLI、沒叫模型。
- **timer 的 help 不變**：同一個根路徑先後用舊、新安裝起 fsm agent，把每一級 help 全走一遍（202 次呼叫），0 不同；`aos help X agent timer` 與 `… add` 逐位元組相同。
- **宣告檔讀不到時**：拿掉安裝裡的 `iface/agent/timer/decl.json` 再起，agent 照起、timer 照跑，help 那一級說一行、log 記一行警告。
- 行程：開工前與收尾 `pgrep` 對過，活樹 22 支 pid 沒變，自己起的一支不剩。

## timer：精簡到哪

舊的兩頁 70 條逐條問同一題：「另一份不同的 timer 違反這條，會不會害到呼叫的人？」會就留，不會就搬去 `impl.md`（別的實作不用守）。

| 去向 | 條數 | 例子 |
|---|---|---|
| 留在規範 | 49 | 各種排程什麼時候到點、名字不回收、漏掉的怎麼補、失敗不重試、最多晚 1 秒 |
| 搬到 `impl.md` | 8 | 另起一支 timer proc、掛了重起三次、log 記哪幾種 |
| 拆兩半（承諾留、做法搬） | 5 | 「agent 沒了就不再叫」留，「因為 stdin 斷了」搬 |
| 形狀，進 `decl.json` | 8 | `add` 的用法列、旗標、預設值、`once|skip`、`ls` 的欄 |

位元組（英文正本）：

| | 之前 | 之後 |
|---|---|---|
| 規範三頁（別的實作也要守） | 10412 | 9791 |
| `impl.md`（只說我們怎麼做） | 沒有 | 2342 |
| `decl.json` | 沒有 | 2107 |

中文三頁 9216 → 8840，`impl.md` 1961。程式裡手打的 timer 列拿掉 1152 位元組，`timercmds.py` 另外四句用法也改成讀宣告。

老實說：**要守的規範只少 6%**。timer 大半是行為，形狀只佔一成，能搬去 `impl.md` 的也不多。賺到的是同一份簽名原本打四遍（英文頁、中文頁、help 列、錯誤訊息），現在只有 `decl.json` 一份，help 不會再跟規範對不上。全表：[timer-rules-main](timer-rules-main.md)、[timer-rules-detail](timer-rules-detail.md)。

## 照慣例自己定的（沒問他）

- 位址四種寫法：`/…`、`$AOS_HOME/…`、`aos-spec/…`（先 `AOS_IFACE_DEFS` 再 `$AOS_HOME/iface/`）、其餘從寫 include 的那個檔所在夾算（C 的 `"…"`）。規範樹裡的介面互相 include 一律寫 `aos-spec/…`。
- 同一個鍵：include 之間相等算一次、不等就都不算；自己寫的蓋在 include 上面、逐欄蓋（C 的重複宣告、C++ 衍生類別蓋掉）。
- `at` 底下只帶 exec、req 的鍵進來，另外六個操作的鍵不帶（plan9 mount：掛上來的東西的根不是掛載點的上層）。
- 找不到的 include：不算、說一行、不跑任何東西；`--claims` 照列（它確實宣稱了）、`--check` 列成 `unresolved`。繞圈的也算。
- `proc` 介面不含 ext：webchat 沒有清單，可有可無的字不進介面。
- 寫的人只宣稱 help 列蓋得住的介面，讀回來會少東西就照舊全寫。
- `aos decl` 收 `*.json` 檔當一份介面檔讀。

## 跟提案對不上的

- fable-3 說出廠的 `aos` 不讀另外五個操作的覆寫檔，查了程式不是：`aosops.py` 七個操作都經 `find_mt`。規範頁沒寫那句。
- fable-3 的 `proc` 介面含 ext，實際沒含（上面那條）。

## 還開著的

- **等換版**：重裝之後 `aos decl --check` 在活樹各跑一次；另一條線（eca-kernel）的規範 `agent/eca/readme.md` 還沒列 `kernel`，規範檢查器現在整棵樹會報那一行，不是這條線的。
- **第 6～8 步沒做、等他點頭**：portable 兩個標記、其他領域一個一個搬（mail 最後）、從宣告產生工具說明。
- `proto9/lib/agent/README.md` 5.2 KB，本來就超過 4 KB，沒順手重排。
