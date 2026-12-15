這份是「照 12-14 界面結構六題的推薦，整理 proto9/spec/aos 的 base、iface 兩夾」的施工計畫入口：結論、範圍、順序與會撞到的線、新名字、要問的題（只擬計畫，沒動規範、程式，沒 commit）。

# 界面結構施工（12-15 早）

← 設計：[界面結構-1214](../../14/界面結構-1214/README.md)｜線 iface-struct-1215｜opus 擬的；日索引那一列沒加（窗口加）

依據：使用者 12-14 晚對六題「都按照推薦。」；12-15 早「我迫不及待想要用到最新的架構了，趕快去實作吧」，選項框選「照新結構整理 proto9/spec/aos：一個界面一夾（README.md／.exec／.iface）、map/ 搬進各界面夾、speccheck 跟著改；先交給我們整理 base、iface 兩夾」。他說過要親手「從最基礎的根基開始」整理 spec/aos，所以這次**不改寫任何條文**，只搬位置、補入口、改連結。

## 結論

1. **這次動三個介面**：base、iface、iface-check（iface 夾裡的子介面）。各自的出處表從 `map/` 搬進自己的夾，改名叫 `map.md`；README 第一行補一句「現在有哪幾樣」；iface 補一行指到概念（概念那兩行是他手寫的，留在 base，不搬）。詳 [02](02-兩夾前後.md)。
2. **半頁整理規矩**寫進 `spec/aos/README.md`，放在「## 規矩」之後、「## 檔案一覽」之前，新開一節。全文草稿在 [01](01-整理規矩.md)。
3. **`.exec`、`.iface` 這次一個都不放。** 三個介面都沒有現成的程式：iface 與 iface-check 的程式是他 12-14 親口叫刪的（commit debeb17a3），重寫是開新工作（鐵律 2），而且原本那支近千行、不是小事（審查建議 2）；base 的實作是夾外的 `aos` 指令（很大），照第 4 題該用連結，但沒有檢查器時把實作放進 `.exec` 會被介面通用規範第4條當成檢查器亂跑。所以 `$AOS_HOME/iface/` 這次沒東西可抄。詳 [03](03-speccheck-install-exec.md)。
4. **speccheck 改四個模組約十五行**（另改說明兩處），讓它認「介面的夾裡的 `map.md`」，舊的 `map/<名>.md` 照認。已在暫存區照抄一份 repo 試過：搬完三份、改完 speccheck，輸出跟現在逐行一樣（6 errors、81 warnings，只差路徑）；故意塞錯的鍵抓得到。詳 [03](03-speccheck-install-exec.md)。
5. **install 改一行**：抄 `doc/spec` 時除了刪 `map/`，再刪各夾的 `map.md`，裝出來的東西跟現在一樣。暫存區裝過一次，`doc/spec` 裡沒有 map。
6. **會動 20 個檔**：搬 3、改 17（規範夾 10、speccheck 6、install 1），沒有新增、沒有刪除（搬走的三個舊路徑要用 `commit-request --rm`，照規矩卡先問窗口）。清單與驗法在 [04](04-動到的檔與驗法.md)。

## 範圍：其餘的介面這次不搬 map、也不動結構

推薦：**agent、kernel、proc、eca、llm 這幾個夾，和所有單檔的介面（req、tooldef、hook、home、aos-cmd、ext-common、wca、webchat、agent-src、timer、各擴充），出處表這次都留在 `map/`，結構也不動。**

理由：

- 他說的是「先交給我們整理 base、iface 兩夾」，而且要親手從根基往上整理；第 6 題的推薦本來就是「照它整理完 base、iface 兩夾，用順了再升」。先拿兩夾試，規矩不順還改得動。
- 單檔的介面沒有夾，`map.md` 放不進去；要放就得把 `req.md` 變成 `req/README.md`，那是動結構，由他整理到那裡時決定。
- `map/agent/` 一夾混了 agent 本體與 goal、compact、tools-call、as-kernel 四個擴充的出處（as-kernel 還住在 kernel 夾），拆法要另想，不是機械搬家。
- 今天另外三條線正在改 `aos-cmd.md`、`req.md`、`home.md`、`kernel` 與它們的 `map/` 檔，現在搬就撞。
- speccheck 兩種位置都認，所以「一半在夾裡、一半在 `map/`」這段過渡不會出錯；`spec/aos/README.md` 與 `map/README.md` 會寫明哪三份已經搬走。

代價：一段時間內出處表有兩個地方可找。入口寫清楚就夠。

## 順序與會撞到的線

今天同時在跑的三條線：aos 指令讀 `.aosm`、換版＋aos-boot、aos-mount。

| 步 | 做什麼 | 會撞到誰 | 怎麼排 |
|---|---|---|---|
| 1 | speccheck 改成兩種位置都認（commit 1） | 沒有人動 speccheck | 隨時可做，先做 |
| 2 | 搬三份出處表、改連結、README 補句、寫半頁規矩（commit 2） | **aos 指令讀 `.aosm` 那條**：照它的計畫（[aos指令-1214/04](../../14/aos指令-1214/04-差距與順序.md)）會改 `base/02-操作.md`、`map/base.md`、`iface/README.md` 第4條的 ps、`map/ext-common.md`、`spec/aos/README.md` 的版號表、`base/README.md` 檔頭的版號 | 等它把規範那一筆交出去再搬；開工前先 `commit-request claims` 看，沒人佔才 claim 這一步的檔。它若還沒開始動規範，就先 claim、快搬快交，交完通知它改寫 `base/map.md` |
| 3 | install 改一行（commit 3） | **換版＋aos-boot 那條**改 `proto9/install/install` | 等它交完再改。晚一點沒關係：沒改之前裝出去只是 `doc/spec` 多三份 `map.md` |

aos-mount 那條動 `proto9/tool/p9ft/`，跟這次沒有共同的檔。

這次刻意**不碰** `base/01-概念.md`（他手寫的；裡面「下一份 [02-呼叫]」那個連結沒斷，`.aosm` 那條也列了要動它）和 `base/02-呼叫.md` 那個殘檔（刪要他說）。

## 新名字

| 名字 | 他會在哪看到 | 放什麼 | 新的嗎 |
|---|---|---|---|
| `map.md` | `base/`、`iface/`、`iface/iface-check/` 夾裡 | 那個介面每一條的出處（原本 `map/<名>.md` 的全文，四節照舊） | 不新：第 5 題推薦「沿用現成的字」，他答照推薦 |
| 「現在有…」 | 三份 README 的第一行 | 這夾現在有概念、規範（文字）、檢查器、實作、出處裡的哪幾樣 | 不新：第 1 題推薦裡寫的後果 |
| 「一個介面一夾」 | `spec/aos/README.md` 新的一節標題 | 半頁整理規矩 | 只是標題，不是新詞 |

**沒有新的詞、指令、旗標、資料夾名，speccheck 也不加新的檢查代號。** 用字照規範現成的「介面」，不寫「界面」（他第 706 段說的界面就是規範裡的介面；規範全夾只有引他原話時出現界面）。也避開「介面夾」：介面通用規範第5條已經拿它叫「拿去比佈局的那個 A」，跟這次放東西的夾不是同一種，草稿裡一律寫「介面的夾」或「`<名>/`」。

## 要問使用者的

**沒有。** 這次照推薦做，碰不到他說過的話；沒答到的都照「實作時自然可解」處理，寫在分檔裡。

不擋這次施工、他整理到那裡時自然會碰到的（不追問、不列待辦，只記在這）：iface 的檢查程式要不要重做（他 12-14 刪的）；`base/02-呼叫.md`、`user.md`、`tool-shell.md` 三個空殼刪不刪；其餘介面什麼時候搬 map。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-整理規矩](01-整理規矩.md) | 半頁規矩的位置、全文草稿、每一句的來源 |
| [02-兩夾前後](02-兩夾前後.md) | base、iface 兩夾前後的樹與逐檔對照、搬後要改的連結；三份 README 與兩份入口要補改的句子 |
| [03-speccheck-install-exec](03-speccheck-install-exec.md) | speccheck 要改的每一行（已在暫存區試過）；`.exec`／`.iface` 每個介面這次放不放；install 改的那一行與 `$AOS_HOME/iface/` 清單 |
| [04-動到的檔與驗法](04-動到的檔與驗法.md) | 搬移、修改、新增、刪除分開列；每一筆怎麼做；驗法（全在暫存區或 repo 內，不碰活樹） |
| [05-審查](05-審查.md) | 沒參與規劃的 opus 審：三條必修、七條建議、tooldef 那題 |
| [06-施工紀錄](06-施工紀錄.md) | 施工照計畫與審查做了什麼、驗的結果、採了哪幾條建議、沒做的 |
| [07-tooldef施工](07-tooldef施工.md) | 加做的那一筆：tooldef 做成第一個三位一體的介面的夾（.exec＋tooldef.json），.exec 比 demo 改了什麼、驗的結果 |
